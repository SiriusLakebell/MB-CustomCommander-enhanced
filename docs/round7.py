"""Round 7: paired scenarios conditional on a council with no pledged title.
Python 3.10+, numpy. Run from anywhere. Only writes docs/round7_*.csv.
"""
from pathlib import Path
import csv
import numpy as np

OUT = Path(__file__).resolve().parent
MOD = OUT.parent
N = 1200
SEED = 7452026
NATIONS = ('Swadia','Vaegirs','Khergit','Nords','Rhodoks','Sarranids')
# 0 and 20 reproduce 4.5F. Other splits are experimental.
MIXES = {0:(11,6,3),10:(10,5,3),20:(8,5,3),30:(7,4,3),40:(6,3,3),50:(5,2,3)}


def packs():
    lines=(MOD/'troops.txt').read_bytes().splitlines()
    troops=[]
    for i,row in enumerate(lines):
        if row.startswith(b'trp_'):
            name=row.split()[0].decode()
            lv=int(lines[i+2].split()[4])
            horse=int(row.split()[4]) & 0x01000000
            hire=((lv+5)**2+40)//5
            wage=(lv+3)**2//25
            if horse:
                hire=hire*3//2
                wage=wage*5//3
            if name in ('trp_mercenary_crossbowman','trp_mercenary_swordsman'):
                wage=wage*5//4
            troops.append((name,hire,max(wage,1),(lv+12)**2//100))
    assert len(troops)==int(lines[1])
    ids={t[0]:i for i,t in enumerate(troops)}
    templates={r.split()[0].decode():r.split()[6:] for r in
               (MOD/'party_templates.txt').read_bytes().splitlines() if r.startswith(b'pt_kingdom_')}
    result=[]
    for n,nation in enumerate(NATIONS,1):
        for mix,quota in MIXES.items():
            men=[ids['trp_mercenary_crossbowman'],ids['trp_mercenary_swordsman']]*(mix//10)
            for tag,seats in zip('abc',quota):
                row=templates[f'pt_kingdom_{n}_reinforcements_{tag}']
                weights=[]
                for i in range(0,len(row),4):
                    if row[i]==b'-1': break
                    t,lo,hi=map(int,row[i:i+3])
                    weights.append((t,lo+hi))
                total=sum(w for _,w in weights)
                take=[w*seats//total for _,w in weights]
                for j in sorted(range(len(take)),key=lambda j:-(weights[j][1]*seats%total))[:seats-sum(take)]:
                    take[j]+=1
                for (t,_),k in zip(weights,take): men.extend([t]*k)
            assert len(men)==20
            hire,wage,power=[sum(troops[t][j] for t in men) for j in range(1,4)]
            price=hire+2*wage
            row=dict(nation=nation,mix=mix,hire=hire,weekly=wage,cost=price,power=power,
                     cost_per_power=round(price/power,3))
            for ratio in (110,120,130,140,150):
                count=(1495*ratio+100*power-1)//(100*power)
                row[f'need_{ratio}']=count*price
            result.append(row)
    assert [(r['cost'],r['power']) for r in result if r['mix'] in (0,20)]==[
        (2232,128),(2544,142),(2230,127),(2497,139),(3828,150),(3822,158),
        (2537,145),(2786,156),(2318,138),(2565,148),(2260,129),(2527,141)]
    return result


def worlds(n,seed):
    r=np.random.default_rng(seed)
    # Identical shocks, resources and chosen target across all six factions.
    count=np.resize([8,12,20],n)
    core=np.maximum(3,np.floor(count*r.uniform(.35,.95,n)).astype(int))
    member=np.arange(20)<count[:,None]
    inner=np.arange(20)<core[:,None]
    wallets=r.triangular(1500,6000,10500,(n,20)).astype(int)
    defense=r.triangular(700,1495,2300,n)
    foreign=np.where(r.random(n)<.35,r.integers(1500,6001,n),0)
    # Re-evaluate every 20 days, start 120, last 1000.
    events=r.random((45,7,n))
    return count,member,inner,wallets,defense,foreign,events


def run(data,table,*,mix=0,threshold=150,rich=100,net=50,aid=False,gift=0,
        reserve=1500,core=50,regular=25,cool=(180,300),tries=3,scale=100,
        hazard=1.,battle=.45,pledge_loss=0,team=None,static=False,ceiling=0,cap=0,
        aid_limit=6000,opening=False):
    count,member,inner,wallets,defense,foreign,events=data
    n=len(count)
    # Use integer wallets, debit in proportion to actual pledges (cumulative floor).
    cash=wallets*rich//100
    if opening:
        cash=np.where(np.arange(20)<5,6000,1200)+np.zeros_like(wallets)
        member=np.ones_like(member)
        inner=np.arange(20)<19
    rate=np.where(inner,core,regular)*member
    if team is not None:
        rate=np.where(np.arange(20)<team,core,0)+np.zeros_like(rate)
    nations=np.arange(n)%6
    options=[mix] if isinstance(mix,int) else mix
    price,power=[np.array([[row[k] for row in table if row['mix']==m] for m in options]).T[nations]
                 for k in ('cost','power')]
    ext=(np.minimum(foreign,aid_limit) if aid else np.zeros(n,int))+gift
    attempts=np.zeros(n,int)
    first=np.zeros(n,int)
    taken=np.zeros(n,int)
    kept=np.zeros(n,bool)
    next_day=np.full(n,120)
    spent=np.zeros(n,int)
    used=np.zeros(n,int)
    forces=np.zeros(n,int)
    first_funds=np.zeros(n,int)
    first_need=np.zeros(n,int)
    assert not (cap and ceiling)
    for t,day in enumerate(range(120,1001,20)):
        eligible=(taken==0)&(attempts<tries)&(day>=next_day)
        if not np.any(eligible) and t: continue
        shock,ambush,march,relief,roll,counter,access=events[t]
        d=np.maximum(1,(defense*scale/100*(1 if static else .80+.40*shock))).astype(int)
        target=(d[:,None]*threshold+power*100-1)//(power*100)
        costs=target*price
        if cap: costs=np.where(target*20<=cap,costs,10**9)
        choice=np.argmin(costs,axis=1)
        need=costs[np.arange(n),choice]
        units=target[np.arange(n),choice]
        strength=units*power[np.arange(n),choice]
        # Net income is AFTER all expenses. No artificial payout for a defeat.
        weeks=(day-120)//7
        balances=np.maximum(0,cash+net*weeks)
        pledges=np.maximum(balances-reserve,0)*rate//100
        if pledge_loss:
            pledges=pledges*np.maximum(0,100-pledge_loss*attempts[:,None])//100
        own=pledges.sum(axis=1)
        budget=own+ext
        if t==0:
            first_funds=budget.copy()
            first_need=need.copy()
        # Optional: if affordable, buy up to the higher ratio on this same date.
        if ceiling:
            for gate in range(threshold+10,ceiling+1,10):
                extra=(d[:,None]*gate+power*100-1)//(power*100)
                totals=extra*price
                c=totals.argmin(axis=1)
                ix=np.arange(n),c
                can=totals[ix]<=budget
                need=np.where(can,totals[ix],need)
                units=np.where(can,extra[ix],units)
                strength=np.where(can,extra[ix]*power[ix],strength)
        launch=eligible & (need<=budget)
        if not launch.any(): continue
        i=np.flatnonzero(launch)
        first[i]=np.where(attempts[i]==0,day,first[i])
        forces[i]=np.where(attempts[i]==0,units[i]*20,forces[i])
        attempts[i]+=1
        bill=np.maximum(0,need[i]-ext[i])
        used[i]+=need[i]-bill
        spent[i]+=need[i]
        # External aid/player gift is a single commitment, not repeated each attempt.
        ext[i]=0
        subtotal=np.cumsum(pledges[i],axis=1)*bill[:,None]//np.maximum(1,own[i,None])
        debit=np.diff(subtotal,axis=1,prepend=0)
        assert (debit.sum(axis=1)==bill).all() and (debit<=pledges[i]).all()
        cash[i]-=debit
        # Round 6 proxy, denominated here in actual regular siege-strength points.
        arrival=strength*(.78+.20*march)
        opposition=d*np.where(relief<.30*hazard,1.45,1.)
        victory=launch & (ambush>=.15*hazard) & (roll<np.minimum(.90,battle*arrival/opposition))
        taken[victory]=day
        # One aggregate 180-day pressure draw. Not an engine simulation.
        kept |= victory & ((access>=.75*hazard) | (arrival*.73+500 >= (800+1700*counter)*hazard))
        next_day[i]=day+60+np.where(attempts[i]==1,cool[0],cool[1])
    assert np.all((first==0)|(first>=120)) and attempts.max()<=tries
    assert not ((taken==0)&kept).any()
    return dict(funds=first_funds,need=first_need,ready=first_funds>=first_need,
                launch500=(first>0)&(first<=500),launch=first>0,won=taken>0,held=kept,
                second=attempts>=2,third=attempts>=3,exhausted=(attempts==3)&(taken==0),
                win_retry=(attempts>1)&(taken>0),paid=spent,external=used,army=forces,first=first)


def summary(name,res,mask,base):
    pct=lambda x:round(float(np.mean(x[mask]))*100,3)
    out=dict(case=name,n=int(mask.sum()))
    for k in ('ready','launch500','launch','won','held','second','third','exhausted','win_retry'):
        out[k]=pct(res[k])
    active=mask&res['launch']
    out['conditional_win']=round(100*res['won'][mask].sum()/max(1,active.sum()),3)
    for k in ('funds','need','army','first','paid','external'):
        selection=active if k in ('army','first','paid','external') else mask
        out[k]=int(np.median(res[k][selection])) if selection.any() else 0
    delta=res['won'][mask].astype(float)-base['won'][mask]
    out['delta_pp']=round(100*delta.mean(),3)
    out['paired_se_pp']=round(100*delta.std(ddof=1)/len(delta)**.5,3)
    return out


def write(name,rows):
    with (OUT/('round7_'+name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    table=packs()
    write('packs',table)
    # Repeat each scenario six times with identical draws for all cultures.
    data=tuple(np.repeat(x,6,axis=2 if x.ndim==3 else 0) for x in worlds(N,SEED))
    nation=np.arange(6*N)%6
    all_rows=np.ones(N*6,bool)
    proposed=dict(mix=(0,10,20,30,40),threshold=130,aid=True)
    cases={'base':{},'base_static':dict(net=0),'base_aid':dict(aid=True),
           'base_gift':dict(gift=5000),'base_both':dict(aid=True,gift=5000),
           'fixed130':proposed}
    for m in MIXES: cases[f'mix{m}']=dict(proposed,mix=m)
    for threshold in (100,110,120,130,140,150,160):
        cases[f'gate{threshold}']=dict(proposed,threshold=threshold)
    for name,alt in {
        'only20':dict(mix=(0,20)), 'max20':dict(mix=(0,10,20)),
        'max50':dict(mix=tuple(MIXES)), 'none':dict(aid=False),
        'gift':dict(gift=5000),'aid3000':dict(aid_limit=3000),
        'low':dict(rich=50),'high':dict(rich=150),'screenshot':dict(opening=True),
        'flat':dict(net=0),'drain':dict(net=-50),'growth':dict(net=100),
        'reserve1000':dict(reserve=1000),'reserve2000':dict(reserve=2000),
        'raise':dict(core=60,regular=30),'lower':dict(core=40,regular=20),
        'once':dict(tries=1),'twice':dict(tries=2),'short':dict(cool=(100,180)),
        'long':dict(cool=(240,360)), 'loss':dict(pledge_loss=25),
        'weak':dict(scale=75),'strong':dict(scale=125),
        'safe':dict(hazard=.6),'pressure':dict(hazard=1.2),
        'cheap_win':dict(battle=.55),'hard_win':dict(battle=.35),
        'constant':dict(static=True),'cap300':dict(cap=300),
        'core5':dict(team=5),'core10':dict(team=10),'core20':dict(team=20)
    }.items(): cases[name]=dict(proposed,**alt)
    for income in (0,100):
        for gate in (110,120,130,140,150):
            cases[f'net{income}_gate{gate}']=dict(proposed,net=income,threshold=gate)
        cases[f'net{income}_once']=dict(proposed,net=income,tries=1)
    cases['opening_flat']=dict(proposed,opening=True,net=0,aid=False)
    flex=dict(proposed,ceiling=150)
    for name,alt in {'flex':{},'flex120':dict(threshold=120),'flex140':dict(threshold=140),
                     'flex_flat':dict(net=0),'flex_growth':dict(net=100),
                     'flex_once':dict(tries=1),'flex_twice':dict(tries=2),
                     'flex_short':dict(cool=(100,180)),'flex_long':dict(cool=(240,360)),
                     'flex_gift':dict(gift=5000),'flex_none':dict(aid=False),
                     'flex_raise':dict(core=60,regular=30),'flex_loss':dict(pledge_loss=25),
                     'flex_20':dict(mix=(0,20)),'flex_0':dict(mix=0),
                     'flex_50':dict(mix=tuple(MIXES))}.items():
        cases[name]=dict(flex,**alt)
    # Fixed heterogeneous incomes per person, independent of core status and cash.
    levels=np.random.default_rng(SEED+1).choice([-50,0,100,150],(N,20)).repeat(6,axis=0)
    for name,alt in {'flex_drain':dict(net=-50),'flex_diverse':dict(net=levels),
                     'flex_opening':dict(opening=True,aid=False),
                     'flex_opening_flat':dict(opening=True,aid=False,net=0),
                     'flex_aid3000':dict(aid_limit=3000),'flex_gift2000':dict(gift=2000),
                     'flex_flat_once':dict(net=0,tries=1),
                     'flex_static_flat':dict(net=0,static=True)}.items():
        cases[name]=dict(flex,**alt)
    base=run(data,table,**flex)
    totals=[]
    nation_rows=[]
    strata=[]
    for name,params in cases.items():
        r=run(data,table,**params)
        row=summary(name,r,all_rows,base)
        # Six cultures share a seed. Use one mean difference per seed for MC error.
        diff=(r['won'].astype(float)-base['won']).reshape(N,6).mean(axis=1)
        row['paired_se_pp']=round(100*diff.std(ddof=1)/N**.5,3)
        assert row['held']<=row['won']<=row['launch'] and row['third']<=row['second']
        if name=='flex_static_flat': assert row['ready']==row['launch']
        if name=='flex_once': assert not row['second']
        totals.append(row)
        for j,national in enumerate(NATIONS):
            nation_rows.append(dict(nation=national,**summary(name,r,nation==j,base)))
        for size in (() if 'team' in params or 'opening' in params else (8,12,20)):
            group=data[0]==size
            g=summary(name,r,group,base)
            g['paired_se_pp']=round(100*diff[group[::6]].std(ddof=1)/(group.sum()/6)**.5,3)
            strata.append(dict(supporters=size,**g))
        print(name,*[row[k] for k in ('ready','launch','won','held','second','third')],flush=True)
    write('results',totals)
    write('nations',nation_rows)
    write('support',strata)
    print(len(cases),N,len(cases)*N*6)


if __name__=='__main__':
    main()
