"""Python 3.10+. Matched ruler/claimant experiments. No game state access."""
from pathlib import Path
from random import Random
from statistics import mean
from concurrent.futures import ProcessPoolExecutor
import csv

N=360
TRAITS='fair tolerant suspicious central martial generous'.split()
ARMS='neutral uniform C C_blind paranoid patron centralized guarded guarded_paranoid sustained sustained_paranoid'.split()

def profile(seed,arm):
    r=Random(seed)
    if arm=='neutral': return [50]*6
    if arm=='uniform': return [r.randrange(101) for _ in TRAITS]
    # One or two distinctive traits. The others cannot be extreme.
    values=[round(sum(r.randint(20,80) for _ in range(3))/3) for _ in TRAITS]
    for i in r.sample(range(6),r.choice([1,2])):
        values[i]=r.choice([r.randint(5,20),r.randint(80,95)])
    return values

def run(seed,war,arm):
    style='neutral' if arm=='neutral' else 'uniform' if arm=='uniform' else 'C'
    king=profile(5000+seed,style)
    heir=profile(9000+seed,style)
    if arm.endswith('paranoid'): king=[50,10,90,50,50,50]
    if arm=='patron': king=[10,50,50,50,50,90]
    if arm=='centralized': king=[50,50,50,90,50,50]
    sustained=arm.startswith('sustained')
    guard=arm.startswith('guarded') or sustained
    streak=[0]*20
    F,T,S,C,M,G=[(v-50)/50 for v in king]
    r=Random(24000+seed)
    ids=range(20)
    kind=[r.randrange(7) for _ in ids]
    home=[r.random() for _ in ids]
    fame=[r.randint(250,1100) for _ in ids]
    rel=[r.randint(-10,35) for _ in ids]
    favorites=set(sorted(ids,key=rel.__getitem__)[-4:])
    service=[r.randint(0,200) for _ in ids]
    estate=[4]*5+[2]*12+[0]*3
    r.shuffle(estate)
    loyal=[70.]*20
    state=['local']*20
    wrong=[[] for _ in ids]
    grants=[0]*20
    # A claimant's relative appeal varies with each lord's values.
    def appeal(profile,k):
        f,t,s,c,m,g=profile
        return (f,.6*t+.4*g,.6*m+.4*f,.5*g+.5*(100-c),
                .5*t+.5*g,t,.6*g+.4*(100-s))[k]
    contrast=[(appeal(heir,k)-appeal(king,k))/4 if arm!='C_blind' else 0 for k in kind]
    first=0
    support=trials=promoted=unfair=vacant=aid=0
    last=0
    for day in range(10,1001,10):
        crisis=war and 300<=day<=600
        shocks=[tuple(r.random() for _ in range(11)) for _ in ids]
        order=r.sample(range(20),20)
        active=[i for i in ids if state[i]=='local']
        if crisis and day%30==0:
            loser=next((i for i in order if state[i]=='local' and estate[i]),None)
            if loser is not None: estate[loser]=0
        for i in active:
            win,loss,dispute,hurt,pay,*_=shocks[i]
            wrong[i]=[d for d in wrong[i] if day-d<180]
            service[i]+=shocks[i][8]*14
            rel[i]+=3*(win<.28)-(16+4*M)*(loss<(.105 if crisis else .015))
            rel[i]-=(10-4*F)*(dispute<.038)
            if hurt<.003:
                wrong[i].append(day); rel[i]-=18
            if estate[i]==0 and pay<.45+.35*G:
                rel[i]+=1; aid+=1
        # One newly available fief per 50 days. 4=city, 2=castle.
        if day%50==0:
            size=4 if day%150==0 else 2
            def score(i):
                bias=(.18-.16*F)*max(-60,min(60,rel[i]))
                merits=(30+8*F+5*M)*min(service[i]/600,1)
                return (merits+20*fame[i]/1200+bias+15/(1+estate[i])
                        -(6+5*C)*max(0,estate[i]/4-1)+16*shocks[i][7])
            if active:
                j=max(active,key=score)
                deserving=max(active,key=service.__getitem__)
                if service[deserving]-service[j]>300 and estate[j]>=estate[deserving]:
                    wrong[deserving].append(day);rel[deserving]-=15;unfair+=1
                service[j]=max(0,service[j]-size*150)
                grants[j]+=1;estate[j]+=size;rel[j]+=10
                promoted+=j in favorites
                for i in active:
                    if i!=j:rel[i]-=(0,0,1,1,2,2,2)[kind[i]]
            else: vacant+=1
        start=state[:]
        bloc=[]
        for i in active:
            k=kind[i]
            v=rel[i]=max(-100,min(100,rel[i]))
            kin=i^1
            family=10 if start[kin]=='local' and estate[kin]>0 else -9 if start[kin]=='exile' else 0
            loss=crisis*(18+12*(estate[i]==0))
            abuse=len(wrong[i])
            response=(.10*v-26*abuse,.67*v+family,.35*v-.60*loss-10*abuse,
                      .23*v+family-loss,.48*v-16*(estate[i]==0),.78*v-8,.24*v+5*min(4,estate[i])-1.3*loss)[k]
            target=57+15*home[i]+response
            loyal[i]+=.25*(max(0,min(100,target))-loyal[i])
            trial,leave,offer=shocks[i][5:7]+(shocks[i][9],)
            threshold=-55+18*S-16*T
            if guard: threshold=min(-45,threshold)
            streak[i]=streak[i]+1 if v<=threshold else 0
            # Sustained hostility and a kingdom-wide review interval.
            continue_trial=not sustained or (streak[i]>=6 and day-last>=90)
            if continue_trial and v<=threshold and trial<.18 and (not guard or day-last>=30):
                state[i]='exile';last=day
                continue
            pressure=min(180,max(0,day-30))*(1+shocks[i][10])/20
            dissent=v-pressure+.4*(loyal[i]-50)-10*home[i]-10*abuse
            if day>30 and (abuse or home[i]>.55 or k==0):
                trials+=1
                if dissent-contrast[i]<=-58:
                    bloc.append(i);support+=1;continue
            if loyal[i]<38 and leave<.3 and offer>.25 and (k!=0 or abuse>=2):
                state[i]='foreign'
        points=sum(estate[i] for i in active if state[i]=='local')
        rebel=sum(estate[i] for i in bloc)
        if not first and len(bloc)+state.count('exile')>=5 and rebel>=max(6,points//(5 if crisis else 3)):
            first=day
        # Keep the original regime for a common observation window; record risk only.
    assert sum(grants)+vacant==20
    assert state.count('local')+state.count('foreign')+state.count('exile')==20
    return dict(seed=seed,war=int(war),arm=arm,**dict(zip(TRAITS,king)),
                **dict(zip(['alt_'+t for t in TRAITS],heir)),exile=state.count('exile'),
                mass=int(state.count('exile')>=5),foreign=state.count('foreign'),
                revolt=int(first>0),first=first,support=support,trials=trials,
                favored=promoted,unfair=unfair,peak=max(grants),vacant=vacant,aid=aid)

def batch(seed):
    return [run(seed,w,a) for w in [False,True] for a in ARMS]

if __name__=='__main__':
    with ProcessPoolExecutor(4) as workers:
        rows=[x for group in workers.map(batch,range(N)) for x in group]
    with Path(__file__).with_name('round3.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader(); w.writerows(rows)
    print('war arm exile mass foreign revolt favored unfair peak vacant support')
    for war in range(2):
        for arm in ARMS:
            g=[x for x in rows if x['war']==war and x['arm']==arm]
            print(war,arm,*[round(mean(x[k] for x in g),3) for k in
                'exile mass foreign revolt favored unfair peak vacant support'.split()])
