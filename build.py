#!/usr/bin/env python3
"""Genera el panel de un candidato: python3 build.py <id-candidato>
Lee plantilla/panel.html + candidatos/<id>/ficha.json (+ foto.txt) y escribe dist/<id>.html"""
import json,sys,os,re
base=os.path.dirname(os.path.abspath(__file__))
cid=sys.argv[1]
d=os.path.join(base,'candidatos',cid)
cfg=json.load(open(os.path.join(d,'ficha.json'),encoding='utf-8'))
t=open(os.path.join(base,'plantilla','panel.html'),encoding='utf-8').read()
val={'FOTO':open(os.path.join(d,'foto.txt')).read().strip(),'ID':cfg['id'],'NOMBRE':cfg['nombre'],'NOMBRE_CORTO':cfg['nombre_corto'],
     'ETIQUETA':cfg['etiqueta'],'TITULO':cfg['titulo'],'CLIENTE':cfg['cliente'],'SLUG_MONITOREO':cfg['slug_monitoreo'],'PROYECTO_RADAR':cfg['proyecto_radar']}
t=re.sub(r'\{\{([A-Z_]+)\}\}',lambda m:val[m.group(1)],t)
faltan=re.findall(r'\{\{[A-Z_]+\}\}',t)
assert not faltan,faltan
os.makedirs(os.path.join(base,'dist'),exist_ok=True)
out=os.path.join(base,'dist',cid+'.html'); open(out,'w',encoding='utf-8').write(t); print('OK',out,len(t))
