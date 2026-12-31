import urllib.request as req, urllib.parse as url, json, time,datetime as dt, csv,io,threading,concurrent.futures as cf,re
types='OperatingRevenue OperatingIncome TotalDebt StockholdersEquity FreeCashFlow NetIncomeCommonStockholders OrdinarySharesNumber InvestedCapital TaxRateForCalcs'.split()
base='https://query1.finance.yahoo.com/'
def read(u):
 with req.urlopen(req.Request(u,headers={'User-Agent':'Radar personal research/1.0'}),timeout=10) as r:return r.read(10000000)
def get(path):
 try:return json.loads(read(base+path))
 except Exception as ex:
  if getattr(ex,'code',0) in (400,401,403,404,429):raise
  return json.loads(read(base.replace('query1','query2')+path))
def accounts(t):
 path='ws/fundamentals-timeseries/v1/finance/timeseries/'+t+'?symbol='+t+'&type='+','.join('annual'+k for k in types)+'&period1=1577836800&period2='+str(int(time.time()))
 data={'annual'+k:{} for k in types}
 def add(raw):
  for i in raw['timeseries']['result']:
   k=i['meta']['type'][0]
   for z in i.get(k) or []:
    if z and z.get('reportedValue',{}).get('raw')!=None:data.setdefault(k,{}).setdefault(z['asOfDate'],z)
 add(get(path))
 ok=lambda:bool(data['annualOperatingRevenue']) and all(max(data['annualOperatingRevenue']) in v for v in data.values())
 def estimate():
  # Si falta la deuda total: capital invertido - patrimonio (no incluye alquileres)
  for d,c in data['annualInvestedCapital'].items():
   q=data['annualStockholdersEquity'].get(d)
   if q and d not in data['annualTotalDebt'] and q.get('currencyCode')==c.get('currencyCode'):
    data['annualTotalDebt'][d]=dict(c,reportedValue={'raw':max(0,c['reportedValue']['raw']-q['reportedValue']['raw'])},estimated=True)
 if not ok():
  time.sleep(.6)
  try:add(json.loads(read(base.replace('query1','query2')+path)))
  except Exception:pass
  estimate()
 return [{'meta':{'type':[k]},k:[v[d] for d in sorted(v)]} for k,v in data.items()]

cache={}
def memo(k,fn,ttl=1800):
 if k not in cache or time.time()-cache[k][0]>ttl:cache[k]=(time.time(),fn())
 return cache[k][1]
def chart(t):
 def run():
  x=get('v8/finance/chart/'+t+'?range=1y&interval=1d&events=split')['chart']['result'][0]
  m=x['meta']
  m['splits']=[[time.strftime('%Y-%m-%d',time.gmtime(z['date'])),z['numerator']/z['denominator']] for z in (x.get('events') or {}).get('splits',{}).values() if z.get('denominator')]
  if time.time()-m['regularMarketTime']>864000:raise ValueError('Cotización antigua')
  q=x['indicators']['quote'][0]
  pairs=[(d,z,b or 0) for d,z,b in zip(x['timestamp'],q['close'],q['volume']) if z and d>=m['regularMarketTime']-364*86400]
  if len(pairs)>=210:
   c=[z for _,z,_ in pairs]
   def rsi(a):
    delta=[y-x for x,y in zip(a,a[1:])]
    u=sum(max(z,0) for z in delta[:14])/14
    down=sum(max(-z,0) for z in delta[:14])/14
    for z in delta[14:]:
     u=(u*13+max(z,0))/14
     down=(down*13+max(-z,0))/14
    return 100*u/(u+down) if u+down else 50
   def trough(i):return min(range(i,i+20),key=lambda j:c[j])
   i,j=trough(-40),trough(-20)
   flow=sum(b*(1 if z>c[k-1] else -1 if z<c[k-1] else 0) for k,(_,z,b) in enumerate(pairs[-20:],-20))
   m['tech']=dict(hi=max(c),lo=min(c),rsi=rsi(c),line=c,signals=[c[-1]>sum(c[-20:])/20,c[-1]>sum(c[-50:])/50,c[j]>c[i],flow>0,c[j]<c[i] and rsi(c[:j+1 or None])>rsi(c[:i+1])])
  return m,[z for z in x['indicators']['quote'][0]['close'] if z]
 return memo(t,run)
def evaluate(t):
 out={'t':t}
 try:
  m,close=chart(t)
  if m['instrumentType']!='EQUITY':raise ValueError('No es una acción')
  unit,div={'GBp':('GBP',100),'ZAc':('ZAR',100),'ILA':('ILS',100)}.get(m['currency'],(m['currency'],1))
  p=m['regularMarketPrice']/div
  out.update(name=m.get('longName') or m.get('shortName') or t,p=p,unit=unit,day=time.strftime('%Y-%m-%d',time.gmtime(m['regularMarketTime'])),trend=round(100*(p*div*200/sum(close[-200:])-1),1) if len(close)>=200 else None)
  out['splits']=m.get('splits',[])
  if 'tech' not in m:raise ValueError('Historial insuficiente')
  out.update(m['tech'])
  out.update(hi=out['hi']/div,lo=out['lo']/div)
  a=memo('fy'+t,lambda:accounts(t),43200)
  series={i['meta']['type'][0][6:]:{x['asOfDate']:x for x in i.get(i['meta']['type'][0],[]) if x.get('reportedValue',{}).get('raw')!=None} for i in a}
  end=max(series['OperatingRevenue'])
  out.update(fy=end)
  if (dt.date.today()-dt.date.fromisoformat(end)).days>550:raise ValueError('Cuentas antiguas')
  if any(d>end for d,_ in out['splits']):raise ValueError('Desdoblamiento reciente: número de acciones sin actualizar')
  years=sorted(series['OperatingRevenue'])[-4:]
  if len(years)!=4 or int(end[:4])-int(years[0][:4])!=3:raise ValueError('Faltan cuatro ejercicios')
  cur=series['OperatingRevenue'][end]['currencyCode']
  def v(k,d=end):
   z=series[types[k]][d]
   if k not in (6,8) and z.get('currencyCode')!=cur:raise ValueError('Cambio de moneda contable')
   return z['reportedValue']['raw']
  fx=1
  if cur!=unit:fx=chart(cur+unit+'=X')[0]['regularMarketPrice']
  rev,op,debt,equity,fcf,net,n,cap,tax=map(v,range(9))
  out.update(fcf=fcf,equity=equity,net=net,titulos=n)
  if min(equity,net,fcf)<=0:out['bad']=True
  if min(equity,net,fcf,n,cap,rev,v(5,years[0]),v(6,years[0]),v(0,years[0]),v(7,years[-2]))<=0 or debt<0:raise ValueError('Base, patrimonio, beneficio o flujo no positivos')
  if not 0<=tax<=1:raise ValueError('Tipo fiscal atípico')
  out.update(latest=100*(net/n*v(6,years[-2])/v(5,years[-2])-1) if v(5,years[-2])>0 else None)
  eps=net/n*fx
  out.update(cur=cur,fx=fx,eps=eps,r=200*op*(1-tax)/(cap+v(7,years[-2])),m=100*op/rev,d=debt/equity,deuda_estimada=bool(series['TotalDebt'][end].get('estimated')),s=100*((rev/v(0,years[0]))**(1/3)-1),e=100*((net/n*v(6,years[0])/v(5,years[0]))**(1/3)-1),pe=p/eps,fc=p*n/fcf/fx,flows=sum(v(4,y)>0 for y in years))
 except ValueError as ex:out['error']=str(ex)[:70]
 except Exception as ex:
  out['error']='Fuente incompleta o no disponible'
  print('AVISO',t,type(ex).__name__,str(ex)[:80])
 return out
def search(q):
 return [[z['symbol'],z.get('longname') or z.get('shortname',''),z.get('exchange',''),z.get('sector','')] for z in get('v1/finance/search?q='+url.quote(q))['quotes'] if z.get('quoteType')=='EQUITY' and re.fullmatch('[A-Z0-9.-]{1,18}',z.get('symbol',''))]
def calendar():
 return {x['symbol']:x['reportDate'] for x in csv.DictReader(io.StringIO(read('https://www.alphavantage.co/query?function=EARNINGS_CALENDAR&horizon=3month&apikey=demo').decode()))}

