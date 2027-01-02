"""5.6E. One initial muster per claimant, including a zero-seat or unfunded oath."""
from header_common import *
from header_operations import *
from module_constants import slot_troop_wealth,slot_troop_renown,slot_troop_leaded_party
from cc_retinue_start import call,FIRST,SECOND,NUM,DEN,KIND,CLAIMANT,ISSUED,PLAN

# PLAN reserves the first mandate until the native independent party exists.
# A new ruler may be a former claimant; the commission follows the person.
reserve=[
    (store_script_param,":t",1),(store_script_param,":cause",2),(store_script_param,":support",3),
    (try_begin,),(troop_slot_eq,":t",KIND,CLAIMANT),(troop_slot_eq,":t",ISSUED,0),
        (troop_slot_eq,":t",PLAN,0),
        (try_begin,),(eq,":cause",4), # civil war
            (val_sub,":support",5),(val_max,":support",0),(val_mul,":support",2),
            (val_add,":support",12),(val_min,":support",25),
        (else_try,), # restoration with land
            (val_add,":support",3),(val_max,":support",10),(val_min,":support",20),
        (try_end,),
        (troop_set_slot,":t",PLAN,":support"),
    (try_end,),
]

# Both variants of the same claimant have identical level and mounted flag.
# Count real additions, including partial deliveries, before charging anyone.
fill=[
    (store_script_param,":t",1),(store_script_param,":p",2),(store_script_param,":n",3),
    (party_get_num_companions,":before",":p"),
    (troop_get_slot,":first",":t",FIRST),(troop_get_slot,":second",":t",SECOND),
    (troop_get_slot,":num",":t",NUM),(troop_get_slot,":den",":t",DEN),
    (store_mul,":left",":n",":num"),(store_div,":half",":den",2),
    (val_add,":left",":half"),(val_div,":left",":den"),(val_sub,":n",":left"),
    (try_begin,),(gt,":left",0),(party_add_members,":p",":first",":left"),(try_end,),
    (try_begin,),(gt,":n",0),(gt,":second",0),(party_add_members,":p",":second",":n"),(try_end,),
    (party_get_num_companions,reg0,":p"),(val_sub,reg0,":before"),
]

# Player oath or the claimant's first independent party. No advance wages.
join=[
    (store_script_param,":t",1),(store_script_param,":p",2),
    (try_begin,),(troop_slot_eq,":t",KIND,CLAIMANT),(troop_slot_eq,":t",ISSUED,0),
        (party_is_active,":p"),(party_count_companions_of_type,":in",":p",":t"),(gt,":in",0),
        (troop_get_slot,":n",":t",PLAN),
        (try_begin,),(eq,":p","p_main_party"),
            (troop_get_slot,":n","trp_player",slot_troop_renown),(val_div,":n",100),
            (val_add,":n",6),(val_max,":n",8),(val_min,":n",15),
            (party_get_free_companions_capacity,":room",":p"),
        (else_try,),
            (call_script,"script_party_get_ideal_size",":p"),(party_get_num_companions,":used",":p"),
            (store_sub,":room",reg0,":used"),
        (try_end,),
        (gt,":n",0),
        (try_begin,),(neq,":p","p_main_party"),(neg|troop_slot_eq,":t",slot_troop_leaded_party,":p"),
            (assign,":n",0),
        (try_end,),(gt,":n",0),
        (troop_set_slot,":t",ISSUED,1),(troop_set_slot,":t",PLAN,0),
        call("cap",":t"),(assign,":limit",reg0),
        (try_for_range,":slot",FIRST,SECOND+1),(troop_get_slot,":u",":t",":slot"),(gt,":u",0),
            (party_count_companions_of_type,":have",":p",":u"),(val_sub,":limit",":have"),
        (try_end,),
        (val_min,":n",":limit"),(val_min,":n",":room"),
        (troop_get_slot,":unit",":t",FIRST),(call_script,"script_game_get_join_cost",":unit"),(assign,":fee",reg0),(gt,":fee",0),
        (troop_get_slot,":cash",":t",slot_troop_wealth),(val_max,":cash",0),
        (store_div,":can",":cash",":fee"),(val_min,":n",":can"),(val_max,":n",0),
        (try_begin,),(gt,":n",0),
            call("fill",":t",":p",":n"),(assign,":n",reg0),
            (store_mul,":paid",":fee",":n"),(val_sub,":cash",":paid"),
            (troop_set_slot,":t",slot_troop_wealth,":cash"),
            (troop_get_slot,":bill",":t",1621),(val_add,":bill",":paid"),(troop_set_slot,":t",1621,":bill"),
        (try_end,),
        (eq,":p","p_main_party"),(assign,reg20,":n"),(display_message,"str_cc_ret_oath"),
    (try_end,),
]

# Preserve the best affordable ordinary gate. Try adding the largest affordable
# contingent at that gate; replace whole packs only when strength still suffices.
# reg29 is included in reg32 (total soldiers), reg33 (invoice), reg35 (prepay).
muster=[
    (store_script_param,":f",1),(store_script_param,":def",2),(store_script_param,":money",3),
    (call_script,"script_cc_muster_plan",":f",":def",":money"),(assign,reg29,0),
    (try_begin,),(gt,reg30,0),
        (faction_get_slot,":t",":f",422),(gt,":t",0),
        (troop_slot_eq,":t",KIND,CLAIMANT),(troop_slot_eq,":t",ISSUED,0),
        (troop_slot_eq,":t",PLAN,0),
        (faction_get_slot,":max",":f",425),(val_add,":max",3),(val_max,":max",10),(val_min,":max",20),
        call("cap",":t"),(val_min,":max",reg0),
        (troop_get_slot,":u",":t",FIRST),(call_script,"script_cc_budget_unit",":u",1),
        (assign,":fee",reg0),(assign,":power",reg1),(store_mul,":pay",reg2,2),
        (store_mul,":target",":def",reg30),(val_add,":max",1),
        (try_for_range,":mix",0,5),
            (call_script,"script_cc_muster_pack",":f",":mix"),
            (store_mul,":den",reg1,100),
            (try_for_range,":n",1,":max"),(ge,":n",reg29),
                (store_mul,":strength",":n",":power"),(val_mul,":strength",100),
                (store_sub,":groups",":target",":strength"),(val_add,":groups",":den"),
                (val_sub,":groups",1),(val_div,":groups",":den"),(val_max,":groups",1),
                (store_mul,":invoice",":groups",reg0),(store_mul,":extra",":fee",":n"),
                (val_add,":invoice",":extra"),(le,":invoice",":money"),
                (this_or_next|gt,":n",reg29),(lt,":invoice",reg33),
                (assign,reg29,":n"),(store_mul,reg31,":mix",10),
                (store_mul,reg32,":groups",20),(val_add,reg32,":n"),
                (assign,reg33,":invoice"),(assign,reg34,0),
                (store_mul,reg35,":groups",reg2),(val_mul,reg35,2),
                (store_mul,":extra",":pay",":n"),(val_add,reg35,":extra"),
                (store_mul,reg36,":groups",":den"),(val_add,reg36,":strength"),(val_div,reg36,":def"),
            (try_end,),
        (try_end,),
    (try_end,),
]

scripts=[("cc_ret_"+k,ops) for k,ops in [("reserve",reserve),("fill",fill),("join",join),("muster",muster)]]
