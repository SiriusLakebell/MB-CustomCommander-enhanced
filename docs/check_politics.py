"""Run with Python 3 from the module directory. Interpret the compiled tracking scripts."""
from collections import defaultdict
from pathlib import Path
from random import Random

lines = Path('scripts.txt').read_bytes().decode('latin1').splitlines()
names = [s.split()[0] for s in lines[2::2]]
rng = Random(445)
realm = {i: 23+(i-261)//20 for i in range(261,381)}
slots = defaultdict(int)
fac = defaultdict(int, {(i,11): i+232 for i in range(23,29)})
party = defaultdict(int)
g = defaultdict(int)
day = 0

def parse(line):
    it = iter(map(int,line.split()))
    ops = [(next(it), [next(it) for _ in range(next(it))]) for _ in range(next(it))]
    stack, jump = [], {}
    for i,(op,_) in enumerate(ops):
        if op in (4,6,7,11):
            stack.append([i])
        elif op == 5:
            stack[-1].append(i)
        elif op == 3:
            block = stack.pop()
            jump[block[0]] = block+[i]
    assert not stack
    return ops,jump

scripts = {n:parse(lines[lines.index(n+' -1')+1]) for n in names[names.index('cc_init_politics'):]}

relations = {}
wars = defaultdict(int)

# Regular bandits start at Forest Bandits (11), after both dark templates.
spawn_ops,_ = parse(lines[lines.index('spawn_bandits -1')+1])
templates = [args[1] for op,args in spawn_ops if op==1100]
assert (8<<56)+6 in templates  # looters
assert all((8<<56)+i not in templates for i in (9,10))
assert any(op==6 and args[1]==(8<<56)+11 for op,args in spawn_ops)
distances = defaultdict(lambda:99)
return_wars, return_messages = [], []

def run(name,*args):
    if name=='party_get_ideal_size':
        g[1<<56]=100
        return
    if name=='village_set_state':
        party[args[0],35]=args[1]
        return
    if name in ('get_improvement_details','get_max_skill_of_player_party'):
        g[1<<56]=10000 if name=='get_improvement_details' else 4
        return
    if name in ('change_player_relation_with_center','change_center_prosperity'):
        slot=26 if name=='change_player_relation_with_center' else 50
        party[args[0],slot]=min(99,party[args[0],slot]+args[1])
        return
    if name == 'troop_get_player_relation':
        g[1<<56] = slots[args[0],22]
        return
    if name == 'npc_decision_checklist_troop_follow_or_not':
        g[1<<56] = int(args[0] in marshal_followers)
        return
    if name == 'start_quest':
        first_events.append('start')
        return
    if name == 'party_set_ai_state':
        p,action,target=args
        if party[p,4]==action and party[p,5]==target:
            return  # native setter short-circuits identical strategic orders
        engine_orders[p]=6
        party[p,4],party[p,5]=action,target
        return
    if name == 'faction_get_num_enemy_factions':
        g[1<<56] = wars[args[0]]
        return
    if name == 'diplomacy_start_war_between_kingdoms':
        return_wars.append(args)
        return
    if name == 'add_notification_menu':
        return_messages.append(args)
        return
    if name == 'troop_get_relation_with_troop':
        g[1<<56] = 0  # neutral fixture
        return
    if name == 'player_join_faction':
        g[global_id('players_kingdom')] = args[0]
        for p in range(21,287):
            if party[p,7] == 0: sides[p] = args[0]
        return
    if name == 'player_leave_faction':
        assert args == (0,)
        g[global_id('player_has_homage')] = 0
        g[global_id('players_kingdom')] = 0
        return
    if name == 'give_center_to_lord':
        party[args[0],7] = args[1]
        return
    if name in ('check_and_finish_active_army_quests_for_faction','troop_change_relation_with_troop',
                'troop_set_title_according_to_faction','set_player_relation_with_faction',
                'give_center_to_faction_while_maintaining_lord','activate_player_faction'):
        return
    if name == 'change_player_relation_with_troop':
        slots[args[0],22] += args[1]
        return
    if name == 'change_troop_faction':
        t,f = args
        realm[t] = f
        fac[f,21] = 0
        for p in range(21,124):
            if party[p,7] == t:
                sides[p] = f
                for v in range(124,287):
                    if party[v,120] == p or (v==124 and p==21 and not party[v,120]):
                        sides[v] = f
                        if party[v,7]!=t: party[v,7] = -1
        for v in range(124,287):
            if party[v,7]==t and sides[v]!=f: party[v,7]=-1
        return
    if name.startswith(('add_notification_menu','diplomacy_', 'set_truce_', 'update_all_notes')):
        return
    if name in ('update_center_notes','update_faction_notes','update_troop_notes'):
        return
    if name == 'change_player_honor':
        slots[0,9998]+=args[0]
        return
    if name == 'lord_get_home_center':
        g[1<<56]=capital
        return
    use_stacks = name in ("cc_ret_scan","cc_ret_player","calculate_weekly_party_wage") or name.startswith("cc_raid_") or name in ("cc_def_release","cc_guard_row","guard_list","cc_land_assets","party_calculate_regular_strength","party_remove_members_with_ratio")
    ops,jump = scripts[name]
    loc = {}
    def value(x):
        if name=='cc_private_apply' and x>>56==19: return x%(1<<56)
        if name.startswith(('cc_arm_','cc_cost_','cc_hire_')) and x>>56==4: return x%(1<<56)
        if x>>56 == 17: return loc[x]
        if x>>56 in (1,2): return g[x]
        if x>>56 in (3,5,6,9,13): return x % (1<<56)
        return x
    def execute(i,end):
        pending = False
        while i < end:
            raw,a = ops[i]
            op = raw & 0x3fffffff
            dest = a[0] if a else None
            x = value(dest) if dest is not None and (dest>>56 != 17 or dest in loc) else None
            y,z = ([value(t) for t in a[1:]]+[0,0])[:2]
            if op in (4,6,7,11):
                block = jump[i]
                if op == 4:
                    for left,right in zip(block,block[1:]):
                        if execute(left+1,right): break
                else:
                    for loc[dest] in (list(sides) if op == 11 else reversed(range(y,z)) if op==7 else range(y,z)): execute(i+1,block[-1])
                i = block[-1]+1
                continue
            if op in (30,31,32,33,37,70,131,132,154,1507,540,541,542,547,560,561,562,903):
                if op == 37: ok = True  # map_free, field wage fixture
                if op == 903: ok = x%(1<<56)==active_grid
                if op == 70: ok = shift and x == 42
                if op == 131: ok = shelter.get(x,-1) in range(21,124)
                if op == 132: ok = x in sides
                if op == 154: ok = horse[x]
                if op == 1507: ok = (255 <= x < 1208) or (x==0 and name=="cc_guard_row")
                if op == 32: ok = x > y
                if op == 30: ok = x >= y
                if op == 561: ok = party[x,y] >= z
                if op == 562: ok = fac[x,y] >= z
                if op == 560: ok = slots[x,y] >= z
                if op == 31: ok = x == y
                if op == 33: ok = y <= x < z
                if op == 540: ok = slots[x,y] == z
                if op == 541: ok = party[x,y] == z
                if op == 542: ok = fac[x,y] == z
                if op == 547: ok = arm_items[x,y] == z
                pending |= ok ^ bool(raw & 0x80000000)
                if not raw & 0x40000000:
                    if not pending: return False
                    pending = False
            elif name=='loot_filter' and op in (1540,1541,1543,2165):
                if op==1543: bags[x][y]=z
                elif op==1540: loc[dest]=len(bags[y])
                elif op==1541: loc[dest]=bags[y][z]
                else: loc[dest]=bags[z].count(y)
            elif name=='cc_land_assets' and op in (1617,1613,1614,1618,1543,1544,1534):
                if op==1617: stacks[x].clear(); prisoners[x].clear()
                if op==1613: stacks[x].append([y,z,0])
                if op==1614: prisoners[x].append([y,z])
                if op==1618: stacks[x][-1][2]=z
                if op==1543: boxes[x,y]=[z,0,0]
                if op==1544: boxes[x,y][1]=z
                if op==1534: boxes[x,y][2]=z
            elif name=='cc_arm_requirement' and op in (1570,2702,2320):
                if op==2320: need_text[x]=a[1]%(1<<56)
                else: (g if dest>>56==1 else loc)[dest]=specs[y][op==2702]
            elif name=='cc_arm_tooltip' and op==60: result_lines.append(need_text[x])
            elif name.startswith(('cc_private_','cc_arm_kit_','cc_arm_view_d_')) and op in (2322,1501,2318,2319,2320):
                if op==2322: draft_strings[x]=draft_names[y]
                if op==1501: draft_names[x]=draft_strings[y]
                if op==2318 and not draft_strings[x]: return False
                if op==2319: draft_strings[x]=''
                if op==2320: draft_strings[x]=draft_strings[y] if y<64 else 'preset'
            elif name.startswith('cc_arm_view_hire') and op in (2322,2320,2330): pass
            elif name.startswith('cc_arm_view_') and op in (910,911,912,913,916,919,944,920,927,929,931,945,946,947,970,971,972,2072,902):
                if op in (910,911,912,913,916,919,944):
                    gallery_objects.append((op,y))
                    (g if dest>>56==1 else loc)[dest]=len(gallery_objects)
                elif op==2072: loc[dest]=args[1]
                elif op==947: gallery_visible[x]=y
                elif op in (970,971,972,902): gallery_events.append((op,x,y))
            elif name.startswith('cc_arm_') and op in (507,527,1540,1541,1542,1543,2230,2100,2114,2115,2319,2325):
                if op==507: arm_items[x,y]=z
                elif op==1543:
                    assert x==0 and y>=10 and z==-1
                    arm_bag[y]=(-1,0)
                elif op in (2319,2325): pass
                else:
                    v={527:lambda:arm_items[y,z],1540:lambda:len(arm_bag),
                       1541:lambda:arm_bag[z][0],1542:lambda:arm_bag[z][1],
                       2230:lambda:arm_prices[y],2100:lambda:x<<y,2114:lambda:x|y,2115:lambda:x&y}[op]()
                    (g if dest>>56==1 else loc)[dest]=v
            elif name.startswith('cc_ret_') and op==1632:
                (g if dest>>56==1 else loc)[dest]=sum(n for t,n in prisoners.get(y,[]) if t==z)
            elif name in ('cc_ret_rescue','cc_ret_capture','cc_ret_convert') and op in (1610,1611,1613,1614,1615,1616):
                captive=op in (1611,1614,1616)
                group=(prisoners if captive else stacks).setdefault(x,[])
                row=next((s for s in group if s[0]==y),None)
                amount=min(z,transfer_limits.get(op,z))
                if op in (1615,1616):
                    assert row and row[1]>=amount
                    row[1]-=amount
                    if not row[1]: group.remove(row)
                elif amount:
                    if row: row[1]+=amount
                    else: group.append([y,amount] if captive else [y,amount,0])
                g[1<<56]=amount
            elif name in ('cc_ret_deliver','cc_ret_fill') and op in (1610,1615):
                entry=next((s for s in stacks[x] if s[0]==y),None)
                if (op,x) in ret_fail:
                    ret_fail.remove((op,x))
                    g[1<<56]=0
                else:
                    if op==1615:
                        assert entry and entry[1]-entry[2]>=z
                        entry[1]-=z
                        if not entry[1]: stacks[x].remove(entry)
                    elif entry: entry[1]+=z
                    else: stacks[x].append([y,z,0])
                    size[x]+=z if op==1610 else -z
                    g[1<<56]=z
            elif name.startswith('cc_ret_') and op in (1694,1665,1631):
                value_ret = shelter.get(y,-1) if op==1694 else ret_town if op==1665 else sum(n for t,n,w in cost_stacks.get(y,[]) if t==z)
                (g if dest>>56==1 else loc)[dest]=value_ret
            elif name=='cc_hire_week' and op==1610:
                cost_stacks.setdefault(x,[]).append((y,min(z,hire_limit),0))
            elif name.startswith(('cc_cost_','cc_hire_')) and op in (1630,2170,2230):
                if op==1630: v=sum(n for t,n,w in cost_stacks.get(y,[]) if t==z)
                elif op==2170:
                    assert y==(19<<56)+1 and z==0
                    v=cost_leadership
                else: v=cost_prices[y]
                (g if dest>>56==1 else loc)[dest]=v
            elif name.startswith('cc_private_') and op in (2172,2176,2170,1540,1541):
                u=z if op==2170 else y
                assert 1147<=u<1159 or 1172<=u<1208
                if op==1540: result=64
                elif op==1541: result=private_kit[u][z]
                else: result=private_stats[u,op,y if op==2170 else z]
                (g if dest>>56==1 else loc)[dest]=result
            elif name=='cc_private_apply' and op in (1520,1521,1523,1517,1543,1530,1501,1502):
                assert 1147<=x<1159 or 1172<=x<1208
                if op==1543:
                    assert z==-1
                    private_kit[x][y]=-1
                elif op==1530:
                    assert z==0
                    private_kit[x][private_kit[x].index(-1,10)]=y % (1<<56)
                elif op==1517: private_group[x]=y
                elif op in (1520,1521,1523): private_stats[x,{1520:2172,1521:2170,1523:2176}[op],y]+=z
            elif name.startswith('probe_') and op in (2172,2176,2170,1516,1540,1541,1631,2114):
                if op==2114: result=x|y
                elif op==1631:
                    assert y==0 and z==probe_id
                    result=size[0]
                else:
                    assert (z if op==2170 else y)==probe_id
                    if op==1540: result=64
                    elif op==1541: result=kit[z] if z<len(kit) else -1
                    else: result=stats[op,y if op==2170 else z]
                (g if dest>>56==1 else loc)[dest]=result
            elif name.startswith('probe_') and op in (1520,1521,1523,1517,1543,1530,1501,1502,2323):
                if op==2323: assert y==probe_id
                else:
                    assert x==probe_id
                    if op==1543: assert z==-1 and 0<=y<64; kit[y]=-1
                    elif op==1530: kit[kit.index(-1,10)]=y
                    elif op==1517: stats[1516,0]=y
                    elif op in (1520,1521,1523): stats[{1520:2172,1521:2170,1523:2176}[op],y]+=z
            elif op==1528: slots[x,9999]+=y
            elif op==1676: party[x,9997]=y
            elif op in (1677,1678,1679): pass
            elif op == 1529: slots[x,9999]-=y
            elif op in (1095,1097): note_flags[op,x]=y
            elif op == 1290: pass
            elif op in (1281,1284): first_events.append(op)
            elif op == 1300: visits.append(x)
            elif op == 2040: returns.append(x)
            elif op == 1232: del sides[x]
            elif name.startswith('cc_def_') and op in (1607,1639,1660,1661,1613,1100):
                if op==1100:
                    g[1<<56]=600
                    stacks[600]=[]
                    templates[600]=y
                    shelter[600]=-1
                    sides[600]=3
                if op==1613: stacks[x].append([y,z,0])
                if op==1660: shelter[x]=y
                if op==1661: shelter[x]=-1
            elif name.startswith(('cc_def_','cc_raid_')) and op in (1609,1694,1630):
                loc[dest]=templates[y] if op==1609 else shelter[y] if op==1694 else sum(n for t,n,w in stacks[y] if t==z)
            elif op == 1100:
                g[1<<56]=600
                sides[600]=3
                size[600]=0
            elif name=='cc_guard_move' and op in (1610,1615):
                stack=next((s for s in stacks[x] if s[0]==y),None)
                if op==1615:
                    assert stack and z<=stack[1]-stack[2]
                    stack[1]-=z
                    if not stack[1]: stacks[x].remove(stack)
                elif stack: stack[1]+=z
                else: stacks[x].append([y,z,0])
                g[1<<56]=z
            elif op==1561: loc[dest]=upgrade_edges[y][z]
            elif op==991: loc[dest]=y*y*100  # engine level boundary fixture
            elif op==1633: (g if dest>>56==1 else loc)[dest]=guard_room
            elif op==939 and name=='guard_list':
                overlays.append((op,a[-1]))
                g[dest]=len(overlays)
            elif op==2318 and name=='options_name':
                if empty_name: return False
            elif op==1275 and name in ('guard_name','options_name'): name_changes.append((x,y))
            elif op in (2075,2060): pass
            elif op in (1610,1612):
                size[x]+=z if op==1610 else 1
                if name=='cc_ret_issue': cost_stacks.setdefault(x,[]).append((y,z,0))
                if name in ('cc_field_launch','cc_muster_fill') and op==1610: field_roster.append((y,z))
                if name=='cc_muster_fill' and fail_fill: size[x]-=1
            elif op == 1615:
                size[x]-=z
                if name=='party_remove_members_with_ratio':
                    removed.append((x,y,z))
            elif op in (1103,1106,1603,1669,1625,1642,1643): pass
            elif op == 985:
                assert fac[3,502] == day+1 and not g[var('test_report')]
                saves.append(day)
            elif op == 1030: stops.append(day)
            elif op == 1640: engine_orders[x]=y
            elif op == 1641: attack_orders.append((x,y))
            elif op == 501: party[x,y] = z
            elif op == 502: fac[x,y] = z
            elif op in (1270,1604): pass
            elif op == 1550: realm[x] = y
            elif op == 1620: sides[x] = y
            elif op == 500: slots[x,y] = z
            elif op == 1: run(names[x], *[value(t) for t in a[1:]])
            elif name=='cc_guard_hint' and op in (2319,2320,2321,2322,1605):
                if op==2319: hint_regs[x]=''
                if op==2320: hint_regs[x]=hint_render(a[1])
                if op==2321: hint_regs[x]=hint_regs[y]
                if op==2322: hint_regs[x]='unit'+str(y)
                if op==1605: hints[x]=hint_render(a[1])
            elif op in (921,2330,729,730,925,926,2124,2320,2322,2335,900,902):
                pass  # skip rendering and presentation transitions
            else:
                if op in (910,912): overlays.append((op,y))
                v = {424:lambda:1,1608:lambda:0,1540:lambda:2,1541:lambda:boxes[y,z][0],1542:lambda:boxes[y,z][1],1537:lambda:boxes[y,z][2],
                     1651:lambda:len(prisoners[y]),1656:lambda:prisoners[y][z][0],1657:lambda:prisoners[y][z][1],
                     2149:lambda:slots[y,9999],2290:lambda:engine_orders[y], 2270:lambda:clock_hours, 1680:lambda:opponent, 2281:lambda:distances[y,z], 2170:lambda:5, 2190:lambda:relations.get((y,z),0), 521:lambda:party[y,z], 2123:lambda:int(y/z),
                     2204:lambda:sides[y], 1695:lambda:len(attached[y]),
                     1696:lambda:attached[y][z], 1650:lambda:len(stacks[y]) if use_stacks else 1,
                     1652:lambda:stacks[y][z][0] if use_stacks else leaders[y],
                     21:lambda:args[0],22:lambda:args[1],2171:lambda:levels[y],1653:lambda:stacks[y][z][1],1654:lambda:stacks[y][z][2], 1601:lambda:size[y], 1602:lambda:captives[y],
                     910:lambda:len(overlays), 912:lambda:len(overlays),
                     2071:lambda:args[0], 2106:lambda:x-y, 2122:lambda:y*z,
                     23:lambda:args[y-1], 520:lambda:slots[y,z], 522:lambda:fac[y,z],
                     2272:lambda:day, 2173:lambda:realm[y], 2136:lambda:rng.randrange(y,z),
                     2133:lambda:y, 2105:lambda:x+y, 2107:lambda:x*y,
                     2119:lambda:y%z,2110:lambda:min(x,y), 2111:lambda:max(x,y), 2112:lambda:max(y,min(x,z-1)),
                     2108:lambda:int(x/y), 2109:lambda:x%y, 2120:lambda:y+z,
                     2121:lambda:y-z}[op]()
                (g if dest>>56 in (1,2) else loc)[dest] = v
            i += 1
        return True
    if name in ('probe_map','probe_hour') or name.startswith(('cc_private_','cc_arm_')):
        return execute(0,len(ops))  # A false trigger guard skips the rebuild.
    if name == 'click':
        # Closing deliberately fails the final guard against reopening.
        assert execute(0,len(ops)) == (args[0] != g[var('close')])
    else:
        assert execute(0,len(ops))

# Force both highlighted slots and ordinary rolls across every profile rule.
# Negative targets are ceilings. Isolla and Valdym deliberately have no rules.
hard_traits={(257,3):65,(258,4):75,(259,4):60,(260,3):65}
soft_traits={(255,4):45,(256,3):50,(257,4):45,(257,5):45,
             (383,0):60,(383,3):-60,(384,0):45,(385,0):55,(385,3):-65,
             (386,1):45,(386,5):50}
class ProfileRolls:
    def randrange(self,lo,hi):
        return {(0,6):first_trait,(1,6):1,(0,2):high_roll,(5,21):20,
                (20,81):ordinary,(0,3):bias_roll}.get((lo,hi),(lo+hi)//2)

saved_rng=rng
rng=ProfileRolls()
for first_trait in range(6):
    for high_roll,ordinary in [(0,20),(0,50),(1,80),(1,50)]:
        for bias_roll in range(3):
            slots.clear()
            g.clear()
            run('cc_init_politics')
            for ruler in [*range(255,261),*range(381,387)]:
                for trait in range(6):
                    marked=trait==first_trait or (high_roll and trait==(first_trait+1)%6)
                    old=20+75*high_roll if marked else ordinary
                    key=ruler,trait
                    target=hard_traits.get(key,soft_traits.get(key,0) if bias_roll<2 else 0)
                    actual=slots[ruler,1200+trait]
                    if (target>0 and old<target) or (target<0 and old>-target):
                        if marked: assert actual==100-old
                        elif target>0: assert target<=actual<80
                        else: assert 20<actual<=-target
                    else: assert actual==old,(key,actual,old)
            before=slots.copy()
            run('cc_init_politics')
            assert slots==before
rng=saved_rng
print('Ruler profiles: 72 forced starts, hard limits, soft odds, untouched rolls and re-entry passed')

for _ in range(100):
    slots.clear()
    g.clear()
    run('cc_init_politics')
    for king in [*range(255,261),*range(381,387)]:
        assert slots[king,1550] == 80
        values = [slots[king,i] for i in range(1200,1206)]
        assert all(5<=v<=95 for v in values)
        assert sum(v<=20 or v>=80 for v in values)>=1
        assert sum(v<20 or v>80 for v in values)<=2
    for lord,f in realm.items():
        assert 0 <= slots[lord,1207] <= 100
        assert [slots[lord,i] for i in (1206,1208,1209,1210,1211)] == [f,70,80,f,0]
    before = slots.copy()
    run('cc_sync_politics')
    assert before == slots

for day,(target,reason,expected) in enumerate([(24,1,1),(25,2,2),(17,2,6),
        (23,7,7),(17,4,4),(23,5,5),(26,3,3),(2,1,1)],1):
    run('cc_record_transfer',261,target,reason)
    run('cc_record_transfer',261,target,0)
    realm[261] = target
    run('cc_sync_politics')
    assert slots[261,1273] == expected and slots[261,1211] == day
    assert sum(slots[0,i] for i in range(1220,1228)) == day
assert slots[261,1253] == 256 and slots[261,1256] == 259
assert [slots[261,i] for i in range(1270,1295,5)] == [8,7,6,5,4]
assert [slots[261,i] for i in range(1220,1228)] == [0,2,1,1,1,1,1,1]
fac[23,21] = 1
realm[262] = 24
run('cc_sync_politics')
assert slots[262,1223] == 1
print('100 starts, duplicate hooks, exile by ruler, event counts, log rotation and daily sync passed')

ui = Path('presentations.txt').read_text(encoding='latin1').splitlines()
start = next(i for i,s in enumerate(ui) if s.startswith('prsnt_cc_politics '))
for i,key in enumerate(('load','click'),1):
    scripts[key] = parse(ui[start+i].split(maxsplit=1)[1])
variables = Path('variables.txt').read_text().splitlines()
def var(key):
    return (2<<56)+variables.index('cc_'+key)

def show(tab):
    assert g[var('tab')] == tab
    overlays.clear()
    run('load')

def click(key):
    obj = g[var(key)]
    assert overlays[obj-1][0] == 912
    run('click',obj)

overlays = []
show(0)
assert len(overlays) == 10+8+12*8+1
click('rt_open')
for page,number,direction in [(0,9,'next'),(1,11,'next'),(2,10,'next'),(0,9,'prev'),(2,10,'next')]:
    show(15)
    assert g[var('offset')]==page and len(overlays)==10+9+number*9+4,(page,len(overlays))
    click(direction)
print('Retinue report: all 30 owners, forward and backward wrapping passed')
click('situation')
show(4)
click('lords')
for page in range(10):
    show(1)
    assert g[var('page')] == page
    for lord in range(261+page*12,273+page*12):
        obj = slots[lord,1212]
        assert overlays[obj-1][0] == 912
        run('click',obj)
        show(3)
        assert g[var('person')] == lord
        click('prev')
        show(1)
    click('next')
show(1)
assert g[var('page')] == 0
click('prev')
show(1)
assert g[var('page')] == 9
for faction in sorted(set(realm.values()))+[0]:
    click('choose')
    show(1)
    assert g[var('filter')] == faction and g[var('page')] == 0
    members = [t for t,f in realm.items() if not faction or f == faction]
    assert g[var('pages')] == (len(members)+11)//12
    for start in range(0,len(members),12):
        assert [t for t in realm if slots[t,1212] >= 0] == members[start:start+12]
        click('next')
        show(1)
click('stats')
show(2)
click('rulers')
show(0)
click('close')
print('Compiled report navigation passed for all 120 lords (rendering skipped)')

def result(name,*args):
    run('cc_'+name,*args)
    return g[1<<56]

# Two exiles, one voluntary foreign transfer, one claimant switch.
assert slots[261,1209] == 55
assert result('can_enter',261,23) == 0
fac[23,11] = 381
assert result('can_enter',261,23) == 1
fac[23,11],fac[23,21] = 255,0
lord = 263
slots[lord,52] = 7
slots[lord,1207] = 100
assert result('target_loyalty',lord,23,-80,0,0,0) == 64
assert result('target_loyalty',lord,23,-80,0,2,0) == 12
assert result('can_leave',lord,24,0) == 0
assert result('can_leave',lord,17,0) == result('can_leave',lord,16,1) == 1
fac[23,21] = 1
assert result('can_leave',lord,24,0) == 1
fac[23,21] = 0
slots[255,1201],slots[255,1202] = 10,90
assert result('hostility_limit',255,80) == -45
slots[255,1201],slots[255,1202] = 90,10
assert result('hostility_limit',255,80) < -75
slots[255,1201],slots[255,1202] = 50,50
party[21,7] = party[22,7] = 264
for day in range(10,70,10):
    assert result('review_lord',lord,23,255,-80) != 2
    run('cc_observe_award',23,264)
assert result('grievances',lord,255) == 0
assert slots[lord,1208] == 64
day = 70
run('cc_observe_award',23,264)
run('cc_observe_award',23,264)
assert result('grievances',lord,255) == 1
assert result('can_leave',lord,24,0) == 0
day = 71
run('cc_observe_award',23,264)
assert result('can_leave',lord,24,0) == 1
assert result('grievances',lord,381) == 0
day = 250
assert result('can_leave',lord,24,0) == 0
assert result('grievances',lord,255) == 1
# Force every random check to pass, isolating timing and protection rules.
class Always:
    def randrange(self,a,b): return a
rng = Always()
day = 300
run('cc_record_transfer',264,24,1)
assert slots[0,1343] == 390
for day in range(300,390,10):
    assert result('review_lord',lord,23,255,-90) != 2
day = 390
assert result('review_lord',lord,23,255,-90) == 2
day = 391
assert result('review_lord',lord,23,255,0) == 0
assert slots[lord,1301] == 0
for day in range(400,460,10):
    assert result('review_lord',lord,23,255,-90) != 2
day = 460
assert result('review_lord',lord,23,255,-90) == 2
assert slots[lord,1209] > 80
print('Compiled loyalty, grievance expiry, claimant, exile, credit and cooldown checks passed')

destination = 'cf_get_random_active_faction_except_player_faction_and_faction'
scripts[destination] = parse(lines[lines.index(destination+' -1')+1])
for f in range(17,29):
    fac[f,21] = 1
fac[23,21] = 0
run(destination,26,261)
assert g[1<<56] == 2  # only surviving monarch expelled this lord
fac[24,21] = 0
run(destination,26,261)
assert g[1<<56] == 24
print('Defeated kingdom fallback and barred destinations passed')


# Third phase. Read real opcodes with synthetic parties and a neutral council.
slots.clear()
party.clear()
g.clear()
realm = defaultdict(int, {t:23 for t in range(255,281)})
for t in range(255,281):
    slots[t,2] = 2
    slots[t,1209] = 80
for t in range(1200,1206): slots[255,t] = 50
fac[23,8],fac[23,11] = 262,255
sides = {0:15,21:24,50:24,501:23,502:23,503:24,504:24}
leaders = {501:261,502:262,503:281}
size = {0:50,501:100,502:50,503:100}
for t in leaders: party[t,0] = 13
attached = defaultdict(list,{501:[502,503,0]})
def global_id(name):
    return (2<<56)+variables.index(name)
g[global_id('players_kingdom')] = 23
g[global_id('player_has_homage')] = 1
run('cc_victory',21,501,1)
assert [slots[t,1360] for t in (0,261,262,281)] == [60,120,120,0]
assert slots[262,1363] == slots[262,1362] == 60
assert slots[261,1363] == 0 and slots[261,1421] == 120
run('cc_victory',504,501,0)  # non-hero
assert slots[261,1360] == 120
attached[501] = []
run('cc_victory',21,501,0)
assert slots[261,1360] == 420 and slots[262,1421] == 0
run('cc_victory',50,0,1)
assert slots[0,1360] == 240
run('cc_victory',503,501,0)
assert slots[261,1360] == 460
for center,cost in [(21,600),(50,300),(124,100)]:
    slots[261,1361] = 800
    run('cc_redeem',261,center)
    assert slots[261,1361] == 800-cost and slots[261,1360] == 460
run('cc_redeem',0,21)
assert slots[0,1361] == 0
g[var('initialized')] = 1
slots[261,1210] = 23
run('cc_record_transfer',261,24,2)
assert slots[261,1360] == 460 and slots[261,1361] == slots[261,1421] == 0

def score(votes=0):
    return result('score_grant',263,50,255,0,votes,80)
base = score()
slots[263,1361] = 600
assert score() == base+30 and score(15) == base+50
slots[263,7] = 1500
assert score() == base+50
slots[263,1366] = 4
assert score() == base+38
slots[255,1203] = 90
assert score() == base+30
slots[255,1203] = 50
for center in range(21,287): party[center,7] = -1
day = 500
slots[263,1211] = 441
def choose(center,decline=1):
    return result('choose_grantee',23,center,255,1,decline)
assert choose(50) != 263 and choose(124) == 263
day += 1
assert choose(50) == 263
slots[263,1209] = 39
assert choose(21) != 263
slots[0,7],slots[0,1361] = 1500,600
assert choose(21,0) == 0 and choose(21,1) != 0
party[21,7] = -3
assert choose(21,0) != 0
start = next(i for i,s in enumerate(ui) if s.startswith('prsnt_cc_merit '))
for i,key in enumerate(('merit_load','merit_click'),1):
    scripts[key] = parse(ui[start+i].split(maxsplit=1)[1])
for page in range(3):
    run('merit_load')
    assert g[var('page')] == page and g[var('pages')] == 3
    run('merit_click',g[var('next')])
assert g[var('page')] == 0
print('Battle shares, command, redemptions, council votes, eligibility and merit pages passed')

# A claim only helps its named recipient, and only after a player capture.
slots[263,1209] = 80
g[global_id('g_castle_requested_by_player')] = 50
party[50,28] = 0
before = score()
g[global_id('g_castle_requested_for_troop')] = 263
assert score() == before+5
party[50,28] = -1
assert score() == before
# One stronghold and a merit deficit >= 300 can qualify as unfair.
party[21,7] = 264
fac[23,64] = 50
slots[263,1210],slots[263,1305],slots[263,1304] = 23,255,1
slots[263,1361],slots[264,1361] = 599,300
run('cc_observe_award',23,264)
assert result('grievances',263,255) == 0
slots[263,1361] = 600
run('cc_observe_award',23,264)
assert result('grievances',263,255) == 1
print('Named claims and merit disparity passed')

day = 550
for p in range(21,300):
    size[p],sides[p],party[p,7] = 60,23,-1
fac[17,11] = 381
party[21,7],party[124,7],party[125,7] = 263,264,264
for t in (263,264):
    realm[t],slots[t,1210],slots[t,1542] = 23,23,17
run('cc_found',17,23,4)
assert fac[17,310] == 21 and party[21,7] == 263 and realm[381] == 17
assert party[124,7] == 264 and sides[125] == 23 and slots[264,1541] == 1
assert fac[17,312] == 2 and fac[17,313] == 1 and slots[264,1540] == 17
slots[264,1209],slots[264,1361],slots[264,46],slots[264,7] = 100,600,10,1500
assert result('choose_grantee',17,50,381,1,1) in (263,264)
run('cc_redeem',264,124)
assert slots[264,1541] == 0
print('Founding court, bound villages, compensation and eligibility passed')

# A severe crisis with two founders. A replacement cannot inherit their clock.
slots.clear()
fac.clear()
fac[17,11],fac[17,21],fac[23,11] = 381,2,255
g[global_id('supported_pretender')] = 381
day = 790
run('cc_league',17)
assert fac[17,322] == 8
g[global_id('supported_pretender')] = 0
for t in range(261,381):
    realm[t] = slots[t,1210] = slots[t,1206] = 23+(t-261)//20
    slots[t,1208] = 60
for t in range(261,267):
    slots[t,2],slots[t,10],slots[t,52] = 2,500+t,7
    size[500+t],sides[500+t] = 100,23
for p in range(21,287): sides[p],party[p,7] = 23,-1
party[21,7] = 261
slots[381,1200] = 95
slots[255,1200] = 5
for t in range(263,267): slots[t,52] = 3
run('cc_league',17)
assert fac[17,316] == 0
fac[23,381],fac[23,382] = 3,-4
run('cc_league',17)
assert [fac[23,i] for i in range(360,365)] == [790,6,1,60,0]
assert fac[23,369] == 1 and fac[23,371] == 22, (fac[23,369],fac[23,371])
assert fac[17,316] == 790 and fac[17,317] == 2, dict(fac)
day = 830
slots[262,8],slots[263,52] = 500,7
run('cc_league',17)
assert fac[17,316] == 0 and fac[17,323] == 2
day = 831
run('cc_league',17)
assert fac[17,316] == 831
day = 890
run('cc_league',17)
assert fac[17,321] == 59 and fac[17,313] == 0
day = 891
realm[270] = slots[270,1210] = 2
run('cc_league',17)
assert fac[17,322] == 6 and fac[17,313] == 1 and realm[261] == 17
assert realm[262] == 23 and realm[270] == 17
assert fac[17,800] == day and fac[17,801] == 0
run('cc_league',17)
assert fac[17,313] == 1
print('Player claim, crisis, signer loss, 60-day quorum, exiles and one-shot founding passed')

# Record engine requests without touching a real save.
camp, infinite = map(global_id, ('g_camp_mode','g_infinite_camping'))
day = 0
saves = []
run('cc_auto_save')
run('cc_auto_save')
assert saves == [0]
for daily in (0,1):
    saves,stops = [],[]
    day = 0
    g[global_id('g_auto_save')] = daily
    for goal in (100,300,600,1000):
        run('cc_test_start')
        assert g[var('test_goal')] == goal
        g[camp] = g[infinite] = 1
        for day in range(day+1,goal+1):
            for hour in range(24): run('cc_test_tick')
        assert g[camp] == g[infinite] == g[var('test_goal')] == 0
        assert g[var('test_report')] == 1
        run('cc_test_show')
        if daily: run('cc_auto_save')  # daily trigger after camp ended
        assert g[var('test_report')] == 0 and g[var('tab')] == 2
    assert stops == [100,300,600,1000]
    assert saves == sorted(set(range(1 if daily else 60,1001,1 if daily else 60)) | set(stops))
    run('cc_test_start')
    assert g[var('test_goal')] == 0
day = 445
saves = []
run('cc_auto_save')
run('cc_test_start')
assert g[var('test_goal')] == 600
run('cc_test_tick')
assert g[var('test_goal')] == 0
run('cc_auto_save')
assert saves == [445]
day += 1
run('cc_auto_save')
assert saves == [445,446]
print('Two 1000-day camp schedules, daily saves, milestone reports and cancellation passed')

g[global_id('players_kingdom')],g[global_id('player_has_homage')] = 23,1
fac[17,316] = 410
run('cc_wronged',21)
run('cc_compact',17,1,21)
assert slots[0,1565] == day and slots[0,1553] == 381
assert result('still_valid') == 1
fac[17,316] += 1
assert result('still_valid') == 0
fac[17,316] -= 1
fac[17,11] = 382
assert result('still_valid') == 0
fac[17,11] = 381
print('Sovereign reputation, grievance, ruler and league identity passed')

fac[17,21],fac[23,21],fac[17,316] = 2,0,day-19
slots[0,1551] = 0
run('cc_correspondence')
assert fac[17,340] == 0 and slots[0,1551] == 0
day += 1
run('cc_correspondence')
assert fac[17,340] == day-20
run('cc_lab_letter')
assert slots[0,1551] == 1 and slots[0,1557] == 21
slots[0,1568] = 15
run('cc_reply',1)
run('cc_reply',3)
assert slots[0,1556] == 1 and slots[0,1559] == 1
run('cc_reply',4)
assert slots[0,1551] == 2 and g[global_id('players_kingdom')] == 23
run('cc_reply',5)
run('cc_correspondence')
assert slots[0,1551] == 6
for suspicion,expected in [(95,8),(5,7)]:
    slots[255,1202],slots[255,1205] = suspicion,55
    run('cc_lab_letter')
    run('cc_reply',7)
    assert slots[0,1567] == expected and fac[17,341] == day+15
assert slots[0,1561] == 1 and slots[0,1563] == day+180
run('cc_lab_letter')
fac[17,316] = 0
run('cc_correspondence')
assert slots[0,1551] == 6 and slots[0,1560] == 0
print('Contact window, terms, withdrawal, bargaining, exposure and dissolution passed')

for verdict in (1,2):
    day += 1
    fac[17,11],fac[23,11],fac[17,21],fac[23,21],fac[23,8] = 381,255,2,0,-1
    slots[381,1550] = 80
    for t in range(261,281):
        realm[t] = slots[t,1210] = 23
    for p in range(21,287):
        sides[p],party[p,7] = 23,-1
    party[21,7],party[22,7],party[23,7],party[124,7] = 280,261,0,0
    g[global_id('players_kingdom')],g[global_id('player_has_homage')] = 23,1
    run('cc_lab_letter')
    run('cc_reply',4)
    run('cc_lab_rise')
    assert slots[0,1551] == 3 and g[global_id('players_kingdom')] == 17
    assert g[global_id('player_has_homage')] == 1 and g[global_id('supported_pretender')] == 0
    assert sides[23] == sides[124] == 17 and party[124,7] == 0
    run('cc_lab_win',verdict)
    assert fac[23,11] == 381 and g[global_id('players_kingdom')] == 23
    assert slots[0,1551] == 3+verdict
    if verdict == 1:
        assert slots[0,1561] == slots[0,1556] and slots[0,1563] == -1
        # Coronation immediately replaces a protected title with a vacant city.
        assert slots[0,1573] == 24 and party[24,7] == 0 and party[21,7] == 280
        assert slots[0,1557] == 0 and slots[0,1567] == 17
        slots[0,1557] = 21
        for q in range(25,50): party[q,7] = 280
        sides[21] = 24
        run('cc_review_oath')
        assert slots[0,1557] == 21 and slots[0,1570] == 0
        sides[21] = 23
        run('cc_review_oath')
        assert slots[0,1570] == 1 and party[21,7] == 280
        assert party[50,7] == -1
        party[26,7] = -1
        run('cc_review_oath')
        assert party[26,7] == 0 and slots[0,1570] == 0
        slots[0,1557],slots[0,1570] = 21,2
        run('cc_land_due')
        assert party[50,7] == 0 and party[21,7] == 280
        slots[0,1557],slots[0,1570] = 21,1
        run('cc_relief',2)
        assert slots[0,1571] == 1 and slots[0,1557] == 0
        run('cc_redeem',0,25)
        assert slots[0,1571] == 0
        slots[0,1557],party[21,7] = 21,-1
        run('cc_land_due')
        assert party[21,7] == 0 and slots[0,1557] == 0
    else:
        run('cc_decide')
        assert slots[381,1550] == 20
        g[global_id('player_honor')] = 37
        run('cc_relief',3)
        assert g[global_id('player_honor')] == 37 and party[23,7] == party[124,7] == 0
        assert g[global_id('player_has_homage')] == 0
print('Ordinary vassal, civil war, succession, fief conflict, remedy and breach passed')

g[global_id('players_kingdom')],g[global_id('player_has_homage')] = 23,1
fac[17,11],fac[23,11],fac[17,21],fac[23,21] = 381,255,2,0
slots[0,1551],slots[381,1550],slots[381,22],slots[255,22] = 0,80,100,-100
rng = Random(1)
fac[17,316] = day-20
run('cc_correspondence')
assert slots[0,1551] == slots[0,1560] == 1
slots[0,1561],slots[0,1562],slots[0,1563] = 1,255,day+180
day += 179
run('cc_review_oath')
assert slots[0,1561] == 1
day += 1
run('cc_review_oath')
assert slots[0,1561] == 0
slots[0,1561],slots[0,1562],slots[0,1563] = 2,255,-1
day += 1000
run('cc_review_oath')
assert slots[0,1561] == 2
fac[23,11] = 381
run('cc_review_oath')
assert slots[0,1561] == 0
import re
menus = Path('menus.txt').read_text(encoding='latin1')
keys = set(re.findall(r'\b(?:menu|mno)_cc_\w+',menus))
assert {'mno_cc_win_break','mno_cc_rise','mno_cc_set3','mno_cc_skip_test','menu_cc_letter'} <= keys
for lang in ('cns','cnt'):
    catalog = (Path('languages')/lang/'game_menus.csv').read_text(encoding='utf8')
    for k in keys: assert catalog.count(k+'|') == 1, k
print('Natural invitation, grant expiry, succession and both menu translations passed')

fac.clear()
slots.clear()
fac[23,11] = 255
for p in range(21,287):
    sides[p],party[p,7] = 24,-1
for t in range(261,381):
    realm[t] = slots[t,1210] = 23 if t < 265 else 24
    slots[t,2] = 2
for p,t in [(21,255),(22,261),(62,261),(63,262),(124,263),(125,263)]:
    sides[p],party[p,7] = 23,t
# 4.5J: cc_window runs even on days without defeats. No history sample can
# overwrite council, actual restoration (450..455) or expedition state (480..499).
protected={(f,k):fac[f,k] for f in range(23,29) for k in range(410,500)}
day = 0
run('cc_window')
for day in range(1,181):
    if day == 1:
        for _ in range(8): run('cc_loss',23)
    if day == 2:
        sides[23] = 23
    run('cc_window')
assert (fac[23,381],fac[23,382]) == (8,1)
day += 1
run('cc_window')
assert (fac[23,381],fac[23,382]) == (0,1)
assert all(fac[key]==v for key,v in protected.items())
fac[17,313] = 6
run('cc_war_date',17,0)
day += 1
run('cc_war_date',17,2)
assert [fac[17,i] for i in range(815,818)] == [181,182,2]
g[var('tab')] = 5
show(5)
assert [fac[23,k] for k in range(350,358)] == [4,1,1,1,1,1,2,5]
for f in range(23,29):
    run('click',fac[f,359])
    show(6)
    assert g[var('country')] == f
    if f == 23:
        click('next')
        show(6)
        assert g[var('offset')] == 5
    click('prev')
    show(5)
print('Census, dated league factors, uncapped losses, net change, history and all six links passed')

fac[17,11] = 381
for day,net,city,paused in [(119,-4,-2,True),(120,-4,0,False),(135,0,-2,False),
                           (179,-3,-1,True),(180,0,0,False)]:
    fac[23,382],fac[23,383],fac[17,21],fac[17,325] = net,city,2,0
    run('cc_league',17)
    assert (fac[17,322] == 8) == paused
day = 700
slots[261,1590],slots[261,1591],slots[261,1544],slots[261,7] = 0,0,0,0
for since,village,fort,city,renown,points in [(641,0,0,0,0,3),(640,0,0,0,0,8),(580,0,0,0,0,14),
        (0,2,0,0,0,2),(0,1,0,0,750,8),(0,0,4,0,0,0),(0,0,4,1,0,-4)]:
    slots[261,1304],slots[261,1590],slots[261,1544],slots[261,1591],slots[261,7]=since,village,fort,city,renown
    run('cc_support',261,23,255,381,0)
    assert g[(1<<56)+26]-g[(1<<56)+25] == points
for code,wait in [(1,180),(2,300)]:
    run('cc_war_date',17,code)
    assert fac[17,325] == day+wait
print('Scheme C protection, land categories, cooldown and replacement grants passed')

for day,penalty in [(180,14),(300,8),(500,4),(700,0)]:
    run('cc_support',261,23,255,381,0)
    assert g[(1<<56)+21] == 39-slots[255,1200]//10-penalty
fac[17,325] = 0
slots[261,52] = 7
for lost,net,city,expected in [(3,0,0,6),(3,-3,0,18),(3,-3,-2,24),(8,-6,-2,35)]:
    fac[23,381],fac[23,382],fac[23,383] = lost,net,city
    for t in (262,263,264): slots[t,2] = 0
    run('cc_league',17)
    assert g[(1<<56)+28]-g[(1<<56)+27] == expected
for lang in ('cns','cnt'):
    entries=dict(l.split('|',1) for l in (Path('languages')/lang/'game_strings.csv').read_text(encoding='utf8').splitlines() if '|' in l)
    assert all(entries['str_cc_'+key].endswith(chr(12288)) for key in ('land','inspect','situation'))
print('Taper, recapture, city loss, pressure cap and Chinese button padding passed')

fac.clear()
slots.clear()
fac[23,11] = 255
g[global_id('players_kingdom')],g[global_id('player_has_homage')] = 23,1
g[global_id('supported_pretender')] = 0
day=50
size[0]=120
slots[0,1361],slots[255,1200],slots[255,1205] = 600,95,95
# Use the actual dialogue consequences in both field and non-field contexts.
dialogue = next(row for row in Path('conversation.txt').read_bytes().decode('latin1').splitlines()
                if row.startswith('dlga_lord_talk:close_window ') and ' 1605 ' in row)
scripts['field_petition'] = parse(dialogue.split('{s65}')[1].split('NO_VOICEOVER')[0].strip().split(maxsplit=1)[1])
for context in (2, 0):
    g[global_id('talk_context')] = context
    slots[0,1605] = g[global_id('g_leave_encounter')] = 0
    run('field_petition')
    assert slots[0,1605] == 1 and g[global_id('g_leave_encounter')] == (context == 2)
slots[0,1605] = 0
rng=Random(20)
run('cc_petition',2)
assert slots[0,1604] == 2 and not slots[0,1561] and not fac[23,390]
assert not slots[0,1600]
rng=Random(1)
run('cc_petition',2)
assert slots[0,1561] == 2 and slots[0,1563] == 230 and fac[23,390] == 90
assert result('count_grants',23)==1 and result('award_regular',23,0,1)==0
day=230
run('cc_review_oath')
assert result('count_grants',23)==0
run('cc_player_offer',1)
assert slots[0,1601] and slots[0,1603]==240
run('cc_petition',5)
assert not slots[0,1601] and not slots[0,1561]
run('cc_player_offer',1)
day=241
run('cc_petition',4)
assert slots[0,1604]==7 and not slots[0,1561]
run('cc_player_offer',1)
fac[23,11]=381
run('cc_petition',4)
assert not slots[0,1561]
run('cc_player_offer',1)
run('cc_petition',4)
assert slots[0,1561] and not slots[0,1601]
print('Field exit, same-day retry, realm cooldown, offers, expiry, patron change and acceptance passed')

# One player, two nobles. Ordinary grants share the same slots and clock.
for t in range(261,381):
    realm[t]=slots[t,1210]=23 if t<281 else 24
    slots[t,2]=2
fac[23,11]=381
day+=40
before=result('support',261,23,381,255,0)
assert result('award_regular',23,261,1)==1
assert result('support',261,23,381,255,0)==before-12
assert not result('award_regular',23,262,2)
day+=40
assert result('award_regular',23,262,2)==1
day+=40
assert result('count_grants',23)==3
assert not result('award_regular',23,263,3)
slots[381,11]=6250
assert result('subsidy',261,8000)==400
slots[262,1606]=168*12000
assert result('subsidy',262,0)==850
assert slots[381,11]==5000 and fac[23,393]==1250 and slots[262,1606]==0
assert result('subsidy',261,8000)==0
g[var('tab')]=6
g[var('country')]=23
show(6)
click('choose')
show(7)
click('prev')
show(6)
run('cc_record_transfer',261,24,2)
realm[261]=24
assert slots[261,1561]==0 and result('count_grants',23)==2
base=result('score_grant',263,50,381,0,0,80)
assert result('award_regular',23,263,3)
assert result('score_grant',263,50,381,0,0,80)==base+25
run('cc_redeem',263,50)
assert slots[263,1561]==0
day+=181
run('cc_review_oath')
fac[23,392]=day+1
run('cc_noble_day')
assert result('count_grants',23)==0 and slots[262,1561]==0
rng=Random(445)
for day in range(day+1,day+151):
    run('cc_noble_council',23)
    assert result('count_grants',23)<=3
assert result('count_grants',23)>0
fac[23,11]=255
assert result('count_grants',23)==0
print('Shared cap, ranking, retention, treasury floor, expiry, rollover and ledger passed')

day+=400
fac[23,390]=fac[23,391]=0
slots[0,1561]=slots[0,1600]=slots[0,1601]=0
run('cc_royal_day')
assert fac[23,392]==day+5
run('cc_noble_day')
assert result('count_grants',23)==0
run('cc_player_offer',1)
assert slots[0,1601] and not result('award_regular',23,262,1)
run('cc_petition',5)
assert not result('award_regular',23,281,1)
assert result('award_regular',23,262,2)
slots[255,11]=20000
slots[262,1606]=168*10000
assert result('subsidy',262,0)==1000 and slots[255,11]==19000
assert result('subsidy',262,0)==0
day+=40
assert result('award_regular',23,263,1)
day+=40
assert result('award_regular',23,0,1)
assert result('count_grants',23)==3 and g[(1<<56)+1]==day+100
print('Petition opening, reserved invitation, eligibility, payment cap and vacancy date passed')

# 4.5A: exercise actual compiled fall hook, all six mock banks and report paging.
slots.clear()
fac.clear()
for p in range(21,287):
    party[p,7],sides[p]=-1,24
for t in range(261,381):
    f=23+(t-261)//20
    realm[t]=slots[t,1206]=f
    slots[t,2],slots[t,1207],slots[t,11]=2,90,6000
    fac[f,11],fac[f-6,11]=f+232,f+358
    fac[f-6,21]=2
    slots[f+358,2]=9
day=350
g[global_id('cheat_mode')]=0
run('cc_mock_fall',23)
assert not fac[3,410]
g[global_id('cheat_mode')]=1
for f in range(23,29):
    run('cc_mock_fall',f)
    assert fac[3,410]==f and fac[3,414]==20 and fac[3,416]==90000
    assert fac[f,21]==0 and not fac[f,410]
assert all(realm[t]==slots[t,1206] and slots[t,11]==6000 for t in realm if 261<=t<381)
realm[281]=23
run('cc_fall',23,23)
fac[23,21]=1
for t in range(261,282):
    realm[t]=24
realm[261]=2
slots[262,8]=500
slots[263,55]=25
slots[264,52]=7
slots[265,10],size[515],sides[515]=515,100,24
party[50,7]=264
party[51,7]=265
party[50,61]=party[51,61]=23
day+=20
run('cc_return_day')
assert [fac[23,k] for k in range(410,415)]==[23,350,255,20,19]
assert fac[23,2200+264]==1 and fac[23,418]==2 and fac[23,419]==1
assert fac[23,417]==99 and fac[23,416]==19*4500
assert fac[23,1200+262]==fac[23,1200+263]==-1
assert fac[23,1000+281]==2
g[var('tab')]=0
show(0)
click('return')
show(8)
run('click',fac[23,420])
for offset in (0,8,16,0):
    show(9)
    assert g[var('offset')]==offset
    click('next')
show(9)
click('prev')
show(8)
fac[23,21]=0
run('cc_return_day')
assert not fac[23,410]
print('Fall snapshot, diaspora, wealth, oaths, six lab choices and restoration pages passed')

# 4.5B: real votes, lifetime bans for this ruler, stable quorum and dissent.
g[global_id('supported_pretender')]=0
for t in range(261,281):
    realm[t]=23
    slots[t,8]=slots[t,55]=slots[t,52]=slots[t,1253]=0
    slots[t,1207]=90
realm[281]=24
for t in (255,381):
    slots[t,1550]=80
    for k in range(1200,1206): slots[t,k]=50
for t in range(261,271): slots[t,1253]=256
run('cc_mock_fall',23)
assert [fac[3,j] for j in range(421,429)]==[5,255,10,10,10,10,8,3]
assert fac[3,2800+261]==-1 and fac[3,2600+261]==0
assert fac[3,2400+261]==2 and fac[3,2600+271]==2
for t in range(271,274): slots[t,8]=500
run('cc_mock_tick')
assert fac[3,421]==3 and fac[3,432]==1 and fac[3,427]==8 and not fac[3,429]
slots[274,1253]=256
run('cc_mock_tick')
assert fac[3,422]==381 and fac[3,429]==100 and fac[3,427]==7
g[var('country')],g[var('tab')],g[var('offset')],g[var('votes')]=3,9,0,0
show(9)
click('toggle')
assert g[var('votes')]==1
for elapsed in (20,40,60):
    show(9)
    click('step')
    assert fac[3,430]==elapsed
assert fac[3,421]==6 and fac[3,423]==6 and fac[3,424]==11
show(9)
click('land')
show(5)
click('return')
show(8)
click('situation')
show(4)
click('return')
show(8)
click('close')
slots[381,8]=500
run('cc_mock_tick')
assert fac[3,421]==2 and not fac[3,429]
slots[381,8]=0
g[global_id('supported_pretender')]=381
run('cc_mock_tick')
assert fac[3,421]==1 and not fac[3,422]
g[global_id('supported_pretender')]=0
# Remove a founder, add a new high-scoring supporter. No inherited timer.
for t in range(261,281):
    slots[t,1253]=0
    slots[t,8]=0 if t<273 else 500
    slots[t,1207]=90 if t<263 else 0
run('cc_mock_fall',23)
assert fac[3,427]==5 and fac[3,428]==2 and fac[3,426]==2
slots[261,8]=500
slots[265,1207]=90
run('cc_mock_tick')
assert fac[3,421]==4 and fac[3,426]==1 and not fac[3,429]
run('cc_mock_tick')
assert fac[3,421]==5 and fac[3,430]==0 and fac[3,429]==100
assert day==370 and fac[23,21]==0 and realm[261]==23
print('Election tie, exile bans, locked quorum, defections, founding core, preview and report navigation passed')

# Independent clocks and overlapping membership. An expatriate can appear in both rolls.
for t in range(261,301):
    slots[t,8]=0
    slots[t,1207]=90
realm[261]=24
for t in (256,382):
    slots[t,1550]=80
    for k in range(1200,1206): slots[t,k]=50
for f in (23,24):
    run('cc_fall',f,f)
    fac[f,21]=1
    run('cc_return_day')
    day+=10
assert fac[23,1000+261]==1 and fac[24,1000+261]==2
day+=40
run('cc_return_day')
assert (fac[23,413],fac[24,413])==(60,50)
assert fac[23,421]==5 and fac[24,421]==0
before={key:v for key,v in fac.items() if key[0] in (23,24)}
run('cc_mock_fall',24)
for _ in range(3): run('cc_mock_tick')
assert fac[3,421]==6 and before=={key:v for key,v in fac.items() if key[0] in (23,24)}
day+=10
run('cc_return_day')
assert fac[24,429]==60
day+=50
run('cc_return_day')
assert fac[23,421]==6 and fac[24,421]==5
fac[23,21]=0
run('cc_return_day')
assert not fac[23,410] and fac[24,410]==24
day+=10
run('cc_fall',23,23)
fac[23,21]=1
run('cc_return_day')
assert fac[23,411]==day and fac[23,421]==0 and fac[24,421]==6
# Every localization keeps the compiled numeric and string placeholders.
import re
for filename, ids in [('game_strings', ('str_cc_h_','str_cc_ledger','str_cc_muster','str_cc_budget','str_cc_expedition','str_cc_field','str_cc_plan','str_cc_phase','str_cc_return','str_cc_election','str_cc_vote','str_cc_ballot')),
                      ('game_menus',('mno_cc_h_', 'menu_cc_h_', 'mno_cc_muster','menu_cc_muster','mno_cc_screening','mno_cc_field','menu_cc_handover','menu_cc_field','menu_notification_kingdom_restoration','mno_cc_mock','menu_cc_mock'))]:
    keys=[]
    for lang in ('cns','cnt'):
        raw=(Path('languages')/lang/(filename+'.csv')).read_text(encoding='utf8')
        labels=[l.split('|',1) for l in raw.splitlines() if l.startswith(ids)]
        assert len(dict(labels))==len(labels)
        keys.append({k: sorted(re.findall(r'[{][^}]+[}]',v)) for k,v in labels})
    assert keys[0]==keys[1] and len(keys[0])>=10
print('Separate fallen realms, second defeat, neutral lab isolation and Chinese labels passed')

def prepare_return(heir=False):
    global day
    day=900
    slots.clear()
    fac.clear()
    party.clear()
    wars.clear()
    distances.clear()
    return_wars.clear()
    return_messages.clear()
    g[global_id('supported_pretender')]=g[global_id('cc_last_return_day')]=0
    for p in range(21,287):
        sides[p]=24
        size[p]=80
        party[p,7]=party[p,54]=-1
        party[p,61]=24
    for t in range(261,381):
        realm[t]=slots[t,1206]=slots[t,1210]=23+(t-261)//20
        slots[t,2]=2
        slots[t,1207]=100
        slots[t,11]=6000
    for f in range(23,29):
        fac[f,11]=232+f
        fac[f-6,11]=f+358
        fac[f-6,21]=2
        slots[f+358,2]=9
    for t in (255,381):
        slots[t,1550]=80
        for k in range(1200,1206): slots[t,k]=50
    run('cc_fall',23,23)
    fac[23,21]=1
    for t in range(261,281):
        realm[t]=slots[t,1210]=24
        if heir: slots[t,1253]=256
    party[50,7]=261
    party[50,61]=23
    party[124,120]=party[125,120]=50
    party[124,7]=262
    party[125,7]=281
    party[126,7]=263
    slots[264,52]=7
    day+=60
    run('cc_return_day')
    day+=60
    run('cc_return_day')

for heir in (False,True):
    prepare_return(heir)
    winner=381 if heir else 255
    assert fac[23,422]==winner and fac[23,433]==3, [fac[23,i] for i in range(410,440)]
    assert not result('land_commit',3)
    wars[24]=1
    run('cc_return_day')
    assert fac[23,433]==4
    party[50,54]=0
    run('cc_return_dispatch')
    assert fac[23,21]==1 and not return_messages and not return_wars
    party[50,54]=-1
    run('cc_return_day')
    run('cc_return_dispatch')
    run('cc_return_dispatch')
    assert fac[23,21]==0 and fac[23,11]==winner and fac[17,11]+winner==636
    assert fac[23,205]==1 and fac[23,450]==day and fac[23,451]==winner
    assert return_wars==[(23,24,1)] and len(return_messages)==1
    assert sides[50]==23 and party[50,7]==261 and size[50]==80
    assert realm[264]==24 and realm[261]==23 and slots[261,11]==6000
    assert party[124,7]==262 and party[125,7]==263 and party[126,7]==-1
    assert [fac[23,i] for i in range(452,456)]==[50,19,24,1]
    show(8)
print('Restoration, siege recheck, oath, throne, titles, village compensation and announcement passed')

prepare_return()
wars[24]=wars[25]=1
party[50,61]=24
party[51,61]=23
party[52,7]=265
realm[265]=sides[52]=25
distances[50,51]=distances[52,51]=20
run('cc_return_day')
assert fac[23,433]==2 and fac[23,3461]==24 and fac[23,3465]==25
realm[265]=sides[52]=24
run('cc_return_day')
assert fac[23,433]==4 and fac[23,435]==4 and not fac[23,3661]
party[50,7]=party[52,7]=-1
party[21,7]=261
distances[21,51]=30
run('cc_return_day')
assert fac[23,433]==4 and fac[23,3661]==1
slots[261,55]=25
run('cc_return_dispatch')
assert not return_wars and fac[23,21]==1
print('Separate hosts, nearby holdings, city vs paired castles and pending transfer passed')

prepare_return()
party[50,61]=24
party[52,7]=265
wars[24]=1
run('cc_return_day')
assert fac[23,433]==4 and fac[23,436]==0
g[global_id('cc_last_return_day')]=day
run('cc_return_dispatch')
assert not return_wars
day+=1
run('cc_return_day')
run('cc_return_dispatch')
assert return_wars==[(23,24,1)]
assert slots[261,1611]>0 and slots[263,1611]==0
run('cc_fall',24,24)
fac[24,21]=1
fac[24,1261]=2
day+=60
run('cc_return_day')
assert fac[24,1461]==-1
print('Remote restoration, once per day, consumed grant weight and rival council exclusion passed')

def field(key):
    return g[global_id('cc_field_'+key)]

engine_orders={}
field_roster=[]
for outcome in range(2,7):
    clock_hours,opponent=100,-1
    prepare_return()
    fac[23,21]=0
    slots[381,8]=-1
    for key in ('state','siege','combat','assault','resets'):
        g[global_id('cc_field_'+key)]=0
    g[global_id('players_kingdom')]=0
    sides[50]=sides[51]=23
    size[51]=50
    g[global_id('cheat_mode')]=0
    run('cc_field_launch',51,0)
    assert field('state')==0
    g[global_id('cheat_mode')]=1
    g[global_id('supported_pretender')]=381
    assert result('field_pick')==-1
    g[global_id('supported_pretender')]=0
    assert result('field_pick')==51
    party[51,54]=0
    run('cc_field_launch',51,0)
    assert field('state')==0 and not return_wars
    party[51,54]=-1
    run('cc_field_launch',51,0)
    run('cc_field_launch',51,0)
    assert field('state')==1 and return_wars==[(17,23,1)]
    assert field('size')==241 and party[600,0]==13 and slots[381,10]==600
    assert realm[381]==sides[600]==17 and fac[17,21]==0
    party[600,4]=0
    run('cc_field_tick')
    assert field('resets')==1 and party[600,4]==1 and party[600,5]==51
    # 4.5D live failure: the capital escort order left both strategic slots intact.
    engine_orders[600]=10
    run('cc_field_tick')
    assert field('resets')==2 and engine_orders[600]==6
    assert field('guard')==50
    party[51,54]=600
    party[600,8]=1
    engine_orders[600]=4
    distances[600,51]=2
    opponent=51
    clock_hours+=10
    run('cc_field_tick')
    assert field('siege')==field('assault')==field('combat')==1
    assert field('resets')==2 and engine_orders[600]==4 and field('near')>=1
    if outcome==2: sides[51]=17
    if outcome==3: del sides[600]
    if outcome==4: sides[51]=24
    if outcome==5: clock_hours=268
    if outcome==6: fac[17,21]=1
    run('cc_field_tick')
    assert field('state')==outcome
    clock_hours+=1
    run('cc_field_tick')
    assert field('hours') in (10,168)
print('Field trial guards, launch, orders, siege evidence and all five terminal states passed')

# Run the compiled daily capital escort guard in isolation for both kinds of party.
found=0
for row in Path('simple_triggers.txt').read_text().splitlines()[2:]:
    if not row.strip() or float(row.split()[0])!=24: continue
    if str(global_id("cc_field_army")) not in row or " 1640 2 " not in row: continue
    ops,_=parse(row.split(None,1)[1])
    for i,(op,a) in enumerate(ops):
        if op!=1640 or a[1]!=10: continue
        if ops[i-1][1]!=[a[0],global_id('cc_field_army')]: continue
        found+=1
        for active,army,expected in ((1,600,0),(1,601,1),(0,600,1),(5,600,1)):
            g[global_id('cc_field_state')]=active
            g[global_id('cc_field_army')]=600
            flag=1<<56
            g[flag]=0
            scripts['escort_guard']=([(4,[]),(2133,[a[0],army])]+ops[i-2:i]+[(2133,[flag,1]),(3,[])],{0:[0,5]})
            run('escort_guard')
            assert g[flag]==expected
assert found==1
print('Capital escort excluded only during the active expedition; other lords unchanged')

# Exercise the actual native script, including hero selection and order emission.
scripts['begin_assault_on_center']=parse(lines[lines.index('begin_assault_on_center -1')+1])
for mode in (0,1,2):
    active=int(mode!=0)
    per_type=300 if mode==2 else 120
    field_roster.clear()
    prepare_return()
    fac[23,21]=0
    slots[381,8]=-1
    sides[50]=sides[51]=23
    size[51]=50
    for key in ('state','attempt','assault','combat','other','near'):
        g[global_id('cc_field_'+key)]=0
    g[global_id('players_kingdom')]=g[global_id('supported_pretender')]=0
    g[global_id('cheat_mode')]=1
    attack_orders=[]
    clock_hours,opponent=100,-1
    for invalid in (-1,6):
        run('cc_field_launch',51,invalid)
        assert not field('state') and not return_wars
    run('cc_field_launch',51,mode)
    run('cc_field_launch',51,(mode+1)%3)
    assert field_roster==[(62,per_type),(58,per_type)] and field("size")==1+2*per_type
    assert field('mode')==mode and field('state')==1
    party[51,54],party[51,64]=600,104
    distances[600,51]=2
    clock_hours=128
    run('cc_field_tick')  # exactly 24h
    clock_hours=129
    distances[600,51]=3
    run('cc_field_tick')
    distances[600,51]=2
    opponent=601
    run('cc_field_tick')
    assert field('other')==1 and field('combat')==0
    opponent=-1
    party[51,54]=601
    run('cc_field_tick')
    party[51,54],party[51,64]=600,129
    clock_hours=153
    run('cc_field_tick')  # new siege, previous hours do not count
    assert not attack_orders and not field('attempt')
    clock_hours=154
    run('cc_field_tick')
    assert field('attempt')==54*active and field('assault')==active
    assert attack_orders==[(600,51)]*active and not field('combat')
    if mode: assert engine_orders[600]==4 and party[600,8]==1
    party[600,8]=0
    g[global_id('cc_field_assault')]=0  # request alone blocks a second attempt
    clock_hours+=1
    run('cc_field_tick')
    assert attack_orders==[(600,51)]*active
    g[global_id('cc_field_attempt')]=0
    g[global_id('cc_field_assault')]=1  # native order already issued
    run('cc_field_tick')
    assert attack_orders==[(600,51)]*active and not field('attempt')
    g[global_id('cc_field_assault')]=0
    clock_hours=268
    run('cc_field_tick')
    assert field('state')==5 and not field('attempt')
print('Native control and one-shot assault, preparation, siege restart, relief battle and timeout passed')

menus=Path('menus.txt').read_bytes().decode('latin1').splitlines()
idx=next(i for i,row in enumerate(menus) if row.startswith('menu_cc_field '))
scripts['field_report']=parse(menus[idx].split(None,4)[4])
for mode,option in enumerate(('go','force','elite')):
    action=menus[idx+1].split('mno_cc_field_'+option+' ')[1].split('Launch_',1)[1].split(None,1)[1].split(' .')[0]
    assert parse(action)[0][0]==(1,[(13<<56)+names.index('cc_field_launch'),global_id('cc_field_preview'),mode])
for besieger,expected in ((600,1),(-1,0),(601,0)):
    party[51,54]=besieger
    run('field_report')
    assert g[(1<<56)+54]==expected and field('state')==5
    assert party[51,54]==besieger
print('All three menu actions and read-only live siege status after timeout passed')

# Simulate the engine handing over the castle. Reopening the report must be read-only.
g[global_id('cc_field_state')]=1
clock_hours=160
sides[51]=sides[124]=17
party[124,120]=party[125,120]=51
party[126,120]=52
sides[126]=17
size[51]=82
run('cc_field_tick')
assert field('state')==2 and field('hours')==60
def capture_snapshot():
    run('field_report')
    return tuple(g[(1<<56)+i] for i in range(55,60))
assert capture_snapshot()==(82,1,2,1,0)
clock_hours+=24
sides[125]=17
size[51]=77
run('cc_field_tick')
assert capture_snapshot()==(77,2,2,1,24)
clock_hours+=1
sides[51]=sides[124]=sides[125]=23
fac[17,21]=1
assert capture_snapshot()==(77,0,2,0,25)
assert field('state')==2 and field('hours')==60 and sides[51]==23
print('Elite roster, captured garrison, bound villages, next-day survival and recapture report passed')


# 4.5E: fresh disposable save, two pledged volunteers, real compiled succession.
captives=defaultdict(int)
for mode,king,rival in ((3,255,381),(4,381,255)):
    prepare_return()
    fac[23,21]=0
    day=1
    clock_hours,opponent=100,-1
    for t in range(261,281): realm[t],slots[t,1210],slots[t,8]=23,23,-1
    for t in range(381,501): realm[t]=17
    realm[255]=23
    slots[255,8]=slots[381,8]=-1
    slots[255,10]=599
    sides[599]=23
    attached[599]=[]
    sides[51]=sides[50]=sides[124]=23
    size[51]=50
    party[124,120]=51
    for k in ('state','mode','attempt','assault','combat','other','near'):
        g[global_id('cc_field_'+k)]=0
    g[global_id('players_kingdom')]=0
    g[global_id('cheat_mode')]=1
    captives[599]=1
    run('cc_field_launch',51,mode)
    assert field('state')==0 and sides[599]==23 and not return_wars
    captives[599]=0
    day=8
    run('cc_field_launch',51,mode)
    assert field('state')==0
    day=1
    run('cc_field_launch',51,mode)
    assert field('state')==1 and field('size')==601 and field('leader')==king
    assert sides[51]==24 and fac[23,21]==1 and 599 not in sides
    assert return_wars==[(17,24,1)] and fac[17,11]==king and realm[king]==17
    assert realm[262]==realm[263]==24 and fac[23,3862]==2 and fac[23,3863]==1
    day=3
    clock_hours+=55
    size[51],size[600],captives[600]=80,489,1
    sides[51]=sides[124]=17
    party[51,7]=party[124,7]=-1
    party[51,54]=600
    assert field('members')==20 and field('pledged')==2
    assert sum(fac[23,k] for k in range(458,464))==20 and fac[23,463]>=2
    g[global_id('cc_field_held')]=0
    party[600,8]=1
    engine_orders[600]=4
    for state,owner,army,seat in ((1,24,600,51),(1,17,601,51),(1,17,600,50),(2,17,600,51)):
        g[global_id('cc_field_state')]=state
        sides[51]=owner
        run('cc_field_hold_capture',army,seat)
        assert not field('held') and party[600,4]==1 and party[600,8]==1
    g[global_id('cc_field_state')]=1
    party[51,54]=-1  # native lift_siege already ran
    run('cc_field_hold_capture',600,51)
    assert field('held')==1 and (party[600,4],party[600,5],party[600,8])==(7,51,0)
    assert party[51,54]==-1 and engine_orders[600]!=4 and not return_messages
    # Daily scan may rewrite the council. No other council may commit on this day.
    run('cc_return_day')
    g[global_id('cc_last_return_day')]=day
    run('cc_field_tick')
    assert field('state')==1 and fac[23,21]==1 and not return_messages and field('wait')==5
    day+=1
    slots[king,8]=777
    run('cc_field_tick')
    assert field('state')==1 and fac[23,21]==1
    assert field('wait')==2
    run('field_report')
    assert g[(1<<56)+55]==2
    slots[king,8]=-1
    sides[51]=24
    assert result('field_restore',23,24,51,600,king)==0
    sides[51]=17
    opponent=777
    run('cc_field_tick')
    assert field('state')==1 and fac[23,21]==1
    assert field('wait')==4
    opponent=-1
    if mode==4:
        party[50,7]=262  # acquired a castle since the pledge
        slots[263,8]=777  # captured volunteer
    party[124,739],party[124,740]=day+90,24
    run('cc_field_tick')
    assert not party[124,739] and not party[124,740]
    assert field('state')==2 and not field('wait') and fac[23,21]==0 and fac[17,21]==2
    assert fac[23,11]==king and fac[17,11]==rival and slots[rival,2]==9
    assert slots[king,10]==600 and slots[king,28]==1 and realm[king]==sides[600]==23
    assert sides[51]==sides[124]==23 and party[51,7]==king and fac[23,310]==51
    assert fac[23,451]==king and fac[23,452]==51 and fac[23,454]==24
    assert return_wars==[(17,24,1),(23,24,1)] and len(return_messages)==1
    assert fac[23,453]==(2 if mode==3 else 0) and fac[23,205]==1
    if mode==3: assert realm[262]==realm[263]==23 and party[124,7] in (262,263)
    else: assert realm[262]==realm[263]==24 and sides[50]==24
    clock_hours+=24
    run('cc_field_tick')
    assert result('field_restore',23,24,51,600,king)==0
    assert len(return_messages)==1 and fac[23,205]==1
    assert capture_snapshot()==(80,1,1,1,24)
    assert tuple(g[(1<<56)+i] for i in (42,43,44))==(489,1,1)
    assert tuple(g[(1<<56)+i] for i in (45,46,47,48))==(20,2,fac[23,453],1)
print('Both field successions, party continuity, delayed handover, volunteers and idempotence passed')

handover_idx=next(i for i,row in enumerate(menus) if row.startswith('menu_cc_handover '))
for mode,option in ((3,'king'),(4,'heir')):
    action=menus[handover_idx+1].split('mno_cc_field_'+option+' ')[1].split('  .')[0]
    assert ' 1 3 %d %d %d 2040 0 ' % ((13<<56)+names.index('cc_field_launch'),global_id('cc_field_preview'),mode) in action+' '
print('Confirmed both 4.5E succession menu actions')

battle=lines[lines.index('game_event_simulate_battle -1')+1].split()
def battle_call(name):
    key=str((13<<56)+names.index(name))
    return battle.index(key)
assert battle_call('give_center_to_faction') < battle_call('order_best_besieger_party_to_guard_center') < battle_call('cc_field_hold_capture') < battle_call('move_prisoners_to_defeated_center')
print('Immediate guard order, capture hook placement and volunteer counts passed')


# 4.5F. Cross-check all prices against exported troop flags and levels.
troop_rows=Path('troops.txt').read_bytes().splitlines()
levels,horse=[],[]
for i,row in enumerate(troop_rows):
    if row.startswith(b'trp_'):
        levels.append(int(troop_rows[i+2].split()[4]))
        horse.append(bool(int(row.split()[4]) & 0x01000000))
assert len(levels)==int(troop_rows[1])
stacks=defaultdict(list)
scripts['party_calculate_regular_strength']=parse(lines[lines.index('party_calculate_regular_strength -1')+1])
def regval(i):
    return g[(1<<56)+i]
def budget_row(a,b):
    return tuple(regval(i) for i in range(a,b+1))
templates={row.split()[0]:row.split()[6:] for row in Path('party_templates.txt').read_bytes().splitlines()
           if row.startswith(b'pt_kingdom_')}
def check_pack(nation,mixed):
    men=[28,28,31,31] if mixed else []
    for tag,count in zip('abc',(8,5,3) if mixed else (11,6,3)):
        raw=templates[('pt_kingdom_%d_reinforcements_%s'%(nation,tag)).encode()]
        weights=[]
        for pos in range(0,len(raw),4):
            if raw[pos]==b'-1': break
            t,lo,hi=map(int,raw[pos:pos+3])
            weights.append((t,lo+hi))
        denom=sum(w for _,w in weights)
        quotas=[count*w/denom for _,w in weights]
        take=[int(q) for q in quotas]
        for j in sorted(range(len(take)),key=lambda j:take[j]-quotas[j])[:count-sum(take)]: take[j]+=1
        for (t,_),n in zip(weights,take): men.extend([t]*n)
    assert len(men)==20
    cost=power=0
    for t in men:
        lv=levels[t]
        hire=((lv+5)**2+40)//5
        wage=(lv+3)**2//25
        if horse[t]: hire,wage=hire*3//2,wage*5//3
        if 27<=t<35: wage=wage*5//4
        cost+=hire+2*max(1,wage)
        power+=(lv+12)**2//100
    run('cc_budget_pack',22+nation,mixed)
    assert budget_row(0,1)==(cost,power),(nation,mixed,budget_row(0,1),cost,power)
    return cost,power
packs={(n,m):check_pack(n,m) for n in range(1,7) for m in (0,1)}
print('National and mixed 20-man pack costs and siege strengths:',packs)
prepare_return()
fac[23,421]=6
for t in range(261,381): fac[23,2600+t]=0
fac[23,2600+261],fac[23,2600+262],fac[23,2600+263]=2,1,1
slots[261,11],slots[262,11],slots[263,11]=9500,5500,1400
fac[23,2200+261]=1  # oath permits funding
slots[257,11]=40000
relations[25,24]=-40
wars[24]=2
for p in range(50,124): party[p,54]=999
party[50,54]=party[51,54]=-1
party[50,61],party[51,61]=23,24
party[50,65]=25
sides[600]=24
attached[50]=[600]
stacks[50]=[(62,35,5)]
stacks[600]=[(255,1,0),(58,13,3)]
def snapshot():
    return tuple({k:v for k,v in d.items() if v} for d in (slots,fac,party,sides,realm,size)),list(return_wars),list(return_messages),rng.getstate()
before=snapshot()
run('cc_budget',23,2000,1)
assert budget_row(40,47)==(2,5000,2000,6000,13000,50,24,2),budget_row(40,47)
defense=(30*((levels[62]+12)**2//100)+10*((levels[58]+12)**2//100))*125//100
assert budget_row(48,49)==(defense,25)
for mix in (0,1):
    c,power=packs[1,mix]
    groups=13000//c
    shortage=max(0,((3*defense+2*power-1)//(2*power))*c-13000)
    assert budget_row(50+mix*4,53+mix*4)==(c,groups*20,groups*power*100//defense,shortage)
assert before==snapshot()
run('cc_budget',23,0,0)
assert regval(44)==5000 and regval(43)==0
fac[23,433]=4
run('cc_budget',23,0,0)
assert regval(58)==1
fac[23,433]=0
party[50,54]=999
distances[51,50]=30
run('cc_budget',23,0,0)
assert regval(47)==1 and regval(48)==1 and regval(58)==4
distances[51,50]=31
run('cc_budget',23,0,0)
assert regval(47)==0
party[51,54]=999
run('cc_budget',23,0,1)
assert regval(45)==-1 and regval(58)==2 and regval(43)==regval(57)==0
fac[23,421]=5
run('cc_budget',23,0,1)
assert regval(58)==0
fac[3,410],fac[3,412],fac[3,421]=23,255,6
party[50,54]=-1
sides[50]=23
g[var('country')],g[var('tab')],g[var('votes')]=3,9,0
g[global_id('cheat_mode')]=1
show(9)
click('choose')
for key,amount,aid in [('choose',0,0),('next',2000,0),('choose',2000,1),('choose',5000,1),('toggle',0,1)]:
    show(9)
    assert regval(42)==amount and regval(43)==aid*6000 and regval(46)==24 and sides[50]==23
    click(key)
assert g[var('votes')]==0
print('Funding, attachments, castle priorities, isolation, mock occupation and preview controls passed')

# Exact boundary, no funds and no sponsor. No change to campaign data.
g[(1<<56)+48]=100
g[(1<<56)+44]=3827
run('cc_budget_compare',25,0)
assert budget_row(2,4)==(0,0,1)
g[(1<<56)+44]=3828
run('cc_budget_compare',25,0)
assert budget_row(2,4)==(20,150,0)
g[(1<<56)+48]=101
run('cc_budget_compare',25,0)
assert budget_row(2,4)==(20,148,3828)
relations.clear()
for t in range(261,381): slots[t,11]=1500
before=snapshot()
run('cc_budget',3,0,1)
assert budget_row(40,44)==(0,0,0,0,0) and regval(58)==3 and regval(49)==-1
assert snapshot()==before
# Compare both localized placeholder sets to the exported English strings.
for lang in ('cns','cnt'):
    translated={l.split('|')[0]:l.split('|')[1] for l in Path('languages',lang,'game_strings.csv').read_text(encoding='utf8').splitlines() if l.startswith('str_cc_budget_')}
    exported={l.split()[0]:l.split(None,1)[1] for l in Path('strings.txt').read_bytes().decode('latin1').splitlines() if l.startswith('str_cc_budget_')}
    tokens=lambda d:{k:sorted(re.findall(r'[{][^}]+[}]',v)) for k,v in d.items()}
    assert tokens(translated)==tokens(exported) and len(exported)==26
print('150 percent threshold, zero budget and localized budget strings passed')

# Khergit day-zero reproduction. Synthetic wallets, not a read of the player's save.
prepare_return()
fac[23,21]=0
for t in range(301,321):
    slots[t,1207]=95
    slots[t,11]=6000 if t<306 else 1200
for t in (257,383):
    slots[t,1550]=80
    for k in range(1200,1206): slots[t,k]=50
g[global_id('cheat_mode')]=1
run('cc_mock_fall',25)
date=day
cash=[slots[t,11] for t in range(301,321)]
for age in range(60,161,20):
    if age>60: run('cc_mock_tick')
    run('cc_budget',3,0,0)
    assert fac[3,413]==age and day==date
    assert [slots[t,11] for t in range(301,321)]==cash
    assert budget_row(40,41)==(5,11250),budget_row(40,41)
assert fac[3,421]==6
slots[301,11]+=1000
run('cc_budget',3,5000,0)
assert budget_row(40,44)==(5,11750,5000,0,16750)
for money,expected in [(11250,(40,20,46170,40,21,46080)),(16250,(80,40,41170,80,42,41080))]:
    g[(1<<56)+44]=money
    g[(1<<56)+48]=1495
    values=()
    for mix in (0,1):
        run('cc_budget_compare',25,mix)
        values+=budget_row(2,4)
    assert values==expected
print('Khergit day-zero mock 60-160, live wallet change and both screenshot budgets passed')

# Weekly ledger snapshots include other gains/losses between settlements.
slots[301,1620],slots[301,1621],slots[301,11]=6000,1700,4900
day=7
run('cc_week_close',301,900,300)
assert [slots[301,k] for k in range(1620,1627)]==[4900,0,900,300,1700,-1100,7]
day=14
slots[301,11]=5100
run('cc_week_close',301,400,200)
assert [slots[301,k] for k in range(1620,1627)]==[5100,0,400,200,0,200,14]
g[var('country')],g[var('tab')],g[var('offset')],g[var('votes')]=3,9,0,1
show(9)
click('toggle')
assert g[var('votes')]==8
show(9)
click('next')
assert g[var('offset')]==8 and g[var('votes')]==8
show(9)
click('toggle')
assert g[var('votes')]==0
print('Weekly ledger and volunteer breakdown passed')

# Check compiled plans and actual spawned stacks against the round 7 prices.
import csv
fail_fill=False
pack_rows=list(csv.DictReader(Path('docs/round7_packs.csv').open(encoding='utf8')))
for n in range(6):
    options=[]
    for mix,row in enumerate(pack_rows[n*6:n*6+5]):
        run('cc_muster_pack',23+n,mix)
        price,power,wage=budget_row(0,2)
        assert (price,power,wage)==tuple(int(row[k]) for k in ('cost','power','weekly'))
        options.append((price,power,wage))
        field_roster.clear()
        size[700]=0
        run('cc_muster_fill',23+n,mix,700,3)
        assert size[700]==60 and sum(q for t,q in field_roster if t in (28,31))==mix*6
        actual=[0,0]
        for t,q in field_roster:
            run('cc_budget_unit',t,q)
            for j in range(2): actual[j]+=regval(j)
        assert actual==[3*price,3*power]
    def best(gate):
        values=[]
        for m,(cost,strength,wage) in enumerate(options):
            units=(1495*gate+100*strength-1)//(100*strength)
            values.append((units*cost,10*m,20*units,2*units*wage,units*strength*100//1495))
        return min(values)
    for money in [0,11250,16250]+[best(r)[0]-i for r in (130,140,150) for i in (1,0)]:
        gate=max([130]+[r for r in (140,150) if best(r)[0]<=money])
        cost,mix,men,pay,power=best(gate)
        run('cc_muster_plan',23+n,1495,money)
        assert budget_row(30,36)==(gate,mix,men,cost,max(0,cost-money),pay,power)
run('cc_muster_plan',25,0,999999)
assert not any(budget_row(30,36))
for a,b,d in [(1,2,3),(80000,70000,88000),(5678901,1500000,8000000),(0,0,3),(8,8,8)]:
    run('cc_prorate',a,b,d)
    assert regval(0)==a*b//d
print('All 30 rosters, dynamic thresholds and large prorated bills passed')

def muster_fixture():
    prepare_return()
    global day,clock_hours,opponent
    fac[23,21]=0
    day,clock_hours,opponent=1,24,-1
    for t in range(261,281):
        realm[t]=slots[t,1210]=23
        slots[t,8]=-1
        slots[t,11]=1200
    for t in range(381,501): realm[t]=17
    realm[255]=23
    slots[255,8]=slots[381,8]=-1
    slots[255,10]=599
    sides[599]=23
    attached[599]=attached[51]=[]
    sides[51]=sides[50]=sides[124]=23
    size[51]=50
    stacks[51]=[(62,150,0)]
    party[124,120]=51
    for k in ('state','mode','attempt','assault','combat','other','near'):
        g[global_id('cc_field_'+k)]=0
    g[global_id('players_kingdom')]=0
    g[global_id('cheat_mode')]=1
    captives[599]=0
    slots[257,11]=40000
    relations[25,24]=-40
    fac[3,464],fac[3,465]=2000,1
    slots[0,9999]=3000
    run('cc_muster_council')
    run('cc_muster_quote',51)
    assert fac[3,421]==6 and regval(34)>0 and regval(37)==0,(fac[3,421],budget_row(30,49))
muster_fixture()
run('cc_field_launch',51,5)
assert not field('state') and sides[599]==23 and slots[0,9999]==3000
fac[3,466]=15000
slots[0,9999]=1999
run('cc_field_launch',51,5)
assert not field('state') and slots[257,11]==40000
slots[0,9999]=3000
fail_fill=True
run('cc_field_launch',51,5)
assert not field('state') and 600 not in sides and sides[599]==23 and slots[261,11]==1200
fail_fill=False
run('cc_muster_quote',51)
assert regval(37)==1 and regval(43)==6000,budget_row(30,49)
men,invoice,_,prepay=budget_row(32,35)
leader=regval(46)
offers={t:fac[3,2600+t]*3375 for t in range(261,281) if fac[3,2600+t]}
run('cc_field_launch',51,5)
assert field('state')==1 and field('leader')==leader and size[600]==men+1
assert slots[0,9999]==1000 and slots[257,11]==34000
assert sum(15000-slots[t,11] for t in offers)==invoice-8000
assert all(0<=15000-slots[t,11]<=q for t,q in offers.items())
assert [fac[3,k] for k in range(467,472)]==[invoice-8000,2000,6000,invoice,prepay]
assert party[600,470]==leader and party[600,472]==prepay*168
before=snapshot()
run('cc_field_launch',51,5)
assert before==snapshot()
run('cc_prepaid',600,leader+1,100)
assert regval(0)==100 and party[600,472]==prepay*168
run('cc_prepaid',600,leader,100)
assert regval(0)==0 and party[600,472]==prepay*168-100
clock_hours+=337
run('cc_prepaid',600,leader,100)
assert regval(0)==100 and party[600,472]==0
clock_hours-=1
party[600,472]=50
run('cc_prepaid',600,leader,100)
assert regval(0)==50 and party[600,472]==0
print('Muster funding, failed spawn, binding, receipt, duplicate click and wage credit passed')

# No test funding. Real uneven wallets, no foreign sponsor or player gold.
muster_fixture()
fac[3,464]=fac[3,465]=0
for t in range(261,281): slots[t,11]=7500+100*(t-261)
wallets={t:slots[t,11] for t in range(261,281)}
run('cc_muster_quote',51)
assert regval(37)==1 and regval(43)==regval(44)==0
invoice=regval(33)
run('cc_field_launch',51,5)
assert field('state')==1 and field('pledged')>2
assert sum(wallets[t]-slots[t,11] for t in wallets)==invoice==fac[3,467]
assert slots[0,9999]==3000 and slots[257,11]==40000
party[51,54],party[51,64]=600,25
clock_hours=51
distances[600,51]=2
attack_orders.clear()
stacks[600]=[(62,1,0)]
run('cc_field_tick')
assert not attack_orders and not field('attempt')
stacks[600]=[(62,300,0)]
run('cc_field_tick')
run('cc_field_tick')
assert attack_orders==[(600,51)]
# Recreate a paid assault with a native callback, then a fresh siege clock.
hook=str((13<<56)+names.index('cc_allow_recall'))
trigger=next(row for row in Path('simple_triggers.txt').read_text().splitlines()[2:] if hook in row)
assert float(trigger.split()[0])==3
ops,_=parse(trigger.split(None,1)[1])
idx=next(i for i,(op,a) in enumerate(ops) if op==1 and a[0]==int(hook))
assert ops[idx+1]==(31,[1<<56,1]) and ops[idx+2][1][0]==(13<<56)+names.index('party_set_ai_state')
opponent=51
run('cc_field_tick')
run('field_report')
assert budget_row(30,33)==(1,1,1,27),budget_row(30,33)
for mode,army,target in [(4,600,51),(5,601,51),(5,600,50)]:
    g[global_id('cc_field_mode')]=mode
    run('cc_allow_recall',army,target)
    assert regval(0)==1
run('cc_allow_recall',600,51)
assert regval(0)==0 and fac[3,474]==1
stacks[600]=[(62,150,0)]
run('cc_allow_recall',600,51)
assert regval(0)==1 and fac[3,475]==1
party[600,8]=0
party[51,64]=52
opponent=-1
clock_hours=76
run('cc_field_tick')
run('field_report')
assert budget_row(30,35)==(0,0,1,27,1,1)
assert field('combat')==1 and len(attack_orders)==1
clock_hours=77
run('cc_field_tick')
assert len(attack_orders)==1
stacks[600]=[(62,300,0)]
opponent=601
run('cc_field_tick')
assert len(attack_orders)==1
opponent=-1
run('cc_field_tick')
run('cc_field_tick')
assert len(attack_orders)==2 and field('attempt')==53 and field('assault')==1
print('Paid siege recall isolation, live report, cooldown and assault resumption passed')
sides[51]=17
party[51,54]=-1
party[600,8]=0
day+=1
run('cc_field_tick')
assert field('state')==2 and field('checked')>2
assert sum(wallets[t]-slots[t,11] for t in wallets)==invoice
print('Live wallets, advantage-only assault, handover with multiple pledges passed')

# 4.5H: use the disposable setup, then switch cheats off for production ticks.
def natural_day(d):
    global day,clock_hours
    day=d
    clock_hours=d*24
    for script in ('cc_return_day','cc_return_dispatch','cc_campaign_day'):
        run(script)

def natural_fixture(weak=False):
    muster_fixture()
    party[51,61]=23
    sides.pop(600,None)
    attached.clear()
    stacks[50]=[(62,35,5)]
    run('cc_campaign_weak_fixture' if weak else 'cc_campaign_fixture')
    assert (fac[23,480],fac[23,489])==(1,4), [fac[23,k] for k in (21,410,421,422,425,426,433,480,489)]
    g[global_id('cheat_mode')]=0
    for amount in [2000,5000,0,2000]:
        run('cc_campaign_gift',23)
        assert fac[23,483]==amount and slots[0,9999]==3000
    natural_day(3)
    assert fac[23,481]==0 and slots[0,9999]==3000

# 5.6E: exercise the real launch and payment with an elected claimant.
natural_fixture()
ret_fail=set()
run('cc_ret_init')
fac[23,422]=fac[23,495]=381
day=4
clock_hours=96
stacks[600]=[]
ret_fail.add((1610,600))
run('cc_campaign_launch',23)
assert not slots[381,2420] and 600 not in sides and slots[0,9999]==3000
stacks[600]=[]
run('cc_campaign_launch',23)
assert slots[381,2420] and fac[23,480]==2 and fac[23,456]==381
assert 10<=sum(n for t,n,w in stacks[600] if t in (slots[381,2410],slots[381,2411]))<=20
assert sum(fac[23,k] for k in (467,468,469))==fac[23,470]
assert party[600,472]==fac[23,471]*168>0
print('Claimant expedition: partial roster cancellation, paid launch and single prepaid wage credit passed')

natural_fixture()
natural_day(4)
assert fac[23,480]==2, [fac[23,k] for k in (21,410,421,422,425,426,433,480,489,495)]+[realm[fac[23,422]],slots[fac[23,422],8]]

assert fac[23,468]==2000 and slots[0,9999]==1000 and fac[23,469]==6000
assert sum(fac[23,k] for k in (467,468,469))==fac[23,470]
assert fac[17,480]==23 and fac[23,481]==1 and party[600,473]==23
natural_day(5)
assert len(return_wars)==1 and slots[0,9999]==1000
relations[17,24]=-40
target=fac[23,485]
party[target,54]=600
stacks[600]=[(62,300,0)]
distances[600,target]=1
run('cc_allow_recall',600,target)
assert g[1<<56]==0,(target,sides[target],party[600,473],party[target,54],opponent,stacks[target],attached[target],regval(0))
clock_hours+=1
run('cc_campaign_tick',23)
assert fac[23,499]==1
sides[target]=17
opponent=target
run('cc_campaign_tick',23)
assert fac[23,480]==3
opponent=-1
king=fac[23,456]
slots[king,8]=601
del sides[600]
slots[king,10]=-1
run('cc_campaign_tick',23)
assert fac[23,480]==3 and not return_messages
slots[king,8]=-1
run('cc_campaign_tick',23)
run('cc_campaign_tick',23)
assert fac[23,480]==6 and sides[target]==23 and fac[17,480]==0 and len(return_messages)==1
print('Natural mobilization, actual expense, siege, captive and released handover passed')

natural_fixture()
fail_fill=True
natural_day(4)
fail_fill=False
assert not fac[23,481] and slots[0,9999]==3000 and 600 not in sides
slots[0,9999]=1000
natural_day(5)
assert fac[23,481]==1 and not fac[23,468] and slots[0,9999]==1000
for attempt,wait in enumerate((180,300,0),1):
    assert fac[23,480]==2 and fac[23,481]==attempt
    relations[17,24]=-40
    clock_hours=fac[23,487]+336
    day=clock_hours//24
    opponent=601
    run('cc_campaign_tick',23)
    assert fac[23,480]==2
    opponent=-1
    count=size[600]
    run('cc_campaign_tick',23)
    assert fac[23,480]==(4 if wait else 5) and fac[23,496]==3
    assert fac[17,480]==0 and party[600,473]==0 and size[600]==count-1
    if not wait: break
    due=day+wait
    assert fac[23,482]==due
    natural_day(due-1)
    assert not fac[23,429]
    for t in range(261,281): slots[t,11]=15000
    natural_day(due)
    assert fac[23,421]==5
    natural_day(due+59)
    assert fac[23,480]==0
    natural_day(due+60)
    assert fac[23,480]==1
    for key in list(party):
        if key[0]==600: del party[key]
    del sides[600]
    natural_day(due+63)
natural_day(day+1)
natural_day(day+60)
assert fac[23,480]==5 and fac[23,481]==3 and fac[23,421]==6
print('Failed fill, wallet recheck, combat timeout, two cooldowns and three attempts passed')

def acquire_land():
    party[50,7]=261
    party[50,54]=-1
    party[50,61]=23
    wars[24]=1
    natural_day(day+1)
    assert fac[23,21]==0 and fac[23,480]==6 and not fac[23,483], [fac[23,k] for k in (421,422,425,426,433,480,481,483,2861,3061,3461)]
acquire_land()
assert fac[23,481]==3
natural_fixture()
acquire_land()
assert not fac[23,481] and slots[0,9999]==3000 and return_wars==[(23,24,1)]
for cause in (1,2,4):
    natural_fixture()
    natural_day(4)
    king=fac[23,456]
    if cause==1:
        del sides[600]
        slots[king,8]=601
    if cause==2: sides[fac[23,485]]=25
    if cause==4: relations[17,24]=0
    run('cc_campaign_tick',23)
    assert fac[23,480]==4 and fac[23,496]==cause and fac[17,480]==0
    if cause==1: assert slots[king,8]==601
    assert fac[17,11]==381 and fac[23,11]==255
print('Title priority before launch and after three losses, capture, displacement and peace passed')

natural_fixture()
g[var('tab')]=8
show(8)
run('click',fac[23,420])
show(9)
click('step')
assert fac[23,483]==5000
show(9)
click('choose')
show(9)
assert g[var('step')]==-1
click('choose')
assert fac[23,483]==5000 and slots[0,9999]==3000
for t in range(261,281): slots[t,11]=100
slots[257,11]=7000
natural_day(4)
assert not fac[23,481] and fac[23,480]==1 and not return_wars
assert slots[257,11]==7000 and slots[0,9999]==3000
print('Production pledge button, trial separation and insufficient funds passed')

# 4.5I: the fixture changes only regular garrison stacks after a successful paid launch.
scripts['party_remove_members_with_ratio']=parse(lines[lines.index('party_remove_members_with_ratio -1')+1])
removed=[]
def check_weak(weak,failed=False):
    global fail_fill
    natural_fixture(weak)
    stacks[50]=[(62,20,5),(261,1,0),(51,15,0)]
    size[50]=36
    captives[50]=9
    fail_fill=failed
    natural_day(4)
    fail_fill=False
    assert captives[50]==9 and fac[3,501]==int(weak and failed)
    if failed:
        assert not removed and not fac[23,481] and size[50]==36
        return
    assert fac[23,485]==50 and sides[50]==24
    assert size[50]==(13 if weak else 36)
    return size[600],tuple(fac[23,k] for k in range(467,472))
normal=check_weak(False)
check_weak(True,True)
assert check_weak(True)==normal
assert removed==[(50,51,15),(50,62,20)]
sides[50]=17
run('cc_campaign_tick',23)
assert fac[23,480]==6 and sides[50]==23 and fac[17,480]==0 and len(return_messages)==1
print('Weak garrison isolation, unchanged invoice and roster size, hero preservation and restoration passed')

# Keep the genuine handover above while other kingdoms have no restoration.
snapshot={(f,k):fac[f,k] for f in range(23,29) for k in range(410,500)}
assert snapshot[23,450]>0 and all(snapshot[f,450]==0 for f in range(24,29))
for day in range(1001):
    run('cc_window')
    if day in (50,80,100,300,600,1000):
        assert all(fac[key]==v for key,v in snapshot.items())
        for f in range(23,29):
            assert fac[f,600+day%180]==sum(sides[p]==f for p in range(21,124))
            assert fac[f,780+day%180]==fac[f,380]
            assert fac[f,1000+day%180]==sum(sides[p]==f for p in range(21,50))
print('1000 days of territorial samples preserved real and empty restoration records')

# 4.5L: execute the compiled Start option, map ticks and town exit hook.
menus = Path('menus.txt').read_text(encoding='latin1')
def menu_ops(key):
    return parse(menus.split(key+'  ',1)[1].split('  ')[2])
scripts['visit_start'] = menu_ops('mno_cc_visit_start')
leave = menu_ops('mno_town_leave')[0]
assert scripts['visit_start'][0][3:] == leave
town_ops, town_jump = parse(menus.split('menu_town ',1)[1].splitlines()[0].split(' none ')[1])
end = next(i for i,b in town_jump.items() if b[-1] == len(town_ops)-1)
def town_block(i):
    stop = town_jump[i][-1]+1
    return town_ops[i:stop],{k-i:[v-i for v in b] for k,b in town_jump.items() if i<=k<stop}
scripts['visit_exit'] = town_block(end)
assert scripts['visit_exit'][0][-len(leave)-2:-2] == leave
redirect = next(i for i in town_jump if town_ops[i+1] == (542,[(6<<56)+3,505,-1]))
scripts['visit_redirect'] = town_block(redirect)
g.clear()
fac.clear()
party.clear()
sides[21],party[21,0],distances[0,21],relations[23,16],opponent = 23,3,0,0,-1
g[global_id('current_town')] = g[global_id('g_encountered_party')] = 21
g[global_id('cheat_mode')] = 1
visits,returns,saves,shift = [],[],[],True
run('visit_start')
for tick in range(1201):
    assert fac[3,503] == 21
    run('cc_visit_tick')
    if fac[3,505] == -1:
        run('visit_redirect')
        run('visit_exit')
assert visits == [21]*100 and len(returns)==101 and not saves
assert fac[3,504]==100 and fac[3,503]==fac[3,505]==0
for shift,party[21,54],relations[23,16],distances[0,21],opponent in (
        (False,0,0,0,-1),(True,90,0,0,-1),(True,0,-1,0,-1),
        (True,0,0,4,-1),(True,0,0,0,400)):
    run('visit_start')
    run('cc_visit_tick')
    assert fac[3,503]==0 and not fac[3,504]
opponent = -1
run('visit_start')
for _ in range(12): run('cc_visit_tick')
assert fac[3,505]==-1
g[global_id('quest_auto_menu')] = 10
before = len(returns)
run('visit_redirect')
run('visit_exit')
assert not fac[3,503] and len(returns)==before and not saves
print('Town test: 100 encounters, native leave, release, siege, hostility, range, battle and quest passed')

# 5.1: run exported first-city scripts. Simulate only native quest, party and award effects.
first_events,marshal_followers=[],{264}
def first_setup():
    global day,clock_hours,opponent
    day,clock_hours,opponent=10,240,-1
    slots.clear(); party.clear(); fac.clear(); g.clear(); first_events.clear()
    g[global_id('players_kingdom')],g[global_id('player_has_homage')]=23,1
    fac[23,11],fac[23,8]=255,262
    slots[0,7],slots[255,22],slots[0,1361]=550,30,80
    relations[23,24]=-40
    for town in range(21,124):
        sides[town],party[town,7]=24 if town<50 else 23,-1
    for lord in range(261,267):
        p=lord+500
        slots[lord,2],realm[lord],slots[lord,10],slots[lord,22]=2,23,p,100
        party[p,0],party[p,4],sides[p],size[p],distances[p,50]=13,7,23,100,0
    size[763]=29
    party[765,4]=11
    party[766,244]=238
    run('cc_fc_service')
    day,clock_hours=31,744
    distances[0,50]=3

def muster():
    run('cc_fc_accept',0)
    assert slots[0,1642]==23 and first_events==['start']
    run('cc_fc_select',50,1)
    run('cc_fc_select',21,2)
    assert slots[0,1643]==slots[0,1644]==0
    run('cc_fc_select',21,1)
    run('cc_fc_select',50,2)
    rng.seed(1)
    run('cc_fc_call')
    assert slots[0,1647]==1 and slots[261,1650]==761
    assert (party[761,4],party[761,5])==(4,50)
    assert all(not slots[lord,1650] for lord in range(262,267))
    run('cc_fc_select',22,1)
    assert slots[0,1643]==21

for key in [(0,7),(255,22),(0,1361),(0,1641)]:
    first_setup()
    slots[key]+=1 if key==(0,1641) else -1
    run('cc_fc_accept',0)
    run('cc_fc_accept',1)
    assert not first_events
first_setup()
party[21,7]=0
g[global_id('cheat_mode')]=1
run('cc_fc_accept',1)
assert not first_events
party[21,7]=-1
slots[0,7]=0
run('cc_fc_accept',1)
assert first_events==['start']
run('cc_fc_leave')
assert first_events==['start',1284] and slots[0,1640]==0
for city,leader in ((21,0),(21,261),(22,261)):
    first_setup(); muster()
    slots[0,1611]=slots[0,1571]=1
    slots[0,1361]=780
    run('cc_fc_capture',50,23)
    run('cc_fc_capture',21,24)
    assert slots[0,1642]==23 and party[50,7]==-1
    distances[0,50]=4
    run('cc_fc_march')
    assert slots[0,1645]==1
    distances[0,50]=3
    run('cc_fc_march')
    assert (party[761,4],party[761,5])==(11,0)
    sides[city],party[city,28]=23,leader
    run('cc_fc_capture',city,23)
    assert first_events==['start',1281] and party[city,7]==0 and slots[0,1648]==city
    assert slots[0,1361]==180 and slots[0,1611]==slots[0,1571]==1
    assert not slots[261,1650] and party[761,4]==-1
    party[city,7]=-1
    run('cc_fc_capture',city,23)
    run('cc_fc_leave')
    run('cc_fc_accept',0)
    assert party[city,7]==-1 and slots[0,1642]==-1 and first_events==['start',1281]
for case in ('peace','siege','time','changed','manual','lost','march'):
    first_setup(); muster()
    if case=='peace': relations[23,24]=0
    if case=='siege': party[50,54]=77
    if case=='time': clock_hours+=120
    if case=='changed': party[761,4],party[761,5]=11,762
    if case=='manual': party[761,247]=1
    if case=='lost': g[global_id('players_kingdom')]=24
    if case=='march':
        run('cc_fc_march')
        clock_hours+=168
    run('cc_fc_review')
    assert slots[0,1645]==(1 if case in ('changed','manual') else 3) and not slots[261,1650],case
    if case=='changed': assert (party[761,4],party[761,5])==(11,762)
    if case=='manual': assert party[761,4]==4
    if case=='lost': assert slots[0,1642]==0 and first_events[-1]==1284
    else: assert slots[0,1642]==23
    if case=='peace':
        assert not slots[0,1643]
        relations[23,24]=-10
        run('cc_fc_select',22,1)
        assert slots[0,1643]==22
        run('cc_fc_call')
        assert slots[0,1645]==3
first_setup()
size[761]=20
run('cc_fc_accept',0)
run('cc_fc_select',21,1)
run('cc_fc_select',50,2)
run('cc_fc_call')
menu='menu_cc_first_city'
scripts[menu]=parse(menus.split(menu+' ',1)[1].splitlines()[0].split(' none ')[1])
run(menu)
assert slots[0,1645]==1 and [g[(1<<56)+i] for i in range(46,50)]==[0,120,0,0]
size[761]=60
rng.seed(1)
clock_hours+=24
run(menu)
assert [g[(1<<56)+i] for i in range(46,50)]==[1,96,0,1]
# Hold on arrival. Only free lords reconsider, once per day before departure.
first_setup(); muster()
assert slots[0,1654]==slots[0,1655]==party[761,8]==1 and engine_orders[761]==0
distances[761,50]=5
run('cc_fc_review')
assert slots[0,1655]==0 and engine_orders[761]!=0
distances[761,50]=3
size[763]=60
clock_hours+=23
run('cc_fc_review')
assert slots[0,1655]==1 and slots[0,1647]==1 and engine_orders[761]==0
clock_hours+=1
rng.seed(1)
run('cc_fc_review')
assert slots[0,1647]==2 and slots[0,1654]==1 and slots[263,1650]==763
assert slots[0,1656]==clock_hours+24
state=rng.getstate()
run('cc_fc_review')
assert rng.getstate()==state
run('cc_fc_march')
clock_hours+=24
run('cc_fc_review')
assert slots[0,1645]==2 and slots[0,1655]==0 and engine_orders[761]!=0 and slots[0,1656]==clock_hours
first_setup(); muster()
party[761,4]=11
run('cc_fc_review')
run('cc_fc_march')
assert slots[0,1645]==1 and slots[0,1647]==0
size[763]=60
clock_hours+=24
rng.seed(1)
run('cc_fc_review')
assert slots[0,1647]==1 and slots[263,1650]==763 and party[761,4]==11
first_setup()
run('cc_fc_accept',0)
sides[25]=23
run('cc_fc_capture',25,23)
assert party[25,7]==0 and first_events==['start',1281]
for kind in ('targets','points'):
    menu='menu_cc_fc_'+kind
    scripts[menu]=parse(menus.split(menu+' ',1)[1].splitlines()[0].split(' none ')[1])
    slots[0,1649]=6
    run(menu)
    assert slots[0,1660]==(28 if kind=='targets' else 55)
print('First town: eligibility, direct award, allied victory, rally, marshal, expiry and pagination passed')

# 5.2 compiled quotes, handover, cooldown and political cost
assert names.count('cc_land_commit')==names.count('cc_land_settle')==1
prisoners=defaultdict(list)
boxes=defaultdict(lambda:[-1,0,0])
def trade(a=21,b=22,rel=30):
    global capital
    first_setup()
    capital=-1
    for i in range(21,310):
        sides[i]=23
        party[i,7]=-1
    for c,l in [(a,0),(b,261)]:
        party[c,7]=l
        party[c,50]=50
        party[c,15]=c+500
        party[c,120]=50
        stacks[c]=[]
        prisoners[c]=[]
    slots[261,22]=rel
    slots[261,11]=11500
    slots[0,1670],slots[0,1671]=a,b
    slots[0,9999]=80000
    g[global_id('g_player_court')]=a
def quote():
    run('cc_land_quote',slots[0,1670],slots[0,1671])
    for i,r in [(1673,40),(1674,44),(1675,45)]: slots[0,i]=g[(1<<56)+r]
    return g[1<<56]
def settle(mode):
    slots[0,1676]=mode
    run('cc_land_settle')
    return g[1<<56]
trade()
party[21,50]=80
assert quote()==1 and slots[0,1674]==-18000 and slots[0,1675]==5000
stacks[21]=[[5,12,3],[9,10,0]]
stacks[22]=[[5,7,1]]
prisoners[21]=[[270,1]]
boxes[521,0]=[33,4,12]
slots[521,9999]=100
party[21,47]=345
assert settle(1)==1 and slots[0,9999]==85000 and slots[261,11]==6500
assert party[21,7]==261 and party[22,7]==0 and party[22,47]==345
assert g[global_id('g_player_court')]==22 and slots[270,8]==22
assert stacks[22]==[[5,12,3],[9,10,0]] and stacks[21]==[[5,7,1]]
assert prisoners[22]==[[270,1]] and not prisoners[21]
assert boxes[522,0]==[33,4,12] and slots[522,9999]==100 and slots[521,9999]==0
assert not settle(1)
slots[0,1670],slots[0,1671]=22,21
day+=29
assert not quote()
day+=1
assert quote()
trade(124,125)
party[124,50]=90
assert quote()==1 and settle(2)==1 and slots[0,9999]==80000
trade(21,50)
assert not quote()
trade(50,51)
party[51,54]=20
assert not quote()
party[51,54]=-1
party[51,50]=60
assert quote()==1 and slots[0,1674]==3000
slots[0,9999]=20
assert not settle(1) and party[50,7]==0
slots[0,9999]=3000
assert settle(1) and slots[0,9999]==0
trade()
fac[23,11]=261
capital=22
assert quote()==3 and not settle(1)
slots[261,22]=60
assert quote()==1 and slots[0,1674]==19800
party[22,50]=51
assert not settle(1)
trade(rel=-10)
assert quote()==2 and not settle(3)
fac[23,11]=0
assert settle(3) and slots[0,9998]==-3 and slots[261,22]==-25 and slots[262,22]==98
print('Fiefs: settlement, capital, decree, assets, waiver, stale terms and cooldown passed')

# Compiled menu navigation and quote previews
def options_in(menu):
    return re.findall(r'mno_\w+', menus.split('\nmenu_'+menu+' ',1)[1].splitlines()[1])
assert options_in('reports')[:4]==['mno_cc_politics','mno_cc_merit','mno_cc_royal_open','mno_cc_read']
assert options_in('reports')[4]=='mno_cc_order_open'
assert 'mno_cc_land_open' in options_in('camp')
assert 'mno_action_view_all_items' in options_in('cc_ui_atlas')
assert 'mno_cc_skip_test  0  ' in menus
assert menu_ops('mno_cc_skip_test')[0] == [
    (2133,[global_id('g_starting_town'),global_id('current_town')]),
    (1,[(13<<56)+names.index('player_arrived')]),
    (2133,[global_id('g_skip_starting_quest'),1]),
    (1623,[9<<56,global_id('g_starting_town'),2]),(2040,[])]
assert [op for op,args in parse(lines[lines.index('player_arrived -1')+1])[0]] == [2133,502,502]
assert 'mno_view_character_report' in options_in('cc_ui_party')
for key in ('cc_probe_open','cc_lab_open','cc_test_camp','cc_fc_test','cc_visit_open','status_check','cheat_faction_orders'):
    ops,_=parse(menus.split('mno_'+key+'  ',1)[1].split('  ')[0])
    assert ops[:2]==[(30,[global_id('cheat_mode'),1]),(70,[42])],key
for prefix in ('menu_cc_guard_','mno_cc_guard_','menu_cc_order_','mno_cc_order_','menu_cc_notes_','mno_cc_notes_','menu_cc_ui_','mno_cc_ui_','menu_cc_land_','mno_cc_land_'):
    for key in set(re.findall(prefix+r'\w+',menus)):
        source=menus.split(key+' ',1)[1]
        label=source.split('  ')[1] if prefix.startswith('mno') else source.split()[1]
        for lang in ('cns','cnt'):
            rows=(Path('languages')/lang/'game_menus.csv').read_text(encoding='utf8').splitlines()
            row,=[r for r in rows if r.startswith(key+'|')]
            def tokens(s): return sorted(re.findall(r'[{][^}]+[}]',s))
            assert tokens(row)==tokens(label),(key,label,row)
trade()
for c in range(23,30):
    party[c,7]=261
    party[c,15]=c+500
for step in ('mine','offers','detail','confirm'):
    key='menu_cc_land_'+step
    scripts[key]=parse(menus.split(key+' ',1)[1].splitlines()[0].split(' none ')[1])
run('menu_cc_land_mine')
assert slots[0,1677]==21
run('menu_cc_land_offers')
assert slots[0,1677]==22 and slots[0,1681]==26
slots[0,1672]=5
run('menu_cc_land_offers')
assert slots[0,1677]==27 and slots[0,1680]==0
run('menu_cc_land_detail')
assert slots[0,1673]==261
run('menu_cc_land_confirm')
print('Navigation, diagnostic guards, Chinese labels and exchange pagination passed')

# Notes use native IDs. Count-only scans must not change any availability.
note_flags={}
first_setup()
realm.update({i:24 for i in range(239,508)})
realm[0]=15
realm[261]=realm[388]=23
slots[239,2]=5
slots[240,1687]=1
slots[0,1683],slots[0,1684]=1,23
run('cc_notes_scan',0)
assert not note_flags and g[1<<56]==4 and g[(1<<56)+1]==0
run('cc_notes_scan',1)
assert {i for (op,i),v in note_flags.items() if v}=={0,239,261,388}
assert (1095,387) not in note_flags and (1095,241) not in note_flags
assert note_flags[1095,240]==0
run('cc_notes_scan',2)
assert all(note_flags.values()) and not slots[0,1686]
slots[0,1683]=3
for p in range(21,287): sides[p]=23 if p%2 else 24
for side in (-1,23,24,28):
    for tier,(lo,hi) in enumerate([(21,287),(21,50),(50,124),(124,287)]):
        slots[0,1684],slots[0,1685]=side,tier
        expected=[p for p in range(lo,hi) if side==-1 or sides[p]==side]
        run('cc_notes_scan',1)
        assert g[1<<56]==len(expected) and g[(1<<56)+1]==next(iter(expected),-1)
        assert sorted(i for (op,i),v in note_flags.items() if op==1097 and v)==expected
        run('cc_notes_scan',2)
        assert all(note_flags.values())
print('Native records: characters, faction x tier, empty results, reset and discovery passed')

# 5.3A. Native skill and building lookup are fixtures, costs and receipts are compiled.
def project(c):
    first_setup()
    sides[c]=23
    party[c,7]=261
    g[global_id('current_town')]=g[global_id('g_encountered_party')]=c
    slots[0,9999]=30000
def fund(c,i,price=8000):
    run('cc_aid_build',c,i,price,261)
    return g[1<<56]
for c in [21,50,124]:
    project(c)
    assert not fund(c,130,7900)
    g[global_id('player_has_homage')]=0
    assert not fund(c,130)
    fac[23,11]=0
    sides[c]=24
    assert not fund(c,130)
    sides[c]=23
    party[c,54]=12
    assert not fund(c,130)
    party[c,54]=-1
    assert bool(fund(c,129))==(c==124)
    assert fund(c,130) and fund(c,132)
    assert not fund(c,130)
    due=party[c,130]
    assert due==1770 and slots[0,9999]==(6000 if c==124 else 14000)
    run('cc_aid_finish',c,130,due)
    run('cc_aid_finish',c,130,due)
    assert slots[261,22]==103 and party[c,26]==3
    party[c,7]=262
    run('cc_aid_finish',c,132,due)
    assert slots[261,22]==103 and slots[262,22]==100 and party[c,26]==6
project(124)
party[124,7]=-1
run('cc_aid_build',124,129,8000,-1)
assert g[1<<56]==1
run('cc_aid_finish',124,129,party[124,129])
assert party[124,26]==3
project(124)
party[124,35]=2
assert not fund(124,130)
party[124,35]=0
slots[0,9999]=7999
assert not fund(124,130)
print('Sponsorship: realm, oath, siege, cost, parallel construction and one-time completion passed')

def donate(v,tier):
    run('cc_aid_donate',v,tier)
    return g[1<<56]
for tier,(price,r,p,ticks) in enumerate([(1000,2,1,12),(3000,6,3,24),(5000,10,5,36),(10000,16,10,60)],1):
    project(124)
    sides[124]=24
    g[global_id('player_has_homage')]=0
    party[124,35],party[124,38]=2,1
    assert donate(124,tier)
    assert slots[0,9999]==30000-price and party[124,26]==r and party[124,50]==p
    assert party[124,37]==ticks and party[124,38]==(3 if ticks>=51 else 2)
    assert party[124,496]==clock_hours+336
    clock_hours+=335
    assert not donate(124,tier) and not donate(125,1)
    g[global_id('current_town')]=g[global_id('g_encountered_party')]=125
    assert donate(125,1) and not party[125,37]
    clock_hours+=1
    g[global_id('current_town')]=g[global_id('g_encountered_party')]=124
    assert donate(124,tier) and slots[0,9999]==29000-price*2
project(124)
assert not donate(124,0) and not donate(124,5)
slots[0,9999]=999
assert not donate(124,1) and slots[0,9999]==999 and not party[124,496]
for start in (88,89,100):
    project(124)
    party[124,35],party[124,37],party[124,38]=2,start,3
    assert donate(124,1)
    if start==88:
        assert party[124,37]==100 and party[124,35]==2
        run('cc_aid_recover',124,1,10,11)
    assert not any(party[124,i] for i in (35,37,38)) and party[124,9997]
print('Village aid: hostile, tiers, affordability, local cooldown and immediate recovery passed')

def works_fixture(c=124):
    project(c)
    slots[261,11],slots[261,1623],slots[261,1624],slots[261,1626]=30000,3000,2000,day
    for f in range(13,29): relations[23,f]=0
    prisoners[c].clear()
    party[c,120]=50
    size[c]=80
def works_result(script,*args):
    run('cc_work_'+script,*args)
    return g[1<<56]
works_fixture()
assert works_result('budget',261)==9500
relations[23,24]=-40
assert works_result('budget',261)==8000
for i in [8,1690]:
    slots[261,i]=1
    assert not works_result('budget',261)
    slots[261,i]=0
size[761]=69
assert not works_result('budget',261)
size[761]=70
assert works_result('budget',261)==8000
assert not works_result('start',261,124,130,7499)
party[124,499]=day+10
run('cc_work_choose',261)
assert party[124,131]>10 and slots[261,11]==22500 and slots[261,1691]==7500 and slots[261,1690]==124
assert not works_result('start',261,124,130,7500)
run('cc_work_finish',124,130)
assert slots[261,1690]==124
party[124,131],party[124,7]=1,262
run('cc_work_finish',124,131)
assert not slots[261,1690] and not party[124,497] and not party[124,26]
run('cc_week_close',261,4000,3000)
assert slots[261,1692]==7500 and not slots[261,1691]
assert not works_result('swap',124,125)
day+=30
assert works_result('swap',124,125)
party[125,50]=21
assert not works_result('swap',124,125)
party[125,50]=0
party[125,130]=200
assert not works_result('swap',124,125)
party[125,130]=party[125,131]=2
assert not works_result('swap',124,125)
for c,rep,job in [(124,6,130),(50,1,132),(21,6,130),(21,1,132)]:
    works_fixture(c)
    if c==21: size[c]=205
    slots[261,52]=rep
    run('cc_work_choose',261)
    assert party[c,job]>10,(c,rep,party[c,497])
works_fixture()
party[124,35],party[124,37],party[124,50]=2,89,30
run('cc_work_relief',124)
assert slots[261,11]==30000
party[50,7]=261
party[124,37]=88
run('cc_work_relief',124)
assert slots[261,11]==30000
party[124,37]=89
run('cc_work_relief',124)
assert slots[261,11]==29000 and party[124,50]==31 and not party[124,35] and not party[124,26] and not party[124,496]
print('Lord works: funding, priorities, receipts, village swaps, profitable relief passed')

def order_quote():
    works_fixture()
    for k,v in enumerate([124,261,130,7500,0],1702): slots[0,k]=v
    run('cc_order_check',261,124,130)
    assert g[1<<56]==4
    fac[23,11]=0
    run('cc_order_check',261,124,130)
    assert [g[(1<<56)+j] for j in range(3)]==[0,7500,9500]
for reason in range(7):
    order_quote()
    if reason==0: slots[0,1705]=7499
    if reason==1: slots[261,2]=0
    if reason==2: size[761]=65
    if reason==3: slots[261,1690]=50
    if reason==4: fac[23,11]=255
    if reason==5: party[124,7]=262
    if reason==6: slots[261,11]=24000
    run('cc_order_check',261,124,130)
    assert g[1<<56]==reason
    before=slots[261,11]
    run('cc_order_sign')
    assert not g[1<<56] and slots[261,11]==before and not party[124,130]
order_quote()
run('cc_order_sign')
assert g[1<<56] and slots[261,11]==22500 and slots[0,9999]==30000 and party[124,130]>10
run('cc_order_sign')
assert not g[1<<56] and slots[261,11]==22500
for c in range(124,400): sides.setdefault(c,24)
slots[0,1700]=23
for c in range(51,57): party[c,7]=261
run('cc_order_list')
assert g[(1<<56)+50]==7 and slots[0,1708]==51
slots[0,1701]=5
run('cc_order_list')
assert slots[0,1709]==124 and not slots[0,1710]
slots[0,1701],slots[0,1707]=0,1
run('cc_order_list')
assert g[(1<<56)+50]==1 and slots[0,1708]==124
print('Royal orders: authority, solvency, stale terms, payment, pagination and filters passed')

# 5.4A/B. Run native wages and prices, not mocked recruitment costs.
for key in ('npc_get_troop_wage','game_get_join_cost','get_random_tier_3_troop_of_culture'):
    scripts[key]=parse(lines[lines.index(key+' -1')+1])
for key in ('home','settings'):
    scripts['guard_'+key]=parse(menus.split('menu_cc_guard_'+key+' ',1)[1].splitlines()[0].split(' none ')[1])
for key in ('toggle','transfer','mode','limit','target'):
    scripts['guard_'+key]=menu_ops('mno_cc_guard_'+key)
assert 'mno_cc_guard_open' in options_in('village')
R=1<<56
def guard_setup():
    global clock_hours,guard_room
    slots.clear(); party.clear(); g.clear()
    clock_hours=10
    guard_room=9
    g[global_id('current_town')]=g[global_id('g_encountered_party')]=124
    party[124,120]=21
    party[21,0]=3
    party[124,19]=9
    fac[9,41],fac[9,42]=50,51
    slots[0,9999]=10000
    stacks[0]=[[0,1,0],[261,1,0],[52,50,3],[56,5,0]]
def roster(c=124):
    rows=dict(divmod(party[c,610+i],128) for i in range(party[c,601]))
    assert sum(rows.values())==party[c,600] and len(rows)==party[c,601]
    return rows
guard_setup()
for manor,capacity,rate in [(0,30,100),(1000,30,100),(1,60,85),(1001,60,85),(2,100,70)]:
    party[124,129]=manor
    run('cc_guard_cap',124)
    assert (g[R],g[R+1])==(capacity,rate)
party[124,129]=0
run('guard_home')
view=next(i for i,line in enumerate(ui) if line.startswith('prsnt_cc_guard_view '))
for i,key in enumerate(('guard_list','guard_click'),1):
    scripts[key]=parse(ui[view+i].split(maxsplit=1)[1])
run('guard_transfer')
overlays.clear()
run('guard_list')
assert [slots[1029,i] for i in (40,41)]==[2,3]
assert sum(op==939 for op,_ in overlays)==2
run('guard_click',slots[1029,5])
assert roster()=={52:5}
run('cc_guard_move',124,0,1,100)
assert g[R]==0
run('cc_guard_move',124,0,2,100)
assert roster()=={52:30} and stacks[0][2]==[52,20,3]
run('npc_get_troop_wage',52,21)
base=g[R]*30
assert base>0
for manor,rate in enumerate((100,85,70)):
    party[124,129]=manor
    run('cc_guard_wage',124)
    assert g[R]==base*rate//100
run('cc_guard_tick')
assert slots[0,443]==base*70//100
run('cc_guard_move',124,0,2,100)
assert roster()=={52:47} and stacks[0][2]==[52,3,3]
run('cc_guard_move',124,0,3,5)
run('cc_guard_move',124,1,0,100)
assert roster()=={52:38,56:5}
guard_room=100
run('cc_guard_move',124,1,0,100)
assert roster()=={56:5} and slots[0,9999]==10000
run('cc_guard_swap',124,125)
assert not roster() and roster(125)=={56:5}
print('Village regulars: capacity, menu transfers, wounds, swap and hourly wages passed')
for culture,row in enumerate([(52,56,53),(72,69,73),(86,89,86),(97,104,98),(112,118,113),(127,131,128)],9):
    run('cc_guard_pick',culture,0)
    assert g[R]>0
    for mode,t in enumerate(row,1):
        run('cc_guard_pick',culture,mode)
        assert g[R]==t
for school,expected in enumerate([{50:5},{50:4,51:3},{50:4,51:4,53:2}]):
    guard_setup()
    party[124,132]=school
    run('guard_home')
    run('guard_toggle')
    assert party[124,602]==178 and party[124,603]==30 and party[124,604]==1000
    party[124,605]=3
    clock_hours=177
    run('cc_guard_tick')
    assert not roster()
    clock_hours=178
    run('cc_guard_tick')
    run('cc_guard_tick')
    assert roster()==expected,(school,roster(),party[124,608])
    cost=0
    for troop,n in expected.items():
        run('game_get_join_cost',troop)
        cost+=g[R]*n
    assert slots[0,9999]==10000-cost and party[124,608]==cost
    run('guard_home')
    run('guard_toggle')
    clock_hours+=168
    run('cc_guard_tick')
    assert roster()==expected and slots[0,9999]==10000-cost
guard_setup()
party[124,132],party[124,605]=2,3
party[124,602],party[124,603],party[124,604]=10,1,1000
for i in range(10):
    run('cc_guard_tick')
    assert next(iter(roster()))==[50,51,50,51,53,51,50,51,50,53][i]
    run('cc_guard_move',124,1,0,1)
    clock_hours+=168
templates=defaultdict(int)
sides={}
for key,value in [(35,2),(39,1),(155,1),(609,1),(604,1),(7,261)]:
    old=party[124,key]
    party[124,key]=value
    run('cc_guard_tick')
    assert not roster()
    party[124,key]=old
    clock_hours+=168
assert not party[124,602]
print('Village recruitment: six cultures, weekly tiers, partial quotas, cost and suspension passed')

# Player branch of the actual activation script, stopping before unrelated diplomacy.
ops,jumps=parse(lines[lines.index('activate_player_faction -1')+1])
start=next(i for i,block in jumps.items() if ops[i+1]==(31,[ops[0][1][0],5<<56]))
def extract(code):
    return parse(' '.join(map(str,[len(code)]+[v for op,a in code for v in [op,len(a),*a]])))
scripts['guard_name']=extract([ops[0]]+ops[start:jumps[start][-1]+1])
name_changes=[]
for custom in (1,0,1):
    g[global_id('players_kingdom_name_set')]=custom
    run('guard_name',0)
assert name_changes==[(16,1)]
scripts['guard_price']=parse(lines[lines.index('get_improvement_details -1')+1])
party[124,0]=4
for lv,price in [(1,8000),(2,12000)]:
    run('guard_price',129,124,lv)
    assert g[R]==price
for lang in ('cns','cnt'):
    root=Path('languages')/lang
    factions=dict(line.split('|',1) for line in (root/'factions.csv').read_text(encoding='utf8').splitlines() if '|' in line)
    assert factions['fac_player_supporters_faction'].strip()!=factions['fac_kingdom_6'].strip()
    rows=(root/'game_strings.csv').read_text(encoding='utf8').splitlines()
    for row in Path('strings.txt').read_text(encoding='latin1').splitlines():
        if row.startswith('str_cc_guard_'):
            key=row.split()[0]
            label,=[r for r in rows if r.startswith(key+'|')]
            assert re.findall(r'{[^}]+}',label)==re.findall(r'{[^}]+}',row)
guard_setup()
run('guard_home')
run('guard_target')
run('guard_limit')
run('guard_mode')
assert [party[124,i] for i in (603,604,605)]==[10,1500,1]
run('guard_home')
run('guard_toggle')
slots[0,9999]=0
clock_hours+=168
run('cc_guard_tick')
assert not roster() and not slots[0,9999]
print('Village options, manor prices, localization and player kingdom naming passed')
guard_setup()
run('guard_transfer')
stacks[0]=[[i,10,0] for i in range(50,56)]
def draw_guard():
    overlays.clear()
    run('guard_list')
def guard_action(index):
    handle=slots[1029,index]
    assert handle>0
    run('guard_click',handle)
    draw_guard()
draw_guard()
guard_action(11)  # field party next
guard_action(1)   # one at a time
guard_action(5)
assert roster()=={55:1} and slots[0,1720]==5
guard_action(12)
assert not roster() and stacks[0][-1]==[55,10,0]
guard_action(10)
assert slots[0,1720]==0
panel=next(i for i,line in enumerate(ui) if line.startswith('prsnt_mod_options '))
load_ops,_=parse(ui[panel+1].split(maxsplit=1)[1])
ops,jumps=parse(ui[panel+3].split(maxsplit=1)[1])
assert (500,[5<<56,1723,0]) in load_ops
assert (500,[5<<56,1723,1]) in ops
assert all(a[0]!=global_id('players_kingdom_name_set') for op,a in ops if op==2133)
write=next(i for i,(op,a) in enumerate(ops) if op==1275)
begin=max(i for i,b in jumps.items() if i<write<b[-1] and ops[i][0]==4)
scripts['options_name']=extract(ops[begin:jumps[begin][-1]+1])
name_changes.clear()
empty_name=False
for changed,box,state,lord in [(0,-1,2,0),(0,10,0,0),(1,-1,0,0),(1,10,2,0),(1,10,0,261),(1,10,0,0)]:
    slots[0,1723]=changed
    g[global_id('g_presentation_obj_admin_panel_24')]=box
    fac[16,21],fac[16,11]=state,lord
    run('options_name')
empty_name=True
run('options_name')
assert name_changes==[(16,7)]
for lang in ('cns','cnt'):
    labels=dict(r.split('|',1) for r in (Path('languages')/lang/'game_menus.csv').read_text(encoding='utf8').splitlines() if '|' in r)
    assert all(labels[key].endswith(' '*56+'\u3000') for key in options_in('village'))
    assert not labels['mno_collect_taxes_qst'].endswith('\u3000')
assert options_in('cc_guard_home')==['mno_cc_guard_transfer','mno_cc_guard_settings','mno_cc_guard_school','mno_cc_guard_leave']
print('Guard portraits, two-way transfer, batch, paging and options rename protection passed')


# 5.4C. Move simulated parties between real compiled orders and hourly callbacks.
key='party_calculate_regular_strength'
scripts[key]=parse(lines[lines.index(key+' -1')+1])
R=1<<56
def defense_setup(n,enemy):
    global templates,shelter,opponent,sides,distances,engine_orders,attack_orders
    guard_setup()
    templates,shelter,engine_orders,attack_orders={},{},{},[]
    sides=defaultdict(int,{124:9,21:9,22:9,501:10})
    distances=defaultdict(lambda:8)
    opponent=-1
    stacks[501]=[[52,enemy,0]]
    run('cc_guard_change',124,52,n)
    party[124,35],party[124,34]=1,501
    run('cc_def_start',124,501)
    assert party[124,609]==600 and stacks[600]==[[52,n,0]]
defense_setup(30,2)
assert party[124,710]==1 and attack_orders[-1]==(600,501)
for raid,player,enemy,side in [(501,0,-10,0),(0,-20,10,2),(502,10,-10,-1)]:
    party[124,34]=raid
    run('cc_def_join',600,501,player,enemy,2)
    assert g[R]==side
party[124,34]=501
party[124,131]=2
distances[600,124]=0
run('cc_def_field',600,100)
assert g[R]==130
opponent=501
party[124,35]=0
run('cc_def_tick',124)
assert party[124,609]==600
opponent=-1
stacks[600][0][1]=21
run('cc_def_tick',124)
assert 600 not in sides and roster()=={52:21} and not party[124,609]
party[124,35]=0
assert party[124,730]==party[124,731]==1
run('cc_def_bandits',124,52)
assert party[124,736]==1
assert g[R]==1
defense_setup(3,90)
assert party[124,710]==2 and attack_orders[-1]==(600,21)
party[21,54]=501
run('cc_def_tick',124)
assert attack_orders[-1]==(600,22)
distances[600,22]=1
run('cc_def_tick',124)
assert shelter[600]==22 and party[124,710]==3
run('cc_def_loss',124,501)
assert g[R]==36
run('cc_def_loss',124,501)
assert g[R]==60 and party[124,733]==party[124,734]==1
party[124,35]=0
run('cc_def_tick',124)
assert shelter[600]==-1 and party[124,710]==4 and attack_orders[-1]==(600,124)
distances[600,124]=1
run('cc_def_tick',124)
assert roster()=={52:3} and not party[124,609]
defense_setup(2,90)
run('cc_def_loss',124,501)
assert g[R]==60
templates[600]=-1
run('cc_def_tick',124)
assert party[124,735]==1
assert 600 in sides and not roster() and not party[124,609]
defense_setup(2,90)
party[124,7]=265
g[global_id("players_kingdom")]=9
party[21,7]=0
size[21]=0
distances[600,21]=0
stacks[21]=[]
run('cc_def_tick',124)
assert stacks[21]==[[52,2,0]] and not roster() and 600 not in sides
print('Village defense, tower, bandits, evacuation, relief, casualties and ownership passed')

# 5.4D. Run the same compiled weekly plan, purchase and hourly wage path.
def patrol_setup():
    global sides,distances,size,realm,day,prisoners
    guard_setup()
    day=21
    fac.clear()
    fac[9,41],fac[9,42]=50,51
    sides=defaultdict(lambda:23,{21:24,761:23})
    distances=defaultdict(lambda:99)
    size=defaultdict(int,{761:100})
    realm=defaultdict(int,{261:23})
    prisoners=defaultdict(list)
    relations.clear()
    relations[23,24]=-20
    slots[261,2],slots[261,10],slots[261,11]=2,761,30000
    slots[261,1623],slots[261,1624],slots[261,1626]=3000,2000,day
    party[124,7],party[124,120]=261,50

trigger=next(row for row in Path('simple_triggers.txt').read_text().splitlines()[2:]
             if str((13<<56)+names.index('cc_patrol_week')) in row)
weekly=[names[a[0]%(1<<56)] for op,a in parse(trigger.split(None,1)[1])[0] if op==1]
assert weekly.index('cc_patrol_plan')<weekly.index('cc_work_choose')<weekly.index('cc_patrol_week')
for risk,targets in enumerate([(0,5,10,15,15),(0,20,30,40,40),(0,40,50,60,75)]):
    for budget,target in zip((499,500,2500,7500,15000),targets):
        run('cc_patrol_target',risk,budget)
        assert g[R]==target
patrol_setup()
run('cc_patrol_plan')
assert party[124,719]==0
distances[124,21]=30
run('cc_patrol_risk',124)
assert party[124,719]==1
distances[124,21]=31
for key,val,risk in [(499,day+1,1),(717,day+1,2),(499,day,0)]:
    party[124,key]=val
    run('cc_patrol_risk',124)
    assert party[124,719]==risk
    party[124,key]=0
party[50,54]=800
run('cc_patrol_risk',124)
assert party[124,719]==1
slots[261,1690]=124
run('cc_patrol_week')
assert roster()=={50:5}
run('game_get_join_cost',50)
cost=g[R]*5
assert slots[261,11]==30000-cost and slots[261,1621]==cost and slots[0,9999]==10000
run('cc_patrol_week')
assert roster()=={50:5} and slots[261,1621]==cost
run('cc_guard_wage',124)
wage=g[R]
run('cc_guard_tick')
assert wage>0 and slots[261,443]==wage and slots[0,443]==0
run('cc_week_close',261,4000,wage)
assert slots[261,1624]==cost and not slots[261,1621]
for key,val in [(7,0),(7,-1),(35,1),(35,2),(39,1),(155,1),(609,600),(19,0)]:
    patrol_setup()
    party[124,key]=val
    run('cc_patrol_hire',124)
    assert not roster() and slots[261,11]==30000
for key,val in [(8,1),(10,0),(2,0),(1626,0),(11,14999)]:
    patrol_setup()
    slots[261,key]=val
    run('cc_patrol_hire',124)
    assert not roster() and not slots[261,1621]
patrol_setup()
size[761]=69
run('cc_patrol_hire',124)
assert not roster()
size[761]=70
day=13
run('cc_patrol_hire',124)
assert not roster()
day=14
sides[124]=24
run('cc_patrol_hire',124)
assert not roster()
patrol_setup()
slots[261,11]=15000
party[125,7],party[125,19],party[125,719]=261,9,2
run('cc_patrol_week')
assert not roster() and roster(125)=={50:5}
for manor,goal in enumerate((30,60,75)):
    patrol_setup()
    party[124,129],party[124,719],party[124,132]=manor,2,2
    slots[261,11]=80000
    for week in range(12):
        run('cc_patrol_hire',124)
        if not week: assert 8<=party[124,600]<=10 and roster()[50]==4 and roster()[51]==4 and slots[261,1621]<=500
        day+=7
    assert party[124,600]==goal
    party[124,719]=0
    run('cc_patrol_hire',124)
    assert party[124,600]==goal
for count,expected in [(5,132),(25,129)]:
    patrol_setup()
    party[124,719],party[124,130],party[124,131]=1,2,2
    run('cc_guard_change',124,50,count)
    run('cc_work_choose',261)
    assert party[124,expected]>10
print('NPC village guard risk, finance, hiring priority, caps, construction and ledger passed')

# The same NPC roster must actually supply both branches of raid response.
for enemy,phase in [(2,1),(100,2)]:
    patrol_setup()
    templates,shelter,engine_orders,attack_orders={},{},{},[]
    opponent=-1
    sides[501]=24
    stacks[501]=[[50,enemy,0]]
    distances[124,21]=20
    for week in range(6):
        run('cc_patrol_plan')
        run('cc_patrol_week')
        day+=7
    assert roster()=={50:30}
    party[124,35],party[124,34]=1,501
    run('cc_def_start',124,501)
    assert party[124,710]==phase and stacks[600]==[[50,30,0]]
    assert attack_orders[-1]==(600,501 if phase==1 else 50)
    party[124,35]=0
    distances[600,124]=0
    run('cc_def_tick',124)
    assert roster()=={50:30} and 600 not in sides and party[124,609]==0
print('NPC recruitment to actual defense orders and return passed')

# Use real detect/undetect callbacks and compiled strings, with simulated map events.
for key in ('game_event_detect_party','game_event_undetect_party'):
    scripts[key]=parse(lines[lines.index(key+' -1')+1])
hint_text={}
for tag,fn,skip in [(3,'strings.txt',2),(22,'quick_strings.txt',1)]:
    for index,row in enumerate(Path(fn).read_text('latin1').splitlines()[skip:]):
        hint_text[(tag<<56)+index]=row.partition(' ')[2].replace('_',' ')
hint_regs,hints={},{}
def hint_render(key):
    return hint_text[key].format(s58=hint_regs.get(58,''),s59=hint_regs.get(59,''),reg60=g[R+60])
guard_setup()
g[R+60]=123
run('game_event_detect_party',124)
assert hints[124]=='Village guard   0'
run('cc_guard_move',124,0,2,5)
run('cc_guard_move',124,0,3,2)
assert hints[124].split('^')==['Village guard   7','  unit52   5','  unit56   2']
run('game_event_detect_party',125)
run('cc_guard_swap',124,125)
assert hints[124]=='Village guard   0' and 'unit52   5' in hints[125]
run('game_event_undetect_party',125)
run('cc_guard_change',125,52,-1)
assert hints[125]==''
for state,status in [(1,'(Being Raided)'),(2,'(Looted)'),(5,'(Under Siege)')]:
    party[125,35]=state
    run('game_event_detect_party',125)
    assert hints[125].startswith(status+'^Village guard   6^') and 'unit52   4' in hints[125]
    run('game_event_undetect_party',125)
    assert hints[125]==status
assert g[R+60]==123
patrol_setup()
run('game_event_detect_party',124)
run('cc_patrol_hire',124)
assert hints[124]=='Village guard   5^  unit50   5'
party[124,35],party[124,34]=1,501
sides[501]=24
stacks[501]=[[50,100,0]]
run('cc_def_start',124,501)
assert hints[124]=='(Being Raided)^Village guard   0   (deployed)'
party[124,35]=0
distances[600,124]=0
run('cc_def_tick',124)
assert hints[124]=='Village guard   5^  unit50   5'
print('Village map tooltip totals, stacks, range exit, swap, raid status and return passed')

# 5.4E-1: real troop edges and native upgrade scripts, simulated engine XP boundaries.
upgrade_edges=[tuple(map(int,row.split()[-2:])) for row in troop_rows if row.startswith(b'trp_')]
troop_ids=[row.split()[0].decode() for row in troop_rows if row.startswith(b'trp_')]
roots=[troop_ids.index('trp_'+k) for k in ('swadian_recruit','vaegir_recruit','khergit_tribesman','nord_recruit','rhodok_tribesman','sarranid_recruit')]
for key in ('game_get_upgrade_xp','game_get_upgrade_cost'):
    scripts[key]=parse(lines[lines.index(key+' -1')+1])
scripts['guard_switch']=menu_ops('mno_cc_guard_school')
for i,root in enumerate(roots):
    for second in filter(bool,upgrade_edges[root]):
        patrol_setup()
        party[124,7],party[124,19],party[124,132]=0,9+i,2
        fac[9+i,41]=root
        run('cc_guard_change',124,root,4)
        run('cc_guard_change',124,second,1)
        run('cc_guard_change',124,roots[i-1],2)
        run('cc_guard_train',124)
        assert party[124,722]==0
        run('guard_switch')
        day+=7
        run('cc_guard_school_week')
        assert party[124,722]==4 and party[124,600]==7 and roster()[roots[i-1]]==2
        assert roster()[root]==1 and sum(roster().get(t,0) for t in upgrade_edges[second] if t)==1
        run('game_get_upgrade_cost',root)
        expected=g[R]*3
        run('game_get_upgrade_cost',second)
        expected+=g[R]
        run('cc_guard_train',124)
        assert slots[0,9999]==10000-expected and party[124,723]==expected
        run('guard_switch')
        assert not party[124,721]
patrol_setup()
party[124,132]=1
run('cc_guard_change',124,50,6)
slots[261,11]=14000
run('cc_guard_train',124)
assert roster()=={50:6}
slots[261,11]=30000
day+=7
run('cc_guard_train',124)
assert roster()=={50:4,51:2} and slots[261,1621]==30000-slots[261,11]>0
for key in (35,39,155,609):
    day+=7
    party[124,key]=1
    run('cc_guard_train',124)
    assert not party[124,722] and roster()=={50:4,51:2}
    party[124,key]=0
day+=7
party[124,7],party[124,721],party[124,738]=0,1,1
run('game_get_upgrade_cost',50)
slots[0,9999]=g[R]
run('cc_guard_train',124)
assert party[124,722]==1 and not slots[0,9999]
run('cc_guard_swap',124,125)
assert not any(party[v,k] for v in [124,125] for k in (721,722,723))
for item,lv,minimum,weights in [(132,0,5,(55,85,100)),(132,1,10,(40,75,95)),(129,0,15,(45,95,115)),(129,1,40,(25,70,105))]:
    for risk,weight in enumerate(weights):
        party[124,719],party[124,item]=risk,lv
        for n in [minimum-1,minimum]:
            party[124,600]=n
            run('cc_school_score',124,item)
            assert g[R]==(weight if n==minimum else 0)
assert weekly.index('cc_work_choose')<weekly.index('cc_guard_school_week')<weekly.index('cc_patrol_week')
print('School training, six cultures, payment, weekly limits and investment scores passed')

# Village ledgers, ownership, guarded detail, pagination and navigation.
defense_setup(30,2)
stacks[600]=[]
run('cc_def_tick',124)
assert [party[124,k] for k in range(730,733)]==[1,0,1]
defense_setup(30,2)
run('cc_def_loss',124,501)
party[124,35]=2
run('cc_def_tick',124)
assert party[124,732]==1 and not party[124,737]
guard_setup()
sides=defaultdict(int,{124:23,125:23})
party[124,129],party[124,131],party[124,132],party[124,499]=2,500,501,80
for t,n in [(50,1),(51,2),(52,3),(55,4)]:
    run('cc_guard_change',124,t,n)
party[124,730]=3
run('cc_vg_summary',23)
assert [g[R+i] for i in range(41,49)]==[2,1,10,10,1,1,0,3]
run('cc_vg_units',124)
assert [g[R+i] for i in range(41,47)]==[10,100,1,2,3,4]
run('cc_vg_works',124)
assert [g[R+i] for i in range(41,47)]==[2,0,0,1,0,20]
sides[124]=24
run('cc_vg_summary',23)
assert g[R+41]==1 and g[R+44]==g[R+48]==0
sides.update({v:23 for v in range(125,135)})
sync_backup=scripts['cc_sync_politics']
scripts['cc_sync_politics']=parse('0')
for cheat,shift in [(0,True),(1,False),(1,True)]:
    g[global_id('cheat_mode')]=cheat
    g[var('tab')]=10
    show(10)
    click('vg_open')
    show(10)
    click('vg_flip')
    show(11)
    assert (fac[23,1199]>0)==bool(cheat and shift)
run('click',fac[23,1199])
show(12)
assert g[var('vg_total')]==10
click('next')
show(12)
assert g[var('offset')]==8
click('vg_flip')
show(13)
click('next')
show(13)
assert not g[var('offset')]
click('prev')
show(11)
scripts['cc_sync_politics']=sync_backup
print('Village reports, counters, access and navigation passed')

# 5.4E-2. Losing a title disbands the original guard, without a free transfer.
patrol_setup()
opponent=-1
party[22,7],party[23,7],party[23,54]=261,261,999
party[125,7],party[125,120]=261,22
size[22]=98
stacks[22],stacks[23],stacks[761]=[],[],[[261,1,0]]
party[761,0]=13
run('cc_guard_change',125,50,29)
run('cc_guard_change',124,51,6)
run('cc_guard_change',124,52,2)
party[124,7],sides[124],party[124,721]=-1,24,1
run('cc_guard_tick')
assert not roster() and roster(125)=={50:29,51:1}
assert stacks[22]==[[52,2,0]] and not stacks[23] and stacks[761][-1]==[51,5,0]
assert not any(party[124,k] for k in (602,609,721,738)) and not slots[261,1750]
run('cc_guard_tick')
assert len(stacks[761])==2
patrol_setup()
slots[261,8]=888
run('cc_guard_change',124,50,12)
run('cc_guard_change',124,52,4)
party[124,7]=262
run('cc_guard_tick')
assert not roster() and slots[261,1750]==2 and slots[261,443]>0
run('cc_def_queue',261,50,8)
slots[261,8]=-1
party[761,0]=13
stacks[761]=[[262,1,0]]
run('cc_guard_tick')
assert len(stacks[761])==1 and slots[261,1750]==2
stacks[761][0][0]=261
run('cc_guard_tick')
assert stacks[761][1:]==[[50,20,0],[52,4,0]] and not slots[261,1750]
defense_setup(30,2)
g[global_id('players_kingdom')]=23
party[124,7]=265
sides[124]=24
opponent=501
run('cc_guard_tick')
assert roster()=={52:30} and party[124,609]==600
stacks[600][0][1]=11
opponent=-1
run('cc_guard_tick')
assert not roster() and 600 not in sides and stacks[0][-1]==[52,11,0]
defense_setup(3,90)
sides[124]=24
run('cc_def_tick',124)
assert party[124,713]==24 and roster()=={52:3} and not slots[0,1750]
print('Lost village survivors, capacity, payroll, delayed delivery and retained title passed')

# 5.4E-3. Run the actual daily exchange script and its startup variant.
swap_key='exchange_villages_between_lords'
scripts[swap_key]=parse(Path('scripts.txt').read_bytes().decode('latin1').splitlines()[3+2*names.index(swap_key)])
def swap_setup():
    global day,opponent
    patrol_setup()
    day=100
    opponent=-1
    realm[262]=23
    sides[21]=sides[22]=sides[124]=sides[125]=23
    party[21,7],party[22,7]=262,261
    party[124,120],party[125,120]=21,22
    party[125,7]=262
    run('cc_guard_change',124,50,4)
    run('cc_guard_change',125,52,6)
def swap_run(daily=1):
    run('exchange_villages_between_lords',daily)
    return (party[124,7],party[125,7])
swap_setup()
assert swap_run(0)==(262,261)
assert not party[124,739] and not party[125,739]
for village in (124,125):
    for k,val in [(739,101),(485,101),(498,101),(609,600),(35,1),(39,51),(155,2),(130,201),(50,21)]:
        swap_setup()
        party[village,k]=val
        party[village,740]=23
        assert swap_run()==(261,262),(village,k)
swap_setup()
sides[125]=24
assert swap_run()==(261,262)
swap_setup()
assert swap_run()==(262,261)
assert roster()=={52:6} and roster(125)=={50:4}
assert party[124,738]==263 and party[125,738]==262
assert party[124,739]==party[125,739]==190 and party[124,740]==party[125,740]==23
assert not party[124,485] and not party[125,485]
g[global_id('players_kingdom')]=23
run('cc_land_check',124)
assert g[R]==3
party[21,7],party[22,7]=261,262
day=189
assert swap_run()==(262,261)
party[126,120],party[127,120]=21,22
party[126,7],party[127,7]=262,261
assert swap_run()==(262,261) and party[126,7]==261 and party[127,7]==262
day=190
assert swap_run()==(261,262) and party[124,739]==280
run('cc_work_unlock',124)
assert party[124,739]==280
sides[124]=24
run('cc_work_unlock',124)
assert not party[124,739] and not party[124,740] and party[125,739]==280
swap_setup()
party[124,739],party[124,740],party[125,498]=100,23,101
assert swap_run()==(261,262)
day=101
assert swap_run()==(262,261)
print('Autonomous exchanges, startup, day 89/90, independent locks and realm changes passed')

# 5.4E-5. Exercise the compiled NPC arrival path, not just the scoring helpers.
native_lines=Path('scripts.txt').read_bytes().decode('latin1').splitlines()
for key in ('process_hero_ai','npc_decision_checklist_party_ai','find_center_to_attack_alt'):
    scripts[key]=parse(native_lines[3+2*names.index(key)])
def raid_calls(script):
    return [names[a[0]%(1<<56)] for op,a in scripts[script][0] if op==1]
assert raid_calls('npc_decision_checklist_party_ai').count('cc_raid_rate')==4
assert raid_calls('npc_decision_checklist_party_ai').count('cc_raid_review')==2
assert 'cc_raid_rate' in raid_calls('find_center_to_attack_alt')
def raid_setup():
    global sides,distances,opponent,shelter,clock_hours,engine_orders,attack_orders,templates
    guard_setup()
    clock_hours=240
    sides={501:23,124:24,125:24,21:24}
    relations.clear()
    relations[24,23]=relations[23,24]=-20
    distances=defaultdict(lambda:99,{(501,124):1,(124,501):1})
    shelter=defaultdict(lambda:-1)
    templates,engine_orders,attack_orders={},{},[]
    opponent=-1
    party[124,7],party[124,50]=262,50
    slots[261,10]=501
    party[501,0],party[501,4],party[501,5],party[501,8]=13,5,124,1
    stacks[501]=[[261,1,0],[52,20,0]]
def raid_result(k,*args):
    run('cc_raid_'+k,*args)
    return g[R]
raid_setup()
for ratio,expected in [(0,0),(69,0),(70,15),(99,15),(100,55),(149,55),(150,85),(199,85),(200,100)]:
    assert raid_result('weight',ratio,0,50)==expected
assert raid_result('weight',100,5,90)>raid_result('weight',100,0,50)>raid_result('weight',100,4,10)
assert raid_result('review',501,124)==100
run('cc_guard_change',124,52,60)
assert raid_result('review',501,124)==0 and raid_result('pick',501,124)==0
distances[125,501]=5
assert raid_result('pick',501,124)==125
party[124,609]=600
assert raid_result('review',501,124)==100
party[124,609]=0
base=raid_result('force',501)
sides[502]=23
slots[263,10]=502
party[502,0],party[502,4],party[502,5]=13,11,501
distances[502,501]=3
stacks[502]=[[263,1,0],[52,300,20]]
assert raid_result('force',501)==base*8 and raid_result('review',501,124)==100
for table,index,value in [(sides,502,24),(distances,(502,501),4),(party,(502,5),599),(shelter,502,21)]:
    old=table[index]
    table[index]=value
    assert raid_result('force',501)==base
    table[index]=old
opponent=599
assert raid_result('force',501)==base
opponent=-1
sides.pop(502)
# A reinforcement arriving after selection vetoes the raid before state and notifications.
run('process_hero_ai',261)
assert party[501,4]==-1 and not party[124,35] and not party[124,609] and not party[124,730]
assert party[124,743]==1 and not party[124,744]
assert party[501,741]==124 and party[501,742]==252
stacks[501][1][1]=200
clock_hours=251
assert raid_result('review',501,124)==0 and raid_result('review',501,125)==100
clock_hours=252
assert raid_result('review',501,124)==100
party[501,4],party[501,5],party[501,8]=5,124,1
run('process_hero_ai',261)
assert party[124,35]==1 and party[124,34]==501 and party[124,609]==600
run('process_hero_ai',261)
assert party[124,749]==2 and party[124,747]==party[124,744]==1
assert party[124,733]+party[124,730]==1
assert raid_result('review',501,124)==100
raid_setup()
party[501,8]=0
run('cc_guard_change',124,52,60)
run('process_hero_ai',261)
assert party[501,4]==-1 and not party[124,35] and not party[124,609]
assert party[124,743]==1
raid_setup()
relations[24,23]=0
run('process_hero_ai',261)
assert not party[124,743] and not party[124,35] and party[501,4]==-1
raid_setup()
run('cc_guard_change',124,52,20)
for hours in range(0,1200,12):
    clock_hours=hours
    party[124,131]=0
    plain=raid_result('review',501,124)
    clock_hours+=11
    assert raid_result('review',501,124)==plain
    party[124,131]=2
    assert raid_result('review',501,124)<=plain
print('Raid willingness, allies, target switch, ownership, arrival veto and restart passed')

# Keep native campaign scores fixed to isolate the marshal's final ranking.
raid_setup()
realm[261]=23
fac[23,8]=261
evaluate='npc_decision_checklist_evaluate_enemy_center_for_attack'
scripts[evaluate]=([(23,[17<<56,2]),(521,[R,17<<56,9998])],{})
party[21,9998],party[124,9998],party[125,9998]=40,100,80
for include in (0,1):
    run('find_center_to_attack_alt',261,1,include)
    assert (g[R],g[R+1])==(124,100)
run('cc_guard_change',124,52,60)
run('find_center_to_attack_alt',261,1,1)
assert (g[R],g[R+1])==(125,80)
run('cc_guard_change',125,52,60)
run('find_center_to_attack_alt',261,1,0)
assert (g[R],g[R+1])==(21,40)
del scripts[evaluate]
print('Marshal raid rankings and unaffected fortress scores passed')

# Committed NPC raids only. Repeated transitions and UI refreshes are idempotent.
raid_setup()
sides=defaultdict(int,sides)
run('process_hero_ai',261)
assert party[124,749]==1
def ledger(faction=24):
    run('cc_raid_ledger',faction)
    return [g[R+i] for i in range(42,50)]
run('cc_raid_begin',124)
run('cc_raid_finish',124,1)
assert ledger()==[0,1,0,0,0,1,-1,-1]
run('cc_raid_finish',124,0)
run('cc_raid_finish',124,2)
party[124,35]=0
run('cc_guard_change',124,52,5)
run('cc_raid_begin',124)
party[124,609]=600
assert ledger()==[0,2,1,0,1,1,-1,0]
run('cc_raid_finish',124,2)
run('cc_raid_begin',124)
run('cc_raid_finish',124,2)
assert ledger()==[0,3,1,2,1,0,100,50]
sides[124]=23
assert ledger()==[0,0,0,0,0,0,-1,-1]
sync_backup=scripts['cc_sync_politics']
scripts['cc_sync_politics']=parse('0')
for cheat,shift in [(0,False),(1,True)]:
    g[global_id('cheat_mode')]=cheat
    g[var('tab')]=10
    show(10)
    click('vg_open')
    show(10)
    click('choose')
    show(14)
    click('vg_flip')
    show(10)
    click('vg_flip')
    show(11)
    click('choose')
    show(14)
    assert (fac[23,1199]>0)==bool(cheat)
    if cheat:
        run('click',fac[23,1199])
        show(12)
        click('prev')
        show(14)
    click('choose')
    show(11)
    assert ledger(23)==[0,3,1,2,1,0,100,50]
scripts['cc_sync_politics']=sync_backup
print('NPC raid statistics, ownership, guarded outcomes and report navigation passed')

# 5.5A. Model signed changes. Persistence and actual agents require Warband.
probe_id=1146
assert troop_rows[2+7*probe_id].startswith(b'trp_cc_probe ')
assert not int(troop_rows[2+7*probe_id].split()[4]) & 16
scripts['probe_read']=parse(menus.split('menu_cc_probe ',1)[1].splitlines()[0].split(' none ')[1])
for key in ['a','b','add','remove']:
    scripts['probe_'+key]=menu_ops('mno_cc_probe_'+key)
for lang in ['cns','cnt']:
    for csv,n in [('game_menus',7),('game_strings',4),('troops',2)]:
        rows=[line for line in Path('languages',lang,csv+'.csv').read_text('utf8').splitlines() if '_cc_probe' in line]
        assert len(rows)==len(set(line.split('|')[0] for line in rows))==n
        if csv=='game_menus':
            body=next(line for line in rows if line.startswith('menu_cc_probe|'))
            assert sorted(re.findall(r'{[^}]+}',body))==sorted(re.findall(r'{[^}]+}',menus.split('menu_cc_probe ',1)[1].split(' none ')[0]))
g[global_id('cheat_mode')]=1
stats=defaultdict(int)
kit=[-1]*64
size[0]=0
for guard_room,total in [(2,2),(10,5)]:
    run('probe_add')
    assert size[0]==total
for key,expected in [('a',[1,15,15,3,1,100,0,22,5,1,4]),('b',[2,21,18,6,5,180,2,22,5,2,7])]*2:
    for repeat in range(2):
        run('probe_'+key)
        run('probe_read')
        assert [g[R+i] for i in range(1,12)]==expected
        assert g[R+12]==int(key=='b')
        if key=='b':
            kit[8],kit[16]=kit[16],-1  # worn horse
for row,event in zip(Path('simple_triggers.txt').read_text().splitlines()[-2:],['map','hour']):
    interval,body=row.split(None,1)
    assert float(interval)==(-75 if event=='map' else 1)
    scripts['probe_'+event]=parse(body)
    stats.clear()
    kit[:]=[-1]*64
    assert slots[0,1657]==2
    assert run('probe_'+event)
    assert run('probe_'+event)==(event=='map')
    run('probe_read')
    assert [g[R+i] for i in range(1,13)]==expected+[1]
kit[16]=-1
run('probe_read')
assert g[R+10]==0 and g[R+11]==6 and g[R+12]==0
run('probe_hour')
assert kit[16]>0
kit[8],kit[16]=kit[16],-1
run('probe_a')
run('probe_read')
assert kit[8]==-1 and [g[R+i] for i in range(10,13)]==[1,4,0]
slots[0,1657]=0
kit[8]=777
assert not run('probe_map')
assert not run('probe_hour')
assert kit[8]==777
run('probe_remove')
assert size[0]==0
print('Private troop compiled orders, signed deltas, gear checks, capacity and localization passed')

# 5.5B. Execute the compiled roster, shared saves and template restoration.
draft_names,draft_strings=defaultdict(str),defaultdict(str)
cost_stacks={}
cost_leadership=7
gear_ids={}
cost_prices=[]
for row in Path('item_kinds1.txt').read_text('latin1').splitlines():
    a=row.split()
    if a and a[0].startswith('itm_'):
        gear_ids[a[0][4:]]=len(cost_prices)
        cost_prices.append(int(a[6+2*int(a[3])]))
private_stats=defaultdict(int)
private_kit=defaultdict(lambda:[-1]*64)
private_group={}
for i in range(12):
    assert troop_ids[1147+i]=='trp_cc_private_%02d'%(i+1)
    assert upgrade_edges[1147+i]==(0,0)
for key in ('open','next','prev','row0','row1','row2','row3','tier','save','cancel'):
    scripts['cc_private_'+key]=menu_ops('mno_cc_private_'+key)
for key in ('list','edit'):
    scripts['cc_private_'+key]=parse(menus.split('menu_cc_private_'+key+' ',1)[1].splitlines()[0].split(' none ')[1])
for row,event in zip(Path('simple_triggers.txt').read_text().splitlines()[-4:-2],['map','hour']):
    interval,body=row.split(None,1)
    assert float(interval)==(-75 if event=='map' else 1)
    scripts['cc_private_'+event]=parse(body)
for lang in ('cns','cnt'):
    for file,count in [('game_menus',13),('game_strings',15),('troops',24)]:
        labels=[line.split('|',1) for line in Path('languages',lang,file+'.csv').read_text('utf8').splitlines() if '_cc_private_' in line]
        assert len(labels)==len(dict(labels))==count
        for key,label in labels:
            if file=='troops': continue
            compiled=menus if file=='game_menus' else Path('strings.txt').read_text('latin1')
            line=compiled.split(key+' ',1)[1].splitlines()[0].split(' mno_')[0]
            assert sorted(re.findall(r'{[^}]+}',label))==sorted(re.findall(r'{[^}]+}',line)),key
def private(key):
    return run('cc_private_'+key)
town=global_id('current_town')
for site,lord,allowed in [(124,0,False),(21,300,False),(50,0,True),(21,0,True)]:
    g[town]=site
    party[site,7]=lord
    assert private('open')==allowed
assert all('mno_'+k+' ' not in menus for k in ('cc_private_role','cc_private_armor','cc_kit_default'))
arm_items=defaultdict(int)
bases=[1172,1147,1184,1196]
for i in range(12):
    if i and i%4==0: assert private('next')
    private('list')
    assert g[R+31+i%4]==i+1
    assert private('row'+str(i%4))
    for _ in range(i%4):assert private('tier')
    private('edit')
    assert [g[R+j] for j in (21,22,30)]==[15+3*(i%4),12+3*(i%4),15+7*(i%4)]
    assert private('save') and g[R+42]==0
    assert slots[0,1902+i*3]==1+i%4
    u=bases[i%4]+i
    assert private_group[u]==0 and gear_ids['sword_medieval_a'] in private_kit[u]
    assert private_stats[u,2172,0]==15+3*(i%4)
    assert all(private_stats[u,2176,j]==100 for j in range(6))
assert not private('next')
g[town]=50
assert private('open') and not private('prev')
assert private('next') and private('next') and private('row3')
private('edit')
assert [g[R+26],g[R+27]]==[24,5]
assert private('tier') and private('cancel') and private('row3')
assert slots[0,1944]==4
assert private('tier')
party[50,7]=300
assert not private('save') and slots[0,1935]==4
party[50,7]=0
assert private('cancel')
saved_kits={u:list(items) for u,items in private_kit.items()}
saved_stats=dict(private_stats)
party[50,7]=300
for event in ('map','hour'):
    private_stats.clear()
    private_kit.clear()
    private(event)
    private(event)
    assert private_kit==saved_kits
    assert all(private_stats[k]==v for k,v in saved_stats.items())
# Legacy presets are still restored until the first new save.
slots[0,2215],slots[0,2009]=0,0
for role in range(1,5):
    for armor in range(1,4):
        for tier in range(1,4):
            slots[0,1900],slots[0,1901],slots[0,1902]=role,armor,tier
            run('cc_private_apply',0)
            weapons=([gear_ids['sword_medieval_a'],gear_ids['tab_shield_heater_cav_a']],[gear_ids['spear'],gear_ids['tab_shield_heater_cav_a']],[gear_ids['crossbow'],273,gear_ids['sword_medieval_a']],[gear_ids['lance'],gear_ids['sword_medieval_a'],gear_ids['tab_shield_heater_cav_a'],215])[role-1]
            clothes=([gear_ids['leather_jerkin'],291,gear_ids['leather_cap']],[gear_ids['padded_cloth'],293,gear_ids['footman_helmet']],[gear_ids['mail_shirt'],298,gear_ids['norman_helmet']])[armor-1]
            assert sorted(x for x in private_kit[1147] if x>0)==sorted(weapons+clothes)
            assert private_stats[1147,2172,0]==12+3*tier
            assert private_stats[1147,2172,1]==9+3*tier
            assert private_stats[1147,2176,4]==60+40*tier
assert private_kit[1207]==saved_kits[1207]
slots[0,2215],slots[0,2009],slots[0,1902]=1,1,1
print('Private roster: 12 designs, 36 combinations, draft cancellation, ownership and reload fallback passed')

# 5.5C. Use compiled item metadata, menu actions and scripts, with physical bag slots.
arm_items=defaultdict(int)
arm_bag=[(-1,0)]*40
arm_prices=defaultdict(lambda:700)
for k in ('home','list','detail','confirm'):
    scripts['cc_arm_show_'+k]=parse(menus.split('menu_cc_arm_'+k+' ',1)[1].splitlines()[0].split(' none ')[1])
for k in ('open','cat0','cat1','filter','prev','next','row0','row1','keep','consume','pick1','choose'):
    scripts['cc_arm_click_'+k]=menu_ops('mno_cc_arm_'+k)
def arm(k,*args):return run('cc_arm_'+k,*args)
def click_arm(k):return arm('click_'+k)
def status_arm(i):
    arm('status',i)
    return g[R],g[R+1]
def allegiance(f,pledge=1,pretender=0):
    for key,v in [('players_kingdom',f),('player_has_homage',pledge),('supported_pretender',pretender)]:
        g[global_id(key)]=v
    run('cc_fc_service')
g[town]=21
party[21,7]=0
slots[0,1950]=slots[0,1951]=0
allegiance(0,0)
arm('show_home')
catalogue={i:v for (i,s),v in arm_items.items() if s==90 and v}
assert len(catalogue)==g[R+21]==443 and g[R+20]==210
rare=set()
for chest in ('trp_zendar_chest','trp_zendar_chest_2'):
    inv=troop_rows[3+7*troop_ids.index(chest)].split()
    rare.update(int(i) for i in inv[::2] if int(i)>0)
assert {i for i,v in catalogue.items() if v==64}==rare
assert not {"black_greaves","black_armor","black_helmet"} & set(gear_ids)
# Run the actual filter between the final casualty roll and the first page sort.
loot,blocks=parse(lines[lines.index('party_calculate_loot -1')+1])
last_roll=max(i for i,(op,_) in enumerate(loot) if op==1539)
start=next(i for i in range(last_roll+1,len(loot)) if loot[i][0]==6)
stop=blocks[start][-1]+1
assert loot[stop][0]==1532
scripts['loot_filter']=(loot[start:stop],{k-start:[j-start for j in v]
    for k,v in blocks.items() if start<=k<stop})
first=troop_ids.index('trp_temp_array_a')
end_pool=troop_ids.index('trp_stack_selection_amounts')
bags={t:[-1]*106 for t in range(first,end_pool)}
for chest in ('trp_zendar_chest','trp_zendar_chest_2'):
    inv=troop_rows[3+7*troop_ids.index(chest)].split()
    bags[troop_ids.index(chest.replace('chest','chest_backup'))]=[int(i) for i in inv[::2]]
original=troop_ids.index('trp_temp_troop')
bags[original]=[-1]*106
bags[original][10:12]=[next(i for i in bags[troop_ids.index(k)] if i>0)
    for k in ('trp_zendar_chest_backup','trp_zendar_chest_backup_2')]
bags[first]=bags[original].copy()
regular=next(i for i,v in catalogue.items() if v==128)
for t in range(first,end_pool):
    pos=12 if t==first else 10
    bags[t][pos:pos+len(rare)]=sorted(rare)
    bags[t][-1]=regular
run('loot_filter')
assert bags[first][10:12]==bags[original][10:12]
for t in range(first,end_pool):
    assert bags[t][-1]==regular and set(bags[t][12 if t==first else 10:-1])=={-1}
print('Special loot: both original awards retained, casualty copies removed across all pages.')
# Cross-check the released troop rows, including fixed modifiers such as
# the reinforced Khan Guard armour. The classifier uses module sources.
def loadout(t):
    return {int(item) for item in troop_rows[3+7*t].split()[::2] if int(item)>0}
dark_gear=set().union(*(loadout(i) for i in range(172,178)))
starter={215,273,291,293,298,gear_ids['padded_cloth'],gear_ids['leather_jerkin'],gear_ids['mail_shirt'],gear_ids['leather_cap'],gear_ids['footman_helmet'],gear_ids['norman_helmet'],gear_ids['sword_medieval_a'],gear_ids['spear'],gear_ids['lance'],gear_ids['tab_shield_heater_cav_a'],gear_ids['crossbow']}
culture_masks=defaultdict(int)
for bit,(lo,hi) in enumerate([(50,63),(67,80),(84,91),(95,106),(110,121),(125,138)]):
    for t in range(lo,hi):
        for item in loadout(t): culture_masks[item]|=1<<bit
for item in (set(culture_masks)|dark_gear|starter):
    mask=culture_masks[item]
    expected=64 if item in rare else 129 if item in dark_gear else 128 if item in starter or bin(mask).count('1')>=3 else mask
    assert catalogue.get(item)==expected,(item,mask,catalogue.get(item))
assert catalogue[gear_ids['khergit_guard_armor']]==4
assert status_arm(gear_ids['plate_armor'])==status_arm(gear_ids['steel_shield'])==(2,64)
assert status_arm(gear_ids['lance'])==(1,129) and status_arm(gear_ids['crossbow'])==(1,128)
fac[23,10]=9
allegiance(23,0)
allegiance(23,1,50)
assert slots[0,1950]==0
allegiance(23)
assert slots[0,1950]==1
allegiance(0,0)
assert slots[0,1950]==1 and status_arm(gear_ids['steel_shield'])==(2,64)
for i,v in catalogue.items():
    if v<64: assert status_arm(i)[0]==(1 if v&1 else 2)
fac[16,11]=0
allegiance(16,0)
assert click_arm('pick1') and arm('show_confirm') and click_arm('choose')
assert not click_arm('choose') and slots[0,1950]==3 and slots[0,1951]==2
assert click_arm('cat1')
seen=[]
for page_no in range(3):
    arm('show_list')
    assert g[R+20]==14 and g[R+21]==page_no+1 and g[R+22]==3
    seen.extend(slots[0,1960+3*j] for j in range(5) if slots[0,1960+3*j])
    assert click_arm('next')==(page_no<2)
assert len(set(seen))==14 and click_arm('prev')
assert click_arm('row0') and arm('show_detail')
click_arm('consume')
assert status_arm(seen[5])[0]==2
arm_bag[8]=(gear_ids['steel_shield'],29)
arm_bag[10:15]=[(gear_ids['steel_shield'],29),(gear_ids['steel_shield'],0),(gear_ids['plate_armor'],3),(1,0),(gear_ids['lance'],0)]
assert click_arm('cat0') and arm('show_list') and g[R+20]==3
assert click_arm('row1') and arm('show_detail') and g[R+21]==2
slots[0,9999]=699
click_arm('keep')
assert slots[0,9999]==699 and status_arm(gear_ids['steel_shield'])[0]==2
arm_bag[11]=(gear_ids['steel_shield'],29)
click_arm('consume')
assert arm_bag[11]==(gear_ids['steel_shield'],29) and status_arm(gear_ids['steel_shield'])[0]==2
arm_bag[11]=(gear_ids['steel_shield'],0)
party[21,7]=261
click_arm('consume')
assert status_arm(gear_ids['steel_shield'])[0]==2
party[21,7]=0
click_arm('consume')
assert arm_bag[11]==(-1,0) and arm_bag[10]==arm_bag[8]==(gear_ids['steel_shield'],29)
assert status_arm(gear_ids['steel_shield'])==(3,64) and slots[0,9999]==699
assert arm('show_list') and g[R+20]==1 and click_arm('row0')
slots[0,9999]=700
arm_prices[gear_ids['plate_armor']]=701
click_arm('keep')
assert slots[0,9999]==700 and status_arm(gear_ids['plate_armor'])[0]==2
arm_prices[gear_ids['plate_armor']]=700
click_arm('keep')
click_arm('keep')
assert slots[0,9999]==0 and arm_bag[12]==(gear_ids['plate_armor'],3)
g[town]=50
party[50,7]=0
arm('show_home')
assert g[R+22]==2 and status_arm(gear_ids['plate_armor'])==(3,64)
assert click_arm('cat1') and click_arm('filter') and arm('show_list') and g[R+20]==12
assert click_arm('cat0') and arm('show_list') and g[R+20]==0
for lang in ('cns','cnt'):
    for file,n in [('game_menus',42),('game_strings',29)]:
        rows=[line.split('|',1) for line in Path('languages',lang,file+'.csv').read_text('utf8').splitlines() if '_cc_arm_' in line]
        assert len(rows)==len(dict(rows))==n
        for key,value in rows:
            source=menus if file=='game_menus' else Path('strings.txt').read_text('latin1')
            line=source.split(key+' ',1)[1].splitlines()[0].split(' mno_')[0]
            assert sorted(re.findall(r'{[^}]+}',value))==sorted(re.findall(r'{[^}]+}',line)),key
print('Armoury: 443 entries, oaths, permanent royal choice, exact samples, charges, special loot and localization passed')

# Native item records, independent of the catalogue slots used at save time.
specs=[]
for line in Path('item_kinds1.txt').read_text('latin1').splitlines():
    fields=line.split()
    if fields and fields[0].startswith('itm_'):
        offset=4+2*int(fields[3])
        specs.append((int(fields[offset])&255,int(fields[offset+9])))
need_text={}
active_grid=-1
# 5.5C2. Run compiled gallery triggers, simulating overlay handles and hover events.
town_section=menus.split('menu_town ',1)[1].splitlines()[1]
assert menus.count('mno_cc_private_open ')==1 and 'mno_cc_private_open ' in town_section
assert town_section.index('mno_cc_private_open ')>town_section.index('mno_walled_center_manage ')
town_id=[line.split()[0] for line in menus.splitlines() if line.startswith('menu_')].index('menu_town')
assert menu_ops('mno_cc_private_back')[0][0][1][0]%(1<<56)==town_id
gallery_objects=[]
gallery_visible={}
gallery_events=[]
view=next(i for i,line in enumerate(ui) if line.startswith('prsnt_cc_arm_gallery '))
for n,k in enumerate(('load','hover','click'),1):
    scripts['cc_arm_view_'+k]=parse(ui[view+n].split(maxsplit=1)[1])
def widget(i):return slots[1029,i]
def press(i,value=0):arm('view_click',widget(i),value)
for i in range(3):
    scripts['cc_arm_view_open']=menu_ops('mno_cc_gallery_'+str(i))
    assert arm('view_open') and slots[0,1952]==i
for category in range(1,9):
    slots[0,1952]=category
    for locked in (0,1,2):
        slots[0,1959]=locked
        arm('view_load')
        targets=[i for i in sorted(catalogue) if arm_items[i,91]==category and (not locked or (status_arm(i)[0]==2)==(locked==1))]
        assert widget(0)==len(targets)
        for j,item in enumerate(targets):
            assert gallery_objects[widget(44+5*j)-1]==(944,item)
            assert gallery_objects[widget(43+5*j)-1][0]==913
press(6)
assert slots[0,1959]==0
press(6)
assert slots[0,1959]==1
press(6)
assert slots[0,1959]==2
press(20)
assert slots[0,1952]==0 and slots[0,1959]==1
arm_items[gear_ids['steel_shield'],92]=0
arm_bag[11]=(gear_ids['steel_shield'],0)
slots[0,9999]=1400
arm('view_load')
assert widget(0)==2 and widget(41)==10 and widget(46)==11
arm('view_hover',widget(43),0)
assert gallery_events[-1]==(972,gear_ids['steel_shield'],29)
arm('view_hover',widget(48),0)
arm('view_hover',widget(43),1)
assert gallery_events[-1][:2]==(970,gear_ids['steel_shield'])
arm('view_hover',widget(48),1)
assert gallery_events[-1][0]==971
press(43)
assert slots[0,1956]==10 and slots[0,1957]==29 and gallery_visible[widget(14)]
press(14)
assert widget(3)==0 and arm_bag[10]==(gear_ids['steel_shield'],29)
press(16)
assert widget(3)==-1 and arm_bag[10]==(gear_ids['steel_shield'],29)
press(14)
press(48)
assert widget(3)==-1 and slots[0,1956]==11
press(13)
press(15)
press(15)
assert slots[0,9999]==700 and arm_bag[11]==(gear_ids['steel_shield'],0) and status_arm(gear_ids['steel_shield'])[0]==3
arm('view_load')
assert widget(0)==0
arm_items[gear_ids['steel_shield'],92]=0
arm('view_load')
press(48)
press(14)
press(15)
assert arm_bag[10]==(gear_ids['steel_shield'],29) and arm_bag[11]==(-1,0) and status_arm(gear_ids['steel_shield'])[0]==3
press(5)
assert gallery_events[-1][:2]==(902,0)
for lang in ('cns','cnt'):
    for file,n in [('game_menus',3),('game_strings',18)]:
        rows=[line.split('|',1) for line in Path('languages',lang,file+'.csv').read_text('utf8').splitlines() if '_cc_gallery_' in line]
        assert len(rows)==len(dict(rows))==n
        for key,value in rows:
            source=menus if file=='game_menus' else Path('strings.txt').read_text('latin1')
            line=source.split(key+' ',1)[1].splitlines()[0].split(' mno_')[0]
            assert sorted(re.findall(r'{[^}]+}',value))==sorted(re.findall(r'{[^}]+}',line)),key
print('Armoury gallery: town entry, all icons, hover modifiers, selection, cancellation and research passed')

# 5.5D. Execute slot buttons and naming, then rebuild a freshly cleared template.
assert troop_ids[1159:1172]==['trp_cc_label_%02d'%i for i in range(1,14)]
for screen,events in [('kit',['load','hover','pick']),('rename',['input','type'])]:
    start=next(i for i,line in enumerate(ui) if line.startswith('prsnt_cc_'+screen+' '))
    for j,event in enumerate(events,1):
        scripts['cc_arm_view_d_'+event]=parse(ui[start+j].split(maxsplit=1)[1])
def editor(k,*args):arm('view_d_'+k,*args)
def choose(slot,item):
    editor('pick',widget(20+slot))
    assert slots[0,1991]==slot
    editor('load')
    if not item:editor('pick',widget(6))
    else:
        row=next(40+5*j for j in range(widget(0)) if widget(40+5*j)==item)
        editor('pick',widget(row+3))
    assert slots[0,1980+slot]==item
g[town]=21
party[21,7]=0
assert private('open') and private('row0')
editor('load')
for part in range(9):
    editor('pick',widget(20+part))
    editor('load')
    kinds=range(2,11) if part<4 else [[12],[13],[15],[14],[1]][part-4]
    assert [widget(40+5*j) for j in range(widget(0))]==[i for i in sorted(catalogue)
        if arm_items[i,93] in kinds and status_arm(i)[0] in (1,3)]
choose(0,gear_ids['crossbow'])
choose(1,0)
before=[slots[0,j] for j in range(2000,2012)]
def rejected(code):
    private('save')
    assert g[R+42]==code,(g[R+42],code)
    assert [slots[0,j] for j in range(2000,2012)]==before
rejected(4)
choose(0,0)
rejected(5)
slots[0,1980]=215
rejected(1)
choose(0,gear_ids['crossbow'])
choose(1,273)
choose(8,215)
arm_items[gear_ids['crossbow'],95]=1
rejected(3)
arm_items[gear_ids['crossbow'],95]=0
slots[0,1944]=1
arm_items[215,94]=4
rejected(2)
arm_items[215,94]=3
editor('input')
editor('type',widget(6))
assert slots[0,1990]==0
draft_strings[0]='Test troop'
editor('type',widget(5))
editor('type',widget(6))
assert private('save') and g[R+42]==0
assert draft_names[1159]==draft_names[1172]=='Test troop'
assert private_group[1172]==4 and 215 in private_kit[1172]
saved=list(private_kit[1172])
assert private('row0')
editor('input')
editor('type',widget(7))
assert slots[0,1990]==0
editor('load')
choose(8,0)
assert private('cancel') and private('row0')
assert slots[0,1988]==215 and slots[0,1990]==1
private_kit[1172]=[-1]*64
draft_names[1172]=''
private('map')
assert private_kit[1172]==saved and draft_names[1172]=='Test troop'
editor('load')
choose(8,0)
assert private('save') and private_group[1172]==1 and 215 not in private_kit[1172]
for lang in ('cns','cnt'):
    for file,n in [('game_menus',2),('game_strings',25)]:
        rows=[line.split('|',1) for line in Path('languages',lang,file+'.csv').read_text('utf8').splitlines() if '_cc_kit_' in line]
        assert len(rows)==len(dict(rows))==n
        for key,value in rows:
            source=menus if file=='game_menus' else Path('strings.txt').read_text('latin1')
            line=source.split(key+' ',1)[1].splitlines()[0].split(' mno_')[0]
            assert sorted(re.findall(r'{[^}]+}',value))==sorted(re.findall(r'{[^}]+}',line)),key
print('Private kit: nine slots, pair checks, riding, names, cancellation and reconstruction passed')

# 5.5D2. Verify native levels as well as the displayed budget.
levels=[int(troop_rows[i+2].split()[-1]) for i,r in enumerate(troop_rows) if r.startswith(b'trp_')]
for base,level in zip(bases,(15,22,29,36)):
    assert levels[base:base+12]==[level]*12
    assert upgrade_edges[base:base+12]==[(0,0)]*12
assert private('open') and private('row0')
slots[0,1991]=0
editor('load')
for kind in range(1,11):
    editor('pick',widget(30+kind-1))
    editor('load')
    assert slots[0,2165]==kind-1
    assert [widget(40+5*j) for j in range(widget(0))]==[i for i in sorted(catalogue)
        if 2<=arm_items[i,93]<=10 and (kind==1 or arm_items[i,93]==kind) and status_arm(i)[0] in (1,3)]
    for j in range(widget(0)):
        if widget(40+5*j)==gear_ids['crossbow']:
            editor('hover',widget(43+5*j),0)
            assert g[R+38]==8 and gallery_visible[widget(19)] and not gallery_visible[widget(18)]
            editor('hover',widget(43+5*j),1)
            assert not gallery_visible[widget(19)] and gallery_visible[widget(18)]
start=next(i for i,line in enumerate(ui) if line.startswith('prsnt_cc_train '))
for j,event in enumerate(('stats','adjust'),1):
    scripts['cc_arm_view_d_'+event]=parse(ui[start+j].split(maxsplit=1)[1])
editor('stats')
def change(handle,n=1):
    for _ in range(n):editor('adjust',widget(handle))
    editor('stats')
change(6)
assert [g[R+j] for j in range(30,36)]==[15,15,300,5,4,160]
for i in range(15):
    change(11+i*2)
    assert slots[0,2150+i]==(1 if i<9 else 70)
change(6)
change(11,6)
change(23,6)
assert slots[0,2150]==5 and slots[0,2156]==4
change(13,5)
change(15,3)
assert g[R+31]==0 and slots[0,2152]==1
for h in (29,31,33,35):change(h,11)
assert [slots[0,2159+i] for i in range(6)]==[160,160,160,60,60,60]
for grade in (2,3,4):
    assert private('tier')
    editor('stats')
    assert g[R+30]==8+7*grade and g[R+31]==7*(grade-1)
change(11,3)
change(29,18)
assert private('save') and g[R+42]==0
assert private_stats[1196,2170,36]==8 and private_stats[1196,2176,0]==340
assert private('row0') and private('tier') and private('save')
assert g[R+42]==6 and slots[0,1902]==4
assert private('cancel') and private('row0')
assert slots[0,2150]==8 and slots[0,2159]==340
private_stats.clear()
private('map')
assert private_stats[1196,2170,36]==8 and private_stats[1196,2176,0]==340
for lang in ('cns','cnt'):
    for file,n in [('game_menus',1),('game_strings',38)]:
        rows=[line.split('|',1) for line in Path('languages',lang,file+'.csv').read_text('utf8').splitlines() if '_cc_train_' in line]
        assert len(rows)==len(dict(rows))==n
        for key,value in rows:
            source=menus if file=='game_menus' else Path('strings.txt').read_text('latin1')
            line=source.split(key+' ',1)[1].splitlines()[0].split(' mno_')[0]
            assert sorted(re.findall(r'{[^}]+}',value))==sorted(re.findall(r'{[^}]+}',line)),key
print('Training: 48 native levels, budgets, caps, downgrades, class filters and requirements passed')

# Execute the actual extra-line reservation block in game_get_item_extra_text.
ops,blocks=parse(lines[lines.index('game_get_item_extra_text -1')+1])
start=next(i for i,(op,a) in enumerate(ops) if op==903+(1<<30))-1
fragment=ops[:3]+ops[start-1:blocks[start][-1]+1]
scripts['cc_arm_tooltip']=parse(str(len(fragment))+' '+' '.join(
    str(v) for op,a in fragment for v in [op,len(a)]+a))
labels=[x.split()[0] for x in Path('strings.txt').read_text('latin1').splitlines() if x.startswith('str_')]
screens=[x.split()[0] for x in ui if x.startswith('prsnt_')]
assert [specs[i] for i in (gear_ids['plate_armor'],gear_ids['war_bow'],gear_ids['javelin'],225)]==[(13,9),(8,5),(10,1),(1,4)]
for screen in ('prsnt_cc_arm_gallery','prsnt_cc_kit'):
    active_grid=screens.index(screen)
    for i in catalogue:
        kind,required=specs[i]
        assert (arm_items[i,93],arm_items[i,94])==(kind,required)
        expected=0 if not required else kind if kind in (1,7,8,10) else 2
        result_lines=[]
        arm('tooltip',i,0,0)
        arm('tooltip',i,1,0)
        assert len(result_lines)==1 and labels[result_lines[0]]=='str_cc_train_need'+str(expected)
        assert g[R+38]==required
active_grid=-1
result_lines=[]
arm('tooltip',gear_ids['plate_armor'],0,0)
assert not result_lines
print('Native tooltips: all catalogue requirements in both grids, ordinary screens unaffected')

# 5.5E. Read the released base prices, not the mock bag research prices.
scripts['cc_cost_detail']=parse(menus.split('menu_cc_cost_detail ',1)[1].splitlines()[0].split(' none ')[1])
for lang in ('cns','cnt'):
    for file,n in [('game_menus',4),('game_strings',1)]:
        rows=[line.split('|',1) for line in Path('languages',lang,file+'.csv').read_text('utf8').splitlines() if '_cc_cost_' in line]
        assert len(rows)==len(dict(rows))==n
        for key,value in rows:
            source=menus if file=='game_menus' else Path('strings.txt').read_text('latin1')
            line=source.split(key+' ',1)[1].splitlines()[0].split(' mno_')[0]
            assert sorted(re.findall(r'{[^}]+}',value))==sorted(re.findall(r'{[^}]+}',line)),key
for key,target in [('open','cc_cost_detail'),('back','cc_private_edit')]:
    assert menu_ops('mno_cc_cost_'+key)[0][-1][1][0]%(1<<56)==next(i for i,s in enumerate(
        x for x in menus.splitlines() if x.startswith('menu_')) if s.startswith('menu_'+target+' '))
def quote_regs(*ids):return tuple(g[R+i] for i in ids)
def gear(items):
    for j,v in enumerate(items):slots[0,1980+j]=v
def quote_state():
    return ({k:v for k,v in slots.items() if v},repr(cost_stacks),repr(private_kit),tuple(arm_bag))
def quote():
    before=quote_state()
    private('edit')
    snapshot=quote_regs(*range(44,64))
    run('cc_cost_detail')
    assert snapshot==quote_regs(*range(44,64)) and before==quote_state()
for site in range(21,124):party[site,7]=0 if site in (21,50) else 300
basic=[gear_ids['sword_medieval_a'],gear_ids['tab_shield_heater_cav_a'],0,0,gear_ids['leather_cap'],gear_ids['leather_jerkin'],0,291,0]
archer=[gear_ids['crossbow'],273,gear_ids['sword_medieval_a'],gear_ids['tab_shield_heater_cav_a'],gear_ids['norman_helmet'],gear_ids['mail_shirt'],0,298,0]
knight=[gear_ids['lance'],gear_ids['sword_medieval_a'],gear_ids['tab_shield_heater_cav_a'],0,gear_ids['norman_helmet'],gear_ids['plate_armor'],0,298,225]
for step,(fee,points,home,foot,horsepay) in enumerate([(60,1,6,7,13),(130,2,12,16,26),(260,3,20,26,42),(520,6,30,39,65)]):
    slots[0,1944]=step+1
    for kit_items,value,field in [(basic,796,foot),(archer,3595,foot),(knight,10943,horsepay)]:
        gear(kit_items)
        for site,capacity in [(21,24),(50,12)]:
            g[town]=site
            quote()
            hire=fee+value//20
            assert quote_regs(40,41,44,45,46,47,48,49)==(value,value//20,fee,points,hire,field,home,7)
            assert quote_regs(52,53,54,57)==(0,1,1,0)
            assert quote_regs(59,60,61,62,63)==(capacity,capacity//points,capacity//points*hire,36//points,36//points*hire)
# The saved grade 36 template remains the source for the active roster.
gear(basic)
slots[0,1944]=4
assert private('save') and g[R+42]==0
assert private('row0')
cost_stacks={0:[(1196,30,4),(1197,10,0)],21:[(1196,50,0)],50:[(1196,20,1)],22:[(1196,99,0)],124:[(1196,12,0)]}
quote()
assert quote_regs(50,51,52,55,56,57,58)==(30,70,100,0,0,0,30*39+70*30)
assert not private('tier') and slots[0,1944]==4
slots[0,1944]=1
private('save')
assert slots[0,1902]==4
slots[0,1944]=4
gear([gear_ids['tab_shield_heater_cav_a'],gear_ids['sword_medieval_a']]+basic[2:])
quote()
assert quote_regs(55,57)==(0,0)
slots[0,1982]=gear_ids['sword_medieval_a']
quote()
assert quote_regs(55,56,57)==(163,8,800)
gear(knight)
quote()
assert quote_regs(55,56,57,58)==(10943-163-229,527,52700,30*65+70*30)
party[21,7]=300
cost_leadership=0
quote()
assert quote_regs(47,51,52,53,54,57,62)==(100,20,50,0,1,26350,2)
slots[0,2009],slots[0,1900],slots[0,1901]=0,1,1
gear(basic)
quote()
assert quote_regs(55,57)==(0,0)
print('Private quotes: documented prices, wages, capacity, roster locks, equipment multiplicity and read-only checks passed')

# Saving must recheck the current bill and commit only after payment.
slots[0,1982]=gear_ids['sword_medieval_a']
slots[0,9999]=399
assert private('save') and quote_regs(42,57)==(0,400)
assert slots[0,9999]==399 and slots[0,2009]==0
slots[0,9999]=400
assert private('save') and slots[0,9999]==0 and slots[0,2002]==gear_ids['sword_medieval_a']
assert private('save') and slots[0,9999]==0 and g[R+57]==0
for lang in ('cns','cnt'):
    for file,compiled,count in [('game_strings',Path('strings.txt').read_text('latin1'),23),('game_menus',menus,1)]:
        rows=[s.split('|',1) for s in Path('languages',lang,file+'.csv').read_text('utf8').splitlines() if '_cc_hire_' in s]
        assert len(rows)==len(dict(rows))==count
        for key,label in rows:
            line=compiled.split(key+' ',1)[1].splitlines()[0].split(' mno_')[0]
            assert sorted(re.findall(r'{[^}]+}',label))==sorted(re.findall(r'{[^}]+}',line)),key

# 5.5F. Exercise compiled orders, real vs manual report, constrained cash and local capacity.
party[21,7]=0
cost_stacks={}
for i,u in enumerate([1172,1148,1186,1199]):
    slots[0,1900+i*3],slots[0,1901+i*3],slots[0,1902+i*3]=1,1,i+1
    slots[0,2215+i*16]=1
    for j,v in enumerate(basic+[1]):slots[0,2000+i*12+j]=v
    run('cc_hire_info',i)
    assert quote_regs(13,14,15,16)==(u,15+7*i,[1,2,3,6][i],[99,169,299,559][i])
    for mount_item in (225,0):
        slots[0,2008+i*12]=mount_item
        run('cc_hire_mount',u)
        assert g[R+17]==int(bool(mount_item))
scripts['cc_arm_view_hire_open']=menu_ops('mno_cc_hire_open')
start=next(i for i,line in enumerate(ui) if line.startswith('prsnt_cc_hire '))
for j,event in enumerate(('load','click'),1):
    scripts['cc_arm_view_hire_'+event]=parse(ui[start+j].split(maxsplit=1)[1])
def plan(site,buttons):
    g[town]=site
    run('cc_arm_view_hire_open')
    for button in buttons:
        run('cc_arm_view_hire_load')
        run('cc_arm_view_hire_click',widget(button))
plan(21,[11]*6+[6])
plan(21,[7,5])
plan(50,[17]*3+[11]*3+[6])
assert party[21,800]==6 and party[50,803]==2 and party[50,812]==5
actual,pay=map(global_id,['g_apply_budget_report_to_gold','g_next_pay_time'])
hire_limit=100
def settle(cash):
    run('cc_hire_week',cash)
    return quote_regs(10,11,12)
g[actual],g[pay]=0,336
def forecast(cash):
    before=({k:v for k,v in party.items() if v},quote_state())
    run('cc_hire_preview',cash)
    assert before==({k:v for k,v in party.items() if v},quote_state())
    return quote_regs(10,11,12)
assert forecast(9999)==(1712,8,11)
assert forecast(1217)==(1217,3,11)
assert forecast(98)==forecast(-1)==(0,0,11)
assert settle(9999)==(0,0,0) and not cost_stacks
g[actual]=1
assert settle(1217)==(1217,3,11)
assert cost_stacks=={50:[(1199,2,0)],21:[(1172,1,0)]}
assert party[50,814]==12 and party[50,818]==2 and party[21,813]==99
assert forecast(9999)==(1712,8,11)
assert settle(9999)==(0,0,0) and party[50,818]==2
g[pay]+=168
assert settle(9999)==(1712,8,11)
g[pay]+=168
hire_limit=1
assert settle(9999)==(757,3,11) and party[50,814]==7
g[pay]+=168
assert settle(-1)==(0,0,11) and party[50,813]==0
party[50,7]=300
run('cc_hire_cleanup')
assert not any(party[50,k] for k in range(800,828)) and party[21,812]==6
party[21,7]=300
g[pay]+=168
assert forecast(9999)==(0,0,0)
assert settle(9999)==(0,0,0) and slots[0,1900]==1 and not party[21,812]
print('Weekly private plans: UI, high grades first, mixed capacity, partial delivery, duplicate pay and lost holdings passed')
# 5.6B. Interpret compiled scripts with a 100-man ideal size, never the engine.
slots.clear()
party.clear()
cost_stacks={}
use_stacks=False
realm.update({255+i:23+i for i in range(6)})
realm.update({381+i:3 for i in range(6)})
realm.update({t:23+(t-261)//20 for t in range(261,381)})
for i in range(6):
    fac[23+i,11]=255+i
    party[21+i,7]=255+i
    party[50+i,7]=255+i
    slots[255+i,7]=1200
run('cc_ret_init')
eligible=[t for t in range(255,387) if slots[t,2416]]
assert len(eligible)==30
assert {slots[t,2410] for t in eligible} | {slots[t,2411] for t in eligible if slots[t,2411]} == set(range(1208,1235))
initial={t:slots[t,2419] for t in eligible}
run('cc_ret_init')
assert initial=={t:slots[t,2419] for t in eligible}
assert all(initial[t]==0 for t in range(381,387))
for i,owner in enumerate([0,124,50,21,21,21]):
    party.clear()
    if owner: party[owner,7]=255
    if i==4: party[50,7]=255
    if i==5: party[22,7]=255
    run('cc_ret_cap',255)
    assert regval(0)==[30,32,36,40,45,50][i]
party.clear()
run('cc_ret_cap',261)
assert regval(0)==0
slots[267,7]=1000
run('cc_ret_cap',267)
assert regval(0)==22
party[21,7]=party[22,7]=267
run('cc_ret_cap',267)
assert regval(0)==30
for a in eligible:
    if slots[a,2416]!=3 or slots[a,2417]!=a: continue
    b=slots[a,2418]
    party.clear()
    party[21,7]=a
    slots[a,7]=1200
    run('cc_ret_cap',a)
    first,total=regval(0),regval(1)
    run('cc_ret_cap',b)
    assert first+regval(0)==total and min(first,regval(0))*10>=total*3
    assert slots[a,2410]==slots[b,2410]
    assert 0.5*slots[a,2414]-0.5 <= initial[a]+initial[b] <= 0.75*slots[a,2414]+0.5
for t in eligible:
    p=900+t
    slots[t,10]=p
    leaders[p]=t
    sides[p]=realm[t]
    size[p]=1
    money=slots[t,11]
    run('cc_ret_issue',t,p)
    assert size[p]==initial[t]+1 and slots[t,11]==money
    run('cc_ret_status',t)
    assert regval(41)==initial[t]
    if t>=381: continue
    assert slots[t,2420]==1
    if slots[t,2411]:
        assert len(cost_stacks[p])==2
        assert abs(cost_stacks[p][0][1]-initial[t]*slots[t,2412]/slots[t,2413])<=0.5
    size[p]=1
    cost_stacks[p]=[]
    realm[t]=23
    run('cc_ret_issue',t,p)
    assert size[p]==1
slots[255,2420]=0
size[1155]=98
run('cc_ret_issue',255,1155)
assert size[1155]==100
cost_stacks[1155][0]=(slots[255,2410],2,2)
run('cc_ret_status',255)
assert regval(41)==2
leaders[1155]=261
run('cc_ret_status',255)
assert regval(41)==0
def calls_in(script):
    return [names[a[0]%(1<<56)] for op,a in parse(lines[lines.index(script+' -1')+1])[0] if op==1 and a[0]>>56==13]
start_calls=calls_in('game_start')
spawn_calls=calls_in('create_kingdom_hero_party')
assert start_calls.index('cc_ret_init')<start_calls.index('create_kingdom_hero_party')
assert spawn_calls.count('cc_ret_issue')==1 and spawn_calls.index('cc_ret_issue')<spawn_calls.index('hire_men_to_kingdom_hero_party')
assert 'cc_ret_issue' not in calls_in('hire_men_to_kingdom_hero_party')
print('Noble companies: 30 owners, caps, family allocation, mixed rosters, wound counts, capacity and no duplicate grants passed')
# 5.6C. Real compiled recruitment/wage scripts, simulated party stacks and ideal size 100.
for script in ('calculate_weekly_party_wage','npc_get_troop_wage','game_get_join_cost'):
    scripts[script]=parse(lines[lines.index(script+' -1')+1])
close_calls=calls_in('calculate_hero_weekly_net_income_and_add_to_wealth')
assert close_calls[-2:]==['cc_ret_week','cc_week_close']
assert start_calls.count('cc_ret_classes')==1
paydate=global_id('g_next_pay_time')
ret_fail=set()
ret_town=opponent=-1
cost_stacks=stacks
def ret_setup(t=255,n=70):
    global ret_town,opponent
    ret_town=opponent=-1
    ret_fail.clear()
    slots.clear(); party.clear(); stacks.clear(); shelter.clear()
    g[paydate]=336
    for i in range(6):
        realm[255+i]=23+i
    run('cc_ret_init')
    slots[t,2420],slots[t,10],slots[t,8],slots[t,2],slots[t,11]=1,600,-1,2,1000000
    leaders[600]=t
    sides[600]=sides[21]=realm[t]
    party[600,0]=13
    party[21,7],party[21,0],party[21,54],party[21,49]=t,3,-1,10000
    stacks[600]=[[t,1,0],[50,n,0]]
    size[600]=1+n
    size[21]=0
    shelter[600]=21
    return slots[t,2410]
def ret_roll(t,n):
    slots[slots[t,2417],2422]=g[paydate]
    slots[t,2423]=n
    run('cc_ret_week',t)
u=ret_setup()
assert horse[u] and levels[u]==40
for home,at,rel,expected in [(255,21,0,4),(261,21,0,3),(261,21,-1,2),(255,-1,0,2)]:
    party[21,7],party[124,7],shelter[600],relations[23,23]=home,255,at,rel
    run('cc_ret_rate',255)
    assert regval(0)==expected
ret_town=21
run('cc_ret_rate',255)
assert regval(0)==4
for slot,bad in [(8,0),(2,0),(10,-1),(2420,0)]:
    saved=slots[255,slot]; slots[255,slot]=bad
    run('cc_ret_rate',255)
    assert not regval(0)
    slots[255,slot]=saved
ret_setup()
party[21,7]=-1
ret_roll(255,2)
assert slots[255,2427]==1 and slots[255,2424]==2 and size[600]==71
run('cc_ret_week',255)
assert slots[255,2424]==2
g[paydate]+=168
ret_roll(255,2)
assert slots[255,2424]==0 and size[600]==72 and slots[255,2428]==1
price=((45**2+40)//5)*3//2
assert slots[255,2429]==slots[255,1621]==price and slots[255,11]==1000000-price
run('cc_ret_week',255)
assert (slots[255,2432],slots[255,2433])==(1,price)
run('cc_week_close',255,0,0)
assert slots[255,1624]==price and slots[255,1621]==0
ret_setup()
party[21,7]=261; party[124,7]=255
ret_roll(255,3)
assert (slots[255,2428],slots[255,2424])==(2,1)
ret_setup(n=59)
ret_roll(255,3)
assert size[600]==60 and slots[255,2425]==3
g[paydate]+=168
slots[255,8]=0
ret_roll(255,3)
assert slots[255,2426]==3 and slots[255,2425]==0
g[paydate]+=168
ret_roll(255,3)
assert not slots[255,2426] and not slots[255,2425]
ret_setup(n=60)
stacks[21]=[[50,20,0]];size[21]=20
run('npc_get_troop_wage',50,600)
raw=regval(0)*60
run('npc_get_troop_wage',u,600)
raw+=regval(0)
run('calculate_weekly_party_wage',21)
reserve=2*(raw*75//100+regval(0))
slots[255,11]=reserve+price-1
run('cc_ret_buy',255,600,u)
assert regval(0)==0 and size[600]==61
slots[255,11]+=1
ret_roll(255,3)
assert slots[255,11]==reserve and slots[255,2428]==1 and slots[255,2425]==2
ret_setup(n=99)
stacks[600]=[[255,1,0],[50,2,2],[51,97,0]]
ret_roll(255,2)
assert size[600]==100 and stacks[21]==[[51,2,0]] and slots[255,2430]==2
assert stacks[600][1]==[50,2,2] and slots[255,1621]==2*price
for block in ('full','poor','siege','foreign','combat','dest_failure','remove_failure','army_failure'):
    ret_setup(n=99)
    if block=='full': size[21]=100
    if block=='poor': party[21,49]=-1
    if block=='siege': party[21,54]=700
    if block=='foreign': party[21,7]=261
    if block=='combat': opponent=742
    if block=='dest_failure':ret_fail.add((1610,21))
    if block=='remove_failure':ret_fail.add((1615,600))
    if block=='army_failure':ret_fail.add((1610,600))
    ret_roll(255,3)
    assert stacks[600]==[[255,1,0],[50,99,0]] and not stacks[21],block
    assert slots[255,11]==1000000 and not slots[255,1621],block
ret_setup(260)
first,second=slots[260,2410],slots[260,2411]
stacks[600].append([first,4,4]); size[600]+=4
ret_roll(260,2)
assert stacks[600][-1]==[second,2,0]
ret_setup(263)
for date in range(400,440):
    run('cc_ret_quota',275,date)
    right=regval(0)
    run('cc_ret_quota',263,date)
    assert 3<=regval(0)+right<=5
    run('cc_ret_quota',275,date)
    assert right==regval(0)
slots[275,10]=601; leaders[601]=275; sides[601]=23; size[601]=41
stacks[601]=[[275,1,0],[slots[263,2410],40,20]]
ret_roll(263,3)
assert not slots[263,2428] and not slots[263,2425]
# Losing the last fief overrides even an attached friendly fort. Do not count prisoners.
ret_setup()
party[21,7]=261
prisoners[600]=[[u,40]]
ret_roll(255,1)
assert slots[255,2427]==1 and slots[255,2424]==1
ret_setup()
stacks[600].append([u,40,40]); size[600]+=40
slots[255,2424]=slots[255,2425]=2
ret_roll(255,3)
assert size[600]==111 and slots[255,2424]==slots[255,2425]==0
ret_setup()
shelter[600]=-1
ret_roll(255,3)
assert size[600]==72 and slots[255,2424]==2
ret_setup(n=99)
stacks[600]=[[255,1,0],[50,99,99]]
ret_roll(255,2)
assert size[600]==100 and not stacks[21] and not slots[255,2428]
for t in eligible:
    unit=slots[t,2410]
    base={40:1,36:2,32:3,30:4}[levels[unit]]
    run('cc_ret_quota',t,9000)
    a,b=slots[t,2417],slots[t,2418]
    roll=slots[a,2423]+(slots[b,2423] if b else 0)
    assert base<=roll<=base+2
print('Weekly retinues: rates, fractional carry, expiry, family rolls, partial cost, reserve, replacement and rollback passed')
# 5.6D. Transfer before the faction write. A second transfer must not resnapshot.
g[global_id('cc_initialized')]=1
for a in eligible:
    if slots[a,2416]!=3 or slots[a,2417]!=a: continue
    b=slots[a,2418]
    realm[a]=realm[b]=23
    ret_setup(a)
    slots[b,1210]=23
    run('cc_ret_cap',a)
    left,total=regval(0),regval(1)
    run('cc_record_transfer',b,24,2)
    realm[b]=24
    assert (slots[a,2431],slots[b,2431])==(left,total-left)
    party[21,7]=261
    slots[b,7]=1000
    run('cc_ret_align',a,2)
    realm[a]=2
    run('cc_ret_align',b,2)
    realm[b]=2
    run('cc_ret_cap',b)
    assert (regval(0),regval(1),regval(2))==(total-left,total,left)
    run('cc_ret_align',a,17)
    realm[a]=17
    run('cc_ret_align',b,17)
    realm[b]=17
    run('cc_ret_cap',a)
    assert slots[a,2431]==slots[b,2431]==0 and regval(1)==slots[a,2414]<total
    assert slots[a,2420]==1 and stacks[600]==[[a,1,0],[50,70,0]]
a,b=263,275
realm[a]=realm[b]=23
unit=ret_setup(a)
slots[b,10]=601
leaders[601]=b
size[601]=41
stacks[601]=[[b,1,0],[unit,40,20]]
run('cc_ret_room',a)
assert regval(0)<=0
realm[b]=24  # Direct switch, picked up by weekly reconciliation
ret_roll(a,3)
assert slots[a,2431]>0 and slots[a,2428]==3 and slots[a,2429]>0
assert stacks[601]==[[b,1,0],[unit,40,20]] and slots[b,11]==0
before=(size[600],slots[a,11],slots[a,2422],slots[a,2423])
run('cc_ret_align',b,23)
realm[b]=23
run('cc_ret_week',a)
assert before==(size[600],slots[a,11],slots[a,2422],slots[a,2423])
run('cc_ret_room',a)
assert regval(0)<=0 and not slots[a,2431] and not slots[b,2431]
print('Eight families: split caps, exile, rebel reunion, isolated costs, retained overstrength and weekly guard passed')
# 5.6E. Party capacity is checked after the player has received the claimant.
assert 'cc_ret_reserve' in calls_in('cc_found')
assert spawn_calls.index('cc_ret_join')<spawn_calls.index('cc_ret_issue')
assert str((13<<56)+names.index('cc_ret_join')).encode() in Path('conversation.txt').read_bytes()
def oath_setup(t):
    ret_setup(t,0)
    slots[t,2420]=0
    sides[0]=16
    stacks[0]=[[0,1,0],[t,1,0]]
    size[0]=2
    slots[0,7]=900
    slots[t,1621]=0
    run('game_get_join_cost',slots[t,2410])
    return regval(0)
for t in range(381,387):
    for guard_room,afford,num in [(100,100,15),(4,12,4),(20,3,3),(0,50,0),(40,0,0)]:
        fee=oath_setup(t)
        slots[t,11]=afford*fee
        run('cc_ret_join',t,0)
        assert size[0]==2+num and slots[t,2420]==1,(t,size[0],num)
        assert slots[t,11]==(afford-num)*fee and slots[t,1621]==num*fee
        if slots[t,2411] and num>=2:
            assert [v[1] for v in stacks[0][2:]]==[(num+1)//2,num//2]
        run('cc_ret_join',t,0)
        run('cc_ret_reserve',t,4,15)
        run('cc_ret_join',t,600)
        assert size[0]==2+num and size[600]==1 and not slots[t,2419]
    for reason,support,want in [(4,5,12),(4,20,25),(5,5,10),(5,13,16)]:
        fee=oath_setup(t)
        run('cc_ret_reserve',t,reason,support)
        run('cc_ret_reserve',t,4,20)
        assert slots[t,2419]==want
        run('cc_ret_issue',t,600)
        assert size[600]==1 and not slots[t,2420]
        run('cc_ret_cap',t)
        want=min(want,regval(0))
        run('cc_ret_join',t,600)
        run('cc_ret_join',t,600)
        assert size[600]==1+want and slots[t,11]==1000000-fee*want
        assert slots[t,2420] and not slots[t,2419]
        run('cc_ret_rate',t)
        assert regval(0)==4
    bank=23+t-381
    oath_setup(t)
    fac[bank,422],fac[bank,425]=t,13
    for money in (0,15000,1000000):
        run('cc_ret_muster',bank,1495,money)
        seats,mix,men,invoice,missing,pay,ratio=[regval(i) for i in (29,31,32,33,34,35,36)]
        assert not slots[t,2420] and slots[t,11]==1000000
        assert 0<=seats<=16 and (men-seats)%20==0 and ratio>=130
        if not money: assert seats==0 and missing>0
        if money==1000000: assert seats==16 and not missing
        packs=(men-seats)//20
        run('cc_muster_pack',bank,mix//10)
        price,power,wage=[regval(i)*packs for i in range(3)]
        run('cc_budget_unit',slots[t,2410],seats)
        assert invoice==price+regval(0) and pay==2*(wage+regval(2))
        assert ratio==(power+regval(1))*100//1495
    slots[t,2420]=1
    run('cc_ret_muster',bank,1495,1000000)
    assert not regval(29)
print('Six claimants: oath, paid civil/land muster, capacity, succession, strength, invoice, advance wages and no repeat passed')
# 5.6F. Distinct rosters even for one troop in the same party. Simulate short writes.
transfer_limits={}
def total_units(u):
    return (sum(row[1] for rows in stacks.values() for row in rows if row[0]==u)
            +sum(n for rows in prisoners.values() for t,n in rows if t==u))
for u in range(1208,1235):
    for op,src,dst,remove,add in [('rescue',601,0,1615,1610),('capture',601,0,1616,1611),
                                  ('convert',0,0,1616,1610),('convert',600,600,1616,1610)]:
        for limit_remove,limit_add in [(0,5),(2,5),(5,0),(5,1),(5,5)]:
            transfer_limits={remove:limit_remove,add:limit_add}
            stacks.clear(); prisoners.clear()
            stacks[src]=[[u,5,0]]
            prisoners[src]=[[u,5]]
            guard_room=3
            run('cc_ret_'+op,src,dst,u,8)
            moved=min(limit_remove,limit_add,3 if op=='convert' and not dst else 5)
            assert regval(0)==moved and total_units(u)==10,(u,op,moved,regval(0))
            dest=(prisoners if op=='capture' else stacks).get(dst,[])
            assert sum(r[1] for r in dest)==moved+(5 if src==dst else 0)
            if moved==5:
                run('cc_ret_'+op,src,dst,u,8)
                assert regval(0)==0 and total_units(u)==10
transfer_limits={}
ret_setup(260)
a,b=slots[260,2410],slots[260,2411]
stacks[0]=[[0,1,0],[a,6,2],[b,3,1],[1207,5,2]]
prisoners[0]=[[a,4],[b,1]]
for p in range(21,124): party[p,7]=261
party[21,7]=party[50,7]=0
stacks[21]=[[a,4,2]]
stacks[50]=[[b,5,0]]
stacks[22]=[[b,33,0]]
run('cc_ret_player',260)
assert [regval(i) for i in range(50,54)]==[9,3,5,9]
run('cc_ret_status',260)
assert regval(41)==0
# Return rescued soldiers to their own leader. Overstrength must survive a pay cycle.
stacks[600].append([a,30,12])
size[600]+=30
prisoners[600]=[[b,20]]
run('cc_ret_status',260)
assert regval(41)==30
run('cc_ret_convert',600,600,b,20)
size[600]+=20
run('cc_ret_status',260)
assert regval(41)==50 and regval(40)<50
ret_roll(260,3)
assert not slots[260,2428] and stacks[600][-2:]==[[a,30,12],[b,20,0]]
# Existing village exchange: deploy healthy members only, recall within free capacity.
g[global_id('current_town')]=g[global_id('g_encountered_party')]=124
party[124,7]=0
guard_room=2
run('cc_guard_move',124,0,1,6)
assert regval(0)==4 and party[124,600]==4 and stacks[0][1]==[a,2,2]
run('cc_guard_move',124,1,0,5)
assert regval(0)==2 and party[124,600]==2 and stacks[0][1]==[a,4,2]
print('Retinue custody: 27 templates, short transfers, prisoners, wounds, returned excess, garrisons and village exchange passed')
# Ordinary player wages, leadership 5, no private training surcharge.
scripts['game_get_troop_wage']=parse(lines[lines.index('game_get_troop_wage -1')+1])
for u in range(1208,1235):
    run('game_get_troop_wage',u,0)
    wage=(levels[u]+3)**2//25
    if horse[u]: wage=wage*5//3
    assert regval(0)==wage*75//100, (u,regval(0),wage)
# A claimant can bridge a funding gap by replacing whole regular packs.
slots[381,2420]=slots[381,2419]=0
fac[23,422]=381
fac[23,425]=15
run('cc_muster_plan',23,1495,35615)
assert regval(33)==35616 and regval(34)==1
run('cc_ret_muster',23,1495,35615)
assert tuple(regval(i) for i in (29,32,33,34,36))==(18,258,35136,0,130)
print('Ordinary retinue wages and claimant funding threshold passed')
