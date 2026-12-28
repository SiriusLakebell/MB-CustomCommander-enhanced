"""Player vassal path for an NPC league. Never set supported_pretender."""
from cc_letters import *

BONUS, LAB_RESULT = 1571,1572
def clear_grant():
    return [setp(GRANT,0),setp(PATRON,0),setp(EXPIRY,0)]

oath_scripts = [
 ("cc_join_rising", [
    (store_script_param, ":reb", 1),
    (try_begin,),
      is_p(STATE,SWORN), is_p(SIDE,":reb"),
      (call_script, "script_cc_still_valid"), (eq, reg0, 1),
      (assign, ":old", "$players_kingdom"),
      (call_script, "script_check_and_finish_active_army_quests_for_faction", ":old"),
      (try_begin,), (faction_slot_eq, ":old", slot_faction_marshall, P),
        (faction_set_slot, ":old", slot_faction_marshall, -1),
        (party_set_marshal, "p_main_party", 0),
      (try_end,),
      # NPC transfers may have cleared the player's village before this point.
      (try_for_range, ":v", villages_begin, villages_end),
        (party_slot_eq, ":v", OLD_OWNER, P), (party_set_slot, ":v", slot_town_lord, P),
      (try_end,),
      (call_script, "script_player_join_faction", ":reb"),
      (assign, "$player_has_homage", 1), setp(BANK, 0),
      (assign, "$g_castle_requested_by_player", -1), (assign, "$g_castle_requested_for_troop", -1),
      (try_for_range, ":v", villages_begin, villages_end),
        (store_faction_of_party, ":side", ":v"), (eq, ":side", ":reb"),
        (party_get_slot, ":owner", ":v", slot_town_lord),
        (gt, ":owner", 0), (store_faction_of_troop, ":country", ":owner"),
        (neq, ":country", ":reb"), (party_set_slot, ":v", slot_town_lord, stl_unassigned),
      (try_end,),
 ] + clear_grant() + [
      setp(STATE,FIGHTING), setp(RESPONSE,10), setp(NOTICE,1),
    (try_end,),
 ]),
 ("cc_decide", [
    # One draw for the entire compact at the first deliverable benefit.
    (try_begin,),
      is_p(VERDICT,0),
      (troop_get_slot, ":heir", P, HEIR), (troop_get_slot, ":fair", ":heir", TRAITS),
      (store_sub, ":risk", 100, ":fair"), (val_mul, ":risk", ":risk"),
      (val_mul, ":risk", 27), (val_div, ":risk", 1000), (val_add, ":risk", 20),
      (troop_get_slot, ":fear", ":heir", TRAITS+2), (val_mul, ":fear", 9), (val_div, ":fear", 10),
      (troop_get_slot, ":control", ":heir", TRAITS+3), (val_mul, ":control", 4), (val_div, ":control", 10),
      (val_add, ":risk", ":fear"), (val_add, ":risk", ":control"),
      (store_random_in_range, ":roll", 0, 10000),
      (try_begin,),
        (this_or_next|troop_slot_eq,P,LAB_RESULT,2),
        (lt, ":roll", ":risk"),
        (neg|troop_slot_eq, P, LAB_RESULT, 1),
        setp(VERDICT,2), setp(STATE,BROKEN), setp(RESPONSE,11), setp(NOTICE,1),
        (troop_get_slot, ":trust", ":heir", PRESTIGE), (val_sub, ":trust", 60),
        (val_max, ":trust", 0), (troop_set_slot, ":heir", PRESTIGE, ":trust"),
        (call_script, "script_change_player_relation_with_troop", ":heir", -40),
        (try_for_range, ":t", lords_begin, lords_end),
          (store_faction_of_troop, ":realm", ":t"), (eq, ":realm", "$players_kingdom"),
          (call_script, "script_troop_change_relation_with_troop", ":t", ":heir", -8),
        (try_end,),
      (else_try,), setp(VERDICT,1), (try_end,),
      setp(LAB_RESULT,0),
    (try_end,),
 ]),
 ("cc_crown", [
    (store_script_param, ":reb", 1),
    (try_begin,),
      is_p(SIDE,":reb"), is_p(STATE,FIGHTING),
      (store_add, ":realm", ":reb", num_kingdoms), (eq, "$players_kingdom", ":realm"),
      (troop_get_slot, ":king", P, HEIR), (faction_slot_eq, ":realm", slot_faction_leader, ":king"),
      (call_script, "script_cc_decide"),
      is_p(VERDICT,1),
      (troop_get_slot, ":gift", P, OFFER), setp(GRANT,":gift"), setp(PATRON,":king"), setp(EXPIRY,-1),
      setp(STATE,CROWNED), setp(RESPONSE,12), setp(NOTICE,1),
      is_p(DUE,1), setp(RESPONSE,13),
    (try_end,),
 ]),
 ("cc_land_due", [
    (try_begin,),
      (this_or_next|troop_slot_eq,P,STATE,FIGHTING), is_p(STATE,CROWNED),
      (troop_get_slot, ":p", P, TARGET), (is_between, ":p", walled_centers_begin, walled_centers_end),
      (store_faction_of_party, ":side", ":p"), (eq, ":side", "$players_kingdom"),
      (troop_get_slot, ":king", P, HEIR), (faction_slot_eq, ":side", slot_faction_leader, ":king"),
      (try_begin,),
        (party_slot_eq, ":p", slot_town_lord, P), setp(TARGET,0),
      (else_try,),
        (party_slot_ge, ":p", slot_town_lord, 1),
        (eq, "$player_has_homage", 1),
        setp(DUE,1), setp(RESPONSE,13), setp(NOTICE,1),
      (else_try,),
        (party_slot_eq, ":p", slot_town_lord, stl_unassigned),
        (call_script, "script_cc_decide"), is_p(VERDICT,1),
        setp(TARGET,0), setp(RESPONSE,14), setp(NOTICE,1),
        (call_script, "script_give_center_to_lord", ":p", P, 0),
        (try_begin,), (faction_slot_eq, ":side", slot_faction_political_issue, ":p"),
          (faction_set_slot, ":side", slot_faction_political_issue, -1), (try_end,),
      (try_end,),
    (try_end,),
 ]),
 ("cc_review_oath", [
    (store_current_day, ":today"),
    (try_begin,),
      (troop_slot_ge,P,GRANT,1), (troop_get_slot, ":patron", P, PATRON),
      (troop_get_slot, ":expires", P, EXPIRY),
      (try_begin,),
        (eq, "$player_has_homage", 1), (is_between, "$players_kingdom", kingdoms_begin, kingdoms_end),
        (faction_slot_eq, "$players_kingdom", slot_faction_leader, ":patron"),
        (this_or_next|lt, ":expires", 0), (lt, ":today", ":expires"),
      (else_try,),
 ] + clear_grant() + [
      (try_end,),
    (try_end,),
    (try_begin,),
      (troop_get_slot, ":state", P, STATE), (is_between, ":state", FIGHTING, CLOSED),
      (troop_get_slot, ":heir", P, HEIR),
      (assign, ":current", 0),
      (try_begin,),
        (eq, "$player_has_homage", 1), (is_between, "$players_kingdom", kingdoms_begin, kingdoms_end),
        (faction_slot_eq, "$players_kingdom", slot_faction_leader, ":heir"),
        (assign, ":current", 1),
        (neg|troop_slot_ge,P,DUE,1), (call_script, "script_cc_land_due"),
      (else_try,),
        (eq, ":current", 0),
        setp(STATE,CLOSED), setp(RESPONSE,6), setp(NOTICE,0), setp(DUE,0), setp(BONUS,0),
      (try_end,),
    (try_end,),
 ]),
 ("cc_relief", [
    (store_script_param, ":action", 1),
    (troop_get_slot, ":king", P, HEIR),
    (try_begin,),
      (eq, "$player_has_homage", 1), (is_between, "$players_kingdom", kingdoms_begin, kingdoms_end),
      (faction_slot_eq, "$players_kingdom", slot_faction_leader, ":king"),
      (try_begin,),
        is_p(STATE,BROKEN),
        setp(STATE,CLOSED), setp(RESPONSE,15), setp(TARGET,0), setp(NOTICE,0),
        (try_begin,), (eq, ":action", 2), setp(BONUS,1), setp(RESPONSE,16),
        (else_try,), (eq, ":action", 3),
          (assign, ":honor", "$player_honor"),
          (try_for_range, ":v", villages_begin, villages_end),
            (party_get_slot, ":owner", ":v", slot_town_lord), (party_set_slot, ":v", OLD_OWNER, ":owner"),
          (try_end,),
          (call_script, "script_player_leave_faction", 0),
          (assign, ":has_land", 0),
          (try_for_range, ":p", centers_begin, centers_end),
            (try_begin,), (is_between, ":p", villages_begin, villages_end), (party_slot_eq, ":p", OLD_OWNER, P),
              (party_set_slot, ":p", slot_town_lord, P),
              (call_script, "script_give_center_to_faction_while_maintaining_lord", ":p", "fac_player_supporters_faction"),
            (try_end,),
            (party_slot_eq, ":p", slot_town_lord, P), (assign, ":has_land", 1),
          (try_end,),
          (try_begin,), (eq, ":has_land", 1), (call_script, "script_activate_player_faction", P), (try_end,),
          (assign, "$player_honor", ":honor"),
        (try_end,),
      (else_try,), is_p(DUE,1),
        setp(TARGET,0), setp(DUE,0), setp(RESPONSE,15),
        (try_begin,), (eq, ":action", 2), setp(BONUS,1), setp(RESPONSE,16), (try_end,),
      (try_end,),
    (try_end,),
 ]),
]

# Lab actions go through the same founding, succession and remedy scripts.
oath_scripts.extend([
 ("cc_lab_rise", [
    (troop_get_slot, ":reb", P, SIDE),
    (assign, ":n", 0),
    (try_for_range, ":t", lords_begin, lords_end),
      (try_begin,), (troop_slot_eq, ":t", BACKER, ":reb"), (troop_set_slot, ":t", BACKER, 0), (try_end,),
      (lt, ":n", 5), (store_faction_of_troop, ":side", ":t"), (eq, ":side", "$players_kingdom"),
      (neg|troop_slot_ge, ":t", slot_troop_prisoner_of_party, 1),
      (troop_set_slot, ":t", BACKER, ":reb"), (val_add, ":n", 1),
    (try_end,),
    (faction_set_slot, ":reb", LAB, 0),
    (call_script, "script_cc_found", ":reb", "$players_kingdom", REBEL),
    (faction_set_slot, ":reb", START, 0),
 ]),
 ("cc_lab_win", [
    (store_script_param, ":result", 1), setp(LAB_RESULT, ":result"),
    (assign, ":reb", "$players_kingdom"), (store_add, ":original", ":reb", num_kingdoms),
    (call_script, "script_diplomacy_start_peace_between_kingdoms", ":reb", ":original", 0),
    (call_script, "script_cc_finish_civil_war", ":original"), setp(LAB_RESULT,0),
 ]),
])

lab.insert(-1, ("cc_rise",debug+vassal+[is_p(STATE,SWORN),
    (call_script, "script_cc_still_valid"), (eq, reg0, 1)],
    "Launch uprising with five local lords.", [(call_script, "script_cc_lab_rise")] + reopen))
for code,k in enumerate(["honour","break"],1):
    lab.insert(-1, ("cc_win_"+k,debug+[is_p(STATE,FIGHTING),
        (is_between, "$players_kingdom", rebel_kingdoms_begin, rebel_kingdoms_end),
        is_p(SIDE,"$players_kingdom"), (this_or_next|troop_slot_eq,P,VERDICT,0), is_p(VERDICT,code)],
        "Force succession: "+k+".",[(call_script,"script_cc_lab_win",code)] + reopen))
lab.insert(-1, ("cc_due",debug+[is_p(STATE,FIGHTING), (troop_slot_ge,P,TARGET,1)],
    "Test recovery of disputed holding.", [
      (troop_get_slot, ":p", P, TARGET),
      (store_faction_of_party, ":owner", ":p"),
      (try_begin,), (neq, ":owner", "$players_kingdom"),
        (call_script, "script_give_center_to_faction", ":p", "$players_kingdom"),
      (try_end,),
      (call_script, "script_cc_land_due")] + reopen))
lab.insert(-1, ("cc_land",debug+vassal,"Take one royal stronghold for the test.",[
      (faction_get_slot, ":king", "$players_kingdom", slot_faction_leader),
      (assign, ":done", 0),
      (try_for_range, ":p", walled_centers_begin, walled_centers_end),
        (eq, ":done", 0), (party_slot_eq, ":p", slot_town_lord, ":king"),
        (call_script, "script_give_center_to_lord", ":p", P, 0), (assign, ":done", 1),
      (try_end,)] + back))
for n,k in enumerate(["waive","compensate","free"],1):
    cond = [is_p(STATE,BROKEN)] if n == 3 else [(this_or_next|troop_slot_eq,P,STATE,BROKEN), is_p(DUE,1)]
    choices.insert(-1, ("cc_"+k,cond,k.capitalize()+".",[(call_script,"script_cc_relief",n),(change_screen_return,)]))
choices.insert(-1, ("cc_abandon",[(this_or_next|troop_slot_eq,P,STATE,FIGHTING),is_p(STATE,CROWNED),
    is_p(DUE,0),(troop_slot_ge,P,TARGET,1)],"Release the land claim.",[setp(TARGET,0)] + reopen))

lab.insert(-1, ("cc_perks",debug+vassal,"Test royal grants.",[(jump_to_menu,"mnu_cc_perks")]))
contract_menus.append(("cc_perks",0,"Replace the current privilege for 180 days.","none",[],[
    ("cc_set%d"%n,debug+vassal,title,[
        (faction_get_slot, ":king", "$players_kingdom", slot_faction_leader),
        (store_current_day, ":end"), (val_add, ":end", 180),
        setp(PATRON,":king"), setp(EXPIRY,":end"), setp(GRANT,n)] + back)
    for n,title in enumerate(["Remove","Tax relief","Wage subsidy","Award priority"])
]+[("cc_perks_back",[],"Back.",back)]))
