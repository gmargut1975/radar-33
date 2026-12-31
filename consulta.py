import world,semillero,json,datetime as dt,concurrent.futures as cf,os
from pathlib import Path
os.chdir(Path(__file__).parent)
def scan():
 with cf.ThreadPoolExecutor(5) as pool:
  rows=list(pool.map(world.evaluate,dict.fromkeys(Path('universo.txt').read_text().split()+list(semillero.LISTA))))
 for x in rows:x.pop('line',None)
 return rows
if __name__=='__main__':Path('../work/data.json').write_text(json.dumps(scan()))
