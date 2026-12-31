"""Chicharros con futuro: empresas europeas en plena recuperación, elegidas a mano.
Su porcentaje está en ajustes.json y tienen sus propias reglas de venta."""
import json
from pathlib import Path
from tesis import eur,n
LISTA=json.loads(Path(__file__).with_name('semillero.json').read_text(encoding='utf8'))
MINIMO,MAXIMO=10,40 # porcentaje del grupo que se puede elegir
PESO=min(MAXIMO,max(MINIMO,int(json.loads(Path(__file__).with_name('ajustes.json').read_text())['porcentaje'])))
TOPE=10 # % máximo por empresa
OBJETIVO=min(TOPE,PESO/len(LISTA)) # % por empresa
STOP=.30 # vende si pierde un 30 % sobre el precio medio pagado
GANANCIA,CAIDA=.50,.25 # si llegó a ganar un 50 %, vende al caer un 25 % desde su máximo
MARGEN=.35 # primera compra: desviación admitida frente al precio estudiado
CARA=2 # no compra por encima del doble de su mínimo anual
BACHE=.15 # no refuerza si pierde más de un 15 %
DILUCION=1.20 # aviso si hay un 20 % más de acciones
NORMAS=[
('Para entrar',[
 'Europea y cotizada, con un valor en bolsa de entre 50 y 1.000 millones de euros.',
 'Viene de pérdidas o de una reestructuración, y su resultado ya mejora.',
 'Su caja mejora en las últimas cuentas. Un plan a cinco años no basta.',
 'Sin una opa en marcha y con el riesgo principal escrito antes de comprar.',
 f'Precio por debajo del doble de su mínimo del último año. *',
 f'Precio a menos de un {MARGEN*100:.0f} % del que se estudió. *']),
('Cuánto comprar',[
 f'Todo el grupo tiene un objetivo de entre el {MINIMO} % y el {MAXIMO} % de la cartera. Lo eliges tú. *',
 f'A partes iguales y con un máximo del {TOPE} % por empresa. *',
 'Subir el porcentaje compra con el efectivo libre; nunca vende otras empresas para conseguirlo. *',
 'Bajarlo no vende nada: solo evita nuevas compras. *']),
('Cuándo no reforzar',[
 f'Si pierde más de un {BACHE*100:.0f} %: no se promedia a la baja. *',
 'Si sus cuentas anuales nuevas dan pérdidas. *',
 f'Si ha aumentado su número de acciones más de un {100*(DILUCION-1):.0f} %, porque tu parte se diluye. *']),
('Cuándo vender',[
 f'Si pierde un {STOP*100:.0f} % sobre el precio medio pagado. *',
 f'Si llegó a ganar un {GANANCIA*100:.0f} % y cae un {CAIDA*100:.0f} % desde su máximo. *',
 'Si unas cuentas anuales nuevas muestran flujo de caja o patrimonio negativos. *',
 'Si el precio salta más de un 45 % de golpe, espera a que otra sesión lo confirme antes de actuar. *',
 'Una empresa vendida no se vuelve a comprar. *']),
('Qué revisar a mano',[
 'Tras cada publicación de resultados: cobros a clientes, ingresos que no se repetirán y deuda.',
 'Si el motivo de la compra ha desaparecido, se retira aunque el bot no lo detecte.'])]
def motivo_venta(x,i,p):
 medio=i['cost']/i['qty'];i['max']=max(i.get('max',medio),p)
 if p<=medio*(1-STOP):return f'Límite de pérdida del {STOP*100:.0f} %'
 if i['max']>=medio*(1+GANANCIA) and p<=i['max']*(1-CAIDA):return f'Cae un {CAIDA*100:.0f} % desde su máximo tras una fuerte subida'
 # Las cuentas nuevas son el examen: sin caja o sin patrimonio, fuera
 if x.get('fcf') is not None and x.get('fy'):
  if i.get('fy') and x['fy']>i['fy']:
   if x['fcf']<=0:return 'Cuentas nuevas con flujo de caja negativo'
   if x['equity']<=0:return 'Cuentas nuevas con patrimonio negativo'
   i['avisos']=['cuentas nuevas con pérdidas']*(x['net']<=0)+['más acciones en circulación']*(bool(i.get('titulos')) and x['titulos']>i['titulos']*DILUCION)
   i['fy']=x['fy'];i['titulos']=x['titulos']
  i['fy']=i.get('fy') or x['fy'];i.setdefault('titulos',x['titulos'])
def bloqueo(x,i,p):
 """Motivo para no comprar o reforzar ahora; vacío si se puede."""
 if x.get('lo') and x['p']>CARA*x['lo']:return 'por encima del doble de su mínimo anual'
 if not i:return 'precio muy distinto del estudiado' if abs(x['p']/LISTA[x['t']]['ref']-1)>MARGEN else ''
 if p<i['cost']/i['qty']*(1-BACHE):return f'pierde más de un {BACHE*100:.0f} %'
 return ', '.join(i.get('avisos',[]))
def normas_html():
 return ''.join(f'<h3>{t}</h3><ul>'+''.join(f'<li>{r}</li>' for r in l)+'</ul>' for t,l in NORMAS)
def compra(x,precio,importe,total,stamp,refuerzo=False):
 f=LISTA[x['t']]
 return dict(tipo='Compra',t=x['t'],nombre=f['nombre'],fecha=stamp,s=[
  ['Qué hace la empresa',f"{f['nombre']} {f['hace']}."],
  ['La idea',('Es un refuerzo: has subido el porcentaje del grupo. ' if refuerzo else '')+'Forma parte de «Chicharros con futuro»: empresas que lo han pasado mal y empiezan a recuperarse. Aquí no compramos calidad probada, sino una mejora que todavía puede fallar.'],
  ['Qué está cambiando',f['giro']],['Cuánto se paga',f['precio']],['Qué puede salir mal',f['riesgo']],
  ['Cuándo venderíamos',f'Si pierde un {STOP*100:.0f} % (unos {eur(precio*(1-STOP))} por acción en esta compra), si llega a ganar un {GANANCIA*100:.0f} % y cae un {CAIDA*100:.0f} % desde su máximo, o si las próximas cuentas anuales muestran flujo de caja o patrimonio negativos.'],
  ['Cuánto invertimos',f'{eur(importe)}, el {n(100*importe/total)} % de la cartera. El objetivo del grupo es el {PESO} %, a partes iguales.'],
  ['Para aprender · Sesgo del superviviente','Recordamos a Nextil porque salió bien. Por cada una así hay otras que se quedaron por el camino; por eso el grupo es pequeño y está repartido.'],
  ['Nota','Selección manual del 31/12/2026 con resultados publicados y prensa. El bot no la actualiza ni lee noticias.']])
def venta(x,i,precio,motivo,stamp,comision):
 f=LISTA.get(x['t'],{'nombre':x['t']});coste=i['cost'];neto=precio*i['qty']*(1-comision)-coste*(1+comision)
 return dict(tipo='Venta',t=x['t'],nombre=f['nombre'],fecha=stamp,s=[
  ['Qué ha pasado',f'Vendemos {f["nombre"]} a {eur(precio)} por acción. La compramos a {eur(coste/i["qty"])}.'],
  ['Resultado',f'{"Ganamos" if neto>=0 else "Perdemos"} {eur(abs(neto))} ({n(100*neto/(coste*(1+comision)))} %), con comisiones.'],
  ['Por qué vendemos',motivo.split(' · ')[0]+'.'],
  ['Qué aprendemos','La mayoría de las recuperaciones son más lentas o frágiles de lo que parecen. Tener la salida escrita antes de comprar limita el daño. No se vuelve a comprar.']])
