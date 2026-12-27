"""Python 3.10+, standard library. Run from any folder. No game files read or written."""
from random import Random
from statistics import mean
from pathlib import Path
import csv
from concurrent.futures import ProcessPoolExecutor

# Baseline is a stress comparator, not an emulator. Same event tapes across rules.
CASES = dict(legacy=(False,0,0,20), reform=(True,0,0,20),
             soft=(True,12,0,20), ambition=(True,12,12,20),
             strong_ambition=(True,12,25,20), low_fame=(True,12,0,10),
             high_fame=(True,12,0,30), stronger=(True,24,0,20))
CASES.update(permanent=CASES['soft'], late=CASES['soft'], expansion_free=CASES['reform'],
             expansion_soft=CASES['soft'], expansion_late=CASES['soft'], expansion_strong=CASES['stronger'])
CASES.update(late_strong=CASES['stronger'], expansion_late_strong=CASES['stronger'],
             shortage_free=CASES['reform'], shortage_late=CASES['stronger'])
SEEDS = 120
N = 121
def run(seed, case):
    reform, penalty, ambition, fame_weight = CASES[case]
    r = Random(19000+seed)
    origin = [i//20 for i in range(120)] + [0]
    faction = origin[:]
    p = [r.randrange(7) for _ in range(N)] # upright, warm, martial, cunning, proud, quarrelsome, cruel
    home = [r.random() for _ in p]
    drive = [r.uniform(-1,1) for _ in p]
    fame = [r.randint(250,1100) for _ in p]
    fame[120] = 1250
    relations = [[r.randint(-20,15) for _ in range(6)] for _ in p]
    for i,k in enumerate(origin): relations[i][k] = r.randint(0,30)
    relations[120][0] = 30
    # 4 towns, 12 castles, 26 villages per state. Crowns retain returned estates.
    land = [[int(i%20<4),int(4<=i%20<16),1+int(i%20>=14)] for i in range(120)]+[[0,0,0]]
    pool = [[0]*3 for _ in range(6)]
    loyalty,credit,days,merit = [70.]*N,[80]*N,[180]*N,[0.]*N
    bans = [set() for _ in p]
    last = [-999]*N
    abuse = [[] for _ in p]
    exiles = moves = repeat = returns = young = grants = 0
    first = 1001
    peak = player_peak = 0
    exposed = [0]*7
    departures = [0]*7
    def value(i):
        a,b,c=land[i]
        return 4*a+2*b+c
    def award(i,t):
        nonlocal young,grants,first
        land[i][t]+=1
        if t<2:
            grants+=1
            young+=days[i]<60
        if i==120 and t==0: first=min(first,day)
        merit[i]=max(0,merit[i]-(600,300,100)[t])
        loyalty[i]=min(100,loyalty[i]+6)
    for day in range(10,1001,10):
        # Exogenous shortage: remove 15 of the original 20 NPCs from kingdom 0.
        if day==200 and case.startswith('shortage'):
            for i in range(15):
                k=faction[i]
                if k!=0: continue
                for t in range(3): pool[k][t]+=land[i][t]; land[i][t]=0
                faction[i]=-1
        # Separate random streams avoid diverging event calendars after a policy change.
        events=Random(seed*10000+day)
        shock=Random(seed*10000+day+3000)
        choice=Random(seed*10000+day+5000)
        groups=[[i for i,k in enumerate(faction) if k==j] for j in range(6)]
        for i,k in enumerate(faction):
            win,loss,dispute,wrong,feast,activity=[events.random() for _ in range(6)]
            if k<0: continue
            days[i]+=10
            if i!=120: exposed[p[i]]+=10
            merit[i]+= (15 if i==120 else 5)*activity*2
            delta=3*(win<.25)-16*(loss<.035)+3*(feast<.18)
            if dispute<.055: delta+=10 if relations[i][k]>10 else -20
            if case!='permanent': abuse[i]=[d for d in abuse[i] if day-d<180]
            if wrong<.012: abuse[i].append(day); delta-=12
            if not sum(land[i]) and (not reform or days[i]>30):
                delta-= (0,0,3,6,9,9,9)[p[i]] if reform else (0,0,6,13,13,13,13)[p[i]]
            relations[i][k]+=delta
        # One paired conquest per 40 days per two states. Select one actual estate.
        order=list(range(6)); shock.shuffle(order)
        if case.startswith('expansion'):
            order.remove(0); order.insert(0,0)
        if day%(20 if case.startswith('expansion') else 40)==0:
            for a,b in zip(order[::2],order[1::2]):
                available=[(i,t) for i in groups[b] for t in range(3) for _ in range(land[i][t])]
                if not available: continue
                i,t=shock.choice(available); land[i][t]-=1; pool[a][t]+=1
                if t<2 and groups[a]:
                    army=shock.sample(groups[a],min(6,len(groups[a])))
                    weights=[shock.uniform(.4,1.6)*(1.5 if j==120 else 1) for j in army]
                    for rank,j in enumerate(army):
                        merit[j]+=(120,60)[t]*(.8*weights[rank]/sum(weights)+.2*(rank==0))
        for k,g in enumerate(groups):
            if not g: continue
            for t in range(3):
                while pool[k][t]:
                    empty=[i for i in g if value(i)==0 and i!=120]
                    eligible=[i for i in g if not reform or t==2 or (days[i]>=60 and credit[i]>=40)]
                    if not eligible: break
                    auto=[i for i in empty if t==2 or (not reform and fame[i]>choice.randrange(*((600,900) if t==0 else (300,600))))]
                    if auto:
                        j=choice.choice(auto)
                    else:
                        def score(i):
                            if not reform:
                                return choice.uniform(.5,1)*(fame[i]+500)/(1+value(i))
                            # Each additional large holding raises the marginal cost; villages exempt.
                            wealth=max(0,land[i][0]+.5*land[i][1]-1)
                            if 'late' in case and not land[i][0]: wealth=0
                            return (fame_weight*min(fame[i]/1200,1)+30*min(merit[i]/600,1)
                                    +15/(1+value(i))+.15*relations[i][k]+.1*credit[i]
                                    +choice.uniform(0,12)-(penalty*wealth if t<2 else 0))
                        j=max(eligible,key=score)
                        for i in g:
                            if i!=j: relations[i][k]-=(0,0,1,1,2,2,2)[p[i]] if reform else (0,0,2,2,3,3,3)[p[i]]
                    pool[k][t]-=1
                    relations[j][k]+=(10,5,0)[t] if auto else 10
                    award(j,t)
        # Fixed rulers. Pair adjacent starting NPCs as proxy families.
        for i in range(120):
            k=faction[i]; u,v,w=events.random(),events.random(),events.random()
            if k<0: continue
            rel=relations[i][k]=min(100,max(-100,relations[i][k]))
            kind=p[i]
            benefit=min(3,value(i))-1
            family=value(i^1) if faction[i^1]==k else 0
            target=55+15*home[i]*(origin[i]==k)+min(12,days[i]/30)-ambition*drive[i]
            target+=(-22*len(abuse[i])+.1*rel,.85*rel, .35*rel-12*(merit[i]>500),
                     .25*rel+9*benefit+min(15,3*family), .5*rel+10*benefit,
                     .75*rel+6*benefit,.25*rel+14*benefit)[kind]
            loyalty[i]+=.22*(max(0,min(100,target))-loyalty[i])
            if reform:
                expelled=rel<=-55 and u<.22
                defect=loyalty[i]<35 and v<.30 and (kind!=0 or len(abuse[i])>=2)
            else:
                expelled=rel<=-50 and u<.50
                defect=rel<=-50 and not expelled
            if not (expelled or defect):
                if rel<0 and w<min(1,-rel/50): relations[i][k]+=1
                continue
            candidates=[j for j in range(6) if j!=k and (not reform or j not in bans[i])]
            if not candidates and not expelled: continue
            dest=max(candidates,key=lambda j: relations[i][j]+(35*home[i] if reform else 100)*(origin[i]==j)+choice.random()*20,default=-1)
            if expelled:
                bans[i].add(k); exiles+=1
                for j in groups[k]:
                    if faction[j]==k: relations[j][k]-=2
            else:
                moves+=1; credit[i]=max(0,credit[i]-20)
                departures[kind]+=1
            for t in range(3):
                if expelled or t==2: pool[k][t]+=land[i][t]; land[i][t]=0
            repeat+=day-last[i]<=60; last[i]=day
            returns+=dest in bans[i]
            faction[i]=dest
            if dest>=0: relations[i][dest]+=10+10*(origin[i]==dest)
            days[i]=merit[i]=0; abuse[i]=[]
            loyalty[i]=55
        player_peak=max(player_peak,land[120][0])
        peak=max(peak,max(x[0] for x in land[:120]))
        assert all(not bans[i] or not reform or k not in bans[i] for i,k in enumerate(faction))
        assert all(sum(x[t] for x in land+pool)==total for t,total in enumerate([24,72,156]))
    return dict(seed=seed,case=case,exiles=exiles,defections=moves,repeat60=repeat,returns=returns,
                out=faction.count(-1),player2=int(player_peak>=2),player3=int(player_peak>=3),npc3=int(peak>=3),player_peak=player_peak,
                first_city=int(first<=1000),first_day=first,landless=sum(not sum(x) and k>=0 for x,k in zip(land,faction)),
                **{'days%d'%i:exposed[i] for i in range(7)},**{'moves%d'%i:departures[i] for i in range(7)})

def batch(seed):
    return [run(seed,c) for c in CASES]

if __name__=='__main__':
    with ProcessPoolExecutor(4) as workers:
        rows=[row for group in workers.map(batch,range(SEEDS)) for row in group]
    with Path(__file__).with_name('campaigns.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    keys=list(rows[0])[2:14]
    print(*keys)
    for c in CASES:
        group=[x for x in rows if x['case']==c]
        print(c,*[round(mean(x[k] for x in group),3) for k in keys])
        print('defections/1000 lord days',*[round(1000*sum(x['moves%d'%i] for x in group)/max(1,sum(x['days%d'%i] for x in group)),3) for i in range(7)])
