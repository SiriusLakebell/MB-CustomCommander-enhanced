"""5.6B. Unique commissions on original nobles, not on kingdoms or parties."""
from header_common import *
from header_operations import *
from module_constants import (kingdoms_begin,kingdoms_end,slot_town_lord, towns_begin, towns_end, castles_end, centers_end,
    slot_troop_renown,slot_troop_leaded_party,slot_faction_leader,slot_faction_marshall,
    slot_troop_spawned_before)
from cc_retinues import companies

FIRST,SECOND,NUM,DEN,LOW,HIGH,KIND,FATHER,SON,PLAN,ISSUED = range(2410,2421)
KING,CLAIMANT,FAMILY,PERSONAL = range(1,5)

def owner_id(nation,no):
    if no==0: return "trp_kingdom_%d_lord"%nation
    if no==-1: return "trp_kingdom_%d_pretender"%nation
    return "trp_knight_%d_%d"%(nation,no)

def call(name,*args):
    return (call_script,"script_cc_ret_"+name)+args

# Family capacity uses combined direct holdings. Return individual weight in reg1.
land=[
    (store_script_param,":t",1),(assign,":cities",0),(assign,":fort",0),(assign,":land",0),
    (try_for_range,":p",towns_begin,centers_end),
        (party_slot_eq,":p",slot_town_lord,":t"),
        (assign,":land",1),
        (try_begin,),(lt,":p",towns_end),(val_add,":cities",1),
        (else_try,),(lt,":p",castles_end),(assign,":fort",1),(try_end,),
    (try_end,),
    (call_script,"script_cc_ret_percent",":cities",":fort",":land"),
    (assign,reg1,reg0),(val_add,reg1,10),
    (troop_get_slot,":renown",":t",slot_troop_renown),(val_max,":renown",0),(val_min,":renown",1000),
    (val_div,":renown",10),(val_add,reg1,":renown"),
    (store_troop_faction,":f",":t"),
    (try_begin,),(faction_slot_eq,":f",slot_faction_leader,":t"),(val_add,reg1,50),(try_end,),
    (try_begin,),(faction_slot_eq,":f",slot_faction_marshall,":t"),(val_add,reg1,25),(try_end,),
    (try_begin,),(troop_get_slot,":army",":t",slot_troop_leaded_party),
        (gt,":army",0),(party_is_active,":army"),(val_add,reg1,20),(try_end,),
    (assign,reg2,":cities"),(assign,reg3,":fort"),(assign,reg4,":land"),
]
percent=[
    (store_script_param,":cities",1),(store_script_param,":fort",2),(store_script_param,":land",3),
    (try_begin,),(ge,":cities",2),(assign,reg0,100),
    (else_try,),(eq,":cities",1),(gt,":fort",0),(assign,reg0,75),
    (else_try,),(eq,":cities",1),(assign,reg0,50),
    (else_try,),(gt,":fort",0),(assign,reg0,30),
    (else_try,),(gt,":land",0),(assign,reg0,10),
    (else_try,),(assign,reg0,0),(try_end,),
]

# A nonzero snapshot belongs to the person. Never move troops or reset the weekly draw.
FROZEN=2431
align=[
    (store_script_param,":t",1),(store_script_param,":dest",2),
    (try_begin,),(troop_slot_eq,":t",KIND,FAMILY),
        (troop_get_slot,":a",":t",FATHER),(troop_get_slot,":b",":t",SON),
        (assign,":other",":a"),(try_begin,),(eq,":t",":a"),(assign,":other",":b"),(try_end,),
        (store_troop_faction,":side",":other"),
        (try_begin,),(eq,":side",":dest"),(is_between,":dest",kingdoms_begin,kingdoms_end),
            (troop_set_slot,":a",FROZEN,0),(troop_set_slot,":b",FROZEN,0),
        (else_try,),(troop_slot_eq,":a",FROZEN,0),
            # Political transfer callers may still need these registers.
            (assign,":v0",reg0),(assign,":v1",reg1),(assign,":v2",reg2),(assign,":v3",reg3),(assign,":v4",reg4),
            call("cap",":a"),(store_sub,":right",reg1,reg2),
            (troop_set_slot,":a",FROZEN,reg2),(troop_set_slot,":b",FROZEN,":right"),
            (assign,reg0,":v0"),(assign,reg1,":v1"),(assign,reg2,":v2"),(assign,reg3,":v3"),(assign,reg4,":v4"),
        (try_end,),
    (try_end,),
]

# reg0 individual cap, reg1 company cap, reg2 father's share.
cap=[
    (store_script_param,":t",1),(assign,reg0,0),(assign,reg1,0),(assign,reg2,0),
    (try_begin,),
        (troop_slot_ge,":t",FROZEN,1),
        (troop_get_slot,":a",":t",FATHER),(troop_get_slot,":b",":t",SON),
        (troop_get_slot,reg0,":t",FROZEN),(troop_get_slot,reg2,":a",FROZEN),
        (troop_get_slot,reg1,":b",FROZEN),(val_add,reg1,reg2),
    (else_try,),
        (troop_get_slot,":kind",":t",KIND),(gt,":kind",0),
        (troop_get_slot,":a",":t",FATHER),(troop_get_slot,":b",":t",SON),
        call("land",":a"),(assign,":pct",reg0),(assign,":wa",reg1),
        (try_begin,),(eq,":kind",FAMILY),
            (assign,":cities",reg2),(assign,":fort",reg3),(assign,":land",reg4),
            call("land",":b"),(store_add,":both",":wa",reg1),
            (val_add,":cities",reg2),(val_add,":fort",reg3),(val_add,":land",reg4),
            call("percent",":cities",":fort",":land"),(assign,":pct",reg0),
        (else_try,),(eq,":kind",PERSONAL),
            (troop_get_slot,":r",":t",slot_troop_renown),(val_max,":r",0),(val_min,":r",1000),
            (val_mul,":pct",10),(val_add,":pct",":r"),(val_div,":pct",20),
        (try_end,),
        (troop_get_slot,":lo",":t",LOW),(troop_get_slot,":total",":t",HIGH),
        (val_sub,":total",":lo"),(val_mul,":total",":pct"),(val_div,":total",100),(val_add,":total",":lo"),
        (assign,reg1,":total"),(assign,reg0,":total"),(assign,reg2,":total"),
        (try_begin,),(eq,":kind",FAMILY),
            (store_mul,":base",":total",3),(val_add,":base",9),(val_div,":base",10),
            (store_sub,":pool",":total",":base"),(val_sub,":pool",":base"),
            (val_mul,":pool",":wa"),(store_div,":half",":both",2),(val_add,":pool",":half"),(val_div,":pool",":both"),
            (store_add,reg2,":pool",":base"),(assign,reg0,reg2),
            (try_begin,),(eq,":t",":b"),(store_sub,reg0,":total",reg2),(try_end,),
        (try_end,),
    (try_end,),
]

# Called once after fiefs are assigned and before any initial party is created.
init=[]
for nation,key,owners,low,high,title,units,num,den in companies:
    people=[owner_id(nation,no) for no in owners]
    kind=FAMILY if len(people)==2 else {0:KING,-1:CLAIMANT}.get(owners[0],PERSONAL)
    a,b=people[0],people[1] if kind==FAMILY else 0
    for t in people:
        init.extend((troop_set_slot,t,slot,value) for slot,value in [
            (FIRST,"trp_cc_"+units[0]),(SECOND,"trp_cc_"+units[1] if len(units)>1 else 0),
            (NUM,num),(DEN,den),(LOW,low),(HIGH,high),(KIND,kind),(FATHER,a),(SON,b)])
    if kind!=CLAIMANT:
        init.append(call("plan",a))

plan=[
    (store_script_param,":a",1),(troop_get_slot,":b",":a",SON),
    (try_begin,),(troop_slot_eq,":a",PLAN,0),(troop_slot_eq,":a",ISSUED,0),
        call("cap",":a"),
        (try_begin,),(troop_slot_eq,":a",KIND,KING),(store_random_in_range,":pct",70,91),
        (else_try,),(store_random_in_range,":pct",50,76),(try_end,),
        (store_mul,":total",reg1,":pct"),(val_add,":total",50),(val_div,":total",100),
        (assign,":left",":total"),
        (try_begin,),(gt,":b",0),
            (val_mul,":left",reg2),(store_div,":half",reg1,2),(val_add,":left",":half"),(val_div,":left",reg1),
            (store_sub,":right",":total",":left"),(troop_set_slot,":b",PLAN,":right"),
        (try_end,),
        (troop_set_slot,":a",PLAN,":left"),
    (try_end,),
]
issue=[
    (store_script_param,":t",1),(store_script_param,":p",2),
    (try_begin,),(neg|troop_slot_eq,":t",KIND,CLAIMANT),(troop_get_slot,":n",":t",PLAN),(gt,":n",0),(troop_slot_eq,":t",ISSUED,0),
        (troop_slot_eq,":t",slot_troop_spawned_before,0),(troop_slot_eq,":t",slot_troop_leaded_party,":p"),
        (party_is_active,":p"),(party_stack_get_troop_id,":leader",":p",0),(eq,":leader",":t"),
        (troop_set_slot,":t",ISSUED,1),
        (call_script,"script_party_get_ideal_size",":p"),(party_get_num_companions,":used",":p"),
        (val_sub,reg0,":used"),(val_min,":n",reg0),(gt,":n",0),
        (troop_get_slot,":first",":t",FIRST),(troop_get_slot,":second",":t",SECOND),
        (troop_get_slot,":num",":t",NUM),(troop_get_slot,":den",":t",DEN),
        (store_mul,":left",":n",":num"),(store_div,":half",":den",2),(val_add,":left",":half"),(val_div,":left",":den"),
        (try_begin,),(gt,":left",0),(party_add_members,":p",":first",":left"),(try_end,),
        (val_sub,":n",":left"),(gt,":n",0),(gt,":second",0),(party_add_members,":p",":second",":n"),
    (try_end,),
]

# Story pages count only the original commander's living stack, including wounded.
status=[
    (store_script_param,":t",1),call("cap",":t"),(assign,reg40,reg0),(assign,reg41,0),
    (troop_get_slot,":p",":t",slot_troop_leaded_party),
    (try_begin,),(gt,":p",0),(party_is_active,":p"),(party_get_num_companions,":size",":p"),(gt,":size",0),
        (party_stack_get_troop_id,":leader",":p",0),(eq,":leader",":t"),
        (try_for_range,":slot",FIRST,SECOND+1),(troop_get_slot,":unit",":t",":slot"),(gt,":unit",0),
            (party_count_companions_of_type,":n",":p",":unit"),(val_add,reg41,":n"),
        (try_end,),
    (try_end,),
]
scripts=[("cc_ret_"+k,ops) for k,ops in [("percent",percent),("land",land),("cap",cap),("plan",plan),
          ("init",init),("issue",issue),("status",status)]]
# Game start only. Never reset player orders on inspection, hiring or load.
from header_mission_templates import grc_infantry,grc_archers,grc_cavalry
from header_troops import tf_guarantee_horse,tf_hero
def defaults():
    from module_troops import troops
    from module_items import items
    private=set("cc_"+u for row in companies for u in row[6])
    ids=[row[0] for row in troops]
    ordinary=set(ids[ids.index("farmer"):ids.index("town_walker_1")])
    yield (class_set_name,4,"str_cc_mounted_archers")
    for row in troops:
        key,flags=row[0],row[3]
        if flags & tf_hero or (key not in private and key not in ordinary): continue
        if flags & tf_guarantee_horse:
            gear=[e[0] if isinstance(e,(tuple,list)) else e for e in row[7]]
            if any((items[i][3]&255) in (8,9,10) for i in gear): group=4
            elif key in private: group=grc_cavalry
            else: continue
        elif key in private:
            group=grc_archers if key in ("cc_oak","cc_whale","cc_sheath") else grc_infantry
        else: continue
        yield (troop_set_class,"trp_"+key,group)
scripts.append(("cc_ret_classes",list(defaults())))
