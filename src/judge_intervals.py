import csv,random,itertools,collections as C
from math import sqrt
R=lambda f:list(csv.DictReader(open(f)))
j=R('results/judge_pairwise.csv'); g=R('results/scores_generation.csv')
W=lambda k,n:(lambda p,z:((p+z*z/2/n-z*sqrt(p*(1-p)/n+z*z/4/n/n))/(1+z*z/n),(p+z*z/2/n+z*sqrt(p*(1-p)/n+z*z/4/n/n))/(1+z*z/n)))(k/n,1.96)
base=[r for r in g if r['config']=='C' and r['cap']=='generous' and r['repeat']=='1' and r['extractor']=='fenced' and r['postpass']=='none' and r['tolerant']=='False']
broken={r['table'] for r in base if r['parsed']=='False'}; print('C rep1',len(base),'broken',len(broken))
bc={(r['table'],r['order'],r['judge']):r['winner'] for r in j if r['valid']=='True' and r['pair']=='BC'}
allv={(r['table'],r['pair'],r['order'],r['judge']):r['winner'] for r in j if r['valid']=='True'}
T=sorted({r['table'] for r in j}); J=['Jclaude','Jopenai','Jqwen']
print(C.Counter(bc.values()))
random.seed(1)
def boot(f,ts,n=4000):
  o=sorted(f([random.choice(ts) for _ in ts]) for _ in range(n)); return o[int(.025*n)],o[int(.975*n)]
for name,ts in(('broken',[t for t in T if t in broken]),('ok',[t for t in T if t not in broken])):
  for jj in J:
    c=C.Counter(bc.get((t,o,jj)) for t in ts for o in('12','21')); 
    f=lambda s:(lambda b,d:(b-d)/max(1,b+d+sum(bc.get((t,o,jj))not in('B','C',None) for t in s for o in('12','21'))))(sum(bc.get((t,o,jj))=='B' for t in s for o in('12','21')),sum(bc.get((t,o,jj))=='C' for t in s for o in('12','21')))
    print(name,jj,dict(c),'net Haiku-DeepSeek',round(f(ts),3),[round(x,3) for x in boot(f,ts)])
  for a,b in itertools.combinations(J,2):
    f=lambda s:(lambda q:sum(q)/max(1,len(q)))([bc[(t,o,a)]==bc[(t,o,b)] for t in s for o in('12','21') if (t,o,a) in bc and (t,o,b) in bc])
    n=sum((t,o,a) in bc and (t,o,b) in bc for t in ts for o in('12','21'))
    print(name,'agree',a,b,n,round(f(ts),3),[round(x,3) for x in boot(f,ts)])
  f=lambda s:(lambda q:sum(q)/len(q))([len({bc[(t,o,x)] for x in J})==1 for t in s for o in('12','21') if all((t,o,x) in bc for x in J)])
  print(name,'all3',round(f(ts),3),[round(x,3) for x in boot(f,ts)])
k=set(x[:3] for x in allv); q=[len({allv[(*x,y)] for y in J})==1 for x in k if all((*x,y) in allv for y in J)]; print('all pairs all3',sum(q),len(q))
# difference claude vs others lean
ok=[t for t in T if t not in broken]
net=lambda s,jj:sum({'B':1,'C':-1}.get(bc.get((t,o,jj)),0) for t in s for o in('12','21'))/(2*len(s))
for o in('Jopenai','Jqwen'): f=lambda s:net(s,'Jclaude')-net(s,o); print('claude minus',o,round(f(ok),3),boot(f,ok))
# defects
for jj in J:
  d=[r for r in R('results/judge_defect.csv') if r['judge']==jj and r['valid']=='True']; m=sum(r['passed']=='True' for r in d); print(jj,len(d),'missed',m,[round(x,3) for x in W(m,len(d))])
# edits distinct
e=R('results/scores_edits.csv'); print(e[0]); 
key=[c for c in e[0] if 'case' in c or c=='id' or c=='edit'][0]
for cf in('B','Bminus','C'):
  s=[r for r in e if r['config']==cf and 'inherited' in str(r) and r['kind']=='conflict']; print(cf,len(s),len({r[key] for r in s}))
# baseline CI by table
for cf in('A','B','Bminus','C'):
  s=C.defaultdict(list)
  for r in g:
    if r['config']==cf and r['cap']=='generous' and r['extractor']=='fenced' and r['postpass']=='none' and r['tolerant']=='False': s[r['table']].append(float(r['role_acc_all']))
  m={t:sum(v)/len(v) for t,v in s.items()}; f=lambda ts:sum(m[t] for t in ts)/len(ts); print(cf,len(m),round(f(list(m)),4),[round(x,4) for x in boot(f,list(m))])
