"""Independent paired scenario tests, Python 3.10+. Run from any directory."""
import csv
from pathlib import Path
from random import Random
from statistics import mean
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

N = 240
ROOT = Path(__file__).parent

def tax(points):
    return min(65, max(0, points-2)*5)

def net(estate, hard):
    gross=sum(x[1] for x in estate)
    levy=tax(sum(1+(t==0) for t,_,_ in estate)) if hard else 0
    return gross-gross*levy//100-sum(x[2] for x in estate)

def economy(seed, scenario, policy, cost):
    # Same offers and candidate noise across all policy arms.
    r=Random(seed)
    n=6 if scenario=='shortage' else 21
    count=36 if scenario=='growth' else 16
    estates=[[] for _ in range(n)]
    for i in range(1,n):
        estates[i].append((0 if i<=3 else 1 if i<=10 else 2,0,0))
    fame=[1250]+[r.randint(250,1100) for _ in range(1,n)]
    merit=[360]+[r.randrange(300) for _ in range(1,n)]
    first=0
    declines=0
    for turn in range(1,count+1):
        t=r.choice([0,0,1,1,1,2,2,2])
        income=r.randint(*[(3000,8000),(500,1800),(300,1200)][t])
        upkeep=int(cost*r.randint(*[(1400,3500),(800,1900),(0,0)][t]))
        offer=(t,income,upkeep)
        scores=[]
        for i,e in enumerate(estates):
            merit[i]+=r.randrange(60)*(3 if i==0 else 1)
            a=sum(x[0]==0 for x in e)
            b=sum(x[0]==1 for x in e)
            score=20*min(1,fame[i]/1200)+30*min(1,merit[i]/600)+15/(1+3*a+b+len(e))+r.uniform(0,20)
            if t!=2 and (a or t==1):
                score-=dict(light=6,soft=12,strong=24,soft_all=12).get(policy,0)*max(0,a+.5*b-1)
            scores.append(score)
        j=max(range(n),key=scores.__getitem__)
        if j==0 and policy not in ('all','soft_all'):
            e=estates[0]
            hard=policy!='no_tax'
            # First castle has a non-cash training benefit.
            if not (t==1 and not any(x[0]==1 for x in e)) and net(e+[offer],hard)<=net(e,hard):
                declines+=1
                j=max(range(1,n),key=scores.__getitem__)
        estates[j].append(offer)
        merit[j]=max(0,merit[j]-(600,300,100)[t])
        if j==0 and t==0 and first==0: first=turn
    assert sum(map(len,estates))==count+n-1
    e=estates[0]
    a,b,c=[sum(x[0]==t for x in e) for t in range(3)]
    return dict(seed=seed,scenario=scenario,policy=policy,cost=cost,first=int(first>0),
                three=int(a>=3),cities=a,castles=b,villages=c,declines=declines,
                tax_pct=tax(2*a+b+c) if policy!='no_tax' else 0,weekly=net(e,policy!='no_tax'))

def politics(seed, scenario, rule):
    # Follow one kingdom's cohort until first uprising or day 1000.
    r=Random(50000+seed)
    ids=range(20)
    kind=[r.randrange(7) for i in ids]
    home=[r.random() for i in ids]
    rel=[r.randint(0,30) for i in ids]
    loyal=[70.]*20
    # castle=2, town=4, village-only=0 for rebellion threshold
    land=[4]*5+[2]*12+[0]*3
    r.shuffle(land)
    status=['local']*20
    abuse=[[] for i in ids]
    claim=returns=oust=foreign=collapse=0
    ban=set()
    moves=[0]*7
    exposure=[0]*7
    for day in range(10,1001,10):
        if scenario=='fall' and day==440:
            collapse=status.count('local')
            break
        crisis=scenario!='peace' and 300<=day<=600
        enemies=3 if crisis else 1
        shocks=[tuple(r.random() for _ in range(8)) for i in ids]
        loss_order=r.sample(range(20),20)
        if crisis and day%30==0:
            owner=next((i for i in loss_order if status[i]=='local' and land[i]),None)
            if owner is not None: land[owner]=0
        bloc=[]
        for i in ids:
            if status[i]!='local': continue
            k=kind[i]; exposure[k]+=10
            dispute,defeat,win,bad=shocks[i][:4]
            # Scenario inputs, not estimates of game event frequencies.
            abuse[i]=[d for d in abuse[i] if day-d<180]
            if bad<(.055 if scenario=='tyrant' and crisis else .003):
                abuse[i].append(day)
                rel[i]-=18
            rel[i]+=3*(win<.28)-16*(defeat<(.105 if crisis else .015))-10*(dispute<.038)
            rel[i]=max(-100,min(100,rel[i]))
        start=status[:]
        for i in ids:
            if start[i]!='local': continue
            k=kind[i]; kin=i^1
            anchored=start[kin]=='local' and land[kin]>0
            kin_effect=(12 if anchored else -9) if rule!='no_family' else 0
            hardship=crisis*(18+12*(land[i]==0))
            grievance=len(abuse[i])
            v=rel[i]
            benefits=(.10*v-26*grievance,.67*v+kin_effect,
                      .35*v-.60*hardship-10*grievance,
                      .23*v+kin_effect-hardship, .48*v-16*(land[i]==0),
                      .78*v-8,.24*v+5*land[i]-1.3*hardship)
            target=57+15*home[i]+benefits[k]
            loyal[i]+=.25*(max(0,min(100,target))-loyal[i])
            trial,exit_roll,offer,age_roll=shocks[i][4:]
            if v<=-55 and trial<.18:
                status[i]='exile'; ban.add(i); oust+=1
                continue
            # Source-like time term versus bounded term; same random quantile.
            age=(day-30) if rule=='uncapped' else min(180,day-30)
            pressure=int(max(0,age)*(1+age_roll)/20)
            dissent=v-pressure
            if rule not in ('uncapped','bounded'):
                dissent+=int((loyal[i]-50)*.40)-int(10*home[i])-10*grievance
            split=rule not in ('uncapped','bounded')
            # Domestic opposition needs a positive reason to back a claimant.
            if split:
                dissent+=max(-12, min(12, kin_effect)) if k in (1,3) else 0
            threshold=-20 if not split else (-48 if rule=='moderate' else -58)
            if day>30 and dissent<=threshold and (not split or grievance or home[i]>.55 or k==0):
                bloc.append(i)
                if split: continue
            if loyal[i]<38 and exit_roll<.30 and offer>.25 and (k!=0 or grievance>=2):
                status[i]='foreign'; foreign+=1; moves[k]+=1
        bloc=[i for i in bloc if status[i]=='local']
        points=sum(land[i] for i in ids if status[i]=='local')
        rebel=sum(land[i] for i in bloc)
        if day>30 and rebel>=max(6,points//(enemies+2)) and len(bloc)+len(ban)>=5:
            claim=len(bloc); returns=len(ban)
            break
    assert not (collapse and claim)
    assert all(status[i]=='exile' for i in ban)
    assert status.count('local')+foreign+oust==20
    return dict(seed=seed,scenario=scenario,policy=rule,days=day,revolt=int(claim>0),
                supporters=claim,exiles_joining=returns,expelled=oust,foreign=foreign,
                refugees=collapse,**{'moves%d'%i:moves[i] for i in range(7)},
                **{'days%d'%i:exposure[i] for i in range(7)})

def restoration(seed, enemies, rule):
    # Isolated restoration window. One host and its enemies, each with 36 native points.
    r=Random(72000+seed)
    expats=[]
    for i in range(20):
        location=r.randrange(5)
        points=r.choice([0,0,0,2,2,4])
        ties=r.random()
        relation=r.randint(-30,60)
        if location<=enemies:
            expats.append((points,ties,relation))
    group=[points for points,h,v in expats if rule=='automatic' or 60*h-v>=10]
    score=sum(group)*(enemies+1)*100//36
    return dict(seed=seed,scenario=str(enemies),policy=rule,eligible=len(expats),
                threshold=int(score>=66),support=len(group) if score>=66 else 0)

def run(seed):
    return ([economy(seed,s,p,c) for s in ('normal','growth','shortage')
             for p in ('all','no_tax','net','light','soft','strong','soft_all') for c in (.7,1,1.3)],
            [politics(seed,s,p) for s in ('peace','war','tyrant','fall')
             for p in ('uncapped','bounded','moderate','split','no_family')],
            [restoration(seed,n,r) for n in (0,1,2,3) for r in ('automatic','willing')])

if __name__=='__main__':
    assert [tax(i) for i in (2,3,4,15,16)]==[0,5,10,65,65]
    with ProcessPoolExecutor(4) as pool:
        batches=list(pool.map(run,range(N)))
    for ix,name in enumerate(('economy','politics','restoration')):
        rows=[x for batch in batches for x in batch[ix]]
        with (ROOT/('round2_'+name+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader(); w.writerows(rows)
        groups=defaultdict(list)
        for row in rows:
            if row.get('cost',1)==1: groups[row['scenario'],row['policy']].append(row)
        keys=list(rows[0])[4:12] if ix==0 else list(rows[0])[3:10]
        print(name,len(rows),keys)
        for key,g in groups.items():
            print(*key,*[round(mean(x[k] for x in g),3) for k in keys])
