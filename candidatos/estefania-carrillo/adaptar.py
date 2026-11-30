# -*- coding: utf-8 -*-
"""Ajustes del panel de Estefanía Carrillo (presidencia municipal de Compostela 2027).

Convierte la plantilla estatal (Nayarit) en un panel municipal:
territorio por zonas y secciones de Compostela, escucha territorial, radar narrativo
filtrado al municipio, rivales locales, calendario de ayuntamientos y sin Medios aliados.
Los datos del territorio salen de territorio.json (misma carpeta).
"""
import json, os, re


def _rep(t, old, new, n=1):
    c = t.count(old)
    assert c == n, 'Se esperaba %d coincidencia(s) y hay %d para: %r' % (n, c, old[:90])
    return t.replace(old, new)


def _corta(t, ini, fin, nuevo, incluir_fin=False):
    a = t.find(ini); assert a >= 0, 'No se encontró el inicio: %r' % ini[:80]
    b = t.find(fin, a + len(ini)); assert b >= 0, 'No se encontró el fin: %r' % fin[:80]
    if incluir_fin: b += len(fin)
    return t[:a] + nuevo + t[b:]


ZONAS = [  # id, nombre corto, perfil, descripción, expresión de localidades (para radar y escucha)
    (1, 'Cabecera de Compostela', 'bastion', 'Cabecera municipal', None),
    (2, 'Sierra y valle', 'solido', 'Ixtapa · Otates · Huicicila · Miravalles',
     r'otates|cantarranas|huicicila|miravalles|refili[oó]n|tepique[ñn]os|ixtapa de la concepci[oó]n|coastecomatillo|el paranal'),
    (3, 'Zacualpan y valle', 'solido', 'Zacualpan · Juan Escutia · Las Piedras',
     r'zacualpan|paso de mesillas|paso de las palmas|juan escutia|las piedras'),
    (4, 'Las Varas', 'bastion', 'Segunda localidad del municipio', r'las varas'),
    (5, 'Costa norte y zona rural', 'solido', 'Chacala · Mazatán · Zapotán · Lima',
     r'chacala|mazat[aá]n|divisadero|el capomo|mamey grande|felipe carrillo puerto|zapot[aá]n|altavista|puerta de la lima|lima de abajo|bella uni[oó]n|el tonino'),
    (6, 'Costa de Jaltemba', 'bastion', 'La Peñita · Guayabitos · Monteón',
     r'pe[ñn]ita|jaltemba|guayabitos|nuevo ixtl[aá]n|monte[oó]n|chulavista|villa morelos|[uú]rsulo galv[aá]n|los ayala|platanitos'),
]


def adaptar(t, cfg, carpeta):
    T = json.load(open(os.path.join(carpeta, 'territorio.json'), encoding='utf-8'))
    LN = T['lista_nominal_vigente']
    zinfo = {z['id']: z for z in T['zonas']}
    zona_de = {}
    for z in T['zonas']:
        for s in z['secciones']: zona_de[s] = z['id']
    nom = {i: 'Zona %d · %s' % (i, n) for i, n, *_ in ZONAS}

    # ---------- Textos generales ----------
    t = _rep(t, '<span class="rz-chip">Nayarit</span>', '<span class="rz-chip">Compostela</span>')
    # Medios digitales = red de páginas (pestaña Nayarit), solo piezas que la mencionan
    t = _rep(t, "fuente: archivo «Pautas Mango Master», pestaña Nayarit", "fuente: archivo «Pautas Mango Master», pestaña Nayarit · solo piezas que mencionan a Estefanía")
    # Medios aliados no aplica: se oculta y no suma al aire
    t = _rep(t, '{{EXTRA_JS}}', '<style>.ni[onclick*="\'t4\'"]{display:none!important}</style><script>window.MED_TOT={};</script>')

    # ---------- Cálculo de la meta (t1) ----------
    locs = {}
    for s in T['secciones']:
        locs.setdefault(s['localidad'], 0); locs[s['localidad']] += s['ln']
    loc_nombres = sorted(locs, key=lambda k: -locs[k])
    loc_idx = {n: i for i, n in enumerate(loc_nombres)}
    regs = ',\n'.join('  { r: %s, ln: %d, est: %d, pags: \'\' }' % (json.dumps(n, ensure_ascii=False), locs[n], locs[n]) for n in loc_nombres)
    t = _corta(t, 'const REGS = [', '\n];', 'const REGS = [\n' + regs, incluir_fin=False)
    regiones = {}
    for s in T['secciones']:
        zn = nom[zona_de[s['s']]]
        regiones.setdefault(zn, [])
        if s['localidad'] not in regiones[zn]: regiones[zn].append(s['localidad'])
    t = re.sub(r"  var REGIONES=\{.*?\};\n", lambda m: '  var REGIONES=' + json.dumps(regiones, ensure_ascii=False) + ';\n', t, count=1, flags=re.S)
    t = _rep(t, 'var LN=969361;', 'var LN=%d;' % LN)
    t = _rep(t, 'var LN=969361, totLN', 'var LN=%d, totLN' % LN)
    secc = [[s['s'], loc_idx[s['localidad']], s['ln']] for s in T['secciones']]
    t = re.sub(r'const SECC=\[\[.*?\]\];', lambda m: 'const SECC=' + json.dumps(secc) + ';', t, count=1, flags=re.S)
    t = re.sub(r'var MUNI=\["Tepic".*?\];', lambda m: 'var MUNI=' + json.dumps(loc_nombres, ensure_ascii=False) + ';', t, count=1, flags=re.S)
    t = _rep(t, "a.download='metas_por_seccion_nayarit.csv'", "a.download='metas_por_seccion_compostela.csv'")
    t = _rep(t, "['seccion','distrito_federal','lista_nominal','meta_votos']", "['seccion','localidad','lista_nominal','meta_votos']")
    t1 = T1_HTML.replace('{LN}', '{:,}'.format(LN)).replace('{SECC}', str(len(T['secciones']))) \
        .replace('{OPC}', ''.join('<option value="%d">%s</option>' % (loc_idx[n], n) for n in sorted(loc_nombres)))
    t = _corta(t, '<div id="t1" class="pnl">', '<!-- ===== T2: MONITOREO ===== -->', t1)

    # ---------- Escucha territorial (t8) ----------
    zonas_js = 'const ZONAS=[\n' + ',\n'.join(
        ' {id:%d,nombre:%s,padron:%s,perfil:"%s",morena:%s}' % (
            i, json.dumps('%s (%s)' % (nom[i], d), ensure_ascii=False), round(zinfo[i]['pct']), p,
            json.dumps('%d secciones · %s electores' % (len(zinfo[i]['secciones']), '{:,}'.format(zinfo[i]['ln_secciones'])), ensure_ascii=False))
        for i, n, p, d, rx in ZONAS) + '\n];'
    t = _corta(t, 'const ZONAS=[', '\n];', zonas_js, incluir_fin=False)
    t = _rep(t, zonas_js + '\n];', zonas_js)  # quita el cierre duplicado
    et_muni = 'const ET_MUNI=[' + ','.join('[/%s/i,%d]' % (rx, i) for i, n, p, d, rx in ZONAS if rx) + ',[/compostela/i,1]];'
    t = re.sub(r'const ET_MUNI=\[\[.*?\]\];', lambda m: et_muni, t, count=1, flags=re.S)
    # la cabecera solo cuenta si la nota no nombra otra localidad del municipio
    t = _rep(t, "function etZona(txt){let b=null;ET_MUNI.forEach(m=>{const x=String(txt||'').search(m[0]);if(x>=0&&(!b||x<b.p))b={p:x,z:m[1]};});return b?b.z:null;}",
             "function etZona(txt){for(const m of ET_MUNI){if(m[0].test(String(txt||'')))return m[1];}return null;}")
    t = _rep(t, "const zm=String(r._z||'').match(/^Zona (\\d)/);const z=zm?+zm[1]:etZona(txt);",
             "const z=etZona(txt);")
    raw = 'let RAW=[\n' + ',\n'.join(
        ' n("2026-01-29",%d,%s,%s,"diagnóstico",%d,"Negativo")' % (z, json.dumps(d, ensure_ascii=False), json.dumps(x, ensure_ascii=False), it)
        for z, d, x, it in DOSSIER) + '\n];'
    t = _corta(t, 'let RAW=[', '\n/* ===================== PIPELINE', raw + '\n')
    t = _rep(t, 'Diagnóstico base: 82 dolores del dossier estatal por municipio (DERFE-INE / IEEN / INEGI).',
             'Diagnóstico base: %d problemas documentados en Compostela (notas de prensa, avisos del Ayuntamiento y Conagua, 2024–2026).' % len(DOSSIER))
    t = _rep(t, "Diagnóstico base (dossier estatal)", "Diagnóstico base (Compostela)")
    t = _rep(t, "' dolores del dossier estatal'", "' problemas del diagnóstico de Compostela'")
    t = _rep(t, "cada nota se ubica en su zona por el municipio que menciona", "cada nota se ubica en su zona por la localidad de Compostela que menciona")
    t = _rep(t, "El dossier estatal queda como diagnóstico base.", "Las notas que no son de Compostela no se cuentan.")
    t = _rep(t, "'dossier estatal':'radar y monitoreo'", "'diagnóstico de Compostela':'radar y monitoreo'")

    # ---------- Radar narrativo (t5) ----------
    muni_js = '  var MUNI=[' + ','.join('[/%s/i,%d,%s]' % (rx, i, json.dumps(n, ensure_ascii=False)) for i, n, p, d, rx in ZONAS if rx) + \
              ',[/compostela/i,1,"Cabecera de Compostela"]];\n'
    t = _corta(t, '  var MUNI=[[/\\btepic\\b/i,1,', '  var ZNOM=', muni_js)
    t = re.sub(r"  var ZNOM=\{.*?\};\n", lambda m: '  var ZNOM=' + json.dumps({i: nom[i] for i in nom}, ensure_ascii=False) + ';\n', t, count=1)
    t = re.sub(r"  var REG=\{.*?\};\n", '  var REG={};\n', t, count=1)
    t = re.sub(r"  var ZORD=\[.*?\];\n", lambda m: '  var ZORD=' + json.dumps([nom[i] for i in nom] + ['Fuera de Compostela'], ensure_ascii=False) + ';\n', t, count=1)
    t = _rep(t, "||'Sin zona');", "||'Fuera de Compostela');")
    t = _rep(t, "r._comp=!!(best&&best.m==='Compostela');", "r._comp=!!best;")
    # en la vista del radar, la primera opción que se recorre es por localidad específica
    t = _rep(t, "MUNI.forEach(function(m){var x=t.search(m[0]);if(x>=0&&(!best||x<best.p))best={p:x,z:m[1],m:m[2]};});",
             "for(var i=0;i<MUNI.length;i++){var x=t.search(MUNI[i][0]);if(x>=0){best={p:x,z:MUNI[i][1],m:MUNI[i][2]};break;}}")
    t = _rep(t, "var GUS=/gustavo ay[oó]n|\\bay[oó]n\\b|alcalde de compostela|presidente municipal de compostela/i;",
             "var GUS=/estefan[ií]a carrillo|\\bestefan[ií]a\\b|presidenta del dif|dif (municipal )?de compostela|dif compostela/i;")
    t = _rep(t, "atender:{l:'Atender como alcalde',c:'#B45309'}", "atender:{l:'Atender en Compostela',c:'#B45309'}")
    t = _rep(t, "m='Obra o programa en Compostela: presentarlo como resultado de su gobierno, con datos.';",
             "m='Obra o programa en Compostela: difundirlo como información del Ayuntamiento y del DIF, sin uso electoral.';")
    t = _rep(t, "m='Positivo en su municipio: compartirlo con orgullo de Compostela y cercanía con la gente.';",
             "m='Positivo en Compostela: compartirlo con cercanía y reconocer a la comunidad.';")
    t = _rep(t, "m='Problema en Compostela: es responsabilidad directa de {{NOMBRE_CORTO}}; responder con la solución y la fecha.';",
             "m='Problema en Compostela: escucharlo y canalizarlo; si toca al DIF, dar solución y fecha. Es tema de campaña para su propuesta.';")
    t = _rep(t, "m='Seguridad en Compostela: comunicar coordinación y prevención como autoridad.';",
             "m='Seguridad en Compostela: solo apoyo a familias y prevención, sin protagonismo.';")
    t = _rep(t, "m='Clima en Compostela: avisos de protección civil del Ayuntamiento.';",
             "m='Clima en Compostela: replicar avisos de protección civil y apoyo del DIF a damnificados.';")
    t = _rep(t, "m='Deporte nacional: es su terreno; opinar como referente.';", "m='Tema nacional: no le suma a la elección municipal.';")
    # fuera de Compostela: no es su elección
    t = _corta(t, "      if(tipo==='pos'){a='aprovechar';m='Positivo en otro municipio:", "    r._a=a; r._m=m;",
               "      a='noentrar';m='Fuera de Compostela: no forma parte de su elección municipal; solo seguimiento.';\n    }\n")
    t = _rep(t, "{{NOMBRE}} es <b>presidente municipal de Compostela</b> (Zona 3 · Costa Sur) y <b>aspirante a la gubernatura de Nayarit en 2027</b>. Eso le da dos papeles: <b>en Compostela es la autoridad responsable</b> y lo que ahí pasa le toca resolverlo; <b>en el resto del estado es aspirante</b> y no responde por esos gobiernos. Cada tema se decide con dos preguntas: <b>¿dónde pasa?</b> y <b>¿qué tipo de tema es?</b>",
             "{{NOMBRE}} es <b>presidenta del DIF de Compostela</b> y <b>aspirante a la presidencia municipal en 2027</b>. Su elección es solo Compostela: lo que pasa en el municipio es su agenda (escuchar, canalizar y proponer) y lo que pasa fuera no le suma. Como el DIF es parte del Ayuntamiento, debe cuidar no usar sus programas con fines electorales. Cada tema se decide con dos preguntas: <b>¿pasa en Compostela?</b> y <b>¿qué tipo de tema es?</b>")
    t = _corta(t, "      fila('Positivo: cultura, deporte, educación, tendencias',", "      '</tbody></table></div>'+",
               "      fila('Positivo: cultura, deporte, educación, tendencias',chip('aprovechar')+' Reconocer a la comunidad, con cercanía.',chip('noentrar')+' No le suma.')+\n"
               "      fila('Obra o programa terminado',chip('aprovechar')+' Información del Ayuntamiento y del DIF, sin uso electoral.',chip('noentrar')+' No difundirlo.')+\n"
               "      fila('Problema: denuncia, servicio que falla, protesta, empleo',chip('atender')+' Escuchar, canalizar y proponer; si es del DIF, solución y fecha.',chip('noentrar')+' Solo seguimiento.')+\n"
               "      fila('Política entre terceros',chip('noentrar')+' Solo si la mencionan.',chip('noentrar')+' No entrar.')+\n"
               "      fila('Seguridad, violencia o tragedia',chip('atender')+' Solo apoyo a familias y prevención.',chip('noentrar')+' No asociar su imagen.')+\n")
    t = _rep(t, "los logros del Ayuntamiento se comunican como información de gobierno; en sus redes personales no deben usarse recursos ni la imagen institucional del Ayuntamiento para promoción personal (artículo 134 constitucional).",
             "las acciones del DIF se comunican como información de gobierno; en sus redes personales no deben usarse recursos, programas ni la imagen institucional del DIF o del Ayuntamiento para promoción personal (artículo 134 constitucional).")
    t = _rep(t, "' por atender como alcalde</b> en Compostela, '", "' por atender</b> en Compostela, '")
    t = _rep(t, "' de Compostela por atender como alcalde.'", "' de Compostela por atender.'")
    t = _rep(t, "{z:'Compostela · su municipio',L:PER.filter(function(r){return r._comp;}),comp:true}", "{z:'Compostela · todo el municipio',L:PER.filter(function(r){return r._comp;}),comp:true}")

    # ---------- Radar de rivales (t6) ----------
    t = _corta(t, '  var ACT=[\n', '  var _ch=null;', ACT_JS)
    t = _corta(t, '<div class="nx-static" role="note" style="background:#EEF6FF;border-color:#CFE3F7;color:#0B3B66"><span aria-hidden="true">ⓘ</span><div><b>Actualizado con la investigación al 28 de noviembre de 20',
               '</div></div>',
               '<div class="nx-static" role="note" style="background:#EEF6FF;border-color:#CFE3F7;color:#0B3B66"><span aria-hidden="true">ⓘ</span><div><b>Investigación al 29 de noviembre de 2026.</b> Ningún partido ha registrado candidaturas; las precampañas de ayuntamientos inician el 24 de enero de 2027. Los rivales aparecen como «mencionados» hasta que haya confirmación.',
               incluir_fin=False)
    t = _corta(t, '  <div class="sec">Tracker de encuestas · Gubernatura Nayarit 2027</div>', '\n\n</div>\n\n\n<!-- ===== T7', TRACKER_HTML)
    t = t.replace('Las notas más recientes del radar de Nayarit que mencionan a los rivales.', 'Las notas más recientes del radar que mencionan a los rivales locales.')

    # ---------- Resumen 2027 (t0) ----------
    t = re.sub(r"  var ENC=\[\n.*?\}\];\n", "  var ENC=[];\n", t, count=1, flags=re.S)
    t = _rep(t, "var HITOS=[['2026-09-10','Inicia el proceso electoral'],['2027-01-04','Precampañas*'],['2027-04-04','Campañas*'],['2027-06-06','Jornada electoral']];",
             "var HITOS=[['2026-09-10','Inicia el proceso electoral'],['2027-01-24','Precampañas'],['2027-05-04','Campañas'],['2027-06-06','Jornada electoral']];")
    t = _rep(t, "*Fechas del calendario federal del INE; las de precampaña y campaña para gubernatura las fija el Instituto Estatal Electoral de Nayarit (IEEN).",
             "Fechas de precampaña y campaña para ayuntamientos del proceso local 2026–2027 (INE · IEEN). Toma de posesión: 17 de septiembre de 2027.")

    # ---------- Ajustes finales ----------
    t = t.replace('font-weight:700">Nayarit</span>', 'font-weight:700">Compostela</span>')
    t = _rep(t, '<span style="font-size:11px;background:#FEF3C7;color:#B45309;padding:3px 12px;border-radius:20px;font-weight:700">● 2º lugar en el careo de Mitofsky (oct 2026)</span>',
             '<span style="font-size:11px;background:#FEF3C7;color:#B45309;padding:3px 12px;border-radius:20px;font-weight:700">● Sin encuestas municipales publicadas</span>')
    t = _rep(t, "' El radar mide la conversación general de Nayarit, no solo la política.'", "' El radar mide la conversación general de Nayarit; los rivales locales todavía aparecen poco.'")
    # el radar abre filtrado a Compostela
    t = _rep(t, "function zonas(){var e=$('rdZona'),v=e.value||'__all',c={};", "function zonas(){var e=$('rdZona'),v=e.value||'__comp',c={};")
    # Medios aliados no aplica a esta candidatura
    t = _rep(t, "+'</b> y medios aliados <b>'+p1(A.aliados.vis/A.vis)+'</b> de los impactos'+(A.aliados.vis?'':' (sin informe de medios aliados en este periodo; el último es de '+(MLG[A.aliados.ult]||A.aliados.ult)+' de 2026)')+'. '",
             "+'</b> de los impactos. '")
    # cobertura: solo cuenta la pauta dirigida a Compostela (la estatal llega sobre todo fuera del municipio)
    t = _rep(t, "mxA=P.reduce(function(m,r){return Math.max(m,+r.alcance||0);},0)", "mxA=P.filter(function(r){return /compostela/i.test(r.zona||'');}).reduce(function(m,r){return Math.max(m,+r.alcance||0);},0)")
    t = _rep(t, "min:pa.reduce(function(m,r){return Math.max(m,+r.alcance||0);},0)", "min:pa.filter(function(r){return /compostela/i.test(r.zona||'');}).reduce(function(m,r){return Math.max(m,+r.alcance||0);},0)")
    t = _rep(t, "Usuarios: parte del universo digital de Nayarit (702,814 usuarios potenciales en redes) que vive en la zona. La pauta estatal se reparte en la misma proporción. No se incluyen anuncios «D1–D5», «prioritaria» o sin zona.",
             "Universo digital de Compostela estimado en 48,160 usuarios en redes (misma proporción usuarios / lista nominal de Nayarit). La cobertura solo cuenta piezas dirigidas a Compostela; las piezas estatales o por distrito llegan sobre todo a otros municipios. La pauta en sus propias cuentas está en Redes sociales.")
    return t


T1_HTML = '''<div id="t1" class="pnl">
  <div style="margin-bottom:10px"><a href="#" onclick="rzIr('t0');return false" style="font-size:12px;font-weight:700;color:#0D71BB;text-decoration:none">← Volver al resumen</a></div>
  <div class="card" style="display:flex;align-items:center;gap:16px;margin-bottom:14px">
    <div class="rs-av"></div>
    <div style="flex:1">
      <div style="font-family:var(--disp);font-weight:800;font-size:20px;color:var(--txt)">{{NOMBRE}}</div>
      <div style="font-size:12px;color:var(--txt-faint);margin:3px 0 9px">Cálculo de la meta electoral · reparto por zona, localidad y sección de Compostela</div>
      <div style="display:flex;gap:7px;flex-wrap:wrap"><span style="font-size:11px;background:#EAF3FB;color:#0D71BB;padding:3px 12px;border-radius:20px;font-weight:700">Compostela</span><span style="font-size:11px;background:#EAF3FB;color:#0D71BB;padding:3px 12px;border-radius:20px;font-weight:700">{{ETIQUETA}}</span></div>
    </div>
    <span class="pill pbl" id="t1Verdict" style="font-size:11px;padding:4px 14px;align-self:flex-start">Define tu meta</span>
  </div>
  <div class="g4" style="margin-bottom:12px"><div class="kpi"><div class="kl">Lista nominal de Compostela</div><div class="kv" style="color:#0D71BB">{LN}</div><div class="ks">INE/DERFE · base de la meta</div></div><div class="kpi"><div class="kl">Votos esperados</div><div class="kv" id="tEmit">—</div><div class="ks">participación × lista nominal</div></div><div class="kpi"><div class="kl">Cuánto ocupamos para ganar</div><div class="kv" style="color:#0B2A45" id="tWin">—</div><div class="ks">votos mínimos al umbral</div></div><div class="kpi"><div class="kl">Referencia 2024</div><div class="kv">28,912</div><div class="ks">votos emitidos · ganó con 56.1%</div></div></div>
  <div class="verdict" id="tVer" style="margin-bottom:16px">—</div>
  <div class="sec">Descubre cuántos votos necesitas para ganar</div>
  <p style="font-size:12px;color:#475569;margin:-4px 0 12px">Modifica la participación esperada y el porcentaje con el que se gana. En 2024 votó cerca del 46% de la lista nominal y la presidencia municipal se ganó con 56.1% (16,228 votos).</p>
  <div class="card" style="margin-bottom:14px">
    <div class="g2">
      <div>
        <div class="calc-row"><div class="calc-lbl">Lista nominal real <small>INE/DERFE corte abr 2026 · fija</small></div><span class="calc-fixed">{LN}</span></div>
        <div class="calc-row"><div class="calc-lbl">Participación esperada <small>% de la lista nominal que vota · 2024: ~46%</small></div><div style="white-space:nowrap"><input class="tinp" id="tParticip" type="number" value="50" min="1" max="100" oninput="tCalc()"> <span style="color:var(--txt-faint);font-weight:600">%</span></div></div>
      </div>
      <div>
        <div class="calc-row"><div class="calc-lbl">Umbral para ganar <small>% de votos emitidos · 2024: ganador 56.1%, segundo 22.7%</small></div><div style="white-space:nowrap"><input class="tinp" id="tUmbral" type="number" value="42" min="1" max="100" oninput="tCalc()"> <span style="color:var(--txt-faint);font-weight:600">%</span></div></div>
        <div class="calc-row"><div class="calc-lbl">Tu meta de votos <small>el número que la campaña se propone</small></div><input class="tinp" id="tMeta" type="number" value="" min="0" oninput="tCalc()"></div>
      </div>
    </div>
    <button class="fbtn" style="margin-top:13px" onclick="tSync()">↺ Igualar mi meta al umbral</button>
  </div>
  <div class="sec">Distribución de tu meta por zona</div>
  <p style="font-size:12px;color:#475569;margin:-4px 0 12px">El municipio dividido en seis zonas por sus secciones electorales: la cabecera, Las Varas, la costa de Jaltemba, la costa norte y zona rural, Zacualpan y valle, y la sierra. Son las mismas zonas de Escucha territorial y Radar narrativo.</p>
  <div class="card">
    <div style="overflow-x:auto"><table class="tbl"><thead><tr><th>Zona</th><th>Lista nominal</th><th>% del padrón</th><th>Tu meta en la zona</th></tr></thead><tbody id="gRegiones"></tbody></table></div>
  </div>
  <div class="sec">Distribución de tu meta por localidad</div>
  <p style="font-size:12px;color:#475569;margin:-4px 0 12px">Cuántos votos hay que conseguir en cada localidad, según su lista nominal.</p>
  <div class="card">
    <div style="overflow-x:auto;max-height:420px"><table class="tbl"><thead><tr><th>Localidad</th><th>Lista nominal</th><th>% del padrón</th><th>Tu meta en la localidad</th></tr></thead><tbody id="tZonas"></tbody></table></div>
  </div>
  <div class="sec">Tu meta distribuida por sección electoral</div>
  <p style="font-size:12px;color:#475569;margin:-4px 0 12px">Las <b>{SECC} secciones electorales</b> de Compostela (0124 a 0195) con su lista nominal y la localidad donde se ubica su casilla. Busca, ordena y descarga el CSV para la estructura territorial.</p>
  <div class="card">
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px">
      <input class="ns" id="tSeccQ" placeholder="Buscar sección..." oninput="tSecc()" style="width:140px">
      <select id="tSeccDist" onchange="tSecc()" style="font-size:11px;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--txt)"><option value="all">Todas las localidades</option>{OPC}</select>
      <select id="tSeccSort" onchange="tSecc()" style="font-size:11px;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--txt)"><option value="sec">Orden por sección</option><option value="ln">Orden por lista nominal</option></select>
      <span id="tSeccN" style="font-size:11px;color:var(--txt-faint)"></span>
      <button class="fbtn" style="margin-left:auto" onclick="tSeccCSV()">↓ Descargar metas por sección (CSV)</button>
    </div>
    <div style="max-height:430px;overflow:auto;border:1px solid var(--line-2);border-radius:10px">
      <table class="tbl"><thead><tr><th style="position:sticky;top:0;z-index:2">Sección</th><th style="position:sticky;top:0;z-index:2">Localidad</th><th style="position:sticky;top:0;z-index:2">Lista nominal</th><th style="position:sticky;top:0;z-index:2">Tu meta en la sección</th></tr></thead><tbody id="tSeccBody"></tbody></table>
    </div>
    <div style="font-size:11px;color:var(--txt-faint);margin-top:8px">Lista nominal por sección del corte INE usado en el panel; la localidad corresponde a la ubicación de casillas del INE. La sección 0183 no aparece en el corte.</div>
  </div>
  </div>

'''

ACT_JS = '''  var ACT=[
    {n:'{{NOMBRE}}',re:/estefan[ií]a carrillo|\\bestefan[ií]a\\b|presidenta del dif/i,c:'#0D71BB',yo:true},
    {n:'Denisse Aguilar Ceja',re:/denisse|aguilar ceja/i,c:'#15803D',tag:'● Aspirante publicada',sub:'PVEM · síndica municipal',d:'Presentada como aspirante el 21 de noviembre de 2026 en la asamblea de Jasmine Bugarín. Fue regidora y es síndica del Ayuntamiento.'},
    {n:'Rosa Mirna Mora Romano',re:/rosa mirna|mora romano/i,c:'#0055A4',sub:'PAN-PRI-PRD (2024) · mencionada',d:'Segundo lugar en 2024 con 22.7%. Exdiputada local. Sin confirmación de aspiración para 2027.'},
    {n:'Romina Chang Aguilar',re:/romina chang|\\bchang aguilar/i,c:'#9F1239',sub:'Morena · expresidenta municipal · mencionada',d:'Gobernó Compostela de 2021 a 2024; originaria de Las Varas. Sin confirmación de aspiración para 2027.'}];
'''

TRACKER_HTML = '''  <div class="sec">Encuestas y antecedentes · Presidencia municipal de Compostela</div>
  <div class="ibox ia" style="margin-bottom:12px;font-size:11.5px;line-height:1.6"><strong>Sin encuestas públicas todavía.</strong> No se ha publicado ninguna encuesta de la presidencia municipal de Compostela para 2027. Mientras tanto, la referencia es la elección de 2024 y la intención de voto estatal. Una encuesta propia por zona daría la medición más confiable.</div>
  <div class="g4" style="margin-bottom:14px">
    <div class="kpi" style="border-left:3px solid #0D71BB"><div class="kl">Ganador 2024</div><div class="kv" style="color:#0D71BB;font-size:16px">56.1%</div><div class="ks">Gustavo Ayón · Morena-PVEM-PT-FxM</div></div>
    <div class="kpi" style="border-left:3px solid #0055A4"><div class="kl">Segundo lugar 2024</div><div class="kv" style="color:#0055A4;font-size:16px">22.7%</div><div class="ks">Rosa Mirna Mora Romano · PAN-PRI-PRD</div></div>
    <div class="kpi"><div class="kl">Votos emitidos 2024</div><div class="kv" style="font-size:16px">28,912</div><div class="ks">cerca de 46% de participación</div></div>
    <div class="kpi" style="border-left:3px solid #B45309"><div class="kl">Lo nuevo en 2027</div><div class="kv" style="color:#B45309;font-size:16px">MC vs Morena</div><div class="ks">la base de 2024 fue de la coalición de Morena</div></div>
  </div>
  <p style="font-size:11px;color:var(--txt-faint);margin:8px 0 0">Fuentes: PREP 2024 del IEEN (vía El Financiero y Yahoo Noticias), Meridiano Nayarit (21 nov 2026) e IEEN.</p>
'''

# Diagnóstico base de Compostela: (zona, dolor, nota, intensidad). Solo problemas documentados en prensa o avisos oficiales.
DOSSIER = [
    (6, 'Agua y servicios', 'La Peñita de Jaltemba: quejas por abasto deficiente de agua desde hace al menos tres administraciones; Conagua clausuró un aprovechamiento irregular (jul 2026)', 3),
    (6, 'Agua y servicios', 'Rincón de Guayabitos: baja presión del pozo «La Gasera» en Mesa, La Joya, Bethel, Esmeralda, El Cerrito y Balcón Turístico (aviso del Ayuntamiento)', 2),
    (6, 'Agua y servicios', 'La Peñita: el basurero «La Colmena» genera problemas constantes a la población', 2),
    (6, 'Inundaciones', 'La Peñita: desbordes del río y marejadas; el huracán Rosa inundó la zona', 3),
    (6, 'Gestión/corrupción', 'Movimiento separatista «Bahía Jaltemba» por centralismo y abandono de la franja costera', 3),
    (6, 'Turismo', 'La derrama de Guayabitos y Litibú no se refleja en servicios para los locales', 2),
    (4, 'Agua y servicios', 'Las Varas: inconformidad por cobro de agua que no llega (prensa local, mayo 2026)', 3),
    (4, 'Empleo y migración', 'Las Varas: economía agrícola (fruta, tabaco, frijol) dependiente del campo', 2),
    (1, 'Agua y servicios', 'Cabecera: suspensiones de agua por mantenimiento de pozos en colonias Conasupo, Subestación, Nueva Esperanza, Buenos Aires y Guadalupana', 2),
    (1, 'Agua y servicios', 'Cabecera: fallas operativas en cárcamos de bombeo del alcantarillado sanitario (aviso del Ayuntamiento)', 2),
    (1, 'Agua y servicios', 'Acuífero Valle de Compostela: Conagua clausura pozos sin concesión y venta ilegal de agua en pipas (2026)', 2),
]
