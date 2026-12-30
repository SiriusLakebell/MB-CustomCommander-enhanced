"""Disposable realistic-save test. No simulated save or direct menu re-entry."""
from header_common import *
from header_operations import *
from header_triggers import key_left_shift
from module_constants import *

# Shared with the original Leave option, including the player's trading preferences.
town_leave_ops = [
        (assign, "$g_permitted_to_center",0),
        (change_screen_return,0),
        ## CC
        (try_begin),
          (party_slot_eq,"$current_town",slot_party_type, spt_town),
          (try_begin),
            (eq, "$g_buy_foods_when_leaving", 1),
            (call_script, "script_auto_buy_food"),
          (try_end),
          (try_begin),
            (eq, "$g_sell_items_when_leaving", 1),
            (call_script, "script_auto_sell_all"),
          (try_end),
        (try_end),
        #(try_begin),
          #(party_slot_eq, "$current_town", slot_town_lord, "trp_player"),
          #(call_script, "script_init_commensalism_troops"),
          #(call_script, "script_auto_adjust_commensalism_troops" , "p_main_party"),
          #(call_script, "script_auto_adjust_commensalism_troops" , "$current_town"),
        #(try_end),
        ## CC
      ]

target, visits, phase = 503, 504, 505  # fac_neutral
limit = 100
eligible = [
    (eq, "$cheat_mode", 1),
    (is_between, "$current_town", towns_begin, towns_end),
    (eq, "$current_town", "$g_encountered_party"),
    (ge, "$g_encountered_party_relation", 0),
    (eq, "$sneaked_into_town", 0),
    (neg|party_slot_ge, "$current_town", slot_center_is_besieged_by, 1),
    (eq, "$g_player_is_captive", 0),
    (eq, "$cc_test_goal", 0),
]
town_test_option = ("cc_visit_open", eligible, "Test repeated town visits",
                    [(jump_to_menu, "mnu_cc_visit")])
town_test_menu = (
    "cc_visit", 0,
    "Disposable realistic-save game only. Repeated visits to {s2} may overwrite your save.^"
    "Hold LEFT SHIFT before clicking Start. Release to stop. Limit 100 visits.^"
    "Auto-buy and auto-sell still apply. Counts visits, not saves.",
    "none", [(str_store_party_name, s2, "$current_town")],
    [
        ("cc_visit_start", eligible, "Start (hold left Shift)", [
            (faction_set_slot, "fac_neutral", visits, 0),
            (faction_set_slot, "fac_neutral", target, "$current_town"),
            (faction_set_slot, "fac_neutral", phase, 12),
        ] + town_leave_ops),
        ("cc_visit_cancel", [], "Cancel", [(jump_to_menu, "mnu_town")]),
    ])

# Return only from a matching, requested visit. Never override a quest redirect.
town_test_exit = [
    (try_begin,),
      (faction_slot_eq, "fac_neutral", phase, -1),
      (faction_slot_eq, "fac_neutral", target, "$current_town"),
      (faction_set_slot, "fac_neutral", phase, 0),
      (try_begin,),
        (eq, "$g_defending_against_siege", 0),
] + eligible + [
        (faction_set_slot, "fac_neutral", phase, 13),
] + town_leave_ops + [
      (try_end,),
    (try_end,),
]

# A free map tick after leaving acknowledges the round trip. A missing menu
# callback cancels instead of retrying a failed encounter indefinitely.
visit_scripts = [
 ("cc_visit_stop", [
    (faction_set_slot, "fac_neutral", target, 0),
    (faction_set_slot, "fac_neutral", phase, 0),
    (faction_get_slot, reg40, "fac_neutral", visits),
    (display_message, "str_cc_visit_stop"),
 ]),
 ("cc_visit_tick", [
    (faction_get_slot, ":town", "fac_neutral", target),
    (faction_get_slot, ":wait", "fac_neutral", phase),
    (faction_get_slot, ":count", "fac_neutral", visits),
    (try_begin,),
      (eq, ":wait", 13),
      (val_add, ":count", 1),
      (faction_set_slot, "fac_neutral", visits, ":count"),
      (assign, ":wait", 12),
      (assign, reg40, ":count"),
      (display_message, "str_cc_visit_progress"),
    (try_end,),
    (try_begin,),
      (is_between, ":wait", 1, 13),
      (is_between, ":count", 0, limit),
      (key_is_down, key_left_shift),
      (eq, "$cheat_mode", 1),
      (eq, "$g_player_is_captive", 0),
      (eq, "$g_camp_mode", 0),
      (eq, "$cc_test_goal", 0),
      (le, "$auto_menu", 0),
      (le, "$auto_enter_town", 0),
      (le, "$auto_besiege_town", 0),
      (le, "$quest_auto_menu", 0),
      (is_between, ":town", towns_begin, towns_end),
      (party_is_active, ":town"),
      (neg|party_slot_ge, ":town", slot_center_is_besieged_by, 1),
      (party_get_battle_opponent, ":enemy", ":town"),
      (le, ":enemy", 0),
      (store_faction_of_party, ":owner", ":town"),
      (store_relation, ":relation", ":owner", "fac_player_supporters_faction"),
      (ge, ":relation", 0),
      (store_distance_to_party_from_party, ":distance", "p_main_party", ":town"),
      (le, ":distance", 2),
      (try_begin,),
        (gt, ":wait", 1),
        (val_sub, ":wait", 1),
        (faction_set_slot, "fac_neutral", phase, ":wait"),
      (else_try,),
        (faction_set_slot, "fac_neutral", phase, -1),
        (start_encounter, ":town"),
      (try_end,),
    (else_try,),
      (call_script, "script_cc_visit_stop"),
    (try_end,),
 ]),
]
visit_trigger = (0, [
    (faction_slot_ge, "fac_neutral", target, 1),
    (map_free,),
    (call_script, "script_cc_visit_tick"),
])
