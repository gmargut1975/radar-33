from consulta import *
import sys,html,time,tesis,semillero
E=html.escape
CAPITAL=750 # euros iniciales
MIN_PRECIO,MAX_PRECIO=.10,1000 # euros por acción
COMISION=.0025 # 0,25 % por compra o venta
FALLOS_TECNICOS=1 # señales técnicas que pueden fallar; 0 = exigir todas
MAX_DIAS=4 # antigüedad máxima del precio para operar
def score(x):
 p=x['p']; a=100*(1-x['pe']/18); h=sum(x['signals']); l=x['latest'] or 0
 z=0.55<=p/x['hi']<=.85
 f=lambda n,m:min(100,max(0,100*n/m))
 q=x['r']>=10 and x['m']>0 and x['d']<=1 and min(x['s'],x['e'])>0 and x['flows']>=3
 n=int(.5+.25*f(a,35)+.075*(f(x['r'],20)+f(x['m'],25))+.1*f(1.5-x['d'],1.5)+.075*(f(x['s'],15)+f(x['e'],15))+.1*f(l,15)+2.5*x['flows']+.1*f(h,4)+5*z)
 tech=[b for c,b in [(not z,'caída fuera del 15–45 %'),(p/x['lo']<=1.05,'rebote ≤ 5 %'),(not 30<=x['rsi']<=55,'RSI fuera de 30–55'),(h<2,'pocas señales')] if c]
 why=[b for c,b in [(not q,'calidad o deuda'),(l<=0,'BPA sin avance'),(a<20,'margen < 20 %'),(n<70,'puntuación < 70')] if c]
 x.update(n=n,a=a,why=', '.join(tech+why) if why or len(tech)>FALLOS_TECNICOS else '',note=', '.join(tech),quality=q)
def euro(x):
 u=x['unit']
 return x['p']*(1 if u=='EUR' else world.chart(u+'EUR=X')[0]['regularMarketPrice'])
def manage(s,rows,today,stamp=None):
 fresh=lambda d:0<=(dt.date.fromisoformat(today)-dt.date.fromisoformat(d)).days<=MAX_DIAS
 pos=s['pos']; sold=set()
 def total():return s['cash']+sum(i['qty']*i['price'] for i in pos.values())
 def trade(side,x,i,m,reason):
  fee=m*COMISION
  s['cash']=max(0,s['cash']+(m if side=='Venta' else -m)-fee)
  reason+=f' · comisión {fee:.3f} €'
  s['log'].append([stamp or today,x['day'],side,x['t'],i['qty'],i['price'],m,reason])
  T=s.setdefault('tesis',[])
  if i.get('semilla'):T.append(semillero.venta(x,i,i['price'],reason,stamp or today,COMISION) if side=='Venta' else semillero.compra(x,i['price'],m,total(),stamp or today))
  elif side=='Venta':T.append(tesis.venta(x,i,i['price'],reason,stamp or today,COMISION,next((z for z in reversed(T) if z['t']==x['t'] and z['tipo']=='Compra'),None)))
  else:T.append(tesis.compra(x,i['price'],m,total(),stamp or today,len(T)))
 for x in rows:
  if not x.get('error'):score(x)
  t=x['t']
  if t not in pos:continue
  i=pos[t];i['flag']='Último valor disponible'
  for d,f in x.get('splits',[]):
   if d>i['entry'] and d not in i.get('splits',[]):i['qty']*=f;i['price']/=f;i.setdefault('splits',[]).append(d)
  try:p=euro(x)
  except Exception:continue
  if not p>0 or abs(p/i['price']-1)>.45:continue
  i.update(price=p,day=x['day'],flag=x.get('error','Mantener'))
  if i.get('semilla'):
   i['flag']='Próxima Nextil · mantener'
   motivo=semillero.motivo_venta(x,i,p) if fresh(x['day']) and x['day']>i['entry'] else None
   if motivo:trade('Venta',x,i,p*i['qty'],motivo);del pos[t];sold.add(t)
   continue
  bad=x.get('bad')
  if fresh(x['day']) and x['day']>i['entry'] and (bad or 'n' in x and (x['pe']>=18 or not x['quality'])):
   trade('Venta',x,i,p*i['qty'],'Pérdidas, flujo de caja o patrimonio no positivos' if bad else 'PER ≥ 18' if x['pe']>=18 else 'Pierde calidad financiera')
   del pos[t];sold.add(t)
 # Próximas Nextil: una sola compra por empresa, a partes iguales y sin pasar del 10 % del grupo
 hechas=s.setdefault('semillas',[])
 for x in rows:
  t=x['t']
  if t not in semillero.LISTA:continue
  x['why']='Próxima Nextil · '+('en cartera' if t in pos else 'ya vendida, no se repite' if t in hechas else 'pendiente de precio')
  if t in pos or t in hechas or not x.get('p'):continue
  if abs(x['p']/semillero.LISTA[t]['ref']-1)>semillero.MARGEN:x['why']='Próxima Nextil · precio muy distinto del estudiado';continue
  if not fresh(x['day']):x['why']='Próxima Nextil · precio demasiado antiguo';continue
  try:p=euro(x);assert MIN_PRECIO<=p<=MAX_PRECIO
  except Exception:x['why']='Próxima Nextil · cambio no disponible';continue
  usado=sum(i['qty']*i['price'] for i in pos.values() if i.get('semilla'))
  m=round(min(total()*semillero.PESO/100/len(semillero.LISTA),total()*semillero.PESO/100-usado,s['cash']/(1+COMISION)),2)
  if m<1:x['why']='Próxima Nextil · sin saldo o límite del 10 %';continue
  i=pos[t]=dict(qty=m/p,price=p,cost=m,entry=x['day'],day=x['day'],flag='Entrada',semilla=True,fy=x.get('fy'))
  trade('Compra',x,i,m,f'Próximas Nextil · {100*m/total():.1f} % de la cartera')
  hechas.append(t);x['why']='Próxima Nextil · comprada ahora'
 rows.sort(key=lambda x:x.get('n',-1),reverse=True)
 for x in rows:
  t=x['t']
  if t in semillero.LISTA or x.get('why','-') or t in pos or t in sold:continue
  if len(pos)>=33 or s['cash']<.5:x['why']='Sin plaza o saldo suficiente';continue
  try:p=euro(x);assert p>0
  except Exception:x['why']='Cambio no disponible';continue
  if not MIN_PRECIO<=p<=MAX_PRECIO:x['why']=f'Precio de {p:.2f} € fuera de 0,10–1000 €';continue
  if not fresh(x['day']):x['why']='Cumple · precio demasiado antiguo';continue
  w=min(10,3+.16*(x['n']-70)+.08*(x['a']-20))
  m=min(s['cash']/(1+COMISION),round(total()*w/100,2))
  qty=m/p
  i=pos[t]=dict(qty=qty,price=p,cost=m,entry=x['day'],day=x['day'],flag='Entrada')
  trade('Compra',x,i,m,f"{x['n']} puntos · margen {x['a']:.1f} % · peso objetivo {w:.2f} %"+(' · fallo tolerado: '+x['note'] if x['note'] else ''))
  x['why']='Comprada ahora'
 T=s.setdefault('tesis',[])
 for x in rows:
  if x['t'] in pos and 'n' in x and not any(z['t']==x['t'] and z['tipo']=='Compra' for z in T):
   i=pos[x['t']];motivo=next((l[-1] for l in reversed(s['log']) if l[3]==x['t'] and l[2]=='Compra'),'')
   x=dict(x,note=motivo.split('fallo tolerado: ')[1].split(' · ')[0] if 'fallo tolerado: ' in motivo else '')
   T.append(tesis.compra(x,i['cost']/i['qty'],i['cost'],total(),stamp or today,len(T),True))
 s['series'][today]=total()
def render(s,rows,today,stamp=None):
 money=lambda v:f'{v:.2f} €'.replace('.',',')
 def table(head,body):
  return '<div><table><tr>'+''.join('<th>'+v+'</th>' for v in head.split('|'))+'</tr>'+(''.join('<tr>'+''.join('<td>'+E(str(v))+'</td>' for v in row)+'</tr>' for row in body) or '<tr><td colspan="9">Sin movimientos por ahora</td></tr>')+'</table></div>'
 fichas=''.join(f"<details><summary>{E(z['tipo'])} · {E(z['nombre'])} <small>{E(z['t'])} · {E(z['fecha'])}</small></summary><dl>"+''.join(f'<dt>{E(h)}</dt><dd>{E(b)}</dd>' for h,b in z['s'])+'</dl></details>' for z in reversed(s.get('tesis',[]))) or '<p>Aparecerán con la próxima revisión.</p>'
 v=s['series'][today];pos=s['pos'];good=sum('n' in x for x in rows)
 page=Path('panel.txt').read_text(encoding='utf8')
 for key,val in dict(tesis=fichas,semillero=table('Empresa|País|Coste|Valor|Resultado|Qué vigilar|Estado',[(f['nombre'],f['pais'],*((money(i['cost']),money(i['qty']*i['price']),f"{100*(i['qty']*i['price']/i['cost']-1):+.2f} %") if (i:=pos.get(t)) else ('—','—','—')),f['vigilar'],next((x.get('why') or '—' for x in rows if x['t']==t),'—').replace('Próxima Nextil · ','')) for t,f in semillero.LISTA.items()]),sempeso=f"{100*sum(i['qty']*i['price'] for i in pos.values() if i.get('semilla'))/v:.2f} %".replace('.',','),fecha=stamp or today,valor=money(v),saldo=money(s['cash']),ret=f'{100*(v/CAPITAL-1):+.2f} %',num=len(pos),datos=f'{good} de {len(rows)} evaluadas',estado='Finalizado' if today>=end else 'Simulación',cartera=table('Empresa|Acciones|Coste|Valor|Peso|Fecha precio|Decisión',[(t,round(i['qty'],7),money(i['cost']),money(m:=i['qty']*i['price']),f'{100*m/v:.2f} %',i['day'],i['flag']) for t,i in pos.items()]),diario=table('Registro|Cotización|Tipo|Empresa|Acciones|Precio EUR|Importe|Motivo',[(d,b,c,t,round(q,7),round(p,5),money(m),r) for d,b,c,t,q,p,m,r in reversed(s['log'])]),lista=table('Símbolo|Empresa|Puntos|Margen|Cotización|Resultado',[(x['t'],x.get('name','—'),x.get('n','—'),f"{x['a']:.1f} %" if 'a'in x else '—',x.get('day','—'),(x['why'] if x['t'] in semillero.LISTA else x.get('error') or x['why']) or 'Cumple') for x in rows]),historial=table('Fecha|Patrimonio|Rentabilidad',[(d,money(m),f'{100*(m/CAPITAL-1):+.2f} %') for d,m in reversed(s['series'].items())])).items():page=page.replace('@'+key+'@',str(val))
 Path('panel.tmp').write_text(page,encoding='utf8');os.replace('panel.tmp','Radar33.html')
end='2027-12-26'
if __name__=='__main__':
 today=dt.date.today().isoformat()
 file=Path('cartera.json')
 s=json.loads(file.read_text()) if file.exists() else dict(cash=CAPITAL,pos={},log=[],series={})
 if today>end:sys.exit()
 lock=Path('revision.lock')
 if lock.exists() and time.time()-lock.stat().st_mtime>900:lock.unlink()
 try:os.close(os.open(lock,os.O_CREAT|os.O_EXCL))
 except FileExistsError:sys.exit('Ya hay una revisión en marcha')
 import atexit;atexit.register(lambda:lock.unlink(missing_ok=True))
 s=json.loads(file.read_text()) if file.exists() else s
 rows=json.loads(Path('../work/data.json').read_text()) if '--initial' in sys.argv else scan()
 if sum(not x.get('error') for x in rows)<20:sys.exit('La fuente de precios no responde')
 stamp=time.strftime('%Y-%m-%d %H:%M')
 manage(s,rows,today,stamp)
 Path('estado.tmp').write_text(json.dumps(s,indent=2))
 render(s,rows,today,stamp)
 os.replace('estado.tmp',file)
 print(len(s['pos']),s['cash'],rows[0]['t'],rows[0]['n'])


