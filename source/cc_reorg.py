"""On loss of title, disband the village unit into the former owner's forces."""
from header_common import *
from header_operations import *
from module_constants import *
from cc_guard import arg,v,get,put,call,P,M,BASE,TOTAL,STACKS,AWAY,SEEN,TAG

# Per lord, dense pairs of troop and quantity. No map party while awaiting release.
WAIT=1750
queue=[arg(":lord",1),arg(":t",2),arg(":n",3),
    (troop_get_slot,":end",":lord",WAIT),(val_mul,":end",2),(val_add,":end",WAIT+1),
    (assign,":i",WAIT+1),(try_for_range,":unused",WAIT+1,":end"),(lt,":i",":end"),
      (neg|troop_slot_eq,":lord",":i",":t"),(val_add,":i",2),(try_end,),
    (try_begin,),(eq,":i",":end"),(troop_get_slot,":k",":lord",WAIT),(val_add,":k",1),
      (troop_set_slot,":lord",WAIT,":k"),(troop_set_slot,":lord",":i",":t"),
    (try_end,),(val_add,":i",1),(troop_get_slot,":old",":lord",":i"),(val_add,":n",":old"),
    (troop_set_slot,":lord",":i",":n")]

# Process before native hourly wages. Never deliver to a recycled party id.
release=[arg(":lord",1),(assign,":dest",-1),
    (try_begin,),(eq,":lord",P),(eq,"$g_player_is_captive",0),(assign,":dest",M),
    (else_try,),(neq,":lord",P),(neg|troop_slot_ge,":lord",slot_troop_prisoner_of_party,1),
      (troop_get_slot,":p",":lord",slot_troop_leaded_party),(gt,":p",0),(party_is_active,":p"),
      (party_slot_eq,":p",slot_party_type,spt_kingdom_hero_party),
      (party_get_num_companion_stacks,":rows",":p"),(gt,":rows",0),
      (party_stack_get_troop_id,":leader",":p",0),(eq,":leader",":lord"),
      (party_get_battle_opponent,":opp",":p"),(lt,":opp",0),(assign,":dest",":p"),
    (try_end,),
    (troop_get_slot,":n",":lord",WAIT),(assign,":i",WAIT+1),(assign,":pay",0),
    (try_for_range,":unused",0,":n"),
      (troop_get_slot,":t",":lord",":i"),(val_add,":i",1),(troop_get_slot,":qty",":lord",":i"),
      (try_begin,),(ge,":dest",0),(party_force_add_members,":dest",":t",":qty"),
        (troop_set_slot,":lord",":i",0),
      (else_try,),(call_script,"script_npc_get_troop_wage",":t",M),(val_mul,":qty",reg0),(val_add,":pay",":qty"),
      (try_end,),(val_add,":i",1),
    (try_end,),
    (try_begin,),(ge,":dest",0),(troop_set_slot,":lord",WAIT,0),
    (else_try,),(troop_get_slot,":w",":lord",slot_troop_accumulated_weekly_wage),
      (val_add,":w",":pay"),(troop_set_slot,":lord",slot_troop_accumulated_weekly_wage,":w"),
    (try_end,)]
# Fill safe forts to their native ideal, then villages to their manor cap.
merge=v+[arg(":lord",2),(try_begin,),(party_slot_ge,":v",TOTAL,1),
    (this_or_next|eq,":lord",P),(is_between,":lord",active_npcs_begin,active_npcs_end),
    (try_begin,),(eq,":lord",P),(assign,":side","$players_kingdom"),
    (else_try,),(store_faction_of_troop,":side",":lord"),(try_end,),
    (assign,":stop",villages_end),(try_for_range,":c",walled_centers_begin,":stop"),
      (neq,":c",":v"),(party_slot_eq,":c",slot_town_lord,":lord"),
      (store_faction_of_party,":f",":c"),(eq,":f",":side"),(assign,":room",0),
      (try_begin,),(lt,":c",walled_centers_end),(neg|party_slot_ge,":c",slot_center_is_besieged_by,1),
        (call_script,"script_party_get_ideal_size",":c"),(party_get_num_companions,":n",":c"),
        (store_sub,":room",reg0,":n"),
      (else_try,),(ge,":c",villages_begin),(party_slot_eq,":c",slot_village_state,svs_normal),
        (party_slot_eq,":c",AWAY,0),(neg|party_slot_ge,":c",slot_village_infested_by_bandits,1),
        (neg|party_slot_ge,":c",slot_center_has_bandits,1),(store_add,":tag",":lord",1),
        (this_or_next|party_slot_eq,":c",TAG,0),(party_slot_eq,":c",TAG,":tag"),
        call("cap",":c"),(party_get_slot,":n",":c",TOTAL),(store_sub,":room",reg0,":n"),
      (try_end,),(gt,":room",0),get(":rows",STACKS),
      (try_for_range_backwards,":i",0,":rows"),(gt,":room",0),call("row",":v",1,":i"),
        (assign,":t",reg0),(assign,":n",reg1),(val_min,":n",":room"),(val_sub,":room",":n"),
        (try_begin,),(lt,":c",walled_centers_end),(party_force_add_members,":c",":t",":n"),
        (else_try,),call("change",":c",":t",":n"),(try_end,),
        (val_mul,":n",-1),call("change",":v",":t",":n"),
      (try_end,),(party_slot_eq,":v",TOTAL,0),(assign,":stop",0),
    (try_end,),
    get(":rows",STACKS),(try_for_range,":i",0,":rows"),call("row",":v",1,":i"),
      (call_script,"script_cc_def_queue",":lord",reg0,reg1),
    (try_end,),put(TOTAL,0),put(STACKS,0),
    (try_begin,),(eq,":lord",P),(str_store_party_name,s17,":v"),(display_message,"str_cc_def_merge"),(try_end,),
    (try_end,),
    (try_for_range,":i",602,609),put(":i",0),(try_end,),
    (try_for_range,":i",721,725),put(":i",0),(try_end,),put(718,0),put(714,0),put(TAG,0),
    (try_begin,),(party_slot_eq,":v",SEEN,1),call("hint",":v"),(try_end,)]
reorg_scripts=[("cc_def_queue",queue),("cc_def_release",release),("cc_def_merge",merge)]
