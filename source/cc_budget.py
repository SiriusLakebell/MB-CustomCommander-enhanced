"""4.5F: read-only quotes. No random draws, temporary parties or campaign writes."""
from header_common import *
from header_operations import *
from module_constants import *
from module_party_templates import party_templates
from ID_troops import trp_mercenary_crossbowman, trp_mercenary_swordsman

# Largest remainders of the template midpoints, ties in template order.
def roster(nation, mixed):
    counts = {}
    for tier, seats in zip("abc", (8,5,3) if mixed else (11,6,3)):
        key = "kingdom_%d_reinforcements_%s" % (nation,tier)
        stacks, = [row[6] for row in party_templates if row[0] == key]
        weights = [seats*(row[1]+row[2]) for row in stacks]
        total = sum(row[1]+row[2] for row in stacks)
        base = [w//total for w in weights]
        for i in sorted(range(len(base)), key=lambda i: -(weights[i]%total))[:seats-sum(base)]:
            base[i] += 1
        for row,n in zip(stacks,base):
            counts[row[0]] = counts.get(row[0],0)+n
    if mixed:
        counts[trp_mercenary_crossbowman] = 2
        counts[trp_mercenary_swordsman] = 2
    assert sum(counts.values()) == 20
    return sorted((t,n) for t,n in counts.items() if n)

def quote_ops():
    ops = [(store_script_param,":realm",1),(store_script_param,":mix",2),
           (assign,":price",0),(assign,":power",0)]
    for nation in range(1,7):
        for mix in (0,1):
            ops += [(try_begin,), (eq,":realm","fac_kingdom_%d"%nation), (eq,":mix",mix)]
            for t,n in roster(nation,mix):
                ops += [(call_script,"script_cc_budget_unit",t,n),
                        (val_add,":price",reg0),(val_add,":power",reg1)]
            ops += [(try_end,)]
    return ops+[(assign,reg0,":price"),(assign,reg1,":power")]

budget_scripts = [
 ("cc_budget_unit", [
    (store_script_param,":t",1),(store_script_param,":n",2),
    (store_character_level,":lv",":t"),
    (store_add,":hire",":lv",5),(val_mul,":hire",":hire"),(val_add,":hire",40),(val_div,":hire",5),
    (store_add,":pay",":lv",3),(val_mul,":pay",":pay"),(val_div,":pay",25),
    (try_begin,), (troop_is_guarantee_horse,":t"),
      (val_mul,":hire",3),(val_div,":hire",2),(val_mul,":pay",5),(val_div,":pay",3),
    (try_end,),
    (try_begin,), (is_between,":t",mercenary_troops_begin,mercenary_troops_end),
      (val_mul,":pay",5),(val_div,":pay",4),
    (try_end,),
    (val_max,":pay",1),(store_mul,reg0,":pay",2),(val_add,reg0,":hire"),(val_mul,reg0,":n"),
    # Same non-hero strength as the siege decision, not the casualty calculation.
    (store_add,reg1,":lv",12),(val_mul,reg1,reg1),(val_div,reg1,100),(val_mul,reg1,":n"),
 ]),
 ("cc_budget_pack", quote_ops()),
 ("cc_budget_target", [
    (store_script_param,":bank",1),(store_script_param,":f",2),
    (assign,":occupier",-1),
    (try_begin,), (eq,":bank","fac_neutral"),
      # A mock defeat leaves the real map intact. Prefer an actual enemy as proxy.
      (assign,":best",0),
      (try_for_range,":other",commom_kingdoms_begin,commom_kingdoms_end),
        (neq,":other",":f"), (faction_slot_eq,":other",slot_faction_state,sfs_active),
        (assign,":rank",1), (store_relation,":rel",":other",":f"),
        (try_begin,), (lt,":rel",0), (assign,":rank",2), (try_end,),
        (gt,":rank",":best"), (assign,":best",":rank"), (assign,":occupier",":other"),
      (try_end,),
    (try_end,),
    (assign,reg45,-1),(assign,reg46,-1),(assign,reg47,-1),(assign,reg48,0),(assign,reg59,0),
    (assign,":best",0),
    (try_for_range,":p",castles_begin,walled_centers_end),
      (party_slot_eq,":p",slot_center_is_besieged_by,-1),
      (store_faction_of_party,":owner",":p"),
      (try_begin,), (eq,":owner",":f"), (assign,":owner",":occupier"), (try_end,),
      (is_between,":owner",kingdoms_begin,kingdoms_end),
      (faction_slot_eq,":owner",slot_faction_state,sfs_active),
      (call_script,"script_cc_return_position",":p",":f"), (assign,":zone",reg0),
      (ge,":zone",reg47),
      (call_script,"script_party_calculate_regular_strength",":p"), (assign,":power",reg0),
      (party_get_num_attached_parties,":n",":p"),
      (try_for_range,":i",0,":n"),
        (party_get_attached_party_with_rank,":party",":p",":i"),
        (party_is_active,":party"),
        (call_script,"script_party_calculate_regular_strength",":party"), (val_add,":power",reg0),
      (try_end,),
      (party_get_slot,":hard",":p",slot_center_siege_hardness),
      (val_add,":hard",100),(val_mul,":power",":hard"),(val_div,":power",100),(val_max,":power",1),
      (call_script,"script_faction_get_num_enemy_factions",":owner"), (assign,":wars",reg0),
      (store_mul,":cost",":power",100), (store_add,":pressure",":wars",10),
      (val_div,":cost",":pressure"),
      (this_or_next|gt,":zone",reg47), (lt,":cost",":best"),
      (assign,":best",":cost"), (assign,reg45,":p"), (assign,reg46,":owner"),
      (assign,reg47,":zone"),(assign,reg48,":power"),(assign,reg59,":wars"),
    (try_end,),
 ]),
 ("cc_budget_compare", [
    (store_script_param,":f",1),(store_script_param,":mix",2),
    (call_script,"script_cc_budget_pack",":f",":mix"),
    (assign,reg2,0),(assign,reg3,0),(assign,reg4,0),
    (try_begin,), (gt,reg0,0), (gt,reg1,0),
      (store_div,reg2,reg44,reg0),
      (try_begin,), (gt,reg48,0),
        (store_mul,reg3,reg2,reg1),(val_mul,reg3,100),(val_div,reg3,reg48),
        # Round up to whole packs at 150 percent of defense.
        (store_mul,reg4,reg48,3),(store_mul,":den",reg1,2),
        (val_add,reg4,":den"),(val_sub,reg4,1),(val_div,reg4,":den"),
        (val_mul,reg4,reg0),(val_sub,reg4,reg44),(val_max,reg4,0),
      (try_end,),
      (val_mul,reg2,20),
    (try_end,),
 ]),
 ("cc_budget", [
    (store_script_param,":bank",1),(store_script_param,":gift",2),(store_script_param,":aid",3),
    (faction_get_slot,":f",":bank",410),
    (assign,reg40,0),(assign,reg41,0),(assign,reg42,":gift"),(assign,reg43,0),
    (try_for_range,":t",lords_begin,lords_end),
      (store_add,":key",2600,":t"), (faction_get_slot,":role",":bank",":key"),
      (is_between,":role",1,3),
      (store_add,":key",1200,":t"), (faction_slot_ge,":bank",":key",0),
      (troop_get_slot,":cash",":t",slot_troop_wealth),(val_sub,":cash",1500),
      (val_mul,":cash",":role"), (val_div,":cash",4),(gt,":cash",0),
      (val_add,reg40,1),(val_add,reg41,":cash"),
    (try_end,),
    (call_script,"script_cc_budget_target",":bank",":f"),
    (assign,reg49,-1),(assign,reg61,0),
    (try_begin,), (gt,reg45,0),
      (try_for_range,":patron",commom_kingdoms_begin,commom_kingdoms_end),
        (neq,":patron",reg46),(neq,":patron",":f"),
        (faction_slot_eq,":patron",slot_faction_state,sfs_active),
        (store_relation,":rel",":patron",reg46),(lt,":rel",0),
        (faction_get_slot,":king",":patron",slot_faction_leader),(gt,":king",0),
        (troop_get_slot,":cash",":king",slot_troop_wealth),
        (val_sub,":cash",1500),(val_div,":cash",4),(val_min,":cash",6000),
        (gt,":cash",reg61),(assign,reg61,":cash"),(assign,reg49,":patron"),
      (try_end,),
      (try_begin,), (eq,":aid",1),(assign,reg43,reg61),(try_end,),
    (try_end,),
    (store_add,reg44,reg41,reg42),(val_add,reg44,reg43),
    (call_script,"script_cc_budget_compare",":f",0),
    (assign,reg50,reg0),(assign,reg51,reg2),(assign,reg52,reg3),(assign,reg53,reg4),
    (call_script,"script_cc_budget_compare",":f",1),
    (assign,reg54,reg0),(assign,reg55,reg2),(assign,reg56,reg3),(assign,reg57,reg4),
    (try_begin,), (neg|faction_slot_eq,":bank",421,6),(assign,reg58,0),
    (else_try,), (faction_slot_eq,":bank",433,4),(assign,reg58,1),
    (else_try,), (lt,reg45,0),(assign,reg58,2),
    (else_try,), (gt,reg53,0),(gt,reg57,0),(assign,reg58,3),
    (else_try,), (assign,reg58,4),(try_end,),
 ]),
]
