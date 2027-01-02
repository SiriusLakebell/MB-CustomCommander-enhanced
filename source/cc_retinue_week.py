"""5.6C. Weekly settlement after wages, before cc_week_close. No daily spawns."""
from header_common import *
from header_operations import *
from module_constants import (slot_troop_wealth,slot_troop_occupation,slto_kingdom_hero,
    slot_troop_prisoner_of_party,slot_party_type,spt_kingdom_hero_party,
    slot_center_is_besieged_by,slot_town_wealth)
from cc_retinue_start import (call,FIRST,SECOND,NUM,DEN,KIND,FROZEN,FATHER,SON,ISSUED,
    slot_troop_leaded_party,slot_town_lord,towns_begin,castles_end,centers_end)

STAMP,ROLL_DATE,ROLL,FRACTION,NEW,OLD,RATE,HIRED,SPENT,SHIFTED = range(2421,2431)

TOTAL_HIRED,TOTAL_SPENT=2432,2433

# Pause unless actually leading the army. Landlessness overrides the location.
rate=[
    (store_script_param,":t",1),(assign,reg0,0),
    (try_begin,),(troop_slot_eq,":t",ISSUED,1),
        (troop_slot_eq,":t",slot_troop_occupation,slto_kingdom_hero),
        (neg|troop_slot_ge,":t",slot_troop_prisoner_of_party,0),
        (troop_get_slot,":p",":t",slot_troop_leaded_party),(gt,":p",0),(party_is_active,":p"),
        (party_slot_eq,":p",slot_party_type,spt_kingdom_hero_party),
        (party_get_num_companions,":size",":p"),(gt,":size",0),
        (party_stack_get_troop_id,":leader",":p",0),(eq,":leader",":t"),
        (assign,reg0,1),
        (try_for_range,":c",towns_begin,centers_end),
            (party_slot_eq,":c",slot_town_lord,":t"),(assign,reg0,2),
        (try_end,),
        (eq,reg0,2),(party_get_attached_to,":at",":p"),
        (try_begin,),(lt,":at",0),(party_get_cur_town,":at",":p"),(try_end,),
        (is_between,":at",towns_begin,castles_end),
        (try_begin,),(party_slot_eq,":at",slot_town_lord,":t"),(assign,reg0,4),
        (else_try,),(store_faction_of_party,":side",":p"),(store_faction_of_party,":host",":at"),
            (store_relation,":rel",":side",":host"),(ge,":rel",0),(assign,reg0,3),
        (try_end,),
    (try_end,),
]

# One roll per company. Cache both shares so settlement order cannot create a second roll.
quota=[
    (store_script_param,":t",1),(store_script_param,":date",2),
    (troop_get_slot,":a",":t",FATHER),(troop_get_slot,":b",":t",SON),
    (try_begin,),(neg|troop_slot_eq,":a",ROLL_DATE,":date"),
        (troop_set_slot,":a",ROLL_DATE,":date"),
        (troop_get_slot,":unit",":t",FIRST),(store_character_level,":lv",":unit"),
        (try_begin,),(ge,":lv",40),(assign,":base",1),
        (else_try,),(ge,":lv",36),(assign,":base",2),
        (else_try,),(ge,":lv",32),(assign,":base",3),
        (else_try,),(assign,":base",4),(try_end,),
        (store_random_in_range,":roll",0,3),(val_add,":roll",":base"),
        (try_begin,),(gt,":b",0),call("cap",":a"),
            (store_mul,":left",":roll",reg2),(store_random_in_range,":extra",0,reg1),
            (val_add,":left",":extra"),(val_div,":left",reg1),
            (store_sub,":right",":roll",":left"),(troop_set_slot,":b",ROLL,":right"),
            (assign,":roll",":left"),
        (try_end,),
        (troop_set_slot,":a",ROLL,":roll"),
    (try_end,),
    (troop_get_slot,reg0,":t",ROLL),
]

# Count ordinary soldiers separately and find the lowest-level healthy line soldier.
# Exclude heroes, messengers, guards, private templates and special/event troops.
ranges = [("swadian","recruit"),("vaegir","recruit"),("khergit","tribesman"),
          ("nord","recruit"),("rhodok","tribesman"),("sarranid","recruit")]
line = [(this_or_next|is_between,":u","trp_farmer","trp_mercenaries_end")]
for prefix,start in ranges:
    line.append((this_or_next|is_between,":u","trp_"+prefix+"_"+start,"trp_"+prefix+"_messenger"))
line[-1]=(is_between,)+line[-1][1:]
scan=[
    (store_script_param,":p",1),(assign,":ordinary",0),(assign,":weak",-1),
    (assign,":lowest",999),(assign,":raw",0),
    (party_get_num_companion_stacks,":count",":p"),
    (try_for_range,":i",1,":count"),
        (party_stack_get_troop_id,":u",":p",":i"),(party_stack_get_size,":n",":p",":i"),
        (call_script,"script_npc_get_troop_wage",":u",":p"),(val_mul,reg0,":n"),(val_add,":raw",reg0),
        (neg|troop_is_hero,":u"),(lt,":u","trp_cc_probe"),(val_add,":ordinary",":n"),
        (party_stack_get_num_wounded,":hurt",":p",":i"),(gt,":n",":hurt"),
    ]+line+[
        (store_character_level,":lv",":u"),(lt,":lv",":lowest"),
        (assign,":weak",":u"),(assign,":lowest",":lv"),
    (try_end,),
    (assign,reg0,":ordinary"),(assign,reg1,":weak"),(assign,reg2,":raw"),
]

# Sum all direct garrisons, and find a safe affordable posting if replacement is needed.
garrisons=[
    (store_script_param,":t",1),(store_script_param,":weak",2),
    (assign,":pay",0),(assign,":dest",-1),(assign,":extra",0),
    (try_for_range,":c",towns_begin,castles_end),
        (party_slot_eq,":c",slot_town_lord,":t"),
        (call_script,"script_calculate_weekly_party_wage",":c"),(assign,":bill",reg0),(val_add,":pay",":bill"),
        (gt,":weak",0),(lt,":dest",0),(neg|party_slot_ge,":c",slot_center_is_besieged_by,0),
        (call_script,"script_party_get_ideal_size",":c"),(party_get_num_companions,":n",":c"),(lt,":n",reg0),
        (call_script,"script_npc_get_troop_wage",":weak",":c"),(val_add,":bill",reg0),
        (party_slot_ge,":c",slot_town_wealth,":bill"),(assign,":dest",":c"),(assign,":extra",reg0),
    (try_end,),
    (store_add,reg0,":pay",":extra"),(assign,reg1,":dest"),
]

# Make room only after both additions have succeeded. Undo any staged additions on failure.
deliver=[
    (store_script_param,":p",1),(store_script_param,":u",2),
    (store_script_param,":weak",3),(store_script_param,":dest",4),(assign,":ok",0),
    (try_begin,),(party_add_members,":p",":u",1),(eq,reg0,1),
        (try_begin,),(lt,":weak",0),(assign,":ok",1),
        (else_try,),(party_add_members,":dest",":weak",1),(eq,reg0,1),
            (party_remove_members,":p",":weak",1),
            (try_begin,),(eq,reg0,1),(assign,":ok",1),
            (else_try,),(party_remove_members,":dest",":weak",1),(try_end,),
        (try_end,),
        (eq,":ok",0),(party_remove_members,":p",":u",1),
    (try_end,),(assign,reg0,":ok"),
]

# Quote each marginal recruit with actual field leadership and all direct garrisons.
buy=[
    (store_script_param,":t",1),(store_script_param,":p",2),(store_script_param,":u",3),
    (assign,":paid",0),(assign,":shift",0),
    (try_begin,),
        (call_script,"script_party_get_ideal_size",":p"),(assign,":ideal",reg0),(gt,":ideal",0),
        (party_get_num_companions,":size",":p"),call("scan",":p"),
        (assign,":ordinary",reg0),(assign,":weak",reg1),(assign,":raw",reg2),
        (try_begin,),(lt,":size",":ideal"),(assign,":weak",-1),
        (else_try,),(gt,":weak",0),(val_sub,":ordinary",1),
            (call_script,"script_npc_get_troop_wage",":weak",":p"),(val_sub,":raw",reg0),
        (try_end,),
        (this_or_next|lt,":size",":ideal"),(gt,":weak",0),
        (val_mul,":ordinary",5),(val_mul,":ideal",3),(ge,":ordinary",":ideal"),
        (call_script,"script_game_get_join_cost",":u"),(assign,":price",reg0),(gt,":price",0),
        (troop_get_slot,":cash",":t",slot_troop_wealth),(val_sub,":cash",":price"),(ge,":cash",0),
        (call_script,"script_npc_get_troop_wage",":u",":p"),(val_add,":raw",reg0),
        (store_skill_level,":lead","skl_leadership",":t"),(val_mul,":lead",5),
        (store_sub,":factor",100,":lead"),(val_mul,":raw",":factor"),(val_div,":raw",100),
        call("garrisons",":t",":weak"),(assign,":dest",reg1),
        (this_or_next|lt,":weak",0),(gt,":dest",0),
        (val_add,":raw",reg0),(val_mul,":raw",2),(ge,":cash",":raw"),
        call("deliver",":p",":u",":weak",":dest"),(eq,reg0,1),
        (troop_set_slot,":t",slot_troop_wealth,":cash"),
        (troop_get_slot,":book",":t",1621),(val_add,":book",":price"),(troop_set_slot,":t",1621,":book"),
        (assign,":paid",":price"),(try_begin,),(gt,":weak",0),(assign,":shift",1),(try_end,),
    (try_end,),(assign,reg0,":paid"),(assign,reg1,":shift"),
]

# Personal and family headroom. An excess on one side blocks shared over-recruitment.
room=[
    (store_script_param,":t",1),call("cap",":t"),(assign,":total",reg1),(assign,":limit",reg0),
    call("status",":t"),(assign,":active",reg41),(val_sub,":limit",":active"),
    (try_begin,),(troop_get_slot,":other",":t",SON),(gt,":other",0),(troop_slot_eq,":t",FROZEN,0),
        (try_begin,),(eq,":other",":t"),(troop_get_slot,":other",":t",FATHER),(try_end,),
        call("status",":other"),(val_sub,":total",reg41),(val_sub,":total",":active"),(val_min,":limit",":total"),
    (try_end,),(assign,reg0,":limit"),(assign,reg1,":active"),
]

# Consume oldest whole vacancies first. Fractions survive across weeks; unused
# whole vacancies last through two further settlements, even if activity pauses.
week=[
    (store_script_param,":t",1),
    (try_begin,),(troop_slot_ge,":t",KIND,1),
        (assign,":date","$g_next_pay_time"),(gt,":date",0),(neg|troop_slot_ge,":t",STAMP,":date"),
        (troop_set_slot,":t",STAMP,":date"),
        (store_troop_faction,":side",":t"),call("align",":t",":side"),
        (troop_get_slot,":old",":t",OLD),(troop_get_slot,":prev",":t",NEW),
        (assign,":fresh",0),(assign,":bought",0),(assign,":spent",0),(assign,":moved",0),
        call("rate",":t"),(assign,":rate",reg0),(troop_set_slot,":t",RATE,":rate"),
        (try_begin,),(gt,":rate",0),
            call("room",":t"),(assign,":space",reg0),(assign,":active",reg1),
            (try_begin,),(le,":space",0),
                (assign,":prev",0),(troop_set_slot,":t",FRACTION,0),
            (else_try,),
                call("quota",":t",":date"),(val_mul,reg0,":rate"),
                (troop_get_slot,":points",":t",FRACTION),(val_add,":points",reg0),
                (store_div,":fresh",":points",4),(val_mod,":points",4),(troop_set_slot,":t",FRACTION,":points"),
                (store_add,":tries",":old",":prev"),(val_add,":tries",":fresh"),(val_min,":tries",":space"),
                (troop_get_slot,":p",":t",slot_troop_leaded_party),
                (party_get_battle_opponent,":enemy",":p"),
                (try_begin,),(ge,":enemy",0),(assign,":tries",0),(try_end,),
                (troop_get_slot,":first",":t",FIRST),(troop_get_slot,":second",":t",SECOND),
                (troop_get_slot,":num",":t",NUM),(troop_get_slot,":den",":t",DEN),
                (party_count_companions_of_type,":left",":p",":first"),(store_div,":half",":den",2),
                (try_for_range,":unused",0,":tries"),(gt,":tries",0),
                    (assign,":u",":first"),
                    (try_begin,),(gt,":second",0),
                        (store_add,":target",":active",1),(val_mul,":target",":num"),
                        (val_add,":target",":half"),(val_div,":target",":den"),
                        (ge,":left",":target"),(assign,":u",":second"),
                    (try_end,),
                    call("buy",":t",":p",":u"),
                    (try_begin,),(le,reg0,0),(assign,":tries",0),
                    (else_try,),(val_add,":spent",reg0),(val_add,":moved",reg1),
                        (val_add,":active",1),(val_add,":bought",1),
                        (try_begin,),(eq,":u",":first"),(val_add,":left",1),(try_end,),
                        (try_begin,),(gt,":old",0),(val_sub,":old",1),
                        (else_try,),(gt,":prev",0),(val_sub,":prev",1),
                        (else_try,),(val_sub,":fresh",1),(try_end,),
                    (try_end,),
                (try_end,),
                (try_begin,),(ge,":bought",":space"),(assign,":prev",0),(assign,":fresh",0),
                    (troop_set_slot,":t",FRACTION,0),(try_end,),
            (try_end,),
        (try_end,),
        (troop_set_slot,":t",OLD,":prev"),(troop_set_slot,":t",NEW,":fresh"),
        (troop_get_slot,":sum_n",":t",TOTAL_HIRED),(val_add,":sum_n",":bought"),(troop_set_slot,":t",TOTAL_HIRED,":sum_n"),
        (troop_get_slot,":sum_fee",":t",TOTAL_SPENT),(val_add,":sum_fee",":spent"),(troop_set_slot,":t",TOTAL_SPENT,":sum_fee"),
        (troop_set_slot,":t",HIRED,":bought"),(troop_set_slot,":t",SPENT,":spent"),(troop_set_slot,":t",SHIFTED,":moved"),
    (try_end,),
]

scripts=[("cc_ret_"+k,ops) for k,ops in [
    ("rate",rate),("quota",quota),("scan",scan),("garrisons",garrisons),
    ("deliver",deliver),("buy",buy),("room",room),("week",week)]]
def report(t):
    return [(troop_get_slot,reg44,t,RATE),(val_mul,reg44,25),
            (troop_get_slot,reg45,t,HIRED),(troop_get_slot,reg46,t,SPENT)]

# Read-only live snapshot. Do not align family caps or roll weekly quotas here.
def snapshot(t,base=54,state=s51):
    pct,rate_now,total,fee=[reg(i) for i in range(base,base+4)]
    return [
        (assign,pct,0),(try_begin,),(gt,reg40,0),(store_mul,pct,reg41,100),(val_div,pct,reg40),(try_end,),
        call("rate",t),(store_mul,rate_now,reg0,25),
        (troop_get_slot,total,t,TOTAL_HIRED),(troop_get_slot,fee,t,TOTAL_SPENT),
        (try_begin,),(troop_slot_eq,t,ISSUED,0),(str_store_string,state,"str_cc_rt_wait"),
        (else_try,),(troop_slot_ge,t,slot_troop_prisoner_of_party,0),(str_store_string,state,"str_cc_rt_held"),
        (else_try,),(eq,rate_now,0),(str_store_string,state,"str_cc_rt_away"),
        (else_try,),(ge,reg41,reg40),(str_store_string,state,"str_cc_rt_full"),
        (else_try,),(str_store_string,state,"str_cc_rt_open"),
        (try_end,)]
