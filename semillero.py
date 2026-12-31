"""Próximas Nextil: empresas europeas en plena recuperación, elegidas a mano.
Ocupan como mucho el 10 % de la cartera y tienen sus propias reglas de venta."""
import json
from pathlib import Path
from tesis import eur,n
LISTA=json.loads(Path(__file__).with_name('semillero.json').read_text(encoding='utf8'))
PESO=10 # % máximo de la cartera para todo el grupo, al comprar
STOP=.30 # vende si pierde un 30 % sobre lo pagado
MARGEN=.35 # no compra si el precio se aleja más de un 35 % del estudiado
def motivo_venta(x,i,p):
 if p<=i['cost']/i['qty']*(1-STOP):return f'Límite de pérdida del {STOP*100:.0f} %'
 # Las cuentas nuevas son el examen: sin caja o sin patrimonio, fuera
 if x.get('fcf') is not None and x.get('fy'):
  if not i.get('fy'):i['fy']=x['fy']
  elif x['fy']>i['fy']:
   if x['fcf']<=0:return 'Cuentas nuevas con flujo de caja negativo'
   if x['equity']<=0:return 'Cuentas nuevas con patrimonio negativo'
   i['fy']=x['fy']
def compra(x,precio,importe,total,stamp):
 f=LISTA[x['t']]
 return dict(tipo='Compra',t=x['t'],nombre=f['nombre'],fecha=stamp,s=[
  ['Qué hace la empresa',f"{f['nombre']} {f['hace']}."],
  ['La idea','Forma parte de «Próximas Nextil»: empresas que lo han pasado mal y empiezan a recuperarse. Aquí no compramos calidad probada, sino una mejora que todavía puede fallar.'],
  ['Qué está cambiando',f['giro']],['Cuánto se paga',f['precio']],['Qué puede salir mal',f['riesgo']],
  ['Cuándo venderíamos',f'Si pierde un {STOP*100:.0f} % (unos {eur(precio*(1-STOP))} por acción) o si las próximas cuentas anuales muestran flujo de caja o patrimonio negativos. No vende solo porque haya subido.'],
  ['Cuánto invertimos',f'{eur(importe)}, el {n(100*importe/total)} % de la cartera. Todo el grupo se limita al {PESO} % al comprar, a partes iguales.'],
  ['Para aprender · Sesgo del superviviente','Recordamos a Nextil porque salió bien. Por cada una así hay otras que se quedaron por el camino; por eso el grupo es pequeño y está repartido.'],
  ['Nota','Selección manual del 31/12/2026 con resultados publicados y prensa. El bot no la actualiza ni lee noticias.']])
def venta(x,i,precio,motivo,stamp,comision):
 f=LISTA.get(x['t'],{'nombre':x['t']});coste=i['cost'];neto=precio*i['qty']*(1-comision)-coste*(1+comision)
 return dict(tipo='Venta',t=x['t'],nombre=f['nombre'],fecha=stamp,s=[
  ['Qué ha pasado',f'Vendemos {f["nombre"]} a {eur(precio)} por acción. La compramos a {eur(coste/i["qty"])}.'],
  ['Resultado',f'{"Ganamos" if neto>=0 else "Perdemos"} {eur(abs(neto))} ({n(100*neto/(coste*(1+comision)))} %), con comisiones.'],
  ['Por qué vendemos',motivo.split(' · ')[0]+'.'],
  ['Qué aprendemos','La mayoría de las recuperaciones son más lentas o frágiles de lo que parecen. Tener la salida escrita antes de comprar limita el daño. No se vuelve a comprar.']])
