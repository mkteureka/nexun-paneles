# Paneles Maestro · NEXUN

Estructura para reutilizar un mismo panel con varios candidatos.

- `plantilla/panel.html` — diseño, secciones, acceso por roles y lógica. Lleva marcadores `{{...}}` en lugar de los datos del candidato.
- `candidatos/<id>/ficha.json` — identidad y claves de datos del candidato (nombre, etiqueta, título, cliente, slug de monitoreo, proyecto de radar).
- `candidatos/<id>/foto.txt` — foto del candidato en base64.
- `build.py` — genera `dist/<id>.html`:  `python3 build.py gustavo-ayon`

## Supabase
- Usuarios y roles: `panel_usuarios` (columna `panel` = id del candidato).
- Claves de datos permitidas por panel: `panel_claves` (panel, clave). El radar regional usa el prefijo `radar:` (ej. `radar:nayarit`) para poder compartirse entre paneles.
- Claves protegidas (solo con sesión): `panel_protegidos`.
- Puerta de datos: `panel_datos(token, función, argumentos)`.

## Candidatos
| id | Cargo | Estado |
|---|---|---|
| gustavo-ayon | Gubernatura de Nayarit 2027 (MC) | En operación |
| estefania-carrillo | Presidencia municipal de Compostela 2027 (MC) | En construcción: ficha, foto, monitoreo (slug est-452487a5) y búsqueda web listos; falta territorio municipal |

## Pendiente de convertir en módulos por candidato
Territorio (zonas, municipios, secciones, lista nominal), dossier de Escucha territorial, rivales y encuestas, medios aliados, criterio del Radar narrativo y menciones del candidato.
