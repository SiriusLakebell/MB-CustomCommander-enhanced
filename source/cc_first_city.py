"""First city. Permanent award and temporary field orders have separate lifetimes."""
from header_common import *
from header_parties import ai_bhvr_hold
from header_operations import *
from module_constants import *

P, K, Q = "trp_player", "$players_kingdom", "qst_cc_first_city"
SERVICE, SINCE, PLEDGE, GOAL, CAMP, PHASE, UNTIL, COUNT, WON, PAGE = range(1640,1650)
UNIT, ORDER, OBJECT, ISSUED = range(1650,1654)
INITIAL, ARRIVED, NEXT_CHECK = range(1654,1657)
ROWS = 1660
# PLEDGE = 0 idle, kingdom while sworn, -1 fulfilled. PHASE 0 unused,
# 1 gathering, 2 following, 3 spent. The award survives campaign expiry.
def put(slot, value):
    return (troop_set_slot, P, slot, value)
def get(dest, slot):
    return (troop_get_slot, dest, P, slot)
def at(slot, value):
    return (troop_slot_eq, P, slot, value)

vassal = [(is_between,K,commom_kingdoms_begin,commom_kingdoms_end),
          (eq,"$player_has_homage",1),(le,"$supported_pretender",0)]
active = vassal + [at(PLEDGE,K)]
first_scripts = [
 ("cc_fc_service", [
    (call_script,"script_cc_arm_service"),
    (try_begin,),
      (this_or_next|neq,"$player_has_homage",1),(gt,"$supported_pretender",0),
      put(SERVICE,0),
    (else_try,),
 ] + vassal + [
      (neg|troop_slot_eq,P,SERVICE,K),
      (store_current_day,":today"),put(SERVICE,K),put(SINCE,":today"),
    (try_end,),
 ]),
 ("cc_fc_status", [
    (call_script,"script_cc_fc_service"),
    (assign,reg(40),0),(assign,reg(41),0),(assign,reg(42),0),(assign,reg(43),0),
    (assign,reg(44),0),(assign,reg(45),0),
    (try_begin,),
 ] + vassal + [
      (faction_get_slot,":king",K,slot_faction_leader),
      (is_between,":king",active_npcs_begin,active_npcs_end),
      (call_script,"script_troop_get_player_relation",":king"),
      (assign,reg(41),reg0),get(reg(40),slot_troop_renown),get(reg(43),1361),
      (store_current_day,reg(42)),get(":since",SINCE),(val_sub,reg(42),":since"),
      (try_for_range,":city",towns_begin,towns_end),
        (party_slot_eq,":city",slot_town_lord,P),(val_add,reg(44),1),
      (try_end,),
      at(PLEDGE,0),(eq,reg(44),0),(ge,reg(40),550),(ge,reg(41),30),
      (ge,reg(42),21),(ge,reg(43),80),(assign,reg(45),1),
    (try_end,),
 ]),
 ("cc_fc_accept", [
    (store_script_param,":test",1),
    (call_script,"script_cc_fc_status"),
    (try_begin,),
 ] + vassal + [
      at(PLEDGE,0),(eq,reg(44),0),
      (faction_get_slot,":king",K,slot_faction_leader),
      (is_between,":king",active_npcs_begin,active_npcs_end),
      (try_begin,),(eq,":test",1),(eq,"$cheat_mode",1),(assign,reg(45),1),(try_end,),
      (eq,reg(45),1),put(PLEDGE,K),put(PHASE,0),put(COUNT,0),
      put(GOAL,0),put(CAMP,0),put(UNTIL,0),put(INITIAL,0),put(ARRIVED,0),
      (setup_quest_text,Q),(str_store_string,s2,"str_cc_fc_oath"),
      (call_script,"script_start_quest",Q,":king"),
    (try_end,),
 ]),
 ("cc_fc_valid", [
    (store_script_param,":place",1),(store_script_param,":kind",2),
    (assign,reg0,0),
    (try_begin,),
      (is_between,":place",walled_centers_begin,walled_centers_end),
      (store_faction_of_party,":side",":place"),
      (try_begin,),
        (eq,":kind",1),(is_between,":place",towns_begin,towns_end),
        (neq,":side",K),(store_relation,":rel",K,":side"),(lt,":rel",0),
        (assign,reg0,1),
      (else_try,),
        (eq,":kind",2),(eq,":side",K),
        (neg|party_slot_ge,":place",slot_center_is_besieged_by,1),
        (assign,reg0,1),
      (try_end,),
    (try_end,),
 ]),
 ("cc_fc_select", [
    (store_script_param,":place",1),(store_script_param,":kind",2),
    (try_begin,),
 ] + active + [
      (call_script,"script_cc_fc_valid",":place",":kind"),(eq,reg0,1),
      (try_begin,),
        (eq,":kind",1),(neg|troop_slot_eq,P,PHASE,1),(neg|troop_slot_eq,P,PHASE,2),
        put(GOAL,":place"),
      (else_try,),
        (eq,":kind",2),at(PHASE,0),put(CAMP,":place"),
      (try_end,),
    (try_end,),
 ]),
 # Match both the original party and its last mission. A superseding order wins.
 ("cc_fc_owns", [
    (store_script_param,":lord",1),(store_script_param,":party",2),
    (assign,reg0,0),
    (try_begin,),
      (gt,":party",0),(party_is_active,":party"),
      (troop_slot_eq,":lord",UNIT,":party"),
      (troop_slot_eq,":lord",slot_troop_leaded_party,":party"),
      (troop_get_slot,":action",":lord",ORDER),(troop_get_slot,":obj",":lord",OBJECT),
      (troop_get_slot,":stamp",":lord",ISSUED),
      (party_slot_eq,":party",slot_party_orders_time,":stamp"),
      (neg|party_slot_ge,":party",slot_party_following_orders_of_troop,1),
      (party_slot_eq,":party",slot_party_following_player,0),
      (party_slot_eq,":party",slot_party_ai_state,":action"),
      (party_slot_eq,":party",slot_party_ai_object,":obj"),
      (try_begin,),
        (eq,":action",spai_accompanying_army),
        (faction_slot_eq,K,slot_faction_marshall,P),
        (faction_get_slot,":plan",K,slot_faction_ai_state),
        (is_between,":plan",sfai_gathering_army,sfai_feast),
        (assign,":action",-1),
      (try_end,),
      (ge,":action",0),
      (assign,reg0,1),
    (try_end,),
 ]),
 ("cc_fc_order", [
    (store_script_param,":lord",1),(store_script_param,":party",2),
    (assign,":action",spai_accompanying_army),(assign,":obj","p_main_party"),
    (try_begin,),at(PHASE,1),(assign,":action",spai_patrolling_around_center),get(":obj",CAMP),(try_end,),
    (party_get_slot,":stamp",":party",slot_party_orders_time),
    (troop_set_slot,":lord",UNIT,":party"),(troop_set_slot,":lord",ORDER,":action"),
    (troop_set_slot,":lord",OBJECT,":obj"),(troop_set_slot,":lord",ISSUED,":stamp"),
    # A lord already patrolling this center still needs a fresh travel order.
    (try_begin,),at(PHASE,1),(party_slot_eq,":party",slot_party_ai_state,":action"),
      (party_set_slot,":party",slot_party_ai_object,-1),
    (try_end,),
    (call_script,"script_party_set_ai_state",":party",":action",":obj"),
    # Skip the native transition from travel to patrol at distance < 6.
    (try_begin,),at(PHASE,1),(party_set_slot,":party",slot_party_ai_substate,1),(try_end,),
 ]),
 ("cc_fc_manage", [
    # 0 release, 1 recount and discard superseded orders, 2 depart
    (store_script_param,":mode",1),(assign,":n",0),
    (assign,":here",0),get(":point",CAMP),
    (try_for_range,":lord",active_npcs_begin,active_npcs_end),
      (troop_get_slot,":party",":lord",UNIT),(gt,":party",0),
      (call_script,"script_cc_fc_owns",":lord",":party"),
      (try_begin,),
        (eq,reg0,1),(gt,":mode",0),
        (store_faction_of_troop,":side",":lord"),(eq,":side",K),
        (neg|faction_slot_eq,K,slot_faction_marshall,":lord"),
        (neg|troop_slot_ge,":lord",slot_troop_prisoner_of_party,1),
        (val_add,":n",1),
        (try_begin,),at(PHASE,1),
          (store_distance_to_party_from_party,":distance",":party",":point"),
          (party_get_battle_opponent,":enemy",":party"),(le,":enemy",0),
          (try_begin,),(le,":distance",3),
            (val_add,":here",1),
            (party_set_ai_behavior,":party",ai_bhvr_hold),
          (else_try,),
            (get_party_ai_behavior,":behavior",":party"),(eq,":behavior",ai_bhvr_hold),
            (call_script,"script_cc_fc_order",":lord",":party"),
          (try_end,),
        (else_try,),(eq,":mode",2),
          (call_script,"script_cc_fc_order",":lord",":party"),
        (try_end,),
      (else_try,),
        (troop_set_slot,":lord",UNIT,0),
        (eq,reg0,1),
        (call_script,"script_party_set_ai_state",":party",spai_undefined,-1),
      (try_end,),
    (try_end,),
    put(COUNT,":n"),put(ARRIVED,":here"),
 ]),
 ("cc_fc_release", [
    (try_begin,),
      (this_or_next|troop_slot_eq,P,PHASE,1),at(PHASE,2),
      put(PHASE,3),(call_script,"script_cc_fc_manage",0),
      (display_message,"str_cc_fc_release"),
    (try_end,),
 ]),
 ("cc_fc_leave", [
    put(SERVICE,0),
    (try_begin,),
      (troop_slot_ge,P,PLEDGE,1),
      (call_script,"script_cc_fc_release"),put(PLEDGE,0),put(GOAL,0),put(CAMP,0),
      (cancel_quest,Q),(display_message,"str_cc_fc_cancelled"),
    (try_end,),
 ]),
 ("cc_fc_review", [
    (try_begin,),
      (troop_slot_ge,P,PLEDGE,1),
      (try_begin,),
 ] + active + [
        get(":city",GOAL),get(":point",CAMP),
        (try_begin,),(gt,":city",0),
          (call_script,"script_cc_fc_valid",":city",1),(eq,reg0,0),
          put(GOAL,0),(call_script,"script_cc_fc_release"),
          (display_message,"str_cc_fc_reselect"),
        (try_end,),
        (try_begin,),(gt,":point",0),
          (call_script,"script_cc_fc_valid",":point",2),(eq,reg0,0),
          put(CAMP,0),(try_begin,),at(PHASE,1),(call_script,"script_cc_fc_release"),(try_end,),
        (try_end,),
        (try_begin,),
          (this_or_next|troop_slot_eq,P,PHASE,1),at(PHASE,2),
          (store_current_hours,":now"),get(":end",UNTIL),
          (try_begin,),
            (this_or_next|ge,":now",":end"),(eq,"$g_player_is_captive",1),
            (call_script,"script_cc_fc_release"),
          (else_try,),
            # Poll before dropping superseded orders so a new command wins this tick.
            (try_begin,),at(PHASE,1),get(":next",NEXT_CHECK),(ge,":now",":next"),
              (call_script,"script_cc_fc_poll"),
            (try_end,),
            (call_script,"script_cc_fc_manage",1),
            at(PHASE,2),at(COUNT,0),(call_script,"script_cc_fc_release"),
          (try_end,),
        (try_end,),
      (else_try,),(call_script,"script_cc_fc_leave"),
      (try_end,),
    (try_end,),
 ]),
]

first_scripts += [
 ("cc_fc_call", [
    (call_script,"script_cc_fc_review"),
    (try_begin,),
 ] + active + [
      at(PHASE,0),(eq,"$g_player_is_captive",0),
      get(":point",CAMP),get(":city",GOAL),
      (call_script,"script_cc_fc_valid",":point",2),(eq,reg0,1),
      (call_script,"script_cc_fc_valid",":city",1),(eq,reg0,1),
      (store_current_hours,":end"),(val_add,":end",120),put(UNTIL,":end"),
      put(PHASE,1),(call_script,"script_cc_fc_poll"),(call_script,"script_cc_fc_manage",1),
      get(reg0,COUNT),put(INITIAL,reg0),(display_message,"str_cc_fc_called"),
    (try_end,),
 ]),
 ("cc_fc_march", [
    (call_script,"script_cc_fc_review"),
    (try_begin,),
 ] + active + [
      at(PHASE,1),(troop_slot_ge,P,COUNT,1),get(":point",CAMP),
      (store_distance_to_party_from_party,":dist","p_main_party",":point"),
      (le,":dist",3),put(PHASE,2),
      (store_current_hours,":end"),(val_add,":end",168),put(UNTIL,":end"),
      (call_script,"script_cc_fc_manage",2),
    (try_end,),
 ]),
 ("cc_fc_capture", [
    (store_script_param,":city",1),(store_script_param,":side",2),
    (try_begin,),
 ] + active + [
      (eq,":side",K),(is_between,":city",towns_begin,towns_end),
      (store_faction_of_party,":owner",":city"),(eq,":owner",K),
      (party_slot_eq,":city",slot_town_lord,stl_unassigned),
      (call_script,"script_give_center_to_lord",":city",P,0),
      (party_slot_eq,":city",slot_town_lord,P),
      put(PLEDGE,-1),put(WON,":city"),
      (call_script,"script_cc_fc_release"),
      (call_script,"script_cc_fc_redeem",P,":city"),
      (try_begin,),(eq,"$g_castle_requested_by_player",":city"),
        (assign,"$g_castle_requested_by_player",-1),(assign,"$g_castle_requested_for_troop",-1),
      (try_end,),
      (complete_quest,Q),(str_store_party_name,s2,":city"),
      (try_begin,),
        at(GOAL,":city"),(party_slot_eq,":city",slot_center_last_taken_by_troop,P),
        (display_message,"str_cc_fc_led"),
      (else_try,),(display_message,"str_cc_fc_awarded"),(try_end,),
      put(GOAL,0),put(CAMP,0),
    (try_end,),
 ]),
]

# Preserve the normal award's service debit and capture reset but keep other privileges.
from cc_merit import award_service
first_scripts.append(("cc_fc_redeem", [
    (store_script_param, ":hero", 1), (store_script_param, ":center", 2),
    (try_begin,),
] + award_service + [(try_end,)]))

first_scripts.append(("cc_fc_poll", [
      (store_current_hours,":now"),(val_add,":now",24),put(NEXT_CHECK,":now"),
      get(":point",CAMP),get(":fame",slot_troop_renown),
      (try_for_range,":lord",active_npcs_begin,active_npcs_end),
        (troop_slot_eq,":lord",UNIT,0),
        (troop_slot_eq,":lord",slot_troop_occupation,slto_kingdom_hero),
        (store_faction_of_troop,":side",":lord"),(eq,":side",K),
        (neg|faction_slot_eq,K,slot_faction_leader,":lord"),
        (neg|faction_slot_eq,K,slot_faction_marshall,":lord"),
        (neg|troop_slot_ge,":lord",slot_troop_prisoner_of_party,1),
        (troop_get_slot,":party",":lord",slot_troop_leaded_party),
        (gt,":party",0),(party_is_active,":party"),
        (party_slot_eq,":party",slot_party_type,spt_kingdom_hero_party),
        (store_faction_of_party,":owner",":party"),(eq,":owner",K),
        (party_get_battle_opponent,":enemy",":party"),(le,":enemy",0),
        (party_slot_eq,":party",slot_party_following_player,0),
        (neg|party_slot_ge,":party",slot_party_following_orders_of_troop,1),
        (party_get_slot,":job",":party",slot_party_ai_state),
        (this_or_next|eq,":job",spai_patrolling_around_center),
        (this_or_next|eq,":job",spai_holding_center),
        (this_or_next|eq,":job",0),(eq,":job",spai_undefined),
        (party_get_num_companions,":men",":party"),(ge,":men",30),
        (call_script,"script_npc_decision_checklist_troop_follow_or_not",":lord"),
        (eq,reg0,0),
        (call_script,"script_troop_get_player_relation",":lord"),
        (store_add,":chance",45,reg0),
        (troop_get_slot,":rank",":lord",slot_troop_renown),
        (store_sub,":diff",":fame",":rank"),(val_div,":diff",40),
        (val_clamp,":diff",-15,16),(val_add,":chance",":diff"),
        (val_div,":men",6),(val_min,":men",20),(val_add,":chance",":men"),
        (store_distance_to_party_from_party,":away",":party",":point"),
        (val_div,":away",3),(val_sub,":chance",":away"),
        (val_clamp,":chance",0,96),(store_random_in_range,":roll",0,100),
        (lt,":roll",":chance"),
        (call_script,"script_cc_fc_order",":lord",":party"),
      (try_end,),
 ]))

def label(slot, dest):
    return [get(":place",slot),(try_begin,),
            (is_between,":place",walled_centers_begin,walled_centers_end),
            (str_store_party_name,dest,":place"),
            (else_try,),(str_store_string,dest,"str_cc_fc_none"),(try_end,)]

home = [(jump_to_menu,"mnu_cc_first_city")]
first_option = ("cc_fc_open",vassal,"Lord of a town",home)
first_menus = [
 ("cc_first_city",0,
    "Lord of a town^Renown {reg40}/550   Relation {reg41}/30   Days {reg42}/21   Unrewarded merit {reg43}/80   Towns {reg44}^"
    "{s3}^Target: {s4}    Rally: {s5}^Initial {reg48}   Current {reg46}   Waiting {reg49}    Hours left: {reg47}^"
    "The next town conquered by our realm is yours once sworn. One nationwide call. Marshal orders take precedence.",
    "none",[
      (call_script,"script_cc_fc_review"),(call_script,"script_cc_fc_status"),
      get(reg(46),COUNT),get(reg(47),UNTIL),(store_current_hours,":now"),
      (val_sub,reg(47),":now"),(val_max,reg(47),0),
      (try_begin,),at(PLEDGE,-1),get(":won",WON),(str_store_party_name,s6,":won"),
        (str_store_string,s3,"str_cc_fc_done"),
      (else_try,),at(PLEDGE,0),(str_store_string,s3,"str_cc_fc_need"),
      (else_try,),at(PHASE,0),(str_store_string,s3,"str_cc_fc_wait"),
      (else_try,),at(PHASE,1),(str_store_string,s3,"str_cc_fc_meet"),
      (else_try,),at(PHASE,2),(str_store_string,s3,"str_cc_fc_follow"),
      (else_try,),(str_store_string,s3,"str_cc_fc_spent"),(try_end,),
      get(reg(48),INITIAL),get(reg(49),ARRIVED),
      (try_begin,),(neg|troop_slot_eq,P,PHASE,1),(assign,reg(49),0),
        (neg|troop_slot_eq,P,PHASE,2),(assign,reg(47),0),
      (try_end,),
    ] + label(GOAL,s4) + label(CAMP,s5),[
      ("cc_fc_accept",[(eq,reg(45),1)],"Request the binding promise",
       [(call_script,"script_cc_fc_accept",0)]+home),
      ("cc_fc_test",vassal+[at(PLEDGE,0),(eq,"$cheat_mode",1),(eq,reg(44),0),(eq,reg(45),0)],
       "Test save only: skip four thresholds and swear",[(call_script,"script_cc_fc_accept",1)]+home),
      ("cc_fc_goal",active+[(neg|troop_slot_eq,P,PHASE,1),(neg|troop_slot_eq,P,PHASE,2)],
       "Select enemy town",[put(PAGE,0),(jump_to_menu,"mnu_cc_fc_targets")]),
      ("cc_fc_camp",active+[at(PHASE,0)],"Select a friendly rally point",
       [put(PAGE,0),(jump_to_menu,"mnu_cc_fc_points")]),
      ("cc_fc_call",active+[at(PHASE,0),(troop_slot_ge,P,GOAL,1),(troop_slot_ge,P,CAMP,1)],
       "Issue the only call to all lords (5 days)",[(call_script,"script_cc_fc_call")]+home),
      ("cc_fc_march",active+[at(PHASE,1),(troop_slot_ge,P,COUNT,1),get(":point",CAMP),
          (store_distance_to_party_from_party,":dist","p_main_party",":point"),(le,":dist",3)],
       "Lead the army (7 days)",[(call_script,"script_cc_fc_march")]+home),
      ("cc_fc_end",active+[(this_or_next|troop_slot_eq,P,PHASE,1),at(PHASE,2)],
       "Dismiss volunteers and spend the call",[(call_script,"script_cc_fc_release")]+home),
      ("cc_fc_return",[],"Return to royal privileges",[(jump_to_menu,"mnu_cc_court")]),
      ("cc_fc_exit",[],"Leave",[(change_screen_return,)]),
    ]),
]

for kind,menu in [(1,"cc_fc_targets"),(2,"cc_fc_points")]:
    prefix = menu + "_"
    refresh = [(jump_to_menu,"mnu_"+menu)]
    first_menus.append((menu,0,"{s3}^Available: {reg40}    Page {reg41}","none",[
        (str_store_string,s3,"str_cc_fc_choose%d"%kind),
        get(":offset",PAGE),(assign,":n",0),
        (try_for_range,":slot",ROWS,ROWS+6),put(":slot",0),(try_end,),
        (try_for_range,":place",walled_centers_begin,walled_centers_end),
          (call_script,"script_cc_fc_valid",":place",kind),(eq,reg0,1),
          (store_sub,":row",":n",":offset"),(val_add,":n",1),
          (is_between,":row",0,6),(val_add,":row",ROWS),put(":row",":place"),
        (try_end,),
        (assign,reg(40),":n"),(store_div,reg(41),":offset",6),(val_add,reg(41),1),
    ],[
        (prefix+str(i),[get(":place",ROWS+i),(gt,":place",0),(str_store_party_name,s6,":place")],
         "{s6}",[get(":place",ROWS+i),(call_script,"script_cc_fc_select",":place",kind)]+home)
        for i in range(6)
    ]+[
        (prefix+"next",[get(":offset",PAGE),(val_add,":offset",6),(lt,":offset",reg(40))],
          "Next",[get(":offset",PAGE),(val_add,":offset",6),put(PAGE,":offset")]+refresh),
        (prefix+"prev",[(troop_slot_ge,P,PAGE,6)],
          "Previous",[get(":offset",PAGE),(val_sub,":offset",6),put(PAGE,":offset")]+refresh),
        (prefix+"back",[],"Back",home),
    ]))
