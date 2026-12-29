"""Restoration observations. The neutral faction holds the isolated lab copy."""
from cc_royal import *

R_REALM, FALL, LAST, AGE, POOL, READY, GOLD, MEN, FORT, NATIVE, R_BUTTON = range(410,421)
# Faction arrays indexed by lord. No overlap with rebellion history on rebel factions.
MEMBER, WILL, FUNDS, FORCE, BASES, ORIGIN, DUTY = range(1000,2400,200)

def record(field,value):
    return [(store_add,":key",field,":t"), (faction_set_slot,":bank",":key",value)]

def read(field,value):
    return [(store_add,":key",field,":t"), (faction_get_slot,value,":bank",":key")]

def plus(field,value):
    return [(faction_get_slot,":sum",":bank",field),(val_add,":sum",value),
            (faction_set_slot,":bank",field,":sum")]

return_scripts = [
 ("cc_fall", [
    (store_script_param,":bank",1), (store_script_param,":f",2),
    (store_current_day,":today"),
    (try_for_range,":j",410,450), (faction_set_slot,":bank",":j",0), (try_end,),
    (faction_set_slot,":bank",R_REALM,":f"), (faction_set_slot,":bank",FALL,":today"),
    (faction_get_slot,":last",":f",slot_faction_leader),
    (faction_set_slot,":bank",LAST,":last"),
    (try_for_range,":t",lords_begin,lords_end),
      (assign,":member",0), (store_faction_of_troop,":side",":t"),
      (try_begin,), (eq,":side",":f"), (assign,":member",2),
      (else_try,), (troop_slot_eq,":t",HOME,":f"), (assign,":member",1),
      (try_end,),
 ] + record(MEMBER,":member") + [
    (try_end,),
 ]),
 ("cc_return_scan", [
    (store_script_param,":bank",1), (store_script_param,":age",2),
    (faction_get_slot,":f",":bank",R_REALM),
    (faction_set_slot,":bank",AGE,":age"),
    (try_for_range,":j",POOL,R_BUTTON), (faction_set_slot,":bank",":j",0), (try_end,),
    # Build temporary holdings in one pass. A mock defeat strips domestic holdings only.
    (try_for_range,":t",lords_begin,lords_end),
 ] + record(BASES,0)+record(ORIGIN,0)+record(DUTY,0)+record(WILL,-1)+[
    (try_end,),
    (try_for_range,":p",centers_begin,centers_end),
      (party_get_slot,":t",":p",slot_town_lord), (is_between,":t",lords_begin,lords_end),
      (store_faction_of_party,":owner",":p"), (neq,":owner",":f"),
      (store_faction_of_troop,":side",":t"), (eq,":owner",":side"),
      (try_begin,), (ge,":p",villages_begin),
 ] + record(DUTY,1)+[
      (else_try,),
        (assign,":pts",2), (try_begin,), (lt,":p",towns_end), (assign,":pts",4), (try_end,),
 ] + read(BASES,":old")+[(val_add,":old",":pts")]+record(BASES,":old")+[
        (try_begin,), (party_slot_eq,":p",slot_center_original_faction,":f"),
 ] + record(ORIGIN,1)+[
        (try_end,),
      (try_end,),
    (try_end,),
    (try_for_range,":t",lords_begin,lords_end),
 ] + read(MEMBER,":member")+[
      (ge,":member",1), (store_faction_of_troop,":side",":t"),
      (neq,":side","fac_player_supporters_faction"),
      (neg|troop_slot_ge,":t",slot_troop_prisoner_of_party,1),
      (neg|troop_slot_ge,":t",slot_troop_change_to_faction,1),
      (this_or_next|eq,":side","fac_outlaws"),
      (troop_slot_eq,":t",slot_troop_occupation,slto_kingdom_hero),
 ] + plus(POOL,1)+read(BASES,":pts")+read(ORIGIN,":home")+read(DUTY,":village")+[
      (troop_get_slot,":score",":t",ATTACH), (val_mul,":score",35), (val_div,":score",100),
      (val_add,":score",27),
      (try_begin,), (eq,":member",2), (val_add,":score",10), (try_end,),
      (store_sub,":fade",":age",100), (val_max,":fade",0),
      (assign,":bound",0),
      (try_begin,), (eq,":side","fac_outlaws"), (val_add,":score",40),
      (else_try,),
        (try_begin,), (ge,":pts",4), (val_sub,":score",25),
        (else_try,), (gt,":pts",0), (val_sub,":score",10),
        (else_try,), (eq,":village",1), (val_add,":score",10),
        (else_try,), (val_add,":score",20), (val_div,":fade",3), (try_end,),
        (val_div,":fade",40), (val_sub,":score",":fade"),
        (try_begin,), (eq,":home",1), (val_add,":score",30), (try_end,),
        (try_begin,), (neq,":side",":f"),
          (is_between,":side",kingdoms_begin,kingdoms_end),
          (faction_slot_eq,":side",slot_faction_state,sfs_active),
          (faction_get_slot,":patron",":side",slot_faction_leader), (gt,":patron",0),
          (troop_get_slot,":loy",":t",LOYAL), (val_div,":loy",4), (val_sub,":score",":loy"),
          (call_script,"script_troop_get_relation_with_troop",":t",":patron"),
          (val_div,reg0,5), (val_sub,":score",reg0),
          (call_script,"script_cc_noble_active",":t",":side"),
          (val_mul,reg0,15), (val_sub,":score",reg0),
          (try_begin,), (troop_slot_eq,":t",slot_lord_reputation_type,lrep_upstanding),
            (call_script,"script_cc_grievances",":t",":patron"), (lt,reg0,2),
            (assign,":bound",1),
          (try_end,),
        (try_end,),
      (try_end,),
      (val_clamp,":score",0,101),
      (troop_get_slot,":money",":t",slot_troop_wealth), (val_sub,":money",1500), (val_max,":money",0),
      (assign,":army",0), (troop_get_slot,":p",":t",slot_troop_leaded_party),
      (try_begin,), (gt,":p",0), (party_is_active,":p"),
        (party_get_num_companions,":army",":p"), (val_sub,":army",1), (val_max,":army",0),
      (try_end,),
 ] + record(WILL,":score")+record(FUNDS,":money")+record(FORCE,":army")+record(DUTY,":bound")+[
      (ge,":score",55),
 ] + plus(READY,1)+plus(GOLD,":money")+[
      (eq,":bound",0),
 ] + plus(MEN,":army")+plus(FORT,":pts")+plus(NATIVE,":home")+[
    (try_end,),
 ]),
 ("cc_return_day", [
    (store_current_day,":now"),
    (try_for_range,":f",commom_kingdoms_begin,commom_kingdoms_end),
      (try_begin,), (faction_slot_eq,":f",slot_faction_state,sfs_defeated),
        (try_begin,), (neg|faction_slot_eq,":f",R_REALM,":f"),
          (call_script,"script_cc_fall",":f",":f"),
        (try_end,),
        (faction_get_slot,":date",":f",FALL), (store_sub,":age",":now",":date"),
        (call_script,"script_cc_return_scan",":f",":age"),
      (else_try,), (faction_set_slot,":f",R_REALM,0),
      (try_end,),
    (try_end,),
 ]),
 ("cc_mock_fall", [
    (store_script_param,":f",1),
    (try_begin,), (ge,"$cheat_mode",1),
      (is_between,":f",commom_kingdoms_begin,commom_kingdoms_end),
      (call_script,"script_cc_fall","fac_neutral",":f"),
      (call_script,"script_cc_return_scan","fac_neutral",60),
    (try_end,),
 ]),
]

lab.insert(-1,("cc_mock_menu",debug,"Simulate a fallen realm.",[(jump_to_menu,"mnu_cc_mock")]))
preview = [(assign,"$cc_country","fac_neutral"),(assign,"$cc_tab",9),
           (assign,"$cc_offset",0),(start_presentation,"prsnt_cc_politics")]
choices = []
for i in range(1,7):
    f = "fac_kingdom_%d"%i
    choices.append(("cc_mock%d"%i,debug+[(str_store_faction_name,s1,f)],"Preview {s1}.",
                    [(call_script,"script_cc_mock_fall",f)] + preview))
choices.append(("cc_mock_exit",[],"Back.",back))
contract_menus.append(("cc_mock",0,"Preview only. No lands or armies change hands.","none",[],choices))
