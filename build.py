#!/usr/bin/env python3
"""Genera el panel de un candidato:  python3 build.py <id-candidato>

Lee plantilla/panel.html y candidatos/<id>/:
  - ficha.json   identidad, textos y claves de datos (reemplaza los marcadores {{...}})
  - foto.txt     foto en base64 (data:image/jpeg;base64,...)
  - adaptar.py   opcional: función adaptar(texto, ficha, carpeta) que ajusta secciones
                 propias del candidato (territorio, rivales, calendario, etc.).
                 Cada cambio debe encontrar su texto exactamente una vez; si la plantilla
                 cambia y un ajuste ya no aplica, el build se detiene con el detalle.
Escribe dist/<id>.html
"""
import json, sys, os, re, importlib.util

base = os.path.dirname(os.path.abspath(__file__))
cid = sys.argv[1]
d = os.path.join(base, 'candidatos', cid)
cfg = json.load(open(os.path.join(d, 'ficha.json'), encoding='utf-8'))
t = open(os.path.join(base, 'plantilla', 'panel.html'), encoding='utf-8').read()

val = {
    'FOTO': open(os.path.join(d, 'foto.txt')).read().strip(),
    'ID': cfg['id'], 'NOMBRE': cfg['nombre'], 'NOMBRE_CORTO': cfg['nombre_corto'],
    'ETIQUETA': cfg['etiqueta'], 'TITULO': cfg['titulo'], 'CLIENTE': cfg['cliente'],
    'SLUG_MONITOREO': cfg['slug_monitoreo'], 'PROYECTO_RADAR': cfg['proyecto_radar'],
    'SUBTITULO': cfg.get('subtitulo', 'Gubernatura Nayarit 2027'),
    'PIE': cfg.get('pie', 'Cuarto de guerra · Nayarit'),
    'ELECCION': cfg.get('eleccion', 'Gubernatura Nayarit 2027'),
    'TERRITORIO': cfg.get('territorio', 'Nayarit'),
    'EXTRA_JS': '',
}

# Ajustes propios del candidato (se aplican antes de los marcadores para poder usar {{...}})
ad = os.path.join(d, 'adaptar.py')
if os.path.exists(ad):
    spec = importlib.util.spec_from_file_location('adaptar_' + cid.replace('-', '_'), ad)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    t = mod.adaptar(t, cfg, d)

t = re.sub(r'\{\{([A-Z_]+)\}\}', lambda m: val[m.group(1)], t)
faltan = re.findall(r'\{\{[A-Z_]+\}\}', t)
assert not faltan, faltan
os.makedirs(os.path.join(base, 'dist'), exist_ok=True)
out = os.path.join(base, 'dist', cid + '.html')
open(out, 'w', encoding='utf-8').write(t)
print('OK', out, len(t))
