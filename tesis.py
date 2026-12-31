"""Convierte los datos de cada compra y venta en una explicación sencilla.
No opina ni consulta noticias: traduce a palabras las cifras que usó el bot."""
from pathlib import Path
import datetime as dt
FICHAS={l.split('|')[0]:l.split('|')[1:] for l in Path(__file__).with_name('empresas.txt').read_text(encoding='utf8').splitlines() if l.count('|')==3}
RIESGOS={
'consumo':'que suban sus costes o que los clientes compren menos o se vayan a marcas más baratas',
'lujo':'que los clientes ricos, sobre todo en Asia y Estados Unidos, recorten gastos',
'viajes':'una crisis, un conflicto o un combustible caro, que hacen que la gente viaje menos o que volar cueste más',
'industria':'una economía más débil, que lleve a sus clientes a retrasar pedidos e inversiones',
'electricas':'cambios en las normas o tarifas y unos tipos de interés altos, porque necesita mucha inversión',
'materias':'una bajada del precio de lo que vende. No lo controla la empresa y puede hundir el beneficio en poco tiempo',
'salud':'que un rival tenga un medicamento mejor, que caduque una patente o que los gobiernos presionen los precios',
'chips':'el carácter cíclico del sector: tras años de mucha demanda suelen venir otros flojos. También las restricciones comerciales',
'software':'que un competidor o la inteligencia artificial le quiten clientes o le obliguen a bajar precios',
'servicios':'que las empresas gasten menos en tecnología o que la inteligencia artificial haga parte de su trabajo',
'hardware':'que un producto no guste, que falten componentes o que la competencia baje precios',
'pagos':'nuevas normas sobre comisiones y otras formas de pagar que no pasen por su red',
'autos':'la competencia en coches eléctricos, los aranceles y una caída de las ventas',
'telecos':'la guerra de precios y la gran inversión que exigen las redes',
'china':'decisiones del gobierno chino, tensiones comerciales y una economía china más débil',
'':'algo propio de su negocio que las cifras no muestran'}
def n(v,d=1):
 s=f'{v:,.{d}f}'.replace(',','_').replace('.',',').replace('_','.')
 return s[:-2] if d==1 and s.endswith(',0') else s
def eur(v):return n(v,2)+' €'
def ficha(x):
 f=FICHAS.get(x['t'])
 return f if f else [x.get('name') or x['t'],'','']
CONCEPTOS=[
('PER','es el precio de la empresa dividido entre lo que gana en un año. Un PER de 10 equivale a pagar 10 € por cada euro de beneficio anual. Bajo puede significar barata, o que el mercado espera problemas.'),
('Margen de seguridad','es la diferencia entre lo que crees que vale algo y lo que pagas. Es un colchón: si te equivocas un poco en la valoración, pierdes menos.'),
('Rentabilidad sobre el capital (ROIC)','mide cuánto gana la empresa con el dinero que tiene invertido en su negocio. Si se mantiene alta durante años, suele haber alguna ventaja sobre los rivales.'),
('Flujo de caja libre','es el dinero que queda después de pagar gastos e inversiones. El beneficio es una cifra contable; la caja es dinero que entra de verdad.'),
('Diversificar','es repartir el dinero entre varias empresas. Por eso ninguna compra supera el 10 % de la cartera: un error no debería arruinar el conjunto.'),
('Trampa de valor','es una empresa que parece barata pero cuyo negocio se deteriora. El beneficio cae después y resulta que no era tan barata.'),
('RSI','es un termómetro de 0 a 100 de la velocidad de las subidas y bajadas. Muy alto indica que ha subido deprisa; muy bajo, que ha caído deprisa. No predice el futuro.')]
def compra(x,precio,importe,total,stamp,num,tarde=False):
 nombre,hace,sector=ficha(x)
 cae=100*(1-x['p']/x['hi']);sube=100*(x['p']/x['lo']-1);caja=100*x['pe']/x['fc'];objetivo=precio*18/x['pe']
 S=[]
 if hace:S.append(['Qué hace la empresa',f'{nombre} {hace}.'])
 S.append(['La idea',f'{nombre} gana dinero y sus ventas y beneficios han crecido en los últimos tres años, pero '+(f'su acción cuesta un {n(cae,0)} % menos que en su mejor momento del último año. ' if cae>=15 else 'su precio sigue siendo bajo comparado con lo que gana. ')+'Compramos porque pensamos que el mercado puede estar siendo demasiado pesimista.'])
 S.append(['Por qué parece barata',f'Pagamos unos {n(x["pe"])} € por cada euro que gana al año. El bot toma 18 € como precio razonable, así que compra con un margen del {n(x["a"],0)} %. Ese 18 es una suposición igual para todas, no una verdad: algunas empresas merecen menos.'])
 deuda=('no parece tener deuda' if x['d']==0 else f'debe {n(100*x["d"],0)} € por cada 100 € de patrimonio')+(' (deuda estimada, porque la fuente no la daba)' if x.get('deuda_estimada') else '')
 S.append(['Por qué parece un buen negocio',f'Gana unos {n(x["r"],0)} € al año por cada 100 € invertidos en su negocio. De cada 100 € que vende, {n(x["m"],0)} € quedan como beneficio de su actividad. Sus ventas crecen un {n(x["s"])} % anual y su beneficio por acción, un {n(x["e"])} %. Además, {deuda} y generó caja en {x["flows"]} de los últimos 4 años.'])
 bien=[t for v,t in zip(x['signals'],['cotiza por encima de su media de 20 días','cotiza por encima de su media de 50 días','su último mínimo es más alto que el anterior','hay más volumen en los días de subida','la caída está perdiendo fuerza']) if v]
 fallo=x.get('note','')
 S.append(['Por qué ahora',f'Ha subido un {n(sube,0)} % desde su mínimo del último año. '+(f'Señales a favor: {", ".join(bien)}. ' if bien else 'No hay señales claras de recuperación. ')+(f'En contra: no cumple una de las cuatro condiciones técnicas ({fallo}). El bot permite un fallo, pero hace la compra algo menos sólida.' if fallo else 'Cumple las cuatro condiciones técnicas del bot.')])
 R=['Lo que más puede dañar a esta empresa: '+RIESGOS.get(sector,RIESGOS[''])+'.']
 if caja<60:R.append(f'Solo {n(caja,0)} € de cada 100 € de beneficio acaban en caja, y conviene entender por qué.')
 if x['d']>.6:R.append('Su deuda es apreciable y pesaría más si bajasen los beneficios.')
 if x['e']>40 or (x.get('latest') or 0)>60:R.append('Su beneficio ha crecido muchísimo; quizá por algo puntual que la hace parecer más barata de lo que es.')
 if x.get('fy'):R.append(f'Las cifras son de las cuentas anuales cerradas el {"/".join(reversed(x["fy"].split("-")))}. Si los beneficios han bajado desde entonces, está menos barata de lo que parece.')
 R.append('El bot no lee noticias ni sabe por qué el mercado la valora tan poco. Con dinero real, averiguarlo sería el primer paso.')
 S.append(['Qué puede salir mal',' '.join(R)])
 S.append(['Cuándo venderíamos',f'Si el precio llega a 18 veces el beneficio, hoy unos {eur(objetivo)} por acción frente a {eur(precio)} de ahora. También si empeoran la deuda, la rentabilidad, el crecimiento o la caja, aunque sea con pérdidas. No es una previsión: puede no llegar nunca.'])
 S.append(['Cuánto invertimos',f'{eur(importe)}, el {n(100*importe/total)} % de la cartera. Cuantos más puntos ({x["n"]} de 100) y más margen, más compra, con un tope del 10 %.'])
 c=CONCEPTOS[num%len(CONCEPTOS)];S.append(['Para aprender · '+c[0],c[0]+' '+c[1]])
 if tarde:S.append(['Nota','Esta explicación se escribió después de la compra. Las cifras de la empresa son del '+stamp+' y pueden variar un poco respecto a las del momento de comprar.'])
 return dict(tipo='Compra',t=x['t'],nombre=nombre,fecha=stamp,s=S)
def venta(x,i,precio,motivo,stamp,comision,previa):
 nombre,hace,sector=ficha(x);coste=i['cost'];neto=precio*i['qty']*(1-comision)-coste*(1+comision);pct=100*neto/(coste*(1+comision));gana=neto>=0
 dias=(dt.date.fromisoformat(stamp[:10])-dt.date.fromisoformat(i['entry'])).days
 S=[['Qué ha pasado',f'Vendemos {nombre} a {eur(precio)} por acción. La compramos a {eur(coste/i["qty"])} hace {dias} {"día" if dias==1 else "días"}.'],
  ['Resultado',f'{"Ganamos" if gana else "Perdemos"} {eur(abs(neto))} ({n(pct)} %), con las comisiones de compra y venta ya descontadas.']]
 if motivo.startswith('PER'):
  S.append(['Por qué vendemos',f'La acción ya cuesta {n(x["pe"])} veces lo que gana la empresa al año, por encima de nuestro límite de 18. Compramos porque estaba barata; ese motivo ha desaparecido.'])
  S.append(['¿Se cumplió la tesis?','Sí: el precio subió hasta lo que considerábamos razonable.' if gana else 'No. El PER no subió porque subiera la acción, sino porque la empresa gana menos que cuando compramos.'])
  S.append(['Qué aprendemos','Vender una buena empresa puede doler, y quizá siga subiendo. Tener una regla escrita antes de comprar evita decidir por euforia.' if gana else 'El PER tiene dos partes, precio y beneficio. Si cae el beneficio, una acción barata puede volverse cara sin haber subido.'])
 else:
  F=[]
  if 'r' in x:
   if x['r']<10:F.append(f'gana solo {n(x["r"])} € por cada 100 € invertidos (pedimos 10)')
   if x['m']<=0:F.append('su actividad ya no da beneficio')
   if x['d']>1:F.append(f'debe {n(100*x["d"],0)} € por cada 100 € de patrimonio (el límite es 100)')
   if x['s']<=0:F.append('sus ventas ya no crecen')
   if x['e']<=0:F.append('su beneficio por acción ya no crece')
   if x['flows']<3:F.append(f'solo generó caja en {x["flows"]} de los últimos 4 años')
  S.append(['Por qué vendemos','La empresa ya no cumple lo que nos hizo comprarla: '+(', '.join(F) if F else 'su beneficio, su caja o su patrimonio han dejado de ser positivos')+'.'])
  S.append(['¿Se cumplió la tesis?','No del todo: ganamos dinero, pero el negocio empeoró. Aquí hubo también suerte.' if gana else 'No. Pensábamos que el negocio era sólido y los datos han dicho lo contrario.'])
  S.append(['Qué aprendemos','Un buen resultado no siempre significa una buena decisión. Conviene revisar qué dato avisaba del deterioro.' if gana else 'Cuando desaparece el motivo de una compra, esperar a «recuperar lo perdido» no es un plan. Aceptar una pérdida limitada forma parte de invertir.'])
 if previa:
  idea=dict(previa['s']).get('La idea')
  if idea:S.insert(1,['Lo que pensábamos al comprar',idea])
 return dict(tipo='Venta',t=x['t'],nombre=nombre,fecha=stamp,s=S)
