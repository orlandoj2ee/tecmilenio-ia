import sys,time,json,statistics as s,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
def f(i):
    t=time.time();r=u.urlopen(u.Request('http://127.0.0.1:5057/agente',json.dumps({'sesion':f'carga-{i:05d}','texto':'info de becas'}).encode(),{'Content-Type':'application/json'}));r.read();return (time.time()-t)*1000
for n in (1,4,10):
    t=time.time()
    with ThreadPoolExecutor(n) as e:x=sorted(e.map(f,range(100)))
    print('usuarios',n,'p50 %.0f p95 %.0f ms, %.0f req/s'%(s.median(x),x[94],100/(time.time()-t)))
