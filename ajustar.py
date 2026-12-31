"""Cambia el porcentaje de Chicharros con futuro. Lee la petición de la variable PETICION."""
import os,re,sys,json
from pathlib import Path
import semillero
m=re.fullmatch(r'(?:Porcentaje Chicharros con futuro: )?(\d{1,2})(?: ?%)?',os.environ.get('PETICION','').strip())
if not m or not semillero.MINIMO<=int(m[1])<=semillero.MAXIMO:sys.exit(f'Escribe un número entre {semillero.MINIMO} y {semillero.MAXIMO}.')
Path(__file__).with_name('ajustes.json').write_text(json.dumps({'porcentaje':int(m[1])})+'\n')
print(int(m[1]))
