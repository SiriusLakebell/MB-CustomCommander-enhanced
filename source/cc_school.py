"""Weekly local training. Use native upgrade edges and price the source troop."""
from header_common import *
from cc_guard import held
from header_operations import *
from module_constants import *
from cc_guard import arg,get,put,v,BASE,STACKS,TOTAL,AWAY,P,call

TRAIN,COUNT,COST,DAY = range(721,725)
school_scripts=[
 ("cc_guard_promote",v+[arg(":from",2),arg(":max",3),arg(":budget",4),
    (assign,":count",0),(assign,":paid",0),
    (try_begin,),(gt,":from",0),(gt,":max",0),(neg|troop_is_hero,":from"),
      get(":end",STACKS),(val_add,":end",BASE),(assign,":have",0),
      (try_for_range,":i",BASE,":end"),get(":row",":i"),(store_div,":t",":row",128),
        (eq,":t",":from"),(store_mod,":have",":row",128),(try_end,),
      (val_min,":max",":have"),(gt,":max",0),
      (troop_get_upgrade_troop,":a",":from",0),(gt,":a",0),
      (troop_get_upgrade_troop,":b",":from",1),
      (call_script,"script_game_get_upgrade_cost",":from"),(assign,":price",reg0),(gt,":price",0),
      (try_for_range,":unused",0,":max"),(ge,":budget",":price"),
        (assign,":to",":a"),
        (try_begin,),(gt,":b",0),(store_random_in_range,":roll",0,2),(eq,":roll",1),(assign,":to",":b"),(try_end,),
        (neg|troop_is_hero,":to"),call("change",":v",":from",-1),call("change",":v",":to",1),
        (val_sub,":budget",":price"),(val_add,":paid",":price"),(val_add,":count",1),
      (try_end,),
    (try_end,),(assign,reg0,":count"),(assign,reg1,":paid"),
 ]),
 ("cc_guard_train",v+[
    (store_current_day,":today"),(val_add,":today",1),
    (try_begin,),(neg|party_slot_eq,":v",DAY,":today"),put(DAY,":today"),put(COUNT,0),put(COST,0),
      ]+held(":v")+[get(":school",slot_center_has_school),(val_mod,":school",10),(ge,":school",1),
      (party_slot_ge,":v",TOTAL,1),(party_slot_eq,":v",AWAY,0),(party_slot_eq,":v",slot_village_state,svs_normal),
      (neg|party_slot_ge,":v",slot_village_infested_by_bandits,1),(neg|party_slot_ge,":v",slot_center_has_bandits,1),
      get(":culture",slot_center_culture),(ge,":culture","fac_culture_1"),(le,":culture","fac_culture_6"),
      get(":lord",slot_town_lord),(assign,":budget",0),
      (try_begin,),(eq,":lord",P),(party_slot_eq,":v",TRAIN,1),(store_troop_gold,":budget",P),
      (else_try,),(is_between,":lord",active_npcs_begin,active_npcs_end),
        (store_faction_of_party,":f",":v"),(store_faction_of_troop,":side",":lord"),(eq,":f",":side"),
        (call_script,"script_cc_patrol_funds",":lord"),(ge,reg0,500),(assign,":budget",reg0),
      (try_end,),(gt,":budget",0),
      (faction_get_slot,":root",":culture",slot_faction_tier_1_troop),(gt,":root",0),
      (assign,":n",0),(assign,":cost",0),
      (try_begin,),(eq,":school",2),
        (store_random_in_range,":offset",0,2),
        (try_for_range,":i",0,2),(eq,":n",0),
          (store_add,":path",":offset",":i"),(val_mod,":path",2),
          (troop_get_upgrade_troop,":second",":root",":path"),(gt,":second",0),
          call("promote",":v",":second",1,":budget"),(assign,":n",reg0),(assign,":cost",reg1),(val_sub,":budget",":cost"),
        (try_end,),
      (try_end,),
      (store_add,":max",":school",1),call("promote",":v",":root",":max",":budget"),
      (val_add,":n",reg0),(val_add,":cost",reg1),(gt,":n",0),put(COUNT,":n"),put(COST,":cost"),
      (try_begin,),(eq,":lord",P),(troop_remove_gold,P,":cost"),
      (else_try,),
        (troop_get_slot,":cash",":lord",slot_troop_wealth),(val_sub,":cash",":cost"),(troop_set_slot,":lord",slot_troop_wealth,":cash"),
        (troop_get_slot,":spent",":lord",1621),(val_add,":spent",":cost"),(troop_set_slot,":lord",1621,":spent"),
      (try_end,),
    (try_end,),
 ]),
 ("cc_guard_school_week",[
    (try_for_range,":v",villages_begin,villages_end),
      (try_begin,),(neg|party_slot_eq,":v",slot_town_lord,P),put(TRAIN,0),(try_end,),
      call("train",":v"),
    (try_end,),
 ]),
]

# First construction and personality bonuses are applied later by cc_work_choose.
scores=v+[arg(":item",2),get(":risk",719),get(":n",TOTAL),get(":lv",":item"),
          (assign,reg0,0),(try_begin,)]
for idx,(item,level,minimum,weights) in enumerate([
    (slot_center_has_school,0,5,(55,85,100)),
    (slot_center_has_school,1,10,(40,75,95)),
    (slot_center_has_manor,0,15,(45,95,115)),
    (slot_center_has_manor,1,40,(25,70,105)),
]):
    if idx: scores.append((else_try,))
    # With no manor, 15 is already below two thirds of the 30-man cap.
    scores += [(eq,":item",item),(eq,":lv",level),(ge,":n",minimum),
               (assign,reg0,weights[0]),(try_begin,),(eq,":risk",1),(assign,reg0,weights[1]),
               (else_try,),(eq,":risk",2),(assign,reg0,weights[2]),(try_end,)]
school_scripts.append(("cc_school_score",scores+[(try_end,)]))
