-- ===================================================================
-- Paneles Maestro NEXUN · Acceso con usuario, clave y roles (Supabase)
-- Proyecto: litcgpyvmmhljdejugwo
-- Roles: admin (todo) · estrategia (todo sin montos de inversión)
--        operativo (monitoreo, redes, radar y escucha; sin pauta)
-- ===================================================================

create table if not exists public.panel_usuarios(
  id bigserial primary key,
  panel text not null default 'gustavo-ayon',          -- id del candidato (ficha.json → id)
  usuario text not null,
  nombre text,
  clave_hash text not null,                             -- crypt(clave, gen_salt('bf'))
  rol text not null check (rol in ('admin','estrategia','operativo')),
  activo boolean not null default true,
  intentos int not null default 0,
  bloqueado_hasta timestamptz,
  creado timestamptz not null default now(),
  ultimo_acceso timestamptz,
  unique(panel,usuario)
);
create table if not exists public.panel_sesiones(
  token text primary key,
  usuario_id bigint not null references public.panel_usuarios(id) on delete cascade,
  creado timestamptz not null default now(),
  expira timestamptz not null                           -- 12 horas
);
-- Claves de datos que solo se entregan con sesión iniciada
create table if not exists public.panel_protegidos(clave text primary key);
-- Claves de datos que puede leer cada panel
create table if not exists public.panel_claves(panel text not null, clave text not null, primary key(panel,clave));

alter table public.panel_usuarios enable row level security;
alter table public.panel_sesiones enable row level security;
alter table public.panel_protegidos enable row level security;
alter table public.panel_claves enable row level security;
revoke all on public.panel_usuarios, public.panel_sesiones, public.panel_protegidos, public.panel_claves from anon, authenticated;

-- Alta de un candidato nuevo (ejemplo con Gustavo):
--   insert into panel_protegidos values ('nayarit'),('gus-80d532fb');
--   insert into panel_claves values ('gustavo-ayon','nayarit'),('gustavo-ayon','gus-80d532fb');
--   insert into panel_usuarios(panel,usuario,nombre,clave_hash,rol)
--     values ('gustavo-ayon','mitzi','Mitzi López Valle',extensions.crypt('CLAVE',extensions.gen_salt('bf')),'admin');

-- ¿Se permite entregar datos de esta clave en esta llamada?
-- Las funciones get_* llevan "and nx_permitido(<clave>)"; panel_datos activa nx.ok tras validar la sesión.
create or replace function public.nx_permitido(p_clave text) returns boolean
language sql stable security definer set search_path=public as $$
  select not exists(select 1 from panel_protegidos where clave=p_clave)
      or coalesce(current_setting('nx.ok',true),'')='1';
$$;
revoke all on function public.nx_permitido(text) from public, anon, authenticated;

create or replace function public.nx_sesion(p_token text) returns public.panel_usuarios
language sql stable security definer set search_path=public as $$
  select u.* from panel_sesiones s join panel_usuarios u on u.id=s.usuario_id
  where s.token=p_token and s.expira>now() and u.activo limit 1;
$$;
revoke all on function public.nx_sesion(text) from public, anon, authenticated;

create or replace function public.panel_login(p_usuario text, p_clave text, p_panel text default 'gustavo-ayon')
returns jsonb language plpgsql security definer set search_path=public, extensions as $$
declare u panel_usuarios; tok text;
begin
  select * into u from panel_usuarios where panel=p_panel and lower(usuario)=lower(trim(p_usuario));
  if not found then perform pg_sleep(0.4); return jsonb_build_object('ok',false,'error','Usuario o clave incorrectos.'); end if;
  if u.bloqueado_hasta is not null and u.bloqueado_hasta>now() then
    return jsonb_build_object('ok',false,'error','Demasiados intentos fallidos. Intente de nuevo en unos minutos.'); end if;
  if u.clave_hash<>crypt(coalesce(p_clave,''),u.clave_hash) then
    update panel_usuarios set intentos=case when intentos+1>=5 then 0 else intentos+1 end,
      bloqueado_hasta=case when intentos+1>=5 then now()+interval '15 minutes' else bloqueado_hasta end where id=u.id;
    perform pg_sleep(0.4);
    return jsonb_build_object('ok',false,'error','Usuario o clave incorrectos.');
  end if;
  if not u.activo then return jsonb_build_object('ok',false,'error','Este usuario está desactivado. Contacte a la administración del panel.'); end if;
  tok:=encode(gen_random_bytes(32),'hex');
  insert into panel_sesiones(token,usuario_id,expira) values (tok,u.id,now()+interval '12 hours');
  update panel_usuarios set intentos=0,bloqueado_hasta=null,ultimo_acceso=now() where id=u.id;
  delete from panel_sesiones where expira<now();
  return jsonb_build_object('ok',true,'token',tok,'rol',u.rol,'nombre',coalesce(u.nombre,u.usuario),'usuario',u.usuario);
end $$;

create or replace function public.panel_sesion(p_token text) returns jsonb
language plpgsql security definer set search_path=public as $$
declare u panel_usuarios;
begin
  u:=nx_sesion(p_token);
  if u.id is null then return jsonb_build_object('ok',false); end if;
  return jsonb_build_object('ok',true,'rol',u.rol,'nombre',coalesce(u.nombre,u.usuario),'usuario',u.usuario);
end $$;

create or replace function public.panel_logout(p_token text) returns jsonb
language sql security definer set search_path=public as $$
  delete from panel_sesiones where token=p_token returning jsonb_build_object('ok',true);
$$;

create or replace function public.panel_cambiar_clave(p_token text, p_actual text, p_nueva text) returns jsonb
language plpgsql security definer set search_path=public, extensions as $$
declare u panel_usuarios;
begin
  u:=nx_sesion(p_token);
  if u.id is null then return jsonb_build_object('ok',false,'error','La sesión terminó. Vuelva a entrar.'); end if;
  if u.clave_hash<>crypt(coalesce(p_actual,''),u.clave_hash) then return jsonb_build_object('ok',false,'error','La clave actual no es correcta.'); end if;
  if length(coalesce(p_nueva,''))<8 then return jsonb_build_object('ok',false,'error','La nueva clave debe tener al menos 8 caracteres.'); end if;
  update panel_usuarios set clave_hash=crypt(p_nueva,gen_salt('bf')) where id=u.id;
  delete from panel_sesiones where usuario_id=u.id and token<>p_token;
  return jsonb_build_object('ok',true);
end $$;

create or replace function public.panel_usuarios_listar(p_token text) returns jsonb
language plpgsql security definer set search_path=public as $$
declare u panel_usuarios;
begin
  u:=nx_sesion(p_token);
  if u.id is null or u.rol<>'admin' then return jsonb_build_object('ok',false,'error','Sin permiso.'); end if;
  return jsonb_build_object('ok',true,'usuarios',(select coalesce(jsonb_agg(jsonb_build_object('id',x.id,'usuario',x.usuario,'nombre',x.nombre,'rol',x.rol,'activo',x.activo,'ultimo',x.ultimo_acceso,'creado',x.creado) order by x.activo desc, x.rol, x.usuario),'[]'::jsonb) from panel_usuarios x where x.panel=u.panel));
end $$;

create or replace function public.panel_usuario_guardar(p_token text, p_id bigint, p_usuario text, p_nombre text, p_rol text, p_activo boolean, p_clave text)
returns jsonb language plpgsql security definer set search_path=public, extensions as $$
declare u panel_usuarios; nid bigint;
begin
  u:=nx_sesion(p_token);
  if u.id is null or u.rol<>'admin' then return jsonb_build_object('ok',false,'error','Sin permiso.'); end if;
  if p_rol not in ('admin','estrategia','operativo') then return jsonb_build_object('ok',false,'error','Rol no válido.'); end if;
  if p_id is not null and p_id=u.id and (p_activo is false or p_rol<>'admin') then
    return jsonb_build_object('ok',false,'error','No puede desactivar ni quitar el rol de administración a su propio usuario.'); end if;
  if p_clave is not null and p_clave<>'' and length(p_clave)<8 then return jsonb_build_object('ok',false,'error','La clave debe tener al menos 8 caracteres.'); end if;
  if p_id is null then
    if coalesce(trim(p_usuario),'')='' or coalesce(p_clave,'')='' then return jsonb_build_object('ok',false,'error','Escriba usuario y clave.'); end if;
    if trim(p_usuario) !~ '^[A-Za-z0-9._-]{3,40}$' then return jsonb_build_object('ok',false,'error','El usuario solo puede llevar letras, números, punto, guion y guion bajo (3 a 40 caracteres).'); end if;
    if exists(select 1 from panel_usuarios where panel=u.panel and lower(usuario)=lower(trim(p_usuario))) then return jsonb_build_object('ok',false,'error','Ese usuario ya existe.'); end if;
    insert into panel_usuarios(panel,usuario,nombre,clave_hash,rol,activo) values (u.panel,trim(p_usuario),nullif(trim(p_nombre),''),crypt(p_clave,gen_salt('bf')),p_rol,coalesce(p_activo,true)) returning id into nid;
  else
    update panel_usuarios set nombre=nullif(trim(p_nombre),''), rol=p_rol, activo=coalesce(p_activo,activo),
      clave_hash=case when coalesce(p_clave,'')<>'' then crypt(p_clave,gen_salt('bf')) else clave_hash end,
      intentos=0, bloqueado_hasta=null
      where id=p_id and panel=u.panel returning id into nid;
    if nid is null then return jsonb_build_object('ok',false,'error','Usuario no encontrado.'); end if;
    if p_activo is false or coalesce(p_clave,'')<>'' then delete from panel_sesiones where usuario_id=nid; end if;
  end if;
  return jsonb_build_object('ok',true,'id',nid);
end $$;

-- Puerta de datos: valida sesión, rol y que la clave pertenezca al panel del usuario
create or replace function public.panel_datos(p_token text, p_fn text, p_args jsonb default '{}'::jsonb)
returns jsonb language plpgsql security definer set search_path=public as $$
declare u panel_usuarios; r jsonb; lim int; off int; k text;
  permisos jsonb:='{"admin":["get_monitoreo","get_fuentes","get_monitoreo_web","get_pautas","get_radar_reciente","get_redes_diario","get_redes_posts"],
                    "estrategia":["get_monitoreo","get_fuentes","get_monitoreo_web","get_pautas","get_radar_reciente","get_redes_diario","get_redes_posts"],
                    "operativo":["get_monitoreo","get_fuentes","get_monitoreo_web","get_radar_reciente","get_redes_diario","get_redes_posts"]}';
begin
  u:=nx_sesion(p_token);
  if u.id is null then return jsonb_build_object('nx_error','sesion'); end if;
  if not (permisos->u.rol) ? p_fn then return jsonb_build_object('nx_error','permiso'); end if;
  -- el radar es regional y puede compartirse entre paneles: su clave lleva el prefijo «radar:»
  k:=case when p_fn='get_radar_reciente' then 'radar:'||(p_args->>'p_proyecto') else coalesce(p_args->>'p_slug',p_args->>'p_cliente') end;
  if k is null or not exists(select 1 from panel_claves where panel=u.panel and clave=k) then return jsonb_build_object('nx_error','permiso'); end if;
  perform set_config('nx.ok','1',true);
  lim:=coalesce((p_args->>'limit')::int,100000); off:=coalesce((p_args->>'offset')::int,0);
  if p_fn='get_monitoreo' then
    select coalesce(jsonb_agg(to_jsonb(m)),'[]'::jsonb) into r from (select * from get_monitoreo(p_args->>'p_slug') limit lim offset off) m;
  elsif p_fn='get_fuentes' then r:=get_fuentes(p_args->>'p_slug');
  elsif p_fn='get_monitoreo_web' then r:=get_monitoreo_web(p_args->>'p_cliente');
  elsif p_fn='get_pautas' then r:=get_pautas(p_args->>'p_cliente');
    if u.rol='estrategia' then
      r:=jsonb_set(r,'{pautas}',coalesce((select jsonb_agg(x - array['presupuesto','gasto','cpi','cpi_ref','cpm','cpm_ref']) from jsonb_array_elements(r->'pautas') x),'[]'::jsonb));
    end if;
  elsif p_fn='get_radar_reciente' then r:=get_radar_reciente(p_args->>'p_proyecto',coalesce((p_args->>'p_dias')::int,60));
  elsif p_fn='get_redes_diario' then r:=get_redes_diario(p_args->>'p_cliente');
  elsif p_fn='get_redes_posts' then r:=get_redes_posts(p_args->>'p_cliente');
  end if;
  perform set_config('nx.ok','',true);
  return r;
end $$;

grant execute on function public.panel_login(text,text,text), public.panel_sesion(text), public.panel_logout(text),
  public.panel_cambiar_clave(text,text,text), public.panel_usuarios_listar(text),
  public.panel_usuario_guardar(text,bigint,text,text,text,boolean,text), public.panel_datos(text,text,jsonb) to anon, authenticated;
