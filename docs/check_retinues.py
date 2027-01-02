"""Read the shipped 5.6A templates, story links and mixed cheat grant (Python 3)."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read(name):
    return (root / name).read_text(encoding="utf-8-sig", errors="replace")


items = [s.split() for s in read("item_kinds1.txt").splitlines() if s.lstrip().startswith("itm_")]
ids = {row[0][4:]: i for i, row in enumerate(items)}
pike = items[ids["cc_guard_pike"]]
base = items[ids["awlpike_long"]]
assert pike[8:] == base[8:]
assert int(pike[6]) & 0x210000 == 0x200000  # two-handed, no merchandise
assert int(pike[7]) == int(base[7]) & ~0x0C000000  # both one-handed thrusts removed

rows = read("troops.txt").splitlines()
starts = [i for i, line in enumerate(rows) if line.startswith("trp_")]
menus = read("menus.txt")
events = read("presentations.txt").split("prsnt_troop_note ", 1)[1].splitlines()[3]
lamps = []
for key, level, wp, skills, gear in [
    ("hedge", 40, (280,350,60), (9,8,0,8,5,0,0), "cc_guard_pike military_pick military_hammer tab_shield_pavise_d"),
    ("lamp_m", 36, (270,100,350), (6,6,9,7,5,9,8), "jarid jarid sarranid_cavalry_sword tab_shield_small_round_c"),
    ("lamp_f", 36, (270,100,350), (6,6,9,7,5,9,8), "jarid jarid sarranid_cavalry_sword tab_shield_small_round_c"),
    ("greywall", 32, (270,100,190), (7,7,4,6,5,0,0), "sword_viking_3 one_handed_war_axe_b throwing_axes tab_shield_round_d"),
]:
    name = "trp_cc_" + key
    i = next(i for i in starts if rows[i].startswith(name + " "))
    troop = (5 << 56) + starts.index(i)
    head = rows[i].split()
    assert head[-2:] == ["0", "0"]
    assert int(rows[i+2].split()[-1]) == level
    prof = list(map(int, rows[i+3].split()))
    assert (prof[0], prof[2], prof[5]) == wp
    packed = sum(int(v) << (32*j) for j,v in enumerate(rows[i+4].split()))
    assert tuple((packed >> (4*j)) & 15 for j in (36,35,34,26,25,24,23)) == skills
    inv = list(map(int, rows[i+1].split()[::2]))
    for item in gear.split():
        inv.remove(ids[item])
    link = menus.split("mno_cc_inspect_" + key + " ", 1)[1].split(" . ", 1)[0]
    assert str(troop) in link and "900 1 " + str((21 << 56) + 47) in link
    if key.startswith("lamp"):
        lamps.append((int(head[4]), rows[i+1:i+5]))
        assert f"1610 3 {9 << 56} {troop} 10 " in events
    for lang in ("cns", "cnt"):
        for file, prefix in (("troops", name), ("game_menus", "mno_cc_inspect_" + key),
                             ("game_menus", "menu_cc_ret_" + key.split("_")[0]),
                             ("item_kinds", "itm_cc_guard_pike"), ("game_strings", "str_cc_lamp_pair")):
            assert read(f"languages/{lang}/{file}.csv").count("\n" + prefix + "|") == 1
assert lamps[0][0] ^ lamps[1][0] == 1 and lamps[0][1] == lamps[1][1]
import runpy
companies = runpy.run_path(str(root / "source/cc_retinues.py"))["companies"]
assert len(companies) == 22
seen = set()
for nation,key,owners,low,high,title,units,num,den in companies:
    assert len(units) in (1,2)
    first = (20*num+den//2)//den
    for index, unit in enumerate(units):
        name = "trp_cc_"+unit
        assert name not in seen
        seen.add(name)
        i = next(i for i in starts if rows[i].startswith(name+" "))
        troop = (5 << 56) + starts.index(i)
        assert rows[i].split()[-2:] == ["0","0"]
        assert int(rows[i+2].split()[-1]) in (30,32,36,40)
        assert str(troop) in menus.split("mno_cc_inspect_"+unit+" ",1)[1].split(" . ",1)[0]
        if len(units)==2:
            count = first if not index else 20-first
            assert f"1610 3 {9 << 56} {troop} {count} " in events
        for lang in ("cns","cnt"):
            for file,keys in (("troops",[name,name+"_pl"]),("game_menus",["menu_cc_ret_"+key,"mno_cc_ret_"+key,"mno_cc_inspect_"+unit])):
                text = read(f"languages/{lang}/{file}.csv")
                assert all(text.count("\n"+k+"|")==1 for k in keys)
assert len(seen)==27
print("Retinues: 27 templates, 22 stories, five mixed grants and both locales passed")
for lang in ("cns","cnt"):
    labels = dict(line.split("|",1) for line in read(f"languages/{lang}/game_menus.csv").splitlines() if "|" in line)
    for nation,key,owners,*rest in companies:
        story = labels["menu_cc_ret_"+key]
        assert story.count("{s50}")==int(len(owners)==2)
        assert all(story.count("{reg%d}"%i)==1 for i in range(50,54))
        assert "mno_cc_ret_test_captives" in labels
        assert all(story.count("{reg%d}"%i)==int(i<42 or len(owners)==2) for i in range(40,44))
        assert all(story.count("{reg%d}"%i)==int(i<47 or len(owners)==2) for i in range(44,50))
        assert "mno_cc_ret_realm%d"%nation in labels
for i in starts:
    if rows[i].split()[0] not in seen:
        continue
    flags = int(rows[i].split()[4])
    gear = [items[int(v)] for v in rows[i+1].split()[::2] if v!="-1"]
    item_flags = [int(it[4+2*int(it[3])]) for it in gear]
    if flags & 1024:
        assert any(f&255==1 for f in item_flags)
        assert not any(f&0x10000000 for f in item_flags)
    assert bool(flags&1)==rows[i].split()[0].endswith("_f")
print("Both story counters, gender flags and mounted equipment checks passed")
# These are default command groups, independent of the mounted wage flag.
script_lines = read("scripts.txt").splitlines()
commands = list(map(int,script_lines[script_lines.index("cc_ret_classes -1")+1].split()))
assert commands[1:4]==[1837,2,4]
expected={}
for j,i in enumerate(starts):
    name,flags=rows[i].split()[0],int(rows[i].split()[4])
    if flags&16 or (name not in seen and j>=180): continue
    if flags&0x01000000:
        gear=[items[int(v)] for v in rows[i+1].split()[::2] if v!="-1"]
        if any((int(it[4+2*int(it[3])])&255) in (8,9,10) for it in gear): expected[name]=4
        elif name in seen: expected[name]=2
    elif name in seen: expected[name]=int(name in ("trp_cc_whale","trp_cc_sheath","trp_cc_oak"))
assert expected["trp_khergit_veteran_horse_archer"]==expected["trp_khergit_horse_archer"]==4
assert commands[0]==1+len(expected)
for offset in range(5,len(commands),4):
    op,n,unit,group=commands[offset:offset+4]
    assert (op,n)==(1517,2)
    row=rows[starts[unit%(1<<56)]].split()
    assert expected.pop(row[0])==group
assert not expected
print("Command defaults passed for retinues and mounted ranged troops")

# 5.6G. The three removed unique pieces must not leave mismatched indices.
assert not {'black_armor','black_helmet','black_greaves'} & ids.keys()
for i in starts:
    inv={int(v) for v in rows[i+1].split()[::2] if v!='-1'}
    assert all(0<=v<len(items) for v in inv),rows[i]
    if rows[i].split()[0] in ('trp_dark_sniper','trp_dark_knight'):
        assert {ids[k] for k in ('coat_of_plates','iron_greaves','great_helmet')}<=inv
    if rows[i].startswith('trp_zendar_chest_2 '):
        assert inv=={ids[k] for k in ('plate_armor','warhorse_plate','heavy_warhorse_plate','tab_shield_pavise_e','steel_shield')}
for lang in ('cns','cnt'):
    def labels_for(file):
        return dict(s.split('|',1) for s in read('languages/'+lang+'/'+file+'.csv').splitlines() if '|' in s)
    stories=labels_for('game_menus')
    labels=labels_for('game_strings')
    assert len([k for k in labels if k.startswith('str_cc_rt_')])==48
    for _,key,owners,*_rest in companies:
        entry=stories['menu_cc_ret_'+key]
        assert labels['str_cc_rt_'+key]==entry.split('^')[0].split('　')[0]
        assert all(entry.count('{reg%d}'%j)==1 for j in range(54,54+4*len(owners)))
        assert entry.count('{s51}')==1 and entry.count('{s52}')==len(owners)-1
print('Report labels, story counters, troop inventory bounds and rare equipment pool passed')
