"""5.6 survey. Run from module root with Python 3. Rebuild the CSV with --write."""
import csv
import io
import sys
from pathlib import Path
import re,collections
def read(f):return Path(f).read_text('utf8')
def loc(k,l='cns'):return {a:''.join(b.split()) for a,b in (s.split('|',1) for s in read('languages/'+l+'/'+k+'.csv').splitlines() if '|' in s)}
I=loc('item_kinds'); P=loc('parties'); T=loc('troops')
items=[s.split() for s in Path('item_kinds1.txt').read_text('latin1').splitlines() if s.lstrip().startswith('itm_')]
troops=Path('troops.txt').read_text('latin1').splitlines()
U={s.split()[0]:[s.split(),list(map(int,troops[i+1].split()[::2])),troops[i+2].split(),troops[i+3].split(),troops[i+4].split()] for i,s in enumerate(troops) if s.startswith('trp_')}
L=[k for k in U if re.fullmatch('trp_(knight_[1-6]_\\d+|kingdom_[1-6]_(lord|pretender))',k)]
places={m.group(1):m.group(2) for m in re.finditer(r'\b(p_(?:town|castle|village)_\d+) (\S+)',Path('parties.txt').read_text('latin1'))}
S=Path('source/module_scripts.py').read_text('latin1')
land={v:k for k,v in re.findall(r'(?m)^\s*\(call_script, "script_give_center_to_lord", "(p_\w+)",\s*"(trp_\w+)", 0\)',S[:S.index('script_assign_lords_to_empty_centers')])}

start=list(U).index('trp_kingdom_1_lady_1')
ladies=list(U)[start:start+120]
assert len(L)==132 and len(places)==266 and len(land)==47
assert all(U[k][0][1].startswith('Lady_') for k in ladies)
assert '(store_sub, ":father", ":cur_troop", 12)' in S
assert '(store_random_in_range, ":random_renown", 125, 200)' in S
assert '(store_random_in_range, ":father_age_at_birth", 23, 26)' in S

# Repeated tutorial IDs share a translation. Six internal meshes/arrays have {!} names.
keys=set(i[0] for i in items if not i[1].startswith('{!}'))
for lang in ['cns','cnt']:
    it,pl,tr,st=[loc(f,lang) for f in ('item_kinds','parties','troops','game_strings')]
    assert keys==set(k for k in it if not k.endswith('_pl'))
    assert all(it[k] and it[k]==it[k+'_pl'] for k in keys)
    assert len(set(it[k] for k in keys))==len(keys)
    groups=collections.defaultdict(list)
    for k in keys:
        m=re.fullmatch(r'(.+?)([0-9]+)',it[k])
        if m:
            groups[m[1]].append(int(m[2]))
            assert it[k][-1:]==I[k][-1:]
    for name,nums in groups.items():
        assert sorted(nums)==list(range(1,len(nums)+1)) and len(nums)<=9 and name not in it.values()
    assert len(set(pl[k] for k in places))==len(places)
    people=L+ladies+['trp_npc'+str(i) for i in range(1,17)]
    assert all(tr[k+'_pl'] in tr[k] for k in people)
    assert len({tr[k] for k in people})==len(people)
    for k in L:
        for site,v in places.items():
            if v==U[k][0][2]+'_Castle':
                assert pl[site]==tr[k+'_pl']+'堡'
    for k,v in places.items():
        if not v.endswith('_Castle'):continue
        for village,other in places.items():
            if other==v[:-7]:assert pl[k]==pl[village]+'堡'
    title='埃米尔' if lang=='cns' else '埃米爾'
    assert st['str_faction_title_male_6']=='{s0}'+title
    assert st['str_sarranid_rebellion_pretender_story_2'].count(title)==3
    for i in range(1,21):
        k='trp_knight_6_'+str(i)
        assert tr[k]==tr[k+'_pl']+title
    print(lang,len(keys),'item keys,',len(groups),'numbered groups,',len(people),'names,',len(places),'settlements')

countries=['斯瓦迪亚','维吉亚','库吉特','诺德','罗多克','萨兰德']
cultures=[('swad',),('vaegir',),('khergit',),('nord','viking'),('rhodok',),('sarran','arabian')]
regular=collections.defaultdict(set)
ids=list(U)
for n,prefix in enumerate(('swadian','vaegir','khergit','nord','rhodok','sarranid'),1):
    first='trp_'+prefix+('_tribesman' if n in (3,5) else '_recruit')
    for troop in ids[ids.index(first):ids.index('trp_'+prefix+'_messenger')]:
        for j in U[troop][1]:
            if j>=0:regular[j].add(n)
out=io.StringIO()
writer=csv.writer(out)
writer.writerow('阵营 身份 姓名 英文名 年龄 初始声望下限 初始声望上限 性格 固定封地 亲属或监护关系 筛选线索 等级 力量 敏捷 智力 魅力 六项熟练度 统御 战术 教练 骑术 强弓 强掷 强击 铁骨 异国正规军独用 本国领主独有 初始物品 物品序号 人物键'.split())
for k in L:
    head,gear,stats,wp,bits=U[k]
    gear=[j for j in gear if j>=0]
    nation=int(k.split('_')[2])
    rank=k.split('_')[-1]
    role={'lord':'君主','pretender':'宣称者'}.get(rank,'领主')
    level=int(stats[4])
    traits=[]
    kin='—'
    holding=P[land[k]] if k in land else ('无' if rank=='pretender' else '开局分配')
    if role=='领主':
        i=int(rank)
        base=(nation-1)*20
        def lord(num):return T['trp_knight_%d_%d'%(nation,num)]
        def lady(num):return T[ladies[base+num]]
        if i<=8:
            age=(45,63)
            nature=['尚武','尚武','好争','自以为是','狡诈','残酷','和善','正直'][i-1]
            kin='妻'+lady(2*i-2)+'、子'+lord(i+12)+'、女'+lady(2*i-1)
        elif i<=12:
            age=(25,35)
            nature='随机'
            kin='监护'+lady(i+7)
        else:
            age=(20,40)
            nature='随机或随父'
            kin='父'+lord(i-12)+'、母'+lady(2*i-26)+'、姊妹'+lady(2*i-25)
        low=level**2//4+age[0]**2//8+125
        high=level**2//4+age[1]**2//8+199
        if low>=798:traits.append('高声望候选')
        if places.get(land.get(k))==head[2]+'_Castle':traits.append('固定同名堡')
        elif head[2]+'_Castle' in places.values():traits.append('仅同名')
        if int(wp[0])>=290:traits.append('熟练度前列')
    else:
        low=high=1200
        age=((47,47) if nation==5 else (50,59)) if rank=='lord' else ((45,45) if nation==5 else (25,29))
        nature='未指定' if rank=='lord' else '无'
    for j in gear:
        key,en=items[j][:2]
        if any(c in (key+en).lower() for h,cs in enumerate(cultures,1) if h!=nation for c in cs):
            traits.append('异文化·'+I[key])
    foreign=[]
    unusual=[]
    for j in dict.fromkeys(gear):
        name=I[items[j][0]]
        if len(regular[j])==1 and nation not in regular[j]:
            foreign.append(name+'（'+countries[next(iter(regular[j]))-1]+'）')
        if role=='领主' and sum(j in U[m][1] for m in L if m.startswith('trp_knight_%s_'%nation))==1:
            unusual.append(name)
    assert len(set(wp[:6]))==1
    skills=[int(bits[q//8])>>(4*(q%8))&15 for q in (1,5,6,24,33,34,35,36)]
    writer.writerow([countries[nation-1],role,T[k],head[1].replace('_',' '),'–'.join(map(str,dict.fromkeys(age))),low,high,nature,holding,kin,'、'.join(traits) or '—',level,*stats[:4],wp[0],*skills,'、'.join(foreign) or '—','、'.join(unusual) or '—','、'.join(I[items[j][0]] for j in gear),' '.join(map(str,gear)),k])
target=Path('docs/nobles.csv')
data=out.getvalue().encode('utf-8-sig')
if '--write' in sys.argv:target.write_bytes(data)
assert target.read_bytes()==data, 'Review source changes and regenerate with --write'
print('Noble roster verified:',len(L))
