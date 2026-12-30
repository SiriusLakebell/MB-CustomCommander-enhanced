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
