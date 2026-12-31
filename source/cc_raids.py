"""NPC raid selection. Read the same regulars and tower bonus as village defence."""
from header_common import *
from header_operations import *
from module_constants import *
from cc_guard import arg,get,held,TOTAL,AWAY

SKIP,UNTIL=741,742 # on the attacking party only
def raid(name,*args): return (call_script,"script_cc_raid_"+name)+args
def regulars(p): return (call_script,"script_party_calculate_regular_strength",p)
p=[arg(":p",1)]
pv=p+[arg(":v",2)]

# Count nearby followers once per selection pass. Ignore unattached bystanders.
force=p+[(assign,":power",0),(try_begin,),(gt,":p",0),(party_is_active,":p"),
    (party_get_num_companion_stacks,":rows",":p"),(gt,":rows",0),regulars(":p"),(assign,":power",reg0),(store_faction_of_party,":side",":p"),
    (try_for_range,":leader",active_npcs_begin,active_npcs_end),
      (troop_get_slot,":ally",":leader",slot_troop_leaded_party),(gt,":ally",0),(neq,":ally",":p"),
      (party_is_active,":ally"),(party_slot_eq,":ally",slot_party_type,spt_kingdom_hero_party),
      (party_slot_eq,":ally",slot_party_ai_state,spai_accompanying_army),
      (party_slot_eq,":ally",slot_party_ai_object,":p"),
      (party_get_num_companion_stacks,":rows",":ally"),(gt,":rows",0),
      (party_stack_get_troop_id,":first",":ally",0),(eq,":first",":leader"),
      (store_faction_of_party,":other",":ally"),(eq,":side",":other"),
      (store_distance_to_party_from_party,":d",":ally",":p"),(lt,":d",4),
      (party_get_attached_to,":at",":ally"),(lt,":at",0),
      (party_get_battle_opponent,":enemy",":ally"),(lt,":enemy",0),
      regulars(":ally"),(val_div,reg0,2),(val_add,":power",reg0),
    (try_end,),(try_end,),(assign,reg0,":power")]

# A stable inclination for each party/village and half-day. Never reroll per AI tick.
weight=[arg(":ratio",1),arg(":rep",2),arg(":prosperity",3),(assign,reg0,0),
    (try_begin,),(ge,":ratio",200),(assign,reg0,100),
    (else_try,),(ge,":ratio",70),
      (try_begin,),(ge,":ratio",150),(assign,reg0,85),
      (else_try,),(ge,":ratio",100),(assign,reg0,55),
      (else_try,),(assign,reg0,15),(try_end,),
      (try_begin,),(this_or_next|eq,":rep",lrep_quarrelsome),(eq,":rep",lrep_debauched),(val_add,reg0,10),
      (else_try,),(this_or_next|eq,":rep",lrep_martial),(eq,":rep",lrep_selfrighteous),(val_add,reg0,5),
      (else_try,),(this_or_next|eq,":rep",lrep_cunning),(eq,":rep",lrep_goodnatured),(val_sub,reg0,5),(try_end,),
      (val_min,":prosperity",100),(val_div,":prosperity",5),(val_sub,":prosperity",10),
      (val_add,reg0,":prosperity"),(val_max,reg0,5),(val_min,reg0,95),
    (try_end,)]

# Zero vetoes a target. Positive weights also scale its native desirability.
rate=pv+[arg(":power",3),(assign,":result",0),(assign,reg1,0),
    (try_begin,),(is_between,":v",villages_begin,villages_end),(gt,":p",0),(party_is_active,":p"),
      (party_get_num_companion_stacks,":rows",":p"),(gt,":rows",0),
      (party_slot_eq,":v",slot_village_state,svs_normal),
      (store_faction_of_party,":side",":p"),(store_faction_of_party,":other",":v"),(neq,":side",":other"),
      (store_relation,":rel",":other",":side"),(lt,":rel",0),
      (store_current_hours,":hour"),(party_get_slot,":until",":p",UNTIL),
      (this_or_next|neg|party_slot_eq,":p",SKIP,":v"),(ge,":hour",":until"),
      (assign,":result",100),
      (try_begin,),(party_slot_ge,":v",TOTAL,1),(party_slot_eq,":v",AWAY,0)]+held(":v")+[
        (call_script,"script_cc_def_power",":v"),(assign,":guard",reg0),(gt,":guard",0),
        (val_div,":hour",12),(store_mul,":seed",":hour",37),(store_mul,":n",":p",53),
        (val_add,":seed",":n"),(store_mul,":n",":v",71),(val_add,":seed",":n"),
        (store_mod,":error",":seed",21),(val_add,":error",90),(val_mul,":guard",":error"),
        (val_mul,":power",10000),(val_div,":power",":guard"),
        (party_stack_get_troop_id,":lord",":p",0),(troop_get_slot,":rep",":lord",slot_lord_reputation_type),
        get(":wealth",slot_town_prosperity),raid("weight",":power",":rep",":wealth"),
        (val_mod,":seed",100),(assign,":result",0),
        (try_begin,),(lt,":seed",reg0),(assign,":result",reg0),
        (else_try,),(assign,reg1,1),(try_end,),
      (try_end,),
    (try_end,),(assign,reg0,":result")]

# Rechecking existing orders must not cancel this party's ongoing raid.
review=pv+[(try_begin,),(is_between,":v",villages_begin,villages_end),
    (party_slot_eq,":v",slot_village_state,svs_being_raided),(party_slot_eq,":v",slot_village_raided_by,":p"),
    (assign,reg0,100),
    (else_try,),raid("force",":p"),raid("rate",":p",":v",reg0),(try_end,)]
pick=pv+[raid("force",":p"),(assign,":power",reg0),(assign,":best",0),(assign,":chosen",0),
    (try_for_range,":c",villages_begin,villages_end),(lt,":best",100),
      (store_distance_to_party_from_party,":d",":c",":p"),(lt,":d",15),
      raid("rate",":p",":c",":power"),(gt,reg0,":best"),(assign,":best",reg0),(assign,":chosen",":c"),
    (try_end,),
    (try_begin,),(eq,":chosen",0),raid("rate",":p",":v",":power"),(gt,reg0,0),(assign,":chosen",":v"),(try_end,),
    (assign,reg0,":chosen")]
# On a failed pick, reg1 belongs to the final fallback rating, not the candidate loop.
abort=pv+[arg(":veto",3),(try_begin,),(eq,":veto",1),(is_between,":v",villages_begin,villages_end),
    (party_slot_eq,":v",slot_village_state,svs_normal),get(":n",743),(val_add,":n",1),
    (party_set_slot,":v",743,":n"),(try_end,),(store_current_hours,":until"),(val_add,":until",12),
    (party_set_slot,":p",SKIP,":v"),(party_set_slot,":p",UNTIL,":until"),
    (party_set_slot,":p",slot_party_ai_substate,0),(party_set_slot,":p",slot_party_follow_me,0),
    (call_script,"script_party_set_ai_state",":p",spai_undefined,-1)]
raid_scripts=[("cc_raid_"+k,ops) for k,ops in [
    ("force",force),("weight",weight),("rate",rate),("review",review),("pick",pick),("abort",abort)]]

# Count committed NPC attempts only. Never count speculative target scans.
DETER,START,WON,STOP,GUARDED,HELD_WON,LIVE=range(743,750)
def bump(slot):
    return [get(":count",slot),(val_add,":count",1),(party_set_slot,":v",slot,":count")]

begin=[arg(":v",1),(try_begin,),(party_slot_eq,":v",LIVE,0)]+bump(START)+[
    (party_set_slot,":v",LIVE,1),
    (try_begin,),(party_slot_ge,":v",TOTAL,1),(party_slot_eq,":v",AWAY,0)]+held(":v")+[
      (party_set_slot,":v",LIVE,2)]+bump(GUARDED)+[(try_end,),(try_end,)]
finish=[arg(":v",1),arg(":state",2),(try_begin,),(is_between,":v",villages_begin,villages_end),
    (neq,":state",svs_being_raided),get(":active",LIVE),(gt,":active",0),(party_set_slot,":v",LIVE,0),
    (try_begin,),(eq,":state",svs_looted)]+bump(WON)+[
      (try_begin,),(eq,":active",2)]+bump(HELD_WON)+[(try_end,),
    (else_try,)]+bump(STOP)+[(try_end,),(try_end,)]

# reg41 villages, 42 deterred, 43 starts, 44 guarded starts, 45 won,
# 46 interrupted, 47 live, 48/49 success percentages among resolved raids.
ledger=[arg(":realm",1),(assign,":guard_live",0),(assign,":guard_won",0)]
ledger += [(assign,reg(i),0) for i in range(41,48)]+[
    (try_for_range,":v",villages_begin,villages_end),(store_faction_of_party,":f",":v"),(eq,":f",":realm"),
      (val_add,reg(41),1)]
for i,k in enumerate([DETER,START,GUARDED,WON,STOP],42):
    ledger += [get(":n",k),(val_add,reg(i),":n")]
ledger += [get(":n",HELD_WON),(val_add,":guard_won",":n"),get(":live",LIVE),
      (try_begin,),(gt,":live",0),(val_add,reg(47),1),(try_end,),
      (try_begin,),(eq,":live",2),(val_add,":guard_live",1),(try_end,),
    (try_end,),
    (store_sub,":guard_done",reg(44),":guard_live"),
    (store_add,":bare_done",reg(45),reg(46)),(val_sub,":bare_done",":guard_done"),
    (store_sub,":bare_won",reg(45),":guard_won")]
for i,prefix in [(48,":guard"),(49,":bare")]:
    ledger += [(assign,reg(i),-1),(try_begin,),(gt,prefix+"_done",0),
               (store_mul,reg(i),prefix+"_won",100),(val_div,reg(i),prefix+"_done"),(try_end,)]
raid_scripts += [("cc_raid_begin",begin),("cc_raid_finish",finish),("cc_raid_ledger",ledger)]
