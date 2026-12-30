"""Read-only planning, weekly accounts and isolated 4.5G paid muster."""
from header_common import *
from header_operations import *
from module_constants import *
from module_party_templates import party_templates
from ID_troops import trp_mercenary_crossbowman, trp_mercenary_swordsman

# Largest remainders of the template midpoints, ties in template order.
QUOTAS = ((11,6,3),(10,5,3),(8,5,3),(7,4,3),(6,3,3))
def roster(nation, mixed):
    counts = {}
    for tier, seats in zip("abc", QUOTAS[mixed]):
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
        counts[trp_mercenary_crossbowman] = mixed
        counts[trp_mercenary_swordsman] = mixed
    assert sum(counts.values()) == 20
    return sorted((t,n) for t,n in counts.items() if n)

# Generate quote and recruitment from the same immutable stacks.
def pack_ops(spawn):
    ops = [(store_script_param,":realm",1),(store_script_param,":mix",2)]
    if spawn:
        ops += [(store_script_param,":army",3),(store_script_param,":groups",4)]
    else:
        ops += [(assign,":price",0),(assign,":power",0),(assign,":wage",0)]
    for nation in range(1,7):
        for mix in range(5):
            ops += [(try_begin,), (eq,":realm","fac_kingdom_%d"%nation), (eq,":mix",mix)]
            for t,n in roster(nation,mix):
                if spawn:
                    ops += [(store_mul,":amount",":groups",n),(party_add_members,":army",t,":amount")]
                else:
                    ops += [(call_script,"script_cc_budget_unit",t,n),
                            (val_add,":price",reg0),(val_add,":power",reg1),(val_add,":wage",reg2)]
            ops += [(try_end,)]
    if not spawn:
        ops += [(assign,reg0,":price"),(assign,reg1,":power"),(assign,reg2,":wage")]
    return ops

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
    (val_max,":pay",1),(store_mul,reg2,":pay",":n"),(store_mul,reg0,":pay",2),(val_add,reg0,":hire"),(val_mul,reg0,":n"),
    # Same non-hero strength as the siege decision, not the casualty calculation.
    (store_add,reg1,":lv",12),(val_mul,reg1,reg1),(val_div,reg1,100),(val_mul,reg1,":n"),
 ]),
 ("cc_budget_pack", [
    (store_script_param,":realm",1),(store_script_param,":mix",2),
    (val_mul,":mix",2),(call_script,"script_cc_muster_pack",":realm",":mix"),
 ]),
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
      (call_script,"script_cc_defense",":p"),(assign,":power",reg0),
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
      (call_script,"script_cc_pledge",":bank",":t"), (gt,reg0,0),
      (val_add,reg40,1),(val_add,reg41,reg0),
    (try_end,),
    (call_script,"script_cc_budget_target",":bank",":f"),
    (assign,reg49,-1),(assign,reg61,0),
    (try_begin,), (gt,reg45,0),
      (call_script,"script_cc_patron",":f",reg46),
      (try_begin,), (neq,":bank","fac_neutral"),(lt,reg61,1500),
        (assign,reg61,0),(assign,reg49,-1),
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

budget_scripts += [
 ("cc_week_close", [
    (store_script_param,":t",1),(store_script_param,":income",2),(store_script_param,":pay",3),
    (troop_get_slot,":last",":t",1620),(troop_get_slot,":now",":t",slot_troop_wealth),
    (store_sub,":net",":now",":last"),(troop_set_slot,":t",1620,":now"),
    (troop_get_slot,":hire",":t",1621),(troop_set_slot,":t",1621,0),
    (troop_set_slot,":t",1622,":income"),(troop_set_slot,":t",1623,":pay"),
    (troop_get_slot,":works",":t",1691),(troop_set_slot,":t",1692,":works"),(troop_set_slot,":t",1691,0),
    (troop_set_slot,":t",1624,":hire"),(troop_set_slot,":t",1625,":net"),
    (store_current_day,":day"),(troop_set_slot,":t",1626,":day"),
 ]),
 ("cc_pledge", [
    (store_script_param,":bank",1),(store_script_param,":t",2),
    (call_script,"script_cc_offer",":bank",":t",0),
 ]),
 ("cc_offer", [
    (store_script_param,":bank",1),(store_script_param,":t",2),(store_script_param,":floor",3),
    (assign,reg0,0),
    (try_begin,),
      (store_add,":key",2600,":t"), (faction_get_slot,":role",":bank",":key"),
      (is_between,":role",1,3),
      (store_add,":key",1200,":t"), (faction_slot_ge,":bank",":key",0),
      (troop_get_slot,":cash",":t",slot_troop_wealth),(val_max,":cash",":floor"),(val_sub,":cash",1500),
      (val_mul,":cash",":role"), (val_div,":cash",4),(gt,":cash",0),
      (assign,reg0,":cash"),
    (try_end,),
 ]),
]

budget_scripts += [
 ("cc_defense", [
    (store_script_param,":p",1),
      (call_script,"script_party_calculate_regular_strength",":p"), (assign,":power",reg0),
      (party_get_num_attached_parties,":n",":p"),
      (try_for_range,":i",0,":n"),
        (party_get_attached_party_with_rank,":party",":p",":i"),
        (party_is_active,":party"),
        (call_script,"script_party_calculate_regular_strength",":party"), (val_add,":power",reg0),
      (try_end,),
      (party_get_slot,":hard",":p",slot_center_siege_hardness),
      (val_add,":hard",100),(val_mul,":power",":hard"),(val_div,":power",100),(val_max,":power",1),
    (assign,reg0,":power"),
 ]),
 ("cc_patron", [
    (store_script_param,":f",1),(store_script_param,":enemy",2),
    (assign,reg49,-1),(assign,reg61,0),
      (try_for_range,":patron",commom_kingdoms_begin,commom_kingdoms_end),
        (neq,":patron",":enemy"),(neq,":patron",":f"),
        (faction_slot_eq,":patron",slot_faction_state,sfs_active),
        (store_relation,":rel",":patron",":enemy"),(lt,":rel",0),
        (faction_get_slot,":king",":patron",slot_faction_leader),(gt,":king",0),
        (neg|troop_slot_ge,":king",slot_troop_prisoner_of_party,1),
        (troop_get_slot,":cash",":king",slot_troop_wealth),
        (val_sub,":cash",1500),(val_div,":cash",4),(val_min,":cash",6000),
        (gt,":cash",reg61),(assign,reg61,":cash"),(assign,reg49,":patron"),
      (try_end,),
 ]),
 ("cc_muster_pack",pack_ops(False)),
 ("cc_muster_fill",pack_ops(True)),
 # reg30-36: gate, mix %, troops, invoice, missing, prepaid wages, actual ratio.
 ("cc_muster_plan", [
    (store_script_param,":f",1),(store_script_param,":def",2),(store_script_param,":money",3),
    (assign,reg30,0),(assign,reg31,0),(assign,reg32,0),(assign,reg33,0),
    (assign,reg34,0),(assign,reg35,0),(assign,reg36,0),
    (try_begin,), (gt,":def",0),(is_between,":f",commom_kingdoms_begin,commom_kingdoms_end),
      (try_for_range,":mix",0,5),
        (call_script,"script_cc_muster_pack",":f",":mix"),
        (store_mul,":den",reg1,100),
        (try_for_range,":step",13,16),
          (store_mul,":gate",":step",10),(store_mul,":n",":def",":gate"),
          (val_add,":n",":den"),(val_sub,":n",1),(val_div,":n",":den"),
          (store_mul,":price",":n",reg0),
          (this_or_next|eq,":gate",130),(le,":price",":money"),
          (ge,":gate",reg30),
          (this_or_next|gt,":gate",reg30),(lt,":price",reg33),
          (assign,reg30,":gate"),(store_mul,reg31,":mix",10),
          (store_mul,reg32,":n",20),(assign,reg33,":price"),
          (store_sub,reg34,reg33,":money"),(val_max,reg34,0),
          (store_mul,reg35,reg2,":n"),(val_mul,reg35,2),
          (store_mul,reg36,":n",":den"),(val_div,reg36,":def"),
        (try_end,),
      (try_end,),
    (try_end,),
 ]),
]

# Lab controls on fac_neutral: 464 gift, 465 request aid, 466 test wallet floor.
# No map effects until the launcher's final confirmation.
budget_scripts += [
 ("cc_muster_council", [
    (call_script,"script_cc_mock_fall","fac_kingdom_1"),
    (try_for_range,":unused",0,3),(call_script,"script_cc_mock_tick"),(try_end,),
 ]),
 ("cc_muster_quote", [
    (store_script_param,":target",1),
    (faction_get_slot,":floor","fac_neutral",466),
    (faction_get_slot,":gift","fac_neutral",464),
    (call_script,"script_cc_defense",":target"),(assign,":def",reg0),
    (call_script,"script_cc_patron","fac_kingdom_1","fac_kingdom_2"),
    (assign,reg40,0),(assign,reg41,0),
    (try_for_range,":t",lords_begin,lords_end),
      (call_script,"script_cc_offer","fac_neutral",":t",":floor"),(gt,reg0,0),
      (val_add,reg40,1),(val_add,reg41,reg0),
    (try_end,),
    (assign,reg43,0),
    (try_begin,), (faction_slot_eq,"fac_neutral",465,1),(assign,reg43,reg61),(try_end,),
    (store_add,":money",reg41,":gift"),(val_add,":money",reg43),
    (call_script,"script_cc_muster_plan","fac_kingdom_1",":def",":money"),
    (assign,reg48,":def"),(assign,reg42,":gift"),(assign,reg44,":floor"),
    (store_troop_gold,reg45,"trp_player"),
    (faction_get_slot,reg46,"fac_neutral",422),(faction_get_slot,reg47,"fac_neutral",465),
    (assign,reg37,0),
    (try_begin,), (ge,"$cheat_mode",1),(eq,"$cc_field_state",0),
      (faction_slot_eq,"fac_neutral",410,"fac_kingdom_1"),
      (faction_slot_eq,"fac_neutral",421,6),(neg|faction_slot_eq,"fac_neutral",433,4),
      (this_or_next|eq,reg46,"trp_kingdom_1_lord"),(eq,reg46,"trp_kingdom_1_pretender"),
      (this_or_next|eq,":floor",0),(eq,":floor",15000),
      (this_or_next|eq,":gift",0),(this_or_next|eq,":gift",2000),(eq,":gift",5000),
      (ge,reg45,":gift"),(eq,reg34,0),(gt,reg32,0),
      (assign,reg37,1),
    (try_end,),
 ]),
 # Floor(a*b/d) without forming the possibly overflowing product. 0 <= a,b <= d.
 ("cc_prorate", [
    (store_script_param,":a",1),(store_script_param,":b",2),(store_script_param,":d",3),
    (assign,":r",0),(assign,reg0,0),(assign,":bit",1073741824),
    (try_for_range,":unused",0,31),
      (val_mul,reg0,2),
      (store_sub,":room",":d",":r"),
      (try_begin,), (ge,":r",":room"),(val_sub,":r",":room"),(val_add,reg0,1),
      (else_try,), (val_mul,":r",2),(try_end,),
      (try_begin,), (ge,":a",":bit"),(val_sub,":a",":bit"),
        (store_sub,":room",":d",":b"),
        (try_begin,), (ge,":r",":room"),(val_sub,":r",":room"),(val_add,reg0,1),
        (else_try,), (val_add,":r",":b"),(try_end,),
      (try_end,),
      (val_div,":bit",2),
    (try_end,),
 ]),
 # Caller holds the freshly checked invoice through spawn and binding. No yield.
 ("cc_muster_pay", [
    (store_script_param,":army",1),(store_script_param,":leader",2),
    (store_script_param,":invoice",3),(store_script_param,":pay",4),
    (store_script_param,":pool",5),(store_script_param,":patron",6),(store_script_param,":aid",7),
    (store_script_param,":bank",8),
    (assign,":ok",0),(assign,":floor",0),
    (try_begin,), (eq,":bank","fac_neutral"),(ge,"$cheat_mode",1),(eq,"$cc_field_state",0),
      (faction_get_slot,":floor",":bank",466),(faction_get_slot,":gift",":bank",464),(assign,":ok",1),
    (else_try,), (is_between,":bank",commom_kingdoms_begin,commom_kingdoms_end),
      (party_slot_eq,":army",473,":bank"),(faction_slot_eq,":bank",484,":army"),
      (faction_get_slot,":gift",":bank",483),(store_troop_gold,":gold","trp_player"),
      (try_begin,), (lt,":gold",":gift"),(assign,":gift",0),(try_end,),(assign,":ok",1),
    (try_end,),
    (try_begin,), (eq,":ok",1),
      (party_is_active,":army"),(party_slot_eq,":army",470,0),
      (troop_slot_eq,":leader",slot_troop_leaded_party,":army"),
      (val_min,":gift",":invoice"),
      (store_sub,":bill",":invoice",":gift"),(val_min,":aid",":bill"),(val_sub,":bill",":aid"),
      (try_begin,), (gt,":gift",0),(troop_remove_gold,"trp_player",":gift"),(try_end,),
      (try_begin,), (gt,":aid",0),
        (faction_get_slot,":king",":patron",slot_faction_leader),
        (troop_get_slot,":wealth",":king",slot_troop_wealth),(val_sub,":wealth",":aid"),
        (troop_set_slot,":king",slot_troop_wealth,":wealth"),
      (try_end,),
      (assign,":sum",0),(assign,":charged",0),
      (try_for_range,":t",lords_begin,lords_end),
        (call_script,"script_cc_offer",":bank",":t",":floor"),(gt,reg0,0),
        (val_add,":sum",reg0),
        (call_script,"script_cc_prorate",":sum",":bill",":pool"),
        (store_sub,":part",reg0,":charged"),(assign,":charged",reg0),
        (troop_get_slot,":cash",":t",slot_troop_wealth),(val_max,":cash",":floor"),
        (val_sub,":cash",":part"),(troop_set_slot,":t",slot_troop_wealth,":cash"),
      (try_end,),
      (store_current_hours,":end"),(val_add,":end",336),
      (party_set_slot,":army",470,":leader"),(party_set_slot,":army",471,":end"),
      (store_mul,":credit",":pay",168),(party_set_slot,":army",472,":credit"),
      (faction_set_slot,":bank",467,":charged"),(faction_set_slot,":bank",468,":gift"),
      (faction_set_slot,":bank",469,":aid"),(faction_set_slot,":bank",470,":invoice"),
      (faction_set_slot,":bank",471,":pay"),
    (try_end,),
 ]),
 ("cc_prepaid", [
    (store_script_param,":army",1),(store_script_param,":t",2),(store_script_param,":wage",3),
    (try_begin,), (party_slot_eq,":army",470,":t"),(party_slot_ge,":army",472,1),
      (store_current_hours,":now"),
      (try_begin,), (neg|party_slot_ge,":army",471,":now"),
        (party_set_slot,":army",472,0),
      (try_end,),
      (party_get_slot,":left",":army",472),(assign,":offset",":wage"),(val_min,":offset",":left"),
      (val_sub,":left",":offset"),(party_set_slot,":army",472,":left"),
      (val_sub,":wage",":offset"),
    (try_end,),(assign,reg0,":wage"),
 ]),
 # Paid expeditions share the same conservative recall check.
 ("cc_allow_recall", [
    (store_script_param,":army",1),(store_script_param,":target",2),
    (assign,":allow",1),
    (party_get_slot,":bank",":army",473),
    (try_begin,), (is_between,":bank",commom_kingdoms_begin,commom_kingdoms_end),
      (faction_slot_eq,":bank",484,":army"),(faction_slot_eq,":bank",485,":target"),
      (party_slot_eq,":target",slot_center_is_besieged_by,":army"),
      (store_faction_of_party,":owner",":target"),(faction_slot_eq,":bank",486,":owner"),
      (party_get_battle_opponent,":foe",":army"),
      (this_or_next|lt,":foe",0),(eq,":foe",":target"),
      (store_distance_to_party_from_party,":d",":army",":target"),(lt,":d",3),
      (call_script,"script_cc_defense",":target"),(assign,":defense",reg0),
      (call_script,"script_party_calculate_regular_strength",":army"),(gt,reg0,":defense"),
      (assign,":allow",0),
    (else_try,), (eq,"$cc_field_state",1),(eq,"$cc_field_mode",5),
      (eq,":army","$cc_field_army"),(eq,":target","$cc_field_target"),
      (party_slot_eq,":target",slot_center_is_besieged_by,":army"),
      (store_faction_of_party,":owner",":target"),(eq,":owner","$cc_field_enemy"),
      (troop_slot_eq,"$cc_field_leader",slot_troop_leaded_party,":army"),
      (party_get_battle_opponent,":foe",":army"),
      (try_begin,),
        (this_or_next|lt,":foe",0),(eq,":foe",":target"),
        (store_distance_to_party_from_party,":d",":army",":target"),(lt,":d",3),
        (call_script,"script_cc_defense",":target"),(assign,":defense",reg0),
        (call_script,"script_party_calculate_regular_strength",":army"),(gt,reg0,":defense"),
        (assign,":allow",0),
      (try_end,),
      (store_add,":key",474,":allow"),(faction_get_slot,":n","fac_neutral",":key"),
      (val_add,":n",1),(faction_set_slot,"fac_neutral",":key",":n"),
    (try_end,), (assign,reg0,":allow"),
 ]),
]
