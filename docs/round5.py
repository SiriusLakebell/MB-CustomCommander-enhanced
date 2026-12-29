"""Round 5. Run python docs/round5.py with numpy 2.3.5."""
import csv
from pathlib import Path
import numpy as np
from round3 import profile

N = 300
# opening, war signal, estate schedule, variable quorum, extra cooldown after defeat
arms = dict(current=(0,0,0,0,0), opening=(1,0,0,0,0), net=(0,1,0,0,0),
            estates=(0,0,1,0,0), quorum=(0,0,0,1,0), recovery=(0,0,0,0,1),
            opening_net=(1,1,0,0,0), combined=(1,1,1,1,1),
            moderate=(1,2,2,1,1), moderate_fixed=(1,2,2,0,1), margin4=(1,1,1,0,1), margin8=(1,1,1,0,1), fixed=(1,1,1,0,1), taper=(1,1,1,0,1))
root = Path(__file__).parent
# Each row is a kingdom. Six form one world. All variants share this tape.
def experiment(rate, friendship=1, late=None):
    rng = np.random.default_rng(4305)
    n = N*6
    rows = np.arange(n)
    count = rng.integers(16,25,n)
    shape = n,24
    live = np.arange(24) < count[:,None]
    kind = rng.integers(0,7,shape)
    home = rng.integers(0,101,shape)
    renown = rng.integers(50,1001,shape)
    men = rng.integers(50,151,shape)*live
    land = np.where(np.arange(24)<4,4,np.where(np.arange(24)<14,2,0))*live
    villages = rng.choice([0,1,2],shape,p=[.12,.66,.22])
    rel = rng.integers(-16,30,shape).astype(float)
    loyalty = np.full(shape,70.)
    homeless = np.zeros(shape,int)
    grievance = np.zeros(shape,int)
    king,heir = [np.array([profile(offset+int(i),'C') for i in rows]) for offset in (50000,60000)]
    def affinity(a,b):
        f,t,s,c,m,g=(a-b).T
        cut=lambda x:np.trunc(x/25)
        return np.stack([cut(f*10),cut(t*6)+cut(g*4),cut(m*6)+cut(f*4),
                         cut(g*5)+cut(-c*5),cut(t*5)+cut(g*5),cut(t*10),cut(g*6)+cut(-s*4)],1)[rows[:,None],kind]
    preference=affinity(heir,king)
    zeros=lambda:np.zeros(n,int)
    def state():
        return dict(start=zeros(),sign=np.zeros(shape,bool),until=zeros(),swap=np.zeros(n,bool),
                    wars=zeros(),heads=zeros(),blocked=zeros(),repeat=zeros(),first=zeros())
    states={key:state() for key in arms}
    tape=[((land>0).sum(1),(land==4).sum(1),zeros())]
    checkpoints={}
    for step in range(1,101):
        day=step*10
        # Rotate the frontier every 200 days. Transfer an actual holding, including repeat captures.
        if step%20==1:
            exposure=rng.permutation(np.tile([.35,.55,.85,1.1,1.4,1.75],N))
        pace=(rate if day<=300 or late is None else late)*(1.35 if day<=180 else 1)
        attacked = rng.random(n)<pace*exposure
        loss = attacked & (land>0).any(1)
        loser = (rng.random(shape)*(land>0)).argmax(1)
        severity=land[rows,loser].copy()
        land[loss,loser[loss]]=0
        rel[loss,loser[loss]]-=12
        # Match losses inside each world to other kingdoms. Multiple forts may go to one lord.
        dest=(rows//6)*6+(rows+rng.integers(1,6,n))%6
        # A second title goes into the crown reserve if everyone has one.
        vacant=(land==0)&live
        recipient=(rng.random(shape)*vacant).argmax(1)
        crown=~vacant.any(1)
        if step==1:
            reserve=np.full(n,2)
            royal_city=np.ones(n,int)
        for j in np.flatnonzero(loss):
            k=dest[j]
            t=recipient[k]
            if crown[k] or land[k,t]:
                reserve[k]+=1
                royal_city[k]+=int(severity[j]==4)
            else:
                land[k,t]=severity[j]
                rel[k,t]+=8
        # Move royal acquisitions to a vacant vassal at review.
        for k in np.flatnonzero((reserve>2)&((land==0)&live).any(1)):
            t=np.flatnonzero((land[k]==0)&live[k])[0]
            city_grant=int(royal_city[k]>1)
            land[k,t]=2+2*city_grant
            reserve[k]-=1
            royal_city[k]-=city_grant
        now=(land>0).sum(1)+reserve-2
        cities=(land==4).sum(1)+royal_city-1
        assert now.sum()==14*n and cities.sum()==4*n
        tape.append((now,cities,tape[-1][2]+loss))
        old,oldcity,log=tape[max(0,step-18)]
        lost=np.minimum(6,tape[-1][2]-log)
        net=np.maximum(0,old-now)
        city=np.maximum(0,oldcity-cities)
        empty=(land==0)&(villages==0)
        homeless=np.where(empty,homeless+10,0)
        grievance=np.where(rng.random(shape)<.006,120,np.maximum(0,grievance-10))
        rel=np.clip(rel+friendship*np.where(land>0,.9,.2)-7*(rng.random(shape)<.05)
                    -3*((land==0)&(rng.random(shape)<.12)),-95,95)
        loyalty+=.24*(np.clip(57+.15*home+.4*rel-2*lost[:,None],0,100)-loyalty)
        available=live&(rng.random(shape)>.045)
        base=39-np.trunc(rel/2)-np.trunc((loyalty-60)/4)+home//11+5*(grievance>0)
        legacy=12*(land==0)
        graded=np.select([land==4,land==2,villages>=2,villages==1,homeless<60,homeless<120],
                          [-4,0,2,5,3,8],14)+3*((renown>=750)&(land==0))
        shocks=[(lost[:,None]>0)*5+((15+4*(kind==2))*lost[:,None])//3]
        for w in (np.minimum(35,2*lost+4*net+3*city),np.minimum(35,3*lost+4*net+3*city)):
            shocks.append(w[:,None]+(kind==2)*(w[:,None]//5))
        win=rng.random(n)<2/7
        duration=rng.integers(6,18,n)*10
        for key,(opening,war,estate,dynamic,recover) in arms.items():
            a=states[key]
            swap=a['swap']
            since=a['start']
            ready=(day>=a['until']) & (day>30)
            if opening:
                ready &= (day>=180)|((day>=120)&((net>=4)|(city>=2)))
            score=base+shocks[war]+[legacy,graded,(legacy+graded)//2][estate]
            score+=np.where(swap[:,None],-preference,preference)-np.where(swap,heir[:,0],king[:,0])[:,None]//10
            score-=dict(margin4=4,margin8=8,taper=min(8,max(0,(700-day)//50))).get(key,0)
            if opening and day<300:
                score-=(300-day)//20
            bloc=available & ready[:,None] & (score>=np.where(since[:,None]>0,55,60))
            hard=bloc & np.where(since[:,None]>0,a['sign']&(score>=65),score>=80)
            num=bloc.sum(1)
            enough=(hard.sum(1)>=2)&(num>=((count+3)//4 if dynamic else 5))
            since[:]=np.where(enough,np.where(since>0,since,day),0)
            forts=(bloc*land).sum(1)
            pressure=lost if not war else np.minimum(6,net+lost//3)
            power=35*(bloc*men).sum(1)//(men.sum(1)+160)+30*forts//(land.sum(1)+2*reserve+2*royal_city)+15*num//count+5*pressure//3
            mature=enough&(day-since>=60)
            fire=mature&(forts>=2)&(power>=24)
            a['blocked']+=10*(mature&(forts==0)&(day>600))
            a['heads']+=fire*num
            a['first'][(a['wars']==0)&fire]=day
            a['wars']+=fire
            a['repeat']+=fire&(a['wars']>1)
            a['until'][fire]=(day+duration+180+recover*120*(~win))[fire]
            swap^=fire&win
            since[fire]=0
            a['sign']=hard
            if day in (100,300,600,1000):
                checkpoints[key,day]=a['wars'].reshape(N,6).sum(1)
    for key,a in states.items():
        vals=[checkpoints[key,d] for d in (100,300,600,1000)]
        end=vals[-1]
        assert (end.sum()==a['wars'].sum())
        yield [key,*[round(x.mean(),3) for x in vals],round((end-vals[2]).mean(),3),
               int((end==0).sum()),int((end>=7).sum()),int((vals[1]>=5).sum()),
               round(a['heads'].sum()/max(1,end.sum()),2),round(a['blocked'].sum()/N,2),
               round(a['repeat'].sum()/N,3)]

if __name__=='__main__':
    with (root/'round5.csv').open('w',newline='') as file:
        out=csv.writer(file)
        out.writerow('scenario policy d100 d300 d600 d1000 late zero seven early5 participants blocked_days repeats'.split())
        for label,r,f in [('quiet',.10,1),('standard',.18,1),('storm',.26,1),('slow',.18,.5),('fast',.18,1.5),('front',.22,1.5)]:
            for result in experiment(r,f,.065 if label=='front' else None):
                out.writerow([label,*result])
