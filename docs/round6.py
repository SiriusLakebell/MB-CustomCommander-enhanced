"""Paired restoration experiments. Run with Python 3.10+ from the module root."""
import csv
from collections import Counter
from math import sqrt
from pathlib import Path
from random import Random
from statistics import mean, median
from round3 import profile
from round4 import appeal

ROOT = Path(__file__).resolve().parent
N = 600
ARMS = {
    'titles': dict(march=False), 'base': {}, 'no_vote': dict(vote=False),
    'no_decay': dict(decay=0), 'no_privileges': dict(grant=0),
    'no_donors': dict(donors=False), 'foreign': dict(aid=6000),
    'foreign_all': dict(aid=6000, universal=True),
    'poorer': dict(money=.7), 'richer': dict(money=1.3),
    'light': dict(mix=1), 'elite': dict(mix=2),
    'weak': dict(defence=.75), 'strong': dict(defence=1.25),
    'no_interception': dict(safe=True), 'no_remote': dict(local=True),
    'single_base': dict(points=2), 'four_captains': dict(minimum=4),
    'high_pressure': dict(counter=1.3), 'long_war': dict(war_chance=.8),
    'short_war': dict(war_chance=.35), 'no_guard': dict(protect=False),
    'mobilize': dict(minimum=4, aid=6000), 'small_pool': dict(pool=9),
    'large_pool': dict(pool=15), 'full_pool':dict(pool=20),
    'regional':dict(regional=True), 'regional_titles':dict(regional=True,march=False),
    'regional_remote_off':dict(regional=True,local=True),
    'regional_two':dict(regional=True,points=2),
    'regional_15':dict(regional=True,pool=15),
    'regional_20':dict(regional=True,pool=20),
    'regional_15_aid':dict(regional=True,pool=15,aid=6000),
    'regional_15_no_vote':dict(regional=True,pool=15,vote=False),
    'regional_15_weak_cash':dict(regional=True,pool=15,money=.7),
    'regional_15_hard':dict(regional=True,pool=15,defence=1.25),
    'regional_15_easy':dict(regional=True,pool=15,defence=.75),
    'regional_15_retry':dict(regional=True,pool=15,refill=True),
    'regional_15_core':dict(regional=True,pool=15,core_limit=3),
    'regional_13':dict(regional=True,pool=13),
    'regional_14':dict(regional=True,pool=14),
    'home_only':dict(regional=True,home_only=True),
    'home_13':dict(regional=True,home_only=True,pool=13),
    'home_14':dict(regional=True,home_only=True,pool=14),
    'home_15':dict(regional=True,home_only=True,pool=15),
    'home_20':dict(regional=True,home_only=True,pool=20),
    'home_13_aid':dict(regional=True,home_only=True,pool=13,aid=6000),
    'home_13_decay_off':dict(regional=True,home_only=True,pool=13,decay=0),
    'home_13_priv_off':dict(regional=True,home_only=True,pool=13,grant=0),
    'home_13_no_vote':dict(regional=True,home_only=True,pool=13,vote=False),
    'home_13_retry':dict(regional=True,home_only=True,pool=13,refill=True),
    'home_13_weak':dict(regional=True,home_only=True,pool=13,defence=.75),
    'home_13_hard':dict(regional=True,home_only=True,pool=13,defence=1.25),
    'home_13_poor':dict(regional=True,home_only=True,pool=13,money=.7),
    'home_13_strict':dict(regional=True,home_only=True,pool=13,core_limit=3),
    'home_13_strong_counter':dict(regional=True,home_only=True,pool=13,counter=1.3),
    **{f'scaled_{p}':dict(regional=True,home_only=True,pool=p,
                         quorum=max(5,(p*2+4)//5),core_limit=2 if p<16 else 3)
       for p in (12,13,14,15,16,18,20)},
    'regional_15_late':dict(regional=True,pool=15,prepare=100),
}


def rosters():
    # Expected troop shares within each actual a/b/c reinforcement template.
    lines = (ROOT.parent/'troops.txt').read_bytes().splitlines()
    men = []
    for i, row in enumerate(lines):
        if row.startswith(b'trp_'):
            level = int(lines[i+2].split()[4])
            horse = int(row.split()[4]) & 0x01000000
            hire = ((level+5)**2+40)//5
            pay = (level+3)**2//25
            if horse:
                hire, pay = hire*3//2, pay*5//3
            men.append((hire, max(1,pay), (level+10)/25))
    assert len(men) == int(lines[1])
    templates = {x.split()[0]: x.split()[6:] for x in
                 (ROOT.parent/'party_templates.txt').read_bytes().splitlines()
                 if x.startswith(b'pt_kingdom_')}
    result = {}
    for nation in range(1,7):
        tiers = []
        for tag in 'abc':
            stacks = templates[f'pt_kingdom_{nation}_reinforcements_{tag}'.encode()]
            units = []
            for i in range(0,len(stacks),4):
                if stacks[i] == b'-1':
                    break
                t, lo, hi = map(int, stacks[i:i+3])
                assert 0 < t < len(men) and lo <= hi
                units.extend([men[t]]*(lo+hi))
            tiers.append(tuple(map(mean,zip(*units))))
        for mix, weights in enumerate(((55,30,15),(80,15,5),(25,30,45))):
            cost, wage, power = [sum(a*b for a,b in zip(weights,column))/100
                                 for column in zip(*tiers)]
            result[nation,mix] = (round(cost+2*wage),power)
    return result


def world(seed):
    r = Random(610000+seed)
    king, heir = profile(620000+seed,'C'), profile(630000+seed,'C')
    blame = r.uniform(0,18)
    people = []
    for i in range(20):
        kind, home = r.randrange(7), r.random()
        ties = r.random()
        exiled = i>=4 and r.random()<.1
        ban, wronged = r.random()<.18, r.random()<.12
        old = 9-blame + .35*(appeal(king,kind)-50)+r.uniform(-10,10)
        new = .35*(appeal(heir,kind)-50)+r.uniform(-10,10)
        # fort size, location (0 home, 1 nearby, 2 remote), village, patronage, capacity
        people.append((home,ties,exiled,ban,kind==0 and not wronged,old,new,
                       4 if r.random()<.3 else 2, r.choice((0,1,1,2,2)),
                       r.random()<.45, r.randrange(1300), r.randint(30,50),
                       r.triangular(1500,10500,6000), r.random()))
    # All variants use identical dated shocks, even after a failed attempt.
    windows = {}
    for day in range(60,1200,20):
        windows[day] = (r.random(), r.randint(85,260),r.uniform(.9,1.2),
                        r.random(), r.uniform(.78,.98),r.random(),r.random(),
                        r.uniform(80,330),r.random())
    return people, windows, r.random()<.35


def trial(people,windows,sponsor,landed,prices,*,march=True,vote=True,decay=1,
          grant=15,donors=True,aid=0,universal=False,money=1,mix=0,defence=1,
          safe=False,local=False,points=4,minimum=5,counter=1,war_chance=.6,
          protect=True,pool=12,regional=False,refill=False,core_limit=2,prepare=60,home_only=False,quorum=5):
    price, power = prices[mix]
    cash, candidates = [], []
    for i, (home,ties,exile,ban,bound,old,new,fort,loc,village,phase,cap,funds,roll) in enumerate(people[:pool]):
        if i>=landed:
            fort=0
        if exile:
            bound=False
        cash.append(max(1500,round(funds*money)))
        base = 27+35*home-30*ties+(-25 if fort==4 else -10 if fort else
                                   40 if exile else 10 if village else 20)
        fade = decay*(0 if exile else .35 if not fort and not village else 1)
        penalty = (0,10,32)[loc]
        if regional and fort:
            # A local power base offsets some of the cost of leaving a patron.
            base += (30,18,6)[loc]
            penalty = (0,4,15)[loc]
        eligible = not (bound and protect)
        candidates.append((base,old,new,ban,fade,phase if not exile else -1,
                           fort,eligible,penalty,cap,roll,loc))
    again, start, chosen, core = 60,0,None,set()
    attempts, taken, held, heir_win, carried, spent, foreign, losses = [],0,0,0,0,0,0,0
    distant = mobilized = intercepted = first_army = 0
    block = Counter()
    first_block = 'none'
    for day in range(60,1001,20):
        if day==520:
            first_block = block.most_common(1)[0][0] if block else 'preparing'
        if refill and attempts:
            cash = [min(10500,x+250) for x in cash]
        if day<again:
            continue
        weather,guards,quality,ambush,arrival,relief,roll,_,_ = windows[day]
        war = weather < war_chance
        scores = []
        for base,old,new,ban,fade,phase,*_ in candidates:
            bonus = 7*war - fade*max(0,day-100)*.025
            if phase>=0 and (phase+day)%1300 < 180:
                bonus -= grant
            scores.append((-999 if ban else base+bonus+old, base+bonus+new))
        if not start:
            ballots = [a for a in scores if max(a)>=55]
            chosen = int(vote and sum(b>a for a,b in ballots)*2>len(ballots))
        willing = [i for i,a in enumerate(scores) if a[chosen]>=(50 if start else 55)]
        strong = {i for i in willing if scores[i][chosen]>=(60 if start else 65)}
        if start:
            strong &= core
        if len(willing)<quorum or len(strong)<core_limit:
            start=0
            block['quorum']+=1
            continue
        assert chosen or not any(candidates[i][3] for i in willing)
        if not start:
            start,core = day,strong
        core = strong
        if day-start<prepare:
            continue
        if not war:
            block['peace']+=1
            continue
        forts = remote = home_forts = 0
        captains, donors_list = [], []
        for i in willing:
            _,_,_,_,_,_,fort,eligible,penalty,cap,draw,loc = candidates[i]
            if fort:
                if eligible and (not local or loc<2) and scores[i][chosen]-penalty>=55+15*draw:
                    forts+=fort
                    remote+=int(loc==2)
                    home_forts+=int(loc==0)
                if donors:
                    donors_list.append(i)
            elif eligible:
                captains.append(i)
            elif donors:
                donors_list.append(i)
        title = forts>=points or (home_only and home_forts>0)
        if title:
            strength = 80+forts*23+len(willing)*8
        else:
            if not march:
                block['titles']+=1
                continue
            if len(captains)<minimum:
                block['captains']+=1
                continue
            available = {i:min(cash[i]-1500,candidates[i][9]*price) for i in captains}
            for i in donors_list:
                available[i]=min(cash[i]-1500,25*price)
            subsidy = aid if sponsor or universal else 0
            n = min(sum(candidates[i][9] for i in captains),(sum(available.values())+subsidy)//price)
            if n < 15*minimum:
                block['funds']+=1
                continue
            strength = n*power
            if strength < guards*quality*defence:
                block['garrison']+=1
                continue
            # Pool funds, choose enough commanders for 15..capacity men each.
            assert min(len(captains),n//15)>=minimum
            cost = n*price
            gift = min(cost,subsidy)
            bill = cost-gift
            before = sum(cash)
            for i in sorted(available,key=available.get,reverse=True):
                debit=min(available[i],bill)
                cash[i]-=debit
                bill-=debit
            assert bill==0 and min(cash)>=1500 and before-sum(cash)+gift==cost
            if day<=500:
                spent+=cost
                foreign+=gift
                mobilized+=1
                first_army=first_army or n
                intercepted+=int(not safe and ambush<.15)
            strength*=arrival
        attempts.append(day)
        assert day>=120 and (len(attempts)==1 or day-attempts[-2]>=180)
        start=0
        enemy=guards*quality*defence*(1.45 if relief<.3 else 1)
        won = title or ((safe or ambush>=.15) and roll<min(.90,.45*strength/enemy))
        if won:
            if not taken:
                taken,heir_win,carried=day,chosen,int(title)
                distant=int(title and remote>0 and day<=500)
            # Nine 20-day intervals. Counterattacks risk a second collapse.
            reserve = strength*(1 if title else .73)
            for t in range(day+20,day+181,20):
                *_,army,raid=windows[t]
                reserve=min(420,reserve+12)
                if raid<.16 and army*counter>reserve:
                    break
            else:
                held=day
                break
            losses+=int(day<=500)
            if title:  # No reuse of lost fiefs; end this trajectory.
                break
            again=t
        else:
            again=day
        if len(attempts)==3:
            break
        again+=180 if len(attempts)==1 else 300
    early = [x for x in attempts if x<=500]
    assert not taken or attempts[0]<=taken
    assert not held or taken<=held
    return dict(attempt=int(bool(early)),established=int(0<taken<=500),
                durable=int(0<held<=500),heir=int(0<taken<=500 and heir_win),
                title=int(0<taken<=500 and carried),remote=distant,sorties=mobilized,intercepts=intercepted,
                army=first_army,cost=spent,aid=foreign,first=early[0] if early else 0,
                collapse=int(0<taken<=500 and losses>0),ever=int(bool(taken)),
                durable1000=int(bool(held)),exhausted=int(len(attempts)==3 and not held and not title),
                blocker=first_block if not early else 'none')

def write(name,rows):
    with (ROOT/('round6_'+name+'.csv')).open('w',newline='',encoding='utf8') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def summarize(name,land,group,refs):
    row=dict(arm=name,fort_owners=land,n=len(group))
    for key in group[0]:
        if key not in ('first','army','blocker'):
            row[key]=sum(x[key] for x in group)
    for key in ('first','army'):
        values = [x[key] for x in group if x[key]]
        row['median_'+key]=median(values) if values else 0
    for key in ('quorum','peace','captains','funds','garrison','titles','preparing'):
        row[key]=sum(x['blocker']==key for x in group)
    for key in ('established','durable'):
        # Paired by seed. Average the three land scenarios inside each seed.
        diffs = [x[key]-y[key] for x,y in zip(group,refs)]
        cluster=len(diffs)//N
        d=[mean(diffs[i:i+cluster]) for i in range(0,len(diffs),cluster)]
        avg=mean(d)
        row[key+'_delta_pp']=round(avg*100,2)
        row[key+'_95_half_pp']=round(196*sqrt(sum((v-avg)**2 for v in d)/(N*(N-1))),2)
    return row


def main():
    ro=rosters()
    results = {a:[] for a in ARMS}
    for seed in range(N):
        env=world(seed)
        for land in (0,2,4):
            for name,opts in ARMS.items():
                data=trial(*env,land,[ro[seed%6+1,m] for m in range(3)],**opts)
                assert data['durable']<=data['established']<=data['attempt']
                assert data['durable1000']<=data['ever']
                if not land:
                    assert not data['title']
                if name=='titles':
                    assert data['established']==data['title'] and not data['cost']
                if name=='no_vote':
                    assert not data['heir']
                results[name].append(data)
    rows=[]
    for name,group in results.items():
        rows.append(summarize(name,'all',group,results['base']))
        for i in range(3):
            rows.append(summarize(name,2*i,group[i::3],results['base'][i::3]))
    write('results',rows)
    contrasts=[]
    for name in ARMS:
        if name.startswith('home_13_') or name in ('regional_13','home_13'):
            contrasts.append(summarize(name,'all',results[name],results['home_13']))
    write('contrasts',contrasts)

    write('rosters',[dict(nation=k[0],mix=k[1],price=v[0],power=round(v[1],4))
                     for k,v in ro.items()])
    assert results['regional'][::3] == results['base'][::3]
    assert results['home_only'][::3] == results['base'][::3]
    assert results['home_13'][::3] == results['regional_13'][::3]
    assert all(not x['remote'] for x in results['regional_remote_off'])
    print(N*3*len(ARMS),'paired trials complete')


if __name__=='__main__':
    main()
