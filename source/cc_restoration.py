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
    (try_begin,), (eq,":bank",":f"),
      (try_for_range,":k",467,500),(faction_set_slot,":bank",":k",0),(try_end,),
    (try_end,),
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
 ] + record(3400,0)+record(BASES,0)+record(ORIGIN,0)+record(DUTY,0)+record(WILL,-1)+[
    (try_end,),
    (try_for_range,":p",centers_begin,centers_end),
      (party_get_slot,":t",":p",slot_town_lord), (is_between,":t",lords_begin,lords_end),
      (store_faction_of_party,":owner",":p"), (neq,":owner",":f"),
      (store_faction_of_troop,":side",":t"), (eq,":owner",":side"),
      (try_begin,), (ge,":p",villages_begin),
 ] + record(DUTY,1)+[
      (else_try,),
        (assign,":pts",2), (try_begin,), (lt,":p",towns_end), (assign,":pts",4),
 ] + record(3400,1)+[(try_end,),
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
      # Founders cannot join a second government while still serving the first.
      (this_or_next|eq,":side",":f"),
      (this_or_next|neg|troop_slot_eq,":t",1610,":side"),
      (neg|faction_slot_eq,":side",slot_faction_state,sfs_active),
      (neg|troop_slot_ge,":t",slot_troop_prisoner_of_party,1),
      (neg|troop_slot_ge,":t",slot_troop_change_to_faction,1),
      (this_or_next|eq,":side","fac_outlaws"),
      (troop_slot_eq,":t",slot_troop_occupation,slto_kingdom_hero),
 ] + plus(POOL,1)+read(3400,":city")+read(BASES,":pts")+read(ORIGIN,":home")+read(DUTY,":village")+[
      (troop_get_slot,":score",":t",ATTACH), (val_mul,":score",35), (val_div,":score",100),
      (val_add,":score",27),
      (try_begin,), (eq,":member",2), (val_add,":score",10), (try_end,),
      (store_sub,":fade",":age",100), (val_max,":fade",0),
      (assign,":bound",0),
      (try_begin,), (eq,":side","fac_outlaws"), (val_add,":score",40),
      (else_try,),
        (try_begin,), (eq,":city",1), (val_sub,":score",25),
        (else_try,), (gt,":pts",0), (val_sub,":score",10),
        (else_try,), (eq,":village",1), (val_add,":score",10),
        (else_try,), (val_add,":score",20), (val_div,":fade",3), (try_end,),
        (val_div,":fade",40), (val_sub,":score",":fade"),
        (try_begin,), (eq,":home",1), (val_add,":score",30),
        (else_try,), (gt,":pts",0),
          (assign,":near",0),
          (try_for_range,":p",walled_centers_begin,walled_centers_end),
            (party_slot_eq,":p",slot_town_lord,":t"),
            (call_script,"script_cc_return_position",":p",":f"), (val_max,":near",reg0),
          (try_end,),
          (val_add,":score",6), (val_mul,":near",12), (val_add,":score",":near"),
        (try_end,),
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
    (call_script,"script_cc_return_council",":bank"),
    (call_script,"script_cc_land_plan",":bank"),
 ]),
 ("cc_return_day", [
    (store_current_day,":now"),
    (try_for_range,":f",commom_kingdoms_begin,commom_kingdoms_end),
      (try_begin,), (faction_slot_eq,":f",slot_faction_state,sfs_defeated),
        (try_begin,), (neg|faction_slot_eq,":f",R_REALM,":f"),
          (call_script,"script_cc_fall",":f",":f"),
        (try_end,),
        (faction_get_slot,":date",":f",FALL), (store_sub,":age",":now",":date"),
        (faction_set_slot,":f",AGE,":age"),
        (try_begin,), (neg|faction_slot_eq,":f",480,2),(neg|faction_slot_eq,":f",480,3),
        (faction_get_slot,":until",":f",482),(ge,":now",":until"),
        (call_script,"script_cc_return_scan",":f",":age"),(try_end,),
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
preview = [(assign,"$cc_country","fac_neutral"),(assign,"$cc_tab",9),(assign,"$cc_votes",0),
           (assign,"$cc_offset",0),(start_presentation,"prsnt_cc_politics")]
choices = []
for i in range(1,7):
    f = "fac_kingdom_%d"%i
    choices.append(("cc_mock%d"%i,debug+[(str_store_faction_name,s1,f)],"Preview {s1}.",
                    [(call_script,"script_cc_mock_fall",f)] + preview))
choices.append(("cc_mock_exit",[],"Back.",back))
contract_menus.append(("cc_mock",0,"Preview only. No lands or armies change hands.","none",[],choices))

# A ballot is distinct from willingness to serve the winner. No faction changes here.
PHASE, NOMINEE, OLD_VOTES, NEW_VOTES, SIGNED_N, INNER, NEED, NEED_CORE, BEGAN, ELAPSED, ALTERNATE, BREAKS = range(421,433)
BALLOT, SIGNED_BY, OLD_SCORE, NEW_SCORE = 2400,2600,2800,3000
# Personality-specific weighting of the candidate's traits.
fit = [(assign,":trait",TRAITS), (try_begin,)]
for kind,offset in [(lrep_martial,4),(lrep_goodnatured,1),(lrep_cunning,5),
                    (lrep_debauched,5),(lrep_quarrelsome,1),(lrep_selfrighteous,5)]:
    fit += [(eq,":kind",kind),(assign,":trait",TRAITS+offset),(else_try,)]
fit += [(assign,":trait",TRAITS),(try_end,)]

return_scripts += [
 ("cc_return_preference", [
    (store_script_param,":t",1), (store_script_param,":f",2),
    (store_script_param,":candidate",3), (store_script_param,":base",4),
    (store_script_param,":old",5),
    (assign,":result",-1),
    (try_begin,), (gt,":candidate",0),
      (store_add,":ban",BAN,":f"), (store_add,":code",":candidate",1),
      (neg|troop_slot_eq,":t",":ban",":code"),
      (troop_get_slot,":kind",":t",slot_lord_reputation_type),
 ] + fit + [
      (troop_get_slot,":v",":candidate",":trait"), (val_sub,":v",50), (val_div,":v",3),
      (val_add,":base",":v"),
      (troop_get_slot,":v",":candidate",PRESTIGE), (val_sub,":v",80), (val_div,":v",4),
      (val_add,":base",":v"),
      (call_script,"script_troop_get_relation_with_troop",":t",":candidate"),
      (val_div,reg0,4), (val_add,":base",reg0),
      (try_begin,), (eq,":old",1),
        # Traditional legitimacy minus responsibility for defeat under an unfair ruler.
        (val_add,":base",5), (troop_get_slot,":v",":candidate",TRAITS),
        (store_sub,":blame",60,":v"), (val_max,":blame",0), (val_div,":blame",4),
        (val_sub,":base",":blame"),
      (try_end,),
      (val_clamp,":base",0,101), (assign,":result",":base"),
    (try_end,),
    (assign,reg0,":result"),
 ]),
 ("cc_return_council", [
    (store_script_param,":bank",1),
    (faction_get_slot,":f",":bank",R_REALM), (faction_get_slot,":age",":bank",AGE),
    (faction_get_slot,":start",":bank",BEGAN),
    (faction_get_slot,":king",":bank",LAST),
    (store_sub,":reb",":f",num_kingdoms),
    (faction_get_slot,":heir",":reb",slot_faction_leader),
    (assign,":paused",0),
    (try_begin,),
      (this_or_next|faction_slot_eq,":reb",slot_faction_state,sfs_active),
      (this_or_next|eq,"$supported_pretender",":king"),
      (eq,"$supported_pretender",":heir"),
      (assign,":paused",1),
    (try_end,),
    (try_begin,),
      (gt,":king",0), (neg|troop_slot_ge,":king",slot_troop_prisoner_of_party,1),
    (else_try,),
      (assign,":king",0),
    (try_end,),
    (try_begin,), (this_or_next|is_between,":heir",kings_begin,kings_end),
      (is_between,":heir",pretenders_begin,pretenders_end),
      (neg|faction_slot_eq,":bank",LAST,":heir"),
      (troop_slot_eq,":heir",slot_troop_occupation,slto_inactive_pretender),
      (neg|troop_slot_ge,":heir",slot_troop_prisoner_of_party,1),
    (else_try,), (assign,":heir",0), (try_end,),
    (faction_set_slot,":bank",ALTERNATE,":heir"),
    (try_begin,), (eq,":start",0),
      (faction_get_slot,":n",":bank",POOL),
      (store_mul,":need",":n",2), (val_add,":need",4), (val_div,":need",5), (val_max,":need",5),
      (assign,":inner",2), (try_begin,), (ge,":n",16), (assign,":inner",3), (try_end,),
      (faction_set_slot,":bank",NEED,":need"), (faction_set_slot,":bank",NEED_CORE,":inner"),
      (faction_set_slot,":bank",OLD_VOTES,0), (faction_set_slot,":bank",NEW_VOTES,0),
      (faction_set_slot,":bank",NOMINEE,0),
    (try_end,),
    (faction_set_slot,":bank",SIGNED_N,0), (faction_set_slot,":bank",INNER,0),
    (faction_set_slot,":bank",ELAPSED,0),
    (assign,":phase",0),
    (try_begin,), (lt,":age",60), (assign,":phase",0),
    (else_try,), (eq,":paused",1), (assign,":phase",1),
    (else_try,), (le,":king",0), (le,":heir",0), (assign,":phase",2),
    (else_try,),
      (try_for_range,":t",lords_begin,lords_end),
 ] + read(WILL,":base")+[
        (try_begin,), (eq,":start",0),
 ] + record(BALLOT,0)+record(SIGNED_BY,0)+[
        (try_end,),
        (ge,":base",0),
        (call_script,"script_cc_return_preference",":t",":f",":king",":base",1),
        (assign,":a",reg0),
        (call_script,"script_cc_return_preference",":t",":f",":heir",":base",0),
        (assign,":b",reg0),
 ] + record(OLD_SCORE,":a")+record(NEW_SCORE,":b")+[
        (eq,":start",0),
        (this_or_next|ge,":a",55), (ge,":b",55),
        (try_begin,), (ge,":a",":b"),
 ] + record(BALLOT,1)+plus(OLD_VOTES,1)+[
        (else_try,),
 ] + record(BALLOT,2)+plus(NEW_VOTES,1)+[
        (try_end,),
      (try_end,),
      (try_begin,), (eq,":start",0),
        (faction_get_slot,":a",":bank",OLD_VOTES), (faction_get_slot,":b",":bank",NEW_VOTES),
        (try_begin,), (gt,":b",":a"), (faction_set_slot,":bank",NOMINEE,":heir"),
        (else_try,), (gt,":a",0), (faction_set_slot,":bank",NOMINEE,":king"), (try_end,),
      (try_end,),
      (faction_get_slot,":winner",":bank",NOMINEE),
      (try_begin,), (le,":winner",0), (assign,":phase",3),
      (else_try,), (neq,":winner",":king"), (neq,":winner",":heir"), (assign,":phase",2),
      (else_try,),
        (assign,":low",55), (assign,":high",65),
        (try_begin,), (gt,":start",0), (assign,":low",50), (assign,":high",60), (try_end,),
        (try_for_range,":t",lords_begin,lords_end),
 ] + read(WILL,":base")+read(SIGNED_BY,":prior")+record(SIGNED_BY,0)+[
          (ge,":base",0),
          (try_begin,), (eq,":winner",":king"),
 ] + read(OLD_SCORE,":vote")+[(else_try,)]+read(NEW_SCORE,":vote")+[
          (try_end,),
          (ge,":vote",":low"),
          (this_or_next|gt,":prior",0), (ge,":vote",55),
 ] + plus(SIGNED_N,1)+record(SIGNED_BY,1)+[
          (ge,":vote",":high"), (this_or_next|eq,":start",0), (eq,":prior",2),
 ] + plus(INNER,1)+record(SIGNED_BY,2)+[
        (try_end,),
        (faction_get_slot,":n",":bank",SIGNED_N), (faction_get_slot,":need",":bank",NEED),
        (faction_get_slot,":core",":bank",INNER), (faction_get_slot,":inner",":bank",NEED_CORE),
        (try_begin,), (lt,":n",":need"), (assign,":phase",3),
        (else_try,), (lt,":core",":inner"), (assign,":phase",4),
        (else_try,),
          (try_begin,), (eq,":start",0), (assign,":start",":age"),
            (faction_set_slot,":bank",BEGAN,":start"), (try_end,),
          (store_sub,":elapsed",":age",":start"), (faction_set_slot,":bank",ELAPSED,":elapsed"),
          (assign,":phase",5), (try_begin,), (ge,":elapsed",60), (assign,":phase",6), (try_end,),
        (try_end,),
      (try_end,),
    (try_end,),
    (try_begin,), (lt,":phase",5),
      (faction_set_slot,":bank",BEGAN,0),
      (try_begin,), (gt,":start",0),
 ] + plus(BREAKS,1)+[
      (try_end,),
    (try_end,),
    (try_begin,), (le,":phase",2),
      (faction_set_slot,":bank",NOMINEE,0), (faction_set_slot,":bank",OLD_VOTES,0),
      (faction_set_slot,":bank",NEW_VOTES,0),
      (try_for_range,":t",lords_begin,lords_end),
 ] + record(BALLOT,0)+record(SIGNED_BY,0)+record(OLD_SCORE,-1)+record(NEW_SCORE,-1)+[
      (try_end,),
    (try_end,),
    (faction_set_slot,":bank",PHASE,":phase"),
 ]),
 ("cc_mock_tick", [
    (try_begin,), (ge,"$cheat_mode",1),
      (faction_get_slot,":realm","fac_neutral",R_REALM),
      (is_between,":realm",commom_kingdoms_begin,commom_kingdoms_end),
      (faction_get_slot,":age","fac_neutral",AGE), (val_add,":age",20),
      (call_script,"script_cc_return_scan","fac_neutral",":age"),
    (try_end,),
 ]),
]
choices.insert(-1,("cc_mock_tick",debug+[(faction_get_slot,":test","fac_neutral",R_REALM),
    (is_between,":test",commom_kingdoms_begin,commom_kingdoms_end)],
    "Advance the simulation by 20 days.",[(call_script,"script_cc_mock_tick")] + preview))
