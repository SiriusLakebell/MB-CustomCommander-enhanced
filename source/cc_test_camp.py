"""Opt-in long run. Use the engine's current save slot, never teleport the player."""
from header_common import *
from header_operations import *
from module_constants import *

test_scripts = [
 ("cc_test_start", [
    (store_current_day, ":day"),
    (assign, "$cc_test_goal", 0),
    (try_begin,), (lt, ":day", 100), (assign, "$cc_test_goal", 100),
    (else_try,), (lt, ":day", 300), (assign, "$cc_test_goal", 300),
    (else_try,), (lt, ":day", 600), (assign, "$cc_test_goal", 600),
    (else_try,), (lt, ":day", 1000), (assign, "$cc_test_goal", 1000),
    (try_end,),
    (assign, "$cc_test_last", ":day"),
    (assign, "$cc_test_report", 0),
 ]),
 ("cc_test_tick", [
    (store_current_day, ":day"),
    (try_begin,),
      (this_or_next|neq, "$g_camp_mode", 1), (neq, "$g_infinite_camping", 1),
      (assign, "$cc_test_goal", 0),
    (else_try,),
      (gt, "$cc_test_goal", 0),
      (gt, ":day", "$cc_test_last"),
      (assign, "$cc_test_last", ":day"),
      (assign, ":mod", ":day"), (val_mod, ":mod", 60),
      (try_begin,),
        (ge, ":day", "$cc_test_goal"),
        (assign, "$cc_test_goal", 0),
        (assign, "$g_camp_mode", 0),
        (assign, "$g_infinite_camping", 0),
        (assign, "$g_player_icon_state", pis_normal),
        (rest_for_hours, 0, 0, 0),
        (call_script, "script_cc_auto_save"),
        (assign, "$cc_test_report", 1),
      (else_try,),
        (this_or_next|eq, ":mod", 0), (eq, "$g_auto_save", 1),
        (call_script, "script_cc_auto_save"),
      (try_end,),
    (try_end,),
 ]),
 ("cc_test_show", [
    (assign, "$cc_test_report", 0),
    (assign, "$cc_filter", 0), (assign, "$cc_page", 0), (assign, "$cc_tab", 2),
    (start_presentation, "prsnt_cc_politics"),
 ]),
]

# Append after campaign scripts to preserve existing script IDs.
save_scripts = [
 ("cc_auto_save", [
    (store_current_day, ":stamp"),
    (val_add, ":stamp", 1),  # zero means never requested
    (try_begin,),
      (neg|faction_slot_eq, "fac_neutral", 502, ":stamp"),
      (faction_set_slot, "fac_neutral", 502, ":stamp"),
      (auto_save,),
    (try_end,),
 ]),
]
