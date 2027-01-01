"""Voluntary and royal fief exchanges. All quotes are rechecked before settlement."""
from header_common import *
from cc_guard import held
from header_operations import *
from module_constants import *

P,K = "trp_player","$players_kingdom"
A,B,PAGE,OTHER,DUE,PAY,MODE,ROWS = range(1670,1678)
LOCK = 485  # center slot, exclusive expiry day
def put(i,x): return (troop_set_slot,P,i,x)
def get(x,i): return (troop_get_slot,x,P,i)
def arg(x,i): return (store_script_param,x,i)
def call(n,*a): return (call_script,"script_cc_land_"+n)+a
def go(m): return (jump_to_menu,"mnu_cc_land_"+m)

access = [(is_between,K,kingdoms_begin,kingdoms_end),
          (this_or_next|faction_slot_eq,K,slot_faction_leader,P),
          (eq,"$player_has_homage",1)]
pair = [get(":a",A),get(":b",B)]
# 0 unavailable, 1 voluntary, 2 refused, 3 capital refused
land_scripts = [
 ("cc_land_check",[
    arg(":c",1),(assign,reg0,0),
    (try_begin,),
      (is_between,":c",centers_begin,centers_end),
      (store_faction_of_party,":f",":c"),(eq,":f",K),
      (party_get_slot,":until",":c",LOCK),(store_current_day,":day"),(le,":until",":day"),
      (party_get_battle_opponent,":enemy",":c"),(le,":enemy",0),
      (neg|party_slot_ge,":c",slot_center_is_besieged_by,1),
      (try_begin,),(lt,":c",towns_end),(assign,reg0,1),
      (else_try,),(lt,":c",castles_end),(assign,reg0,2),
      (else_try,),(party_slot_eq,":c",slot_village_state,svs_normal),(party_slot_eq,":c",609,0)]+held(":c")+[
        (party_get_slot,":parent",":c",slot_village_bound_center),
        (is_between,":parent",walled_centers_begin,walled_centers_end),
        (neg|party_slot_ge,":parent",slot_center_is_besieged_by,1),(assign,reg0,3),
      (try_end,),
    (try_end,),
 ]),
 ("cc_land_value",[
    arg(":c",1),arg(":lord",2),arg(":kind",3),
    (party_get_slot,":score",":c",slot_town_prosperity),(val_add,":score",60),
    (try_for_range,":i",village_improvements_begin,village_improvements_end),
      (party_slot_ge,":c",":i",1),(val_add,":score",4),
    (try_end,),
    (assign,":near",100),(assign,":danger",100),
    (try_for_range,":p",centers_begin,centers_end),
      (neq,":p",":c"),
      (try_begin,),(party_slot_eq,":p",slot_town_lord,":lord"),
        (store_distance_to_party_from_party,":d",":c",":p"),(val_min,":near",":d"),
      (else_try,),(lt,":p",walled_centers_end),
        (store_faction_of_party,":f",":p"),(neq,":f",K),
        (store_relation,":rel",K,":f"),(lt,":rel",0),
        (store_distance_to_party_from_party,":d",":c",":p"),(val_min,":danger",":d"),
      (try_end,),
      (ge,":p",villages_begin),(party_slot_eq,":p",slot_village_bound_center,":c"),
      (val_add,":score",6),
    (try_end,),
    (try_begin,),(le,":near",25),(val_add,":score",15),(try_end,),
    (try_begin,),(le,":danger",30),(val_sub,":score",15),(try_end,),
    (try_begin,),(eq,":kind",1),(val_mul,":score",600),
    (else_try,),(eq,":kind",2),(val_mul,":score",300),
    (else_try,),(val_mul,":score",80),(try_end,),
    (assign,reg0,":score"),
 ]),
 ("cc_land_quote",[
    arg(":a",1),arg(":b",2),(assign,":ok",0),
    (try_begin,),
 ]+access+[
      call("check",":a"),(assign,":kind",reg0),(gt,":kind",0),
      (party_slot_eq,":a",slot_town_lord,P),
      call("check",":b"),(eq,reg0,":kind"),
      (party_get_slot,":lord",":b",slot_town_lord),
      (is_between,":lord",active_npcs_begin,active_npcs_end),
      (troop_slot_eq,":lord",slot_troop_occupation,slto_kingdom_hero),
      (store_faction_of_troop,":realm",":lord"),(eq,":realm",K),
      (try_begin,),(lt,":kind",3),
        (party_get_slot,":x",":a",slot_town_seneschal),
        (party_get_slot,":y",":b",slot_town_seneschal),
        (gt,":x",0),(gt,":y",0),(neq,":x",":y"),
        (troop_get_inventory_capacity,":cx",":x"),(troop_get_inventory_capacity,":cy",":y"),
        (eq,":cx",":cy"),(assign,":ok",1),
      (else_try,),(eq,":kind",3),(assign,":ok",1),(try_end,),
      (eq,":ok",1),
      (assign,":capital",0),
      (try_begin,),(faction_slot_eq,K,slot_faction_leader,":lord"),
        (call_script,"script_lord_get_home_center",":lord"),(eq,reg0,":b"),(assign,":capital",1),
      (try_end,),
      (call_script,"script_troop_get_player_relation",":lord"),(assign,":r",reg0),
      call("value",":a",":lord",":kind"),(assign,":mine",reg0),
      call("value",":b",":lord",":kind"),(assign,":theirs",reg0),
      (store_sub,":delta",":theirs",":mine"),
      (assign,":rate",0),
      (try_begin,),(eq,":capital",1),(assign,":rate",30),
        (try_begin,),(lt,":r",60),(assign,":ok",3),(try_end,),
      (else_try,),(lt,":r",0),(assign,":ok",2),
      (else_try,),(lt,":r",20),(assign,":rate",15),
      (else_try,),(ge,":r",80),(assign,":rate",-15),
      (else_try,),(ge,":r",60),(assign,":rate",-10),
      (else_try,),(ge,":r",40),(assign,":rate",-5),(try_end,),
      (store_mul,":extra",":theirs",":rate"),(val_div,":extra",100),
      (try_begin,),(lt,":extra",0),
        (try_begin,),(gt,":delta",0),(val_add,":delta",":extra"),(val_max,":delta",0),(try_end,),
      (else_try,),(val_add,":delta",":extra"),(try_end,),
      (troop_get_slot,":cash",":lord",slot_troop_wealth),
      (val_sub,":cash",1500),(val_max,":cash",0),(val_div,":cash",2),
      (store_sub,":pay",0,":delta"),(val_clamp,":pay",0,10000000),(val_min,":pay",":cash"),
      (assign,reg(40),":lord"),(assign,reg(41),":r"),(assign,reg(42),":mine"),(assign,reg(43),":theirs"),
      (assign,reg(44),":delta"),(assign,reg(45),":pay"),(assign,reg(46),":capital"),
    (try_end,),
    (assign,reg0,":ok"),
 ]),
]

# Snapshot both rosters before rebuilding either one. Attached parties never enter the stacks.
T = "trp_temp_troop"
assets = pair + [(assign,":i",1800)]
for src in [":a",":b"]:
    for prisoner in [False,True]:
        count,unit,num = ((party_get_num_prisoner_stacks,party_prisoner_stack_get_troop_id,party_prisoner_stack_get_size)
                          if prisoner else (party_get_num_companion_stacks,party_stack_get_troop_id,party_stack_get_size))
        assets += [(count,":n",src),(troop_set_slot,T,":i",":n"),(val_add,":i",1),
                   (try_for_range,":j",0,":n"),(unit,":u",src,":j"),(num,":size",src,":j")]
        if not prisoner:
            assets += [(party_stack_get_num_wounded,":w",src,":j")]
        for v in ([":u",":size"] if prisoner else [":u",":size",":w"]):
            assets += [(troop_set_slot,T,":i",v),(val_add,":i",1)]
        assets += [(try_end,)]
assets += [(party_clear,":a"),(party_clear,":b"),(assign,":i",1800)]
for dst in [":b",":a"]:
    for prisoner in [False,True]:
        assets += [(troop_get_slot,":n",T,":i"),(val_add,":i",1),(try_for_range,":j",0,":n")]
        for v in ([":u",":size"] if prisoner else [":u",":size",":w"]):
            assets += [(troop_get_slot,v,T,":i"),(val_add,":i",1)]
        if prisoner:
            assets += [(party_force_add_prisoners,dst,":u",":size"),(troop_is_hero,":u"),
                       (troop_set_slot,":u",slot_troop_prisoner_of_party,dst)]
        else:
            assets += [(party_force_add_members,dst,":u",":size"),(gt,":w",0),
                       (party_wound_members,dst,":u",":w")]
        assets += [(try_end,)]
assets += [
    (party_get_slot,":x",":a",slot_town_seneschal),(party_get_slot,":y",":b",slot_town_seneschal),
    (troop_get_inventory_capacity,":cap",":x"),
    (try_for_range,":i",0,":cap"),
]
for tag in ["x","y"]:
    assets += [(troop_get_inventory_slot,":item"+tag,":"+tag,":i"),
               (troop_get_inventory_slot_modifier,":mod"+tag,":"+tag,":i"),
               (troop_inventory_slot_get_item_amount,":amt"+tag,":"+tag,":i")]
for tag,dest in [("x",":y"),("y",":x")]:
    assets += [(troop_set_inventory_slot,dest,":i",":item"+tag),
               (try_begin,),(ge,":item"+tag,0),
                 (troop_set_inventory_slot_modifier,dest,":i",":mod"+tag),
                 (gt,":amt"+tag,0),(troop_inventory_slot_set_item_amount,dest,":i",":amt"+tag),
               (try_end,)]
assets += [(try_end,),(store_troop_gold,":gx",":x"),(store_troop_gold,":gy",":y"),
           (troop_remove_gold,":x",":gx"),(troop_remove_gold,":y",":gy"),
           (troop_add_gold,":x",":gy"),(troop_add_gold,":y",":gx"),
           (try_begin,),(eq,"$g_player_court",":a"),(assign,"$g_player_court",":b"),(try_end,)]
title = [(store_current_day,":until"),(val_add,":until",30)]
for center,owner in [(":a",":lord"),(":b",P)]:
    title += [(call_script,"script_cc_hire_clear",center),(party_set_slot,center,slot_town_lord,owner),(party_set_slot,center,LOCK,":until"),
              (try_begin,),(lt,center,walled_centers_end),
                (troop_get_slot,":flag",owner,slot_troop_banner_scene_prop),(gt,":flag",0),
                (val_sub,":flag",banner_scene_props_begin),(val_add,":flag",banner_map_icons_begin),
                (party_set_banner_icon,center,":flag"),(try_end,)]
for slot in [slot_center_accumulated_rents,slot_center_accumulated_tariffs]:
    title += [(party_get_slot,":v",":a",slot),(party_get_slot,":w",":b",slot),
              (party_set_slot,":a",slot,":w"),(party_set_slot,":b",slot,":v")]
land_scripts += [
 ("cc_land_assets",assets),
 ("cc_land_settle",pair+[
    get(":mode",MODE),(assign,":done",0),
    (try_begin,),
      call("quote",":a",":b"),(gt,reg0,0),
      (troop_slot_eq,P,OTHER,reg(40)),(troop_slot_eq,P,DUE,reg(44)),(troop_slot_eq,P,PAY,reg(45)),
      (assign,":lord",reg(40)),(assign,":gold",0),(assign,":allowed",0),
      (try_begin,),(eq,":mode",3),(faction_slot_eq,K,slot_faction_leader,P),(assign,":allowed",1),
      (else_try,),(eq,reg0,1),(eq,":mode",2),(lt,reg(44),0),(assign,":allowed",1),
      (else_try,),(eq,reg0,1),(eq,":mode",1),
        (store_troop_gold,":wallet",P),(ge,":wallet",reg(44)),(assign,":allowed",1),
        (assign,":gold",reg(44)),(val_max,":gold",0),(val_sub,":gold",reg(45)),
      (try_end,),
      (eq,":allowed",1),
      (try_begin,),(lt,":a",walled_centers_end),call("assets"),
      (else_try,),(call_script,"script_cc_guard_swap",":a",":b"),(try_end,),
 ]+title+[
      (try_begin,),(gt,":gold",0),(troop_remove_gold,P,":gold"),
      (else_try,),(lt,":gold",0),(store_sub,":gain",0,":gold"),(troop_add_gold,P,":gain"),(try_end,),
      (troop_get_slot,":wealth",":lord",slot_troop_wealth),(val_add,":wealth",":gold"),
      (troop_set_slot,":lord",slot_troop_wealth,":wealth"),
      (try_begin,),(eq,":mode",3),
        (call_script,"script_change_player_honor",-3),
        (call_script,"script_change_player_relation_with_troop",":lord",-15),
        (try_for_range,":l",active_npcs_begin,active_npcs_end),
          (neq,":l",":lord"),(troop_slot_eq,":l",slot_troop_occupation,slto_kingdom_hero),
          (store_faction_of_troop,":f",":l"),(eq,":f",K),
          (call_script,"script_change_player_relation_with_troop",":l",-2),
        (try_end,),
      (try_end,),
      (call_script,"script_update_center_notes",":a"),(call_script,"script_update_center_notes",":b"),
      (call_script,"script_update_troop_notes",P),(call_script,"script_update_troop_notes",":lord"),
      (call_script,"script_update_faction_notes",K),
      (assign,":done",1),put(MODE,0),
    (try_end,),
    (assign,reg0,":done"),
 ]),
]

status = [(try_begin,),(eq,reg(52),1),(str_store_string,s9,"str_cc_land_yes"),
          (else_try,),(eq,reg(52),2),(str_store_string,s9,"str_cc_land_no"),
          (else_try,),(eq,reg(52),3),(str_store_string,s9,"str_cc_land_cap"),
          (else_try,),(str_store_string,s9,"str_cc_land_na"),(try_end,)]
land_open = ("cc_land_open",access,"Exchange fiefs",[put(PAGE,0),go("mine")])
land_menus = []
for own,key in [(True,"mine"),(False,"offers")]:
    prefix = "cc_land_"+key+"_"
    scan = [get(":offset",PAGE),(assign,":n",0),
            (try_for_range,":i",ROWS,ROWS+5),(troop_set_slot,P,":i",0),(try_end,),
            (try_for_range,":p",centers_begin,centers_end)]
    if own:
        scan += [(party_slot_eq,":p",slot_town_lord,P),call("check",":p"),(gt,reg0,0)]
    else:
        scan += [(neg|party_slot_eq,":p",slot_town_lord,P),get(":a",A),call("check",":a"),(assign,":k",reg0),(gt,":k",0),call("check",":p"),(eq,reg0,":k"),(party_get_slot,":l",":p",slot_town_lord),(is_between,":l",active_npcs_begin,active_npcs_end),(troop_slot_eq,":l",slot_troop_occupation,slto_kingdom_hero),(store_faction_of_troop,":realm",":l"),(eq,":realm",K)]
    scan += [(store_sub,":index",":n",":offset"),(val_add,":n",1),
             (is_between,":index",0,5),(val_add,":index",ROWS),(troop_set_slot,P,":index",":p"),
             (try_end,),(assign,reg(50),":n"),(store_div,reg(51),":offset",5),(val_add,reg(51),1)]
    if not own: scan += [(str_store_party_name,s8,":a")]
    options = []
    for i in range(5):
        cond = [get(":p",ROWS+i),(gt,":p",0)]
        if own:
            cond += [(party_get_slot,reg(52),":p",slot_town_prosperity)]
            text = "{s6}   Prosperity {reg52}"
            action = [put(A,":p"),put(PAGE,0),go("offers")]
        else:
            cond += [get(":a",A),call("quote",":a",":p"),(gt,reg0,0),
                     (str_store_troop_name,s7,reg(40)),(assign,reg(52),reg0)]
            text = "{s6}   {s7}   Relation {reg41}   Quote {reg44}   {s9}"
            action = [put(B,":p"),go("detail")]
        options.append((prefix+str(i),cond+([] if own else status)+[(str_store_party_name,s6,":p")],text,[get(":p",ROWS+i)]+action))
    options += [(prefix+"prev",[(troop_slot_ge,P,PAGE,5)],"Previous",[get(":o",PAGE),(val_sub,":o",5),put(PAGE,":o"),go(key)]),
                (prefix+"next",[get(":o",PAGE),(val_add,":o",5),(lt,":o",reg(50))],"Next",[get(":o",PAGE),(val_add,":o",5),put(PAGE,":o"),go(key)]),
                (prefix+"back",[],"Back",[(jump_to_menu,"mnu_camp")] if own else [put(PAGE,0),go("mine")])]
    head = ("Choose your fief^Same type only. Sieges, unsafe villages and 30-day cooldowns are excluded." if own else
            "Offer {s8}^Positive: you pay. Negative: they owe. Choose a holding to see terms.")
    land_menus.append(("cc_land_"+key,0,head+"^Eligible {reg50}    Page {reg51}","none",scan,options))

names = pair+[(str_store_party_name,s6,":a"),(str_store_party_name,s7,":b")]
land_menus += [
 ("cc_land_detail",0,
  "Exchange with {s5}   Relation {reg41}   Capital {reg46}^Give {s6}   Value {reg42}   Prosperity {reg53}^Receive {s7}   Value {reg43}   Prosperity {reg54}^Quote {reg44} (+ pay / - receive)   Collectible {reg45}   Purse {reg55}^Attitude: {s9}",
  "none",names+[
    call("quote",":a",":b"),(assign,reg(52),reg0),
    (try_begin,),(gt,reg(52),0),put(OTHER,reg(40)),put(DUE,reg(44)),put(PAY,reg(45)),
      (str_store_troop_name,s5,reg(40)),(party_get_slot,reg(53),":a",slot_town_prosperity),
      (party_get_slot,reg(54),":b",slot_town_prosperity),(store_troop_gold,reg(55),P),
    (try_end,)]+status,[
      ("cc_land_accept",[(eq,reg(52),1),(ge,reg(55),reg(44))],"Accept actual payment",[put(MODE,1),go("confirm")]),
      ("cc_land_short",[(eq,reg(52),1),(lt,reg(55),reg(44))],"Insufficient funds - return",[go("offers")]),
      ("cc_land_waive",[(eq,reg(52),1),(lt,reg(44),0),(gt,reg(45),0)],"Waive all payment",[put(MODE,2),go("confirm")]),
      ("cc_land_force",[(gt,reg(52),0),(faction_slot_eq,K,slot_faction_leader,P)],"Royal decree (political penalties)",[put(MODE,3),go("confirm")]),
      ("cc_land_back",[],"Back to offers",[go("offers")]),
  ]),
 ("cc_land_confirm",0,
  "Give {s6} for {s7}^Pay {reg50}   Receive {reg51}   Both locked for 30 days.^Garrison, prisoners, chests and accrued revenues follow owners. Buildings and villages stay.^Royal decree only: honor -3, lord -15, other vassals -2.",
  "none",names+[get(reg(52),MODE),(assign,reg(50),0),(assign,reg(51),0),
    (try_begin,),(eq,reg(52),1),get(reg(50),DUE),(val_max,reg(50),0),get(reg(51),PAY),(try_end,)],[
      ("cc_land_seal",[(neq,reg(52),3)],"Sign agreement",[call("settle"),(try_begin,),(eq,reg0,1),go("done"),(else_try,),go("failed"),(try_end,)]),
      ("cc_land_decree",[(eq,reg(52),3)],"Enforce and take penalties",[call("settle"),(try_begin,),(eq,reg0,1),go("done"),(else_try,),go("failed"),(try_end,)]),
      ("cc_land_cancel",[],"Cancel",[go("detail")]),
  ]),
 ("cc_land_done",0,"Exchange complete. You now hold {s7}.","none",names,[("cc_land_leave",[],"Return to camp",[(jump_to_menu,"mnu_camp")])]),
 ("cc_land_failed",0,"Terms changed. Nothing transferred.","none",[],[("cc_land_retry",[],"Choose again",[put(PAGE,0),go("mine")])]),
]
