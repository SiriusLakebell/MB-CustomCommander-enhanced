"""Player-financed improvements and village relief."""
from header_common import *
from header_operations import *
from header_terrain_types import *
from module_constants import *

P,K,C,I = "trp_player","$players_kingdom","$g_encountered_party","$g_improvement_type"
# Five independent building slots. Check the recorded finish time on completion.
RECEIPT,FINISH,COOLDOWN = 486,491,496
def call(name,*args): return (call_script,"script_cc_aid_"+name)+args
def arg(name,n): return (store_script_param,name,n)
def go(key): return (jump_to_menu,"mnu_"+key)

aid_scripts = [
 ("cc_aid_allowed",[
    arg(":c",1),(assign,reg0,0),
    (try_begin,),
      (is_between,":c",centers_begin,centers_end),
      (is_between,K,kingdoms_begin,kingdoms_end),
      (this_or_next|faction_slot_eq,K,slot_faction_leader,P),(eq,"$player_has_homage",1),
      (store_faction_of_party,":f",":c"),(eq,":f",K),
      (party_get_slot,":owner",":c",slot_town_lord),
      (try_begin,),(is_between,":owner",active_npcs_begin,active_npcs_end),
        (store_faction_of_troop,":side",":owner"),
      (else_try,),(eq,":owner",stl_unassigned),(assign,":side",K),
      (else_try,),(assign,":side",-1),(try_end,),(eq,":side",K),
      (neg|party_slot_ge,":c",slot_center_is_besieged_by,1),
      (try_begin,),(lt,":c",villages_begin),(assign,reg0,1),
      (else_try,),(party_slot_eq,":c",slot_village_state,svs_normal),
        (neg|party_slot_ge,":c",slot_village_infested_by_bandits,1),(assign,reg0,1),
      (try_end,),
    (try_end,),
 ]),
 ("cc_aid_build",[
    arg(":c",1),arg(":i",2),arg(":quote",3),arg(":who",4),
    (assign,":done",0),
    (try_begin,),
      (eq,":c","$current_town"),(eq,":c",C),
      call("allowed",":c"),(eq,reg0,1),(party_slot_eq,":c",slot_town_lord,":who"),
      (is_between,":i",village_improvements_begin,village_improvements_end),
      (this_or_next|ge,":c",villages_begin),(ge,":i",walled_center_improvements_begin),
      (party_get_slot,":level",":c",":i"),(is_between,":level",0,2),
      (this_or_next|eq,":level",0),(is_between,":i",slot_center_has_fish_pond,slot_center_has_messenger_post),
      (store_add,":next",":level",1),
      (call_script,"script_get_improvement_details",":i",":c",":next"),(assign,":price",reg0),
      (call_script,"script_get_max_skill_of_player_party","skl_engineer"),
      (store_sub,":factor",20,reg0),(val_mul,":price",":factor"),(val_div,":price",20),
      (gt,":price",0),(eq,":price",":quote"),(store_troop_gold,":cash",P),(ge,":cash",":price"),
      (store_div,":duration",":price",200),(val_add,":duration",3),(val_mul,":duration",24),
      (store_current_hours,":due"),(val_add,":due",":duration"),
      (val_div,":due",10),(val_mul,":due",10),(val_add,":due",":level"),
      (store_div,":reward",":price",3000),(val_add,":reward",1),(val_min,":reward",5),
      (store_add,":receipt",":who",1),(val_mul,":receipt",10),(val_add,":receipt",":reward"),
      (store_add,":slot",":i",RECEIPT-village_improvements_begin),
      (troop_remove_gold,P,":price"),
      (party_set_slot,":c",":i",":due"),
      (party_set_slot,":c",":slot",":receipt"),(val_add,":slot",FINISH-RECEIPT),
      (party_set_slot,":c",":slot",":due"),(assign,":done",1),
    (try_end,),(assign,reg0,":done"),
 ]),
 ("cc_aid_finish",[
    arg(":c",1),arg(":i",2),arg(":due",3),
    (store_add,":slot",":i",RECEIPT-village_improvements_begin),
    (try_begin,),
      (party_get_slot,":receipt",":c",":slot"),(gt,":receipt",0),
      (party_set_slot,":c",":slot",0),(val_add,":slot",FINISH-RECEIPT),
      (party_get_slot,":stamp",":c",":slot"),(party_set_slot,":c",":slot",0),
      (eq,":due",":stamp"),
      (store_div,":lord",":receipt",10),(val_sub,":lord",1),(store_mod,":gain",":receipt",10),
      (str_store_party_name,s4,":c"),(display_message,"str_cc_aid_finished"),
      (call_script,"script_change_player_relation_with_center",":c",":gain"),
      (is_between,":lord",active_npcs_begin,active_npcs_end),(party_slot_eq,":c",slot_town_lord,":lord"),
      (store_faction_of_party,":f",":c"),(eq,":f",K),
      (store_faction_of_troop,":side",":lord"),(eq,":side",K),
      (call_script,"script_change_player_relation_with_troop",":lord",":gain"),
    (try_end,),
 ]),
]
aid_strings = [
 ("cc_aid_finished","Your sponsored improvement {s0} at {s4} is complete."),
 ("cc_aid_changed","Terms changed. No payment taken."),
 ("cc_aid_started","Construction funded. Relations improve upon completion."),
]
def install_aid(menus):
    index = dict((m[0],m) for m in menus)
    for key,anchor in [("town","walled_center_manage"),("village","village_manage")]:
        options=index[key][5]
        pos=next(i for i,o in enumerate(options) if o[0]==anchor)
        options.insert(pos+1,("cc_aid_"+key,[(eq,C,"$current_town"),call("allowed",C),(eq,reg0,1)],
             "Sponsor construction",[(assign,"$g_next_menu","mnu_"+key),go("center_manage")]))
    # The native manage menu already guards non-building actions by ownership.
    improve=index["center_improve"]
    improve[4].append((party_get_slot,reg(58),C,slot_town_lord))
    options=improve[5]
    i=next(i for i,o in enumerate(options) if o[0]=="improve_cont")
    options[i][1].insert(0,(party_slot_eq,C,slot_town_lord,P))
    options.insert(i,("cc_aid_pay",[(neq,reg(58),P),(store_troop_gold,":cash",P),(ge,":cash",reg5)],
        "Fund this improvement for {reg5} denars",[
          call("build",C,I,reg5,reg(58)),
          (try_begin,),(eq,reg0,1),(display_message,"str_cc_aid_started"),go("center_manage"),
          (else_try,),(display_message,"str_cc_aid_changed"),(jump_to_menu,"$g_next_menu"),(try_end,)]))
    village=index["village"][5]
    pos=next(i for i,o in enumerate(village) if o[0]=="cc_aid_village")
    village.insert(pos+1,("cc_aid_give",[], "Donate to the village",[go("cc_aid_relief")]))
    menus.extend(relief_menus)

# Price, relation, prosperity, days off a 2-hour recovery clock.
TIERS=[(1000,2,1,1),(3000,6,3,2),(5000,10,5,3),(10000,16,10,5)]
quote=[(assign,":price",0)]
for n,(price,rel,pros,days) in enumerate(TIERS,1):
    quote += [(try_begin,),(eq,":tier",n),(assign,":price",price),
              (assign,":rel",rel),(assign,":pros",pros),(assign,":ticks",days*12),(try_end,)]

aid_scripts += [
 ("cc_aid_recover",[
    arg(":village_no",1),arg(":advance",2),arg(":normal_village_icon",3),arg(":deserted_village_icon",4),
    (party_get_slot, ":recover_progress", ":village_no", slot_village_recover_progress),
    (val_add, ":recover_progress", ":advance"),
    (party_set_slot, ":village_no", slot_village_recover_progress, ":recover_progress"), #village looted
    (try_begin),
      (ge, ":recover_progress", 10),
      (party_slot_eq, ":village_no", slot_village_smoke_added, 1),
      (party_clear_particle_systems, ":village_no"),
      (party_add_particle_system, ":village_no", "psys_map_village_looted_smoke"),
      (party_set_slot, ":village_no", slot_village_smoke_added, 2),
    (try_end),
    (try_begin),
      (gt, ":recover_progress", 50),
      (party_slot_eq, ":village_no", slot_village_smoke_added, 2),
      (party_clear_particle_systems, ":village_no"),
      (party_set_slot, ":village_no", slot_village_smoke_added, 3),
     (party_set_icon, ":village_no", ":deserted_village_icon"), ##CABA FIX
    (try_end),
    (try_begin),
      (gt, ":recover_progress", 100),
      (call_script, "script_village_set_state",  ":village_no", 0),#village back to normal
      (party_set_slot, ":village_no", slot_village_recover_progress, 0),
      (party_clear_particle_systems, ":village_no"),
      (party_set_slot, ":village_no", slot_village_smoke_added, 0),
     (party_set_icon, ":village_no", ":normal_village_icon"), ##CABA FIX
    (try_end),
 ]),
 ("cc_aid_donate",[
    arg(":v",1),arg(":tier",2),(assign,reg0,0),
    (try_begin,),
      (is_between,":v",villages_begin,villages_end),(eq,":v",C),(eq,":v","$current_town"),
    ]+quote+[
      (gt,":price",0),(store_troop_gold,":cash",P),(ge,":cash",":price"),
      (store_current_hours,":now"),(party_get_slot,":until",":v",COOLDOWN),(ge,":now",":until"),
      (troop_remove_gold,P,":price"),(val_add,":now",336),(party_set_slot,":v",COOLDOWN,":now"),
      (call_script,"script_change_player_relation_with_center",":v",":rel"),
      (call_script,"script_change_center_prosperity",":v",":pros"),
      (try_begin,),(party_slot_eq,":v",slot_village_state,svs_looted),
        call("advance",":v",":ticks"),
      (try_end,),
      (assign,reg0,1),
    (try_end,),
 ]),
]

summary=[
 (str_store_party_name,s0,C),(store_troop_gold,reg1,P),
 (party_get_slot,reg2,C,slot_center_player_relation),(party_get_slot,reg3,C,slot_town_prosperity),
 (party_get_slot,reg4,C,COOLDOWN),(store_current_hours,":now"),(val_sub,reg4,":now"),(val_max,reg4,0),
 (assign,reg5,0),(try_begin,),(party_slot_eq,C,slot_village_state,svs_looted),
   (party_get_slot,":done",C,slot_village_recover_progress),(store_sub,reg5,101,":done"),(val_mul,reg5,2),
 (try_end,),
]
choices=[]
relief_menus=[("cc_aid_relief",0,
 "Relief for {s0}^Funds {reg1}   Relation {reg2}   Prosperity {reg3}^Cooldown {reg4} h   Recovery about {reg5} h^Every 14 days per village. Only looted villages recover faster.",
 "none",summary,choices)]
for n,(price,rel,pros,days) in enumerate(TIERS,1):
    key="cc_aid_tier%d"%n
    choices.append((key,[],"%d denars   Relation +%d   Prosperity +%d   Recovery up to %d days faster"%(price,rel,pros,days),[go(key)]))
    relief_menus.append((key,0,
      "{s0}   Donate {reg6} denars   Funds {reg1}^Relation {reg2} +{reg7}   Prosperity {reg3} +{reg8}^Recovery about {reg5} h left   Reduce by {reg9} h^Cooldown remaining {reg4} h. Payment starts a 14-day cooldown.",
      "none",summary+[
       (assign,reg6,price),(store_sub,reg7,99,reg2),(val_min,reg7,rel),
       (store_sub,reg8,99,reg3),(val_min,reg8,pros),(assign,reg9,days*24),(val_min,reg9,reg5)],
      [("cc_aid_confirm%d"%n,[(eq,reg4,0),(ge,reg1,price)],"Confirm donation",[
        call("donate",C,n),(try_begin,),(eq,reg0,0),(display_message,"str_cc_aid_changed"),(try_end,),go("cc_aid_relief")]),
       ("cc_aid_wait%d"%n,[(gt,reg4,0)],"Still on cooldown. Go back.",[go("cc_aid_relief")]),
       ("cc_aid_short%d"%n,[(eq,reg4,0),(lt,reg1,price)],"Insufficient funds. Go back.",[go("cc_aid_relief")]),
       ("cc_aid_cancel%d"%n,[(eq,reg4,0),(ge,reg1,price)],"Cancel",[go("cc_aid_relief")])]))
choices.append(("cc_aid_leave",[],"Return to the village",[go("village")]))
aid_scripts.append(("cc_aid_advance",[arg(":v",1),arg(":ticks",2),
        (party_get_current_terrain,":terrain",":v"),
        (try_begin,),(this_or_next|eq,":terrain",rt_snow),(eq,":terrain",rt_snow_forest),
          (assign,":normal","icon_village_snow_a"),(assign,":deserted","icon_village_snow_deserted_a"),
        (else_try,),(this_or_next|eq,":terrain",rt_desert),(eq,":terrain",rt_desert_forest),
          (assign,":normal","icon_village_c"),(assign,":deserted","icon_village_deserted_c"),
        (else_try,),(assign,":normal","icon_village_a"),(assign,":deserted","icon_village_deserted_a"),
        (try_end,),
        call("recover",":v",":ticks",":normal",":deserted"),
]))
