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
