"""Run with Python 3 from a compiled module root. Exercise the actual issue gates."""
from itertools import product
from pathlib import Path

def lines(name):
    return Path(name+'.txt').read_bytes().decode('latin1').splitlines()

def unpack(line):
    it=iter(map(int,line.split()))
    return [(next(it),[next(it) for _ in range(next(it))]) for _ in range(next(it))]

names=lines('variables')
def var(name):
    return (2<<56)+names.index(name)

scripts=lines('scripts')
def script(name):
    return unpack(scripts[scripts.index(name+' -1')+1])

skip=script('cc_player_skips_issue')
vote=script('npc_decision_checklist_take_stand_on_issue')
sid=(13<<56)+(scripts.index('cc_player_skips_issue -1')-2)//2
assert vote[4]==(1,[sid,vote[3][1][0]])
assert str(sid) in str(script('assign_lords_to_empty_centers'))
flags=[var('cc_skip_'+n) for n in ('marshal_election','town','castle','village')]
ui=lines('presentations')
idx=next(i for i,x in enumerate(ui) if x.startswith('prsnt_mod_options '))
load=unpack(ui[idx+1].split(None,1)[1])
event=unpack(ui[idx+3].split(None,1)[1])
for flag in flags:
    box=var(names[flag-(2<<56)].replace('_election','')+'_checkbox')
    assert (927,[box,flag]) in load
    assert any(op==2133 and args[0]==flag for op,args in event)
assert any(op==1 and a[0]==sid for op,a in event)
assert sum(str(sid) in row for row in lines('conversation'))==2

def execute(seq,state,owner):
    # Interpret the flat try/else chains in these two blocks only.
    active=True
    for op,args in seq:
        if op==5:
            if active: break
            active=True
        elif active:
            a=[state.get(x,x & ((1<<56)-1)) for x in args]
            if op==2133: state[args[0]]=a[1]
            elif op==31: active=a[0]==a[1]
            elif op==32: active=a[0]>a[1]
            elif op==33: active=a[1]<=a[0]<a[2]
            elif op==541: active=a[1]==28 and owner==a[2]
            else: assert op in (3,4)

count=0
for bits,issue,claim,fd,md in product(product((0,1),repeat=4),
        (0,1,20,21,49,50,123,124,286,287),range(4),(0,1,2,30),(0,1,2,30)):
    state=dict(zip(flags,bits))
    state[var('g_castle_requested_by_player')]=issue if claim else -1
    state[var('g_castle_requested_for_troop')]=300 if claim==2 else 0
    state[var('g_dont_give_fief_to_player_days')]=fd
    state[var('g_dont_give_marshalship_to_player_days')]=md
    state[skip[0][1][0]]=issue
    execute(skip[1:],state,300 if claim==3 else 0)
    expected=(issue==1 and bits[0] or 21<=issue<50 and bits[1] and claim!=1
              or 50<=issue<124 and bits[2] and claim!=1 or 124<=issue<287 and bits[3])
    assert state[1<<56]==expected
    state[vote[3][1][0]]=issue
    execute(vote[5:16],state,0)
    assert state[vote[6][1][0]]==bool(expected or issue==1 and md>1 or 21<=issue<287 and fd>1)
    count+=1
print(count,'compiled preference/cooldown combinations passed')
