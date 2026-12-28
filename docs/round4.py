"""Offline round 4 experiments. Python 3.10+, no saves or compiler required."""
import csv
from collections import Counter
from pathlib import Path
from random import Random
from statistics import mean
from round3 import profile

N = 400
ROOT = Path(__file__).parent


def save(name, rows):
    with (ROOT / ('round4_' + name + '.csv')).open('w', newline='', encoding='utf8') as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def appeal(person, kind):
    f,t,s,c,m,g = person
    return (f,.6*t+.4*g,.6*m+.4*f,.5*g+.5*(100-c),
            .5*t+.5*g,t,.6*g+.4*(100-s))[kind]


# Required core, days of preparation, minimum military index, simultaneous privileges.
RULES = dict(cautious=(3,60,26,3), open=(2,40,20,3), middle=(2,60,24,3),
             no_grants=(2,60,24,0), one_grant=(2,60,24,1), six_grants=(2,60,24,6),
             long=(2,100,24,3), blind=(2,60,24,3), crisis=(2,60,24,3), crisis_no=(2,60,24,0), crisis_six=(2,60,24,6),
             compact=(2,60,24,3), compact_strict=(3,60,24,3),
             compact_no=(2,60,24,0),compact_six=(2,60,24,6), compact_blind=(2,60,24,3),
             compact_one=(2,60,24,1), compact_fast=(2,40,20,3),
             compact_relief=(2,60,24,3), relief_none=(2,60,24,0),
             relief_one=(2,60,24,1), relief_six=(2,60,24,6), compact_slow=(2,100,24,3))


def kingdom(seed, severity, recovery=1, forced=None):
    # An independent exposure trajectory. All policies see identical shocks,
    # even after a hypothetical first uprising. Never count a second one.
    r = Random(40000+seed)
    king, heir = profile(50000+seed,'C'),profile(60000+seed,'C')
    f,t,s,c,m,g = king
    ids = range(20)
    kind = [r.randrange(7) for _ in ids]
    contrast = [(appeal(heir,k)-appeal(king,k))*.42 for k in kind]
    home = [r.random() for _ in ids]
    rel = [r.randint(-12,38) for _ in ids]
    loyal = [70.]*20
    strength = [r.randint(55,145) for _ in ids]
    merit = [r.random() for _ in ids]
    land = [4]*4+[2]*10+[0]*6
    r.shuffle(land)
    start = r.randrange(180,501,20)
    losses = r.sample([i for i in ids if land[i]],severity*3)
    clocks = {a:0 for a in RULES}
    first = dict.fromkeys(['legacy',*RULES],0)
    signers = {a:set() for a in RULES}
    formed = dict.fromkeys(RULES,0)
    gifts = {cap:{} for cap in (0,1,3,6)}
    departed = set()
    hostile = [0]*20
    last = -100
    royal = 8
    # Exit, availability and grant decisions use distinct streams.
    attrition = Random(111000+seed)
    court_rng = Random(120000+seed)
    exits = 0
    n_asked = n_offered = 0
    peak = max_gifts = 0
    for day in range(20,1001,20):
        age = day-start
        pressure = severity*max(0,min(1,(age+20)/140,(500-age)/200))
        enemies = severity if pressure else 0
        if 0 <= age < len(losses)*40 and age%40==0:
            loser = losses[age//40]
            land[loser] = 0
            rel[loser] -= 18
        # A council session can approve at most one award. Same ranked queue for all caps.
        for cap,bag in gifts.items():
            gifts[cap] = {i:end for i,end in bag.items() if end>day}
        if day%40 == 0:
            ranked = []
            for i in ids:
                petition = court_rng.random()<.12
                court = court_rng.random()
                favour = (rel[i]+100)/200
                score = (f*merit[i]+(100-f)*favour)/100
                score += .18*(strength[i]/145) + .14*(rel[i]<0) + .06*petition
                if i not in departed and court < (.055+.001*g-.00045*s)*score:
                    ranked.append((score,i,petition))
            for cap,bag in gifts.items():
                if len(bag)>=cap:
                    continue
                for _,i,petition in sorted(ranked,reverse=True):
                    if i not in bag:
                        bag[i] = day+180
                        if cap==3:
                            n_asked += int(petition)
                            n_offered += int(not petition)
                        break
        max_gifts = max(max_gifts,len(gifts[3]))
        assert all(len(bag)<=cap for cap,bag in gifts.items())
        support,old = [],[]
        for i in ids:
            a,b,d,e = (r.random() for _ in range(4))
            rel[i] += recovery*((1.8 if land[i] else .4) + .015*max(0,-rel[i]))
            rel[i] = max(-100,min(100,rel[i]+3*(a<.32)-10*(b<.065)
                                  -12*(d<.055*pressure)-3*(not land[i] and kind[i]>=3 and a<.4)))
            target = 57+15*home[i]+(.1,.67,.35,.23,.48,.78,.24)[kind[i]]*rel[i]
            target -= (0,0,5,7,9,4,10)[kind[i]]*pressure
            loyal[i] += .4*(min(100,max(0,target))-loyal[i])
            trial,leave,captured = (attrition.random() for _ in range(3))
            hostile[i] = hostile[i]+20 if rel[i]<=min(-45,-55+.36*(s-50)-.32*(t-50)) else 0
            if i not in departed:
                exile = hostile[i]>=80 and day-last>=90 and trial<.3
                if forced is None and (exile or (kind[i]!=0 and loyal[i]<38 and leave<.12)):
                    departed.add(i)
                    royal += land[i]
                    land[i] = 0
                    if exile:
                        last = day
                        exits += 1
            absent = i in departed or captured < .035+.05*pressure
            # Dissatisfaction with this sovereign, not disloyalty to the country.
            grievance = (100-f)*.1 + 12*(not land[i]) + pressure*(14 if kind[i]==2 else 10)
            base = 29+grievance-.49*rel[i]+.25*(60-loyal[i])+9*home[i]+(e-.5)*12
            support.append(-500 if absent else base)
            old.append(not absent and day>30 and rel[i]-(day-30)*(.05+.05*e)<=-20)
        # Stress test only. Remove the most disaffected incumbent, no replacements.
        if forced:
            for when,event in forced:
                if day==when:
                    j = max((i for i in ids if i not in departed),
                            key=lambda i:-rel[i] if event=='exile' else -loyal[i])
                    royal += land[j]
                    land[j] = 0
                    departed.add(j)
                    exits += event=='exile'
                    old[j],support[j] = False,-500
        total = sum(land)+royal  # royal demesne
        if not first['legacy'] and sum(old)>=5 and sum(land[i] for i in ids if old[i])>=max(6,total//(enemies+2)):
            first['legacy'] = day
        for arm,(core,wait,minimum,cap) in RULES.items():
            if first[arm] or day<=30:
                continue
            organizing = arm.startswith(('compact','relief'))
            urgency = 5*pressure if organizing or arm.startswith("crisis") else 0
            if arm=='compact_relief' or arm.startswith('relief'):
                urgency += 5*min(1,pressure)
            values = [support[i]+urgency+(0 if arm.endswith('blind') else contrast[i])
                      -12*(i in gifts[cap]) for i in ids]
            # Signed supporters can tolerate a short setback. The two founding
            # signatories must remain throughout; resets discard previous days.
            bloc = [i for i in ids if values[i]>=(55 if organizing and clocks[arm] else 60)]
            hard = {i for i in bloc if values[i]>=80}
            if arm=='middle':
                peak = max(peak,len(hard))
            if organizing and clocks[arm]:
                signers[arm] &= {i for i in bloc if values[i]>=65}
                hard = signers[arm]
            if len(hard) < core or len(bloc)<5:
                clocks[arm] = 0
                continue
            if not formed[arm]:
                formed[arm] = day
            if not clocks[arm]:
                clocks[arm] = day
                signers[arm] = hard.copy()
            estates = sum(land[i] for i in bloc)
            troops = sum(strength[i] for i in bloc)
            index = 35*troops/(sum(strength[i] for i in ids if i not in departed)+160)+30*estates/total+15*len(bloc)/20+5*pressure
            if day-clocks[arm]>=wait and estates>=2 and index>=minimum:
                first[arm] = day
    return dict(seed=seed,stress=severity,compact_formed=formed['compact'],exile=exits,defect=len(departed)-exits,fair=f,heir_fair=heir[0],requests=n_asked,
                offers=n_offered,max_gifts=max_gifts,peak_core=peak,formed=formed['middle'],**first)


def restoration(seed, landed):
    # 12 potential returnees. A single target, 400 days after elimination.
    r = Random(80000+seed)
    king, heir = profile(90000+seed,'C'),profile(100000+seed,'C')
    ids = range(12)
    rebels = []
    for i in ids:
        kind, home, attachment = r.randrange(7),r.random(),r.random()
        ban = r.random()<.18
        fort = (4 if i%3==0 else 2) if i<landed else 0
        funds = r.randint(1500,9500)
        host = r.randrange(5)
        regret = 22+50*home-22*attachment+12*(fort==0)
        old = -100 if ban else regret+.32*(appeal(king,kind)-50)+r.uniform(-9,15)
        new = regret+.32*(appeal(heir,kind)-50)+r.uniform(-9,9)
        rebels.append((old,new,ban,fort,funds,host))
    # A common external schedule of weak garrisons and wars.
    windows = [(r.randrange(4),r.randint(95,310),r.random()) for _ in range(20)]
    out = dict(seed=seed,landed=landed)
    original = rebels[:]
    for arm in ('legacy','old_only','vote','army','costly','fund','fund_costly'):
        rebels = original[:]
        first = success = army = leader = participants = cost = 0
        again = 60
        for day,(wars,guards,roll) in enumerate(windows,1):
            day *= 20
            if day<again and arm!='legacy':
                continue
            if arm=='legacy':
                if day<=30: continue
                eligible = [x for x in rebels if not x[2] and x[5]<=wars]
                rest = 36-sum(x[3] for x in eligible if x[5]==0)
                if rest>=4 and sum(x[3] for x in eligible)*(wars+1)*100//rest>=66:
                    first=success=day
                    break
                continue
            bonus = 3*min(wars,2)
            threshold = 55-bonus
            ballots = [x for x in rebels if max(x[:2])>=threshold]
            leader = int(arm!='old_only' and sum(x[1]>x[0] for x in ballots)*2>len(ballots))
            willing = [x for x in rebels if x[leader]>=threshold]
            assert leader or not any(x[2] for x in willing)
            if len(willing)<5: continue
            if sum(x[3] for x in willing if x[5]<=wars)>=4 and wars:
                first = first or day
                success,participants = day,len(willing)
                break
            if arm in ('vote','old_only') or not wars: continue
            # Only volunteers with no fortress may raise a field force.
            price = 105 if arm.endswith('costly') else 75
            # No garrison transfers. Donors may pay to fill empty enlistment
            # positions, up to 50 soldiers per landless commander.
            commanders = [i for i,x in enumerate(rebels) if x[leader]>=threshold and not x[3]]
            donors = [i for i,x in enumerate(rebels) if x[leader]>=threshold and x[3]]
            raised = {i:min(50,(rebels[i][4]-1500)//price) for i in commanders}
            bills = {i:n*price for i,n in raised.items() if n>=15}
            raised = {i:n if n>=15 else 0 for i,n in raised.items()}
            if arm.startswith('fund'):
                for i in donors:
                    extra = min(25,(rebels[i][4]-1500)//price)
                    for j in sorted(commanders,key=raised.get):
                        n = min(extra,50-raised[j])
                        if raised[j]+n>=15:
                            raised[j] += n
                            extra -= n
                            bills[i] = bills.get(i,0)+price*n
            strength = sum(raised.values())
            if sum(n>=15 for n in raised.values())<5 or strength<guards: continue
            assert sum(bills.values())==strength*price and max(raised.values())<=50
            participants = sum(n>=15 for n in raised.values())
            first = first or day
            army += 1
            cost += strength*price
            if roll<min(.8,.4*strength/guards):
                success = day
                break
            rebels = [(*x[:4],x[4]-bills.get(i,0),x[5]) for i,x in enumerate(rebels)]
            assert min(x[4] for x in rebels)>=1500
            again = day+180
        out.update({arm:first,arm+'_won':success,arm+'_heir':int(success>0 and leader),
                    arm+'_sorties':army,arm+'_spent':cost,arm+'_joined':participants})
    return out


def tax(points, base, allowance):
    # Good campaign AI, positive weekly receipts. As in module_presentations.
    return base*min(65,5*max(0,points-2-allowance))//100


def contract(seed):
    """One solicitation opportunity with common randomness for comparable terms."""
    r = Random(130000+seed)
    f,t,s,c,m,g = profile(140000+seed,'C')
    fixed = r.random()
    power = r.random()
    petition = r.random()
    attract = r.random()
    demand = r.random()
    offer = r.random()
    ready = r.random()<.72
    # Probability conditional on a mature, feasible promise only.
    risk = .002+.027*((100-f)/100)**2+.009*s/100+.004*c/100
    breach = ready and fixed<risk
    credit = max(0,80-60*breach)
    # Choosing to secede is one branch of a remedy, not an AI decision for a player.
    holdings,honor = (2,1),45
    if breach:
        separated = (holdings,honor,False)
        assert separated[:2]==(holdings,honor) and credit==20
    def grants(merit,relation):
        value = f/100*merit+(1-f/100)*relation
        return min(.9,(.22+.004*g+.001*t-.001*s)*value+.12*power)
    chance = grants(.8,.85)
    # The same single free slot and the same candidate in all evaluations.
    request = petition<chance
    proactive = attract<chance*.55
    assert .002<=risk<.043
    def asks(cities,castles):
        return (cities+castles>=3 and max(cities,castles)>=2
                and demand < max(0,(c+s-f*.5-60)/260))
    assert not asks(1,1)
    def accepts(relation,wrong,privilege,claim):
        # Sensitivity example only. No loyalty or automated decisions imposed on players.
        utility = 15*wrong + 18*claim*wrong + 10*privilege - .4*relation - 15
        return offer < 1/(1+2.71828**(-utility/8))
    # Same subsequent negotiation, with ruler credibility as a multiplier.
    future = r.random()
    def recruits(reputation):
        return breach and future < (.25+.5*power)*reputation/80
    return dict(fair=f,ready=ready,breach=breach,next_no_penalty=recruits(80),
                next_light=recruits(60),next_severe=recruits(credit),request=request,proactive=proactive,
                either=request or proactive,ask_large=asks(2,2),
                satisfied=accepts(80,0,1,0),unhappy=accepts(20,1,0,0),
                promised=accepts(20,1,0,1),both=accepts(20,1,1,1))


def main():
    rows = [kingdom(i,k) for k in range(3) for i in range(N)]
    save('council',rows)
    # A constructed continent of 6 distinct polities, not a joint war model.
    # Each kingdom appears once in each stress arm, no clones within a continent.
    worlds = []
    for i in range(N):
        group = [rows[k*N+(i+61*j)%N] for j,k in enumerate((0,0,0,1,1,2))]
        worlds.append(dict(seed=i, **{a:sum(x[a]>0 for x in group) for a in ['legacy',*RULES]}))
        for tag,levels in [('quiet',(0,0,0,0,1,1)), ('war',(0,0,1,1,2,2))]:
            for arm in ('compact','compact_relief'):
                worlds[-1][tag+'_'+arm] = sum(rows[k*N+(i+61*j)%N][arm]>0
                                              for j,k in enumerate(levels))
    save('worlds',worlds)
    # Historical counts in each interval, without presuming which kingdom lost whom.
    stress = []
    for i in range(N):
        r = Random(180000+i)
        schedules = [[] for _ in range(6)]
        for lo,hi,expelled,defected in [(0,100,0,1),(100,300,2,2),(300,600,8,4),(600,1000,9,6)]:
            for event,n in (('exile',expelled),('foreign',defected)):
                for _ in range(n):
                    schedules[r.randrange(6)].append((r.randrange(lo+20,hi+1,20),event))
        cases = [kingdom((i+61*j)%N,k,forced=schedules[j])
                 for j,k in enumerate((0,0,0,1,1,2))]
        assert sum(x['exile'] for x in cases)==19 and sum(x['defect'] for x in cases)==13
        stress.append(dict(seed=i,**{a:sum(x[a]>0 for x in cases)
                                      for a in ('legacy','compact','compact_relief','relief_none','relief_one','relief_six')}))
    save('turnover',stress)
    sensitivity = []
    for factor in (0,.5,1,1.5):
        for k in range(3):
            cases = [kingdom(i,k,factor) for i in range(100)] if factor!=1 else rows[k*N:k*N+100]
            sensitivity.append(dict(recovery=factor,stress=k,n=len(cases),
                                    **{a:sum(x[a]>0 for x in cases) for a in ('legacy','middle','crisis','compact','compact_relief')}))
    save('sensitivity',sensitivity)
    restore = [restoration(i,k) for k in (0,2,4) for i in range(N)]
    save('restoration',restore)
    bins = {'all':Counter(),'fair_0_29':Counter(),'fair_30_69':Counter(),'fair_70_100':Counter()}
    for i in range(50000):
        sample = contract(i)
        fair = sample.pop('fair')
        sample['n'] = 1
        bins['all'].update(sample)
        bins['fair_0_29' if fair<30 else 'fair_70_100' if fair>=70 else 'fair_30_69'].update(sample)
    save('contracts',[dict(group=b,**c) for b,c in bins.items()])
    save('tax',[dict(points=p,base=8000,standard=tax(p,8000,0),
                     extra_one=tax(p,8000,1),extra_two=tax(p,8000,2)) for p in range(1,19)])
    assert tax(3,8000,0)-tax(3,8000,1)==400 and tax(20,8000,2)==5200
    assert all(x['army_won']==0 or x['army_won']>=60 for x in restore)
    assert all(x['army_sorties']<=2 and x['costly_sorties']<=2 for x in restore)
    assert all(x['fund_sorties']<=2 for x in restore)
    for k in range(3):
        part = rows[k*N:(k+1)*N]
        print(k,{a:sum(x[a]>0 for x in part) for a in ['legacy','formed',*RULES]})
    print('worlds', {a:round(mean(x[a] for x in worlds),3) for a in ['legacy',*RULES]})
    for k in (0,2,4):
        part = [x for x in restore if x['landed']==k]
        print(k,{a:sum(x[a]>0 for x in part) for a in ('legacy','old_only','vote','army','army_won','army_heir','costly_won','fund','fund_won','fund_costly_won')})
    print(bins)


if __name__=='__main__':
    main()
