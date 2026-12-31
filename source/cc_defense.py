"""Village guards on the map. Only the tagged party can write back survivors."""
from header_common import *
from header_operations import *
from header_parties import *
from module_constants import *
from cc_guard import SEEN,P,M,TOTAL,STACKS,BASE,AWAY,DUE,get,put,arg,v

PHASE,FORT,LORD,SIDE,COVER,LOSS,HOME = range(710,717)
PT="pt_cc_guard"
# One pending outcome per sortie. 730..736 are lifetime village counters.
PENDING=737
def count(i):
    return [get(":stat",730+i),(val_add,":stat",1),put(730+i,":stat")]
def finish(mode,i):
    return [(try_begin,),(party_slot_eq,":v",PENDING,mode),put(PENDING,0)]+count(i)+[(try_end,)]
wiped=finish(1,2)+finish(2,5)
def call(n,*a): return (call_script,"script_cc_def_"+n)+a
def notice(n):
    return [(try_begin,),(party_slot_eq,":v",LORD,P),(str_store_party_name,s17,":v"),
            (display_message,"str_cc_def_"+n),(try_end,)]
def order(mode,target):
    return [(party_set_ai_behavior,":p",mode),(party_set_ai_object,":p",target)]
def unit(t):
    return [(store_character_level,":power",t),(val_add,":power",12),
            (val_mul,":power",":power"),(val_div,":power",100)]
def accessible(c):
    return [(is_between,c,walled_centers_begin,walled_centers_end),
            (store_faction_of_party,":side",c),(eq,":side",":f"),
            (neg|party_slot_ge,c,slot_center_is_besieged_by,1)]
detach=[(try_begin,),(party_get_attached_to,":at",":p"),(ge,":at",0),(party_detach,":p"),(try_end,)]
clear=[put(PENDING,0),put(AWAY,0),put(PHASE,0),put(FORT,0)]
wipe=[put(TOTAL,0),put(STACKS,0)]
rows=[get(":end",STACKS),(val_add,":end",BASE),(try_for_range,":i",BASE,":end"),
      get(":n",":i"),(store_div,":t",":n",128),(val_mod,":n",128)]
scripts_defense=[
 ("cc_def_join",[arg(":p",1),arg(":enemy",2),arg(":player_rel",3),arg(":enemy_rel",4),arg(":side",5),
    (assign,reg0,-1),(party_get_slot,":v",":p",HOME),
    (try_begin,),(is_between,":v",villages_begin,villages_end),(party_slot_eq,":v",AWAY,":p"),
      (party_slot_eq,":v",PHASE,1),(party_slot_eq,":v",slot_village_state,svs_being_raided),
      get(":r",slot_village_raided_by),
      (try_begin,),(eq,":r",":enemy"),(ge,":player_rel",0),(lt,":enemy_rel",0),(assign,reg0,0),
      (else_try,),(eq,":r",M),(lt,":player_rel",0),(gt,":enemy_rel",0),(assign,reg0,":side"),
      (try_end,),
    (try_end,)]),
 ("cc_def_bonus",v+[arg(":s",2),get(":lv",slot_center_has_watch_tower),(val_mod,":lv",10),
    (val_min,":lv",2),(val_mul,":lv",15),(val_add,":lv",100),
    (store_mul,reg0,":s",":lv"),(val_div,reg0,100)]),
 ("cc_def_field",[arg(":p",1),arg(":s",2),(assign,reg0,":s"),
    (try_begin,),(party_get_template_id,":pt",":p"),(eq,":pt",PT),
      (party_get_slot,":v",":p",HOME),(is_between,":v",villages_begin,villages_end),
      (party_slot_eq,":v",AWAY,":p"),(party_slot_eq,":v",PHASE,1),
      (party_slot_eq,":v",slot_village_state,svs_being_raided),
      (store_distance_to_party_from_party,":d",":p",":v"),(lt,":d",raid_distance),
      call("bonus",":v",":s"),(try_end,)]),
 ("cc_def_power",v+[(assign,":s",0)]+rows+unit(":t")+[
    (val_mul,":power",":n"),(val_add,":s",":power"),(try_end,),call("bonus",":v",":s")]),
 ("cc_def_bandits",v+[arg(":b",2),(assign,":blocked",0),
    (try_begin,),(party_slot_ge,":v",TOTAL,1),(party_slot_eq,":v",AWAY,0),
      (party_slot_eq,":v",slot_village_state,svs_normal),
      (store_character_level,":num",P),(val_add,":num",10),(val_mul,":num",12),(val_div,":num",10),
      ]+unit(":b")+[(val_mul,":power",":num"),call("power",":v"),(ge,reg0,":power"),
      (assign,":blocked",1)]+count(6)+[(val_mul,":power",2),
      (try_begin,),(gt,":power",reg0),get(":n",STACKS),(val_sub,":n",1),(val_add,":n",BASE),
        get(":t",":n"),(val_div,":t",128),(call_script,"script_cc_guard_change",":v",":t",-1),
      (try_end,),get(":lord",slot_town_lord),put(LORD,":lord")]+notice("bandits")+[
    (try_end,),(assign,reg0,":blocked")]),
 ("cc_def_fort",v+[arg(":p",2),get(":f",SIDE),get(":c",slot_village_bound_center),
    (try_begin,)]+accessible(":c")+[(assign,reg0,":c"),
    (else_try,),(assign,reg0,-1),(assign,":best",99999),
      (try_for_range,":c",walled_centers_begin,walled_centers_end)]+accessible(":c")+[
        (store_distance_to_party_from_party,":d",":p",":c"),(lt,":d",":best"),
        (assign,":best",":d"),(assign,reg0,":c"),(try_end,),
    (try_end,)]),
 ("cc_def_start",v+[arg(":r",2),
    (try_begin,),(party_slot_eq,":v",AWAY,0),(party_slot_ge,":v",TOTAL,1),
      (store_faction_of_party,":f",":v"),get(":lord",slot_town_lord),
      (set_spawn_radius,0),(spawn_around_party,":v",PT),(assign,":p",reg0),
      (gt,":p",0),(party_is_active,":p"),(party_set_faction,":p",":f"),
      (party_set_slot,":p",HOME,":v"),put(AWAY,":p"),put(SIDE,":f"),put(LORD,":lord"),
      (try_begin,),(party_slot_eq,":v",SEEN,1),(call_script,"script_cc_guard_hint",":v"),(try_end,),
      (str_store_party_name,s17,":v"),(party_set_name,":p","str_cc_def_name"),
      (party_set_ai_initiative,":p",0)]+rows+[(party_force_add_members,":p",":t",":n"),(try_end,),
      (call_script,"script_party_calculate_regular_strength",":r"),(assign,":enemy",reg0),
      (val_add,":enemy",10),(val_mul,":enemy",4),call("power",":v"),(val_mul,reg0,5),
      (assign,":fort",-1),(try_begin,),(lt,reg0,":enemy"),call("fort",":v",":p"),(assign,":fort",reg0),(try_end,),
      (try_begin,),(gt,":fort",0),put(PENDING,2)]+count(3)+[put(PHASE,2),put(FORT,":fort"),(store_add,":key",":r",1),put(COVER,":key")
        ]+order(ai_bhvr_travel_to_party,":fort")+notice("run")+[
      (else_try,),put(PENDING,1)]+count(0)+[put(PHASE,1),(party_set_courage,":p",15)]+order(ai_bhvr_attack_party,":r")+notice("fight")+[
      (try_end,),
    (try_end,)]),
 ("cc_def_tick",v+[get(":p",AWAY),
    (try_begin,),(party_is_active,":p"),(party_get_template_id,":pt",":p"),(eq,":pt",PT),
      (party_slot_eq,":p",HOME,":v"),
      (try_begin,),(party_get_battle_opponent,":opp",":p"),(lt,":opp",0),
        # Only debit casualties from the original roster, never import rescued troops.
        get(":end",STACKS),(val_add,":end",BASE),
        (try_for_range_backwards,":i",BASE,":end"),
          get(":n",":i"),(store_div,":t",":n",128),(val_mod,":n",128),
          (party_count_members_of_type,":left",":p",":t"),(lt,":left",":n"),
          (val_sub,":left",":n"),(call_script,"script_cc_guard_change",":v",":t",":left"),
        (try_end,),
        get(":phase",PHASE),get(":f",SIDE),get(":owner",LORD),(store_faction_of_party,":now",":v"),
        (assign,":lost",0),(try_begin,),(this_or_next|neq,":f",":now"),
          (neg|party_slot_eq,":v",slot_town_lord,":owner"),(assign,":lost",1),put(DUE,0),(try_end,),
        (try_begin,),(party_slot_eq,":v",TOTAL,0)]+wiped+detach+[(remove_party,":p")]+clear+notice("lost")+[
        (else_try,),(eq,":lost",0),(party_slot_eq,":v",slot_village_state,svs_normal)
          ]+finish(1,1)+[put(PENDING,0)]+detach+[(store_distance_to_party_from_party,":d",":p",":v"),
          (try_begin,),(lt,":d",2),(remove_party,":p")]+clear+notice("back")+[
          (else_try,),put(PHASE,4)]+order(ai_bhvr_travel_to_party,":v")+[(try_end,),
        (else_try,),(eq,":lost",0),(eq,":phase",1),(party_slot_eq,":v",slot_village_state,svs_being_raided),
          get(":r",slot_village_raided_by),(ge,":r",0),(party_is_active,":r"),
          (store_distance_to_party_from_party,":d",":r",":v"),(lt,":d",raid_distance)
          ]+order(ai_bhvr_attack_party,":r")+[
        (else_try,),(try_begin,),(eq,":lost",1),put(PENDING,0),
          (else_try,),(party_slot_eq,":v",slot_village_state,svs_looted)]+finish(1,2)+[(try_end,),get(":old",FORT),(assign,":dest",-1),
          (try_begin,)]+accessible(":old")+[(assign,":dest",":old"),
          (else_try,),call("fort",":v",":p"),(assign,":dest",reg0),put(FORT,":dest"),(try_end,),
          (try_begin,),(lt,":dest",1)]+detach+[
            (try_begin,),(eq,":lost",1),(remove_party,":p")]+clear+wipe+notice("lost")+[
            (else_try,),put(PHASE,4)]+order(ai_bhvr_travel_to_party,":v")+[(try_end,),
          (else_try,),(store_distance_to_party_from_party,":d",":p",":dest"),(lt,":d",2),
            (try_begin,),(eq,":lost",1)]+detach+rows+[(party_force_add_members,":dest",":t",":n"),(try_end,),
              (remove_party,":p")]+clear+wipe+notice("merge")+[
            (else_try,),(party_get_attached_to,":at",":p"),(neq,":at",":dest")]+detach+[
              (party_attach_to_party,":p",":dest")]+notice("safe")+[(try_end,),put(PHASE,3),put(PENDING,0),
          (else_try,)]+detach+[put(PHASE,2)]+order(ai_bhvr_travel_to_party,":dest")+[(try_end,),
        (try_end,),
      (try_end,),
    (else_try,)]+wiped+clear+wipe+notice("lost")+[(try_end,),
    (try_begin,),(party_slot_eq,":v",AWAY,0),(party_slot_eq,":v",SEEN,1),
      (call_script,"script_cc_guard_hint",":v"),(try_end,)]),
 ("cc_def_loss",v+[arg(":r",2),(store_add,":key",":r",1),(assign,reg0,60)]+finish(1,2)+[
    (try_begin,),(party_slot_eq,":v",COVER,":key"),(party_slot_eq,":v",PHASE,3),
      get(":p",AWAY),(gt,":p",0),(party_is_active,":p"),(party_slot_eq,":p",HOME,":v"),
      (party_get_attached_to,":at",":p"),(gt,":at",0),(party_slot_eq,":v",FORT,":at"),
      get(":f",SIDE),get(":lord",LORD),(party_slot_eq,":v",slot_town_lord,":lord"),(party_get_template_id,":pt",":p"),(eq,":pt",PT)]+accessible(":at")+[(assign,reg0,36)]+count(4)+[(try_end,),put(LOSS,reg0),put(COVER,0)]),
]
defense_strings=[("cc_def_"+k,t) for k,t in [
 ("name","{s17} guard"),("run","The guard of {s17} is escorting villagers to safety."),
 ("safe","The guard of {s17} reached shelter."),("fight","The guard of {s17} is fighting the raiders."),
 ("lost","The guard of {s17} has been lost."),("back","The guard of {s17} has returned."),
 ("merge","The former guard of {s17} joined a friendly garrison."),("bandits","The guard of {s17} repelled bandits.")]]
