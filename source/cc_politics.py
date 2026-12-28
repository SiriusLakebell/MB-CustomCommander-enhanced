"""Political observations only. Nothing here changes native AI decisions."""
from header_common import *
from header_operations import *
from header_presentations import *
from header_triggers import *
from module_constants import *
from ID_meshes import *

# Beyond native troop relations (indexed by troop ID).
TRAITS = 1200
HOME, ATTACH, LOYAL, CREDIT, REALM, SINCE, ROW = range(1206,1213)
COUNT = 1220  # per event, both per lord and global (on trp_player)
BAN = 1230    # plus faction ID, monarch ID + 1 (player is troop zero)
LOG = 1270    # five records of day, source, destination, reason, ruler
OTHER, EXILE, DEFECT, DISPLACED, REBEL, RESTORE, CLAIM, SUCCESSION = range(8)
EVENTS = 8

politics_scripts = [
 ("cc_init_politics", [
    (try_begin,),
      (eq, "$cc_initialized", 0),
      (store_current_day, ":day"),
      (try_for_range, ":r", kings_begin, pretenders_end),
        (neg|is_between, ":r", lords_begin, lords_end),
        (store_random_in_range, ":first", 0, 6),
        (store_random_in_range, ":second", 1, 6),
        (val_add, ":second", ":first"),
        (val_mod, ":second", 6),
        (store_random_in_range, ":coin", 0, 2),
        (try_begin,),
          (eq, ":coin", 0),
          (assign, ":second", -1),
        (try_end,),
        (try_for_range, ":i", 0, 6),
          (try_begin,),
            (this_or_next|eq, ":i", ":first"),
            (eq, ":i", ":second"),
            (store_random_in_range, ":v", 5, 21),
            (store_random_in_range, ":high", 0, 2),
            (val_mul, ":high", 75),
            (val_add, ":v", ":high"),
          (else_try,),
            (assign, ":v", 1), # nearest integer after division
            (try_for_range, ":unused", 0, 3),
              (store_random_in_range, ":roll", 20, 81),
              (val_add, ":v", ":roll"),
            (try_end,),
            (val_div, ":v", 3),
          (try_end,),
          (store_add, ":slot", TRAITS, ":i"),
          (troop_set_slot, ":r", ":slot", ":v"),
        (try_end,),
      (try_end,),
      (try_for_range, ":lord", lords_begin, lords_end),
        (store_random_in_range, ":v", 0, 101),
        (store_faction_of_troop, ":realm", ":lord"),
        (troop_set_slot, ":lord", HOME, ":realm"),
        (troop_set_slot, ":lord", REALM, ":realm"),
        (troop_set_slot, ":lord", ATTACH, ":v"),
        (troop_set_slot, ":lord", LOYAL, 70),
        (troop_set_slot, ":lord", CREDIT, 80),
        (troop_set_slot, ":lord", SINCE, ":day"),
      (try_end,),
      (assign, "$cc_initialized", 1),
    (try_end,),
 ]),
 # Typed observations precede the common transfer hook. The stored realm
 # makes repeated observations idempotent. Do not overwrite caller registers.
 ("cc_record_transfer", [
    (store_script_param, ":lord", 1),
    (store_script_param, ":dest", 2),
    (store_script_param, ":why", 3),
    (try_begin,),
      (eq, "$cc_initialized", 1),
      (is_between, ":lord", lords_begin, lords_end),
      (neg|troop_slot_eq, ":lord", REALM, ":dest"),
      (troop_get_slot, ":old", ":lord", REALM),
      (faction_get_slot, ":king", ":old", slot_faction_leader),
      (try_begin,),
        (eq, ":why", EXILE),
        (store_add, ":slot", BAN, ":old"),
        (store_add, ":encoded", ":king", 1),
        (troop_set_slot, ":lord", ":slot", ":encoded"),
      (else_try,),
        (eq, ":why", DEFECT),
        (is_between, ":dest", rebel_kingdoms_begin, rebel_kingdoms_end),
        (assign, ":why", CLAIM),
      (else_try,),
        (eq, ":why", OTHER),
        (is_between, ":old", kingdoms_begin, kingdoms_end),
        (faction_slot_eq, ":old", slot_faction_state, sfs_defeated),
        (assign, ":why", DISPLACED),
      (try_end,),
      (store_add, ":slot", COUNT, ":why"),
      (troop_get_slot, ":n", ":lord", ":slot"),
      (val_add, ":n", 1),
      (troop_set_slot, ":lord", ":slot", ":n"),
      (troop_get_slot, ":n", "trp_player", ":slot"),
      (val_add, ":n", 1),
      (troop_set_slot, "trp_player", ":slot", ":n"),
      (try_for_range, ":i", 0, 20),
        (store_sub, ":src", LOG+19, ":i"),
        (store_add, ":slot", ":src", 5),
        (troop_get_slot, ":v", ":lord", ":src"),
        (troop_set_slot, ":lord", ":slot", ":v"),
      (try_end,),
      (store_current_day, ":day"),
      (troop_set_slot, ":lord", LOG, ":day"),
      (troop_set_slot, ":lord", LOG+1, ":old"),
      (troop_set_slot, ":lord", LOG+2, ":dest"),
      (troop_set_slot, ":lord", LOG+3, ":why"),
      (troop_set_slot, ":lord", LOG+4, ":king"),
      (troop_set_slot, ":lord", REALM, ":dest"),
      (troop_set_slot, ":lord", SINCE, ":day"),
    (try_end,),
 ]),
 ("cc_sync_politics", [
    (call_script, "script_cc_init_politics"),
    (try_for_range, ":lord", lords_begin, lords_end),
      (store_faction_of_troop, ":dest", ":lord"),
      (neg|troop_slot_eq, ":lord", REALM, ":dest"),
      (call_script, "script_cc_record_transfer", ":lord", ":dest", OTHER),
    (try_end,),
 ]),
]

# The presentation uses a fixed page of 12 rows and a separate detail view.
def cell(label, x, y=":y", size=800, button=None):
    obj = button or reg(60)
    op = create_button_overlay if button else create_text_overlay
    return [(op, obj, "str_cc_"+label, tf_center_justify),
            (position_set_x, pos1, x), (position_set_y, pos1, y),
            (overlay_set_position, obj, pos1),
            (position_set_x, pos2, size), (position_set_y, pos2, size),
            (overlay_set_size, obj, pos2)]

def heads(labels, xs):
    return sum([cell(k,x,536,785) for k,x in zip(labels.split(),xs)], [])

def numbers(slots, xs):
    return sum([[(troop_get_slot, reg(40), ":who", slot)] +
                cell("num",x) for slot,x in zip(slots,xs)], [])

def faction(slot, x):
    return [(troop_get_slot, ":fac", ":who", slot),
            (str_store_faction_name, s1, ":fac"),
            (try_begin,), (eq, ":fac", "fac_outlaws"),
              (str_store_string, s1, "str_cc_away"),
            (try_end,)] + cell("text",x,size=660)

columns = [150,346,472,566,654,742,830,920]
tabs = ["rulers","lords","stats"]
load_report = [
    (presentation_set_duration, 999999),
    (set_fixed_point_multiplier, 1000),
    (call_script, "script_cc_sync_politics"),
    (store_current_day, ":day"),
    (assign, "$cc_prev", -1), (assign, "$cc_next", -1),
] + cell("title",500,619,950)
for i,k in enumerate(tabs):
    load_report += cell(k,185+i*245,577,850,"$cc_"+k)
load_report += cell("close",884,577,850,"$cc_close") + [
    (try_begin,),
      (eq, "$cc_tab", 0),
] + heads("name role fair tolerant suspicious central martial generous",columns) + [
      (assign, ":y", 503),
      (try_for_range, ":who", kings_begin, pretenders_end),
        (neg|is_between, ":who", lords_begin, lords_end),
        (str_store_troop_name, s1, ":who"),
] + cell("text",150,size=720) + [
        (try_begin,), (lt, ":who", kings_end),
] + cell("king",346) + [(else_try,)] + cell("claimant",346) + [
        (try_end,),
] + numbers(range(TRAITS,TRAITS+6),columns[2:]) + [
        (val_sub, ":y", 27),
      (try_end,),
] + cell("scale",500,155) + [
    (else_try,),
      (eq, "$cc_tab", 1),
] + heads("name realm days home loyal credit exile defect",columns) + [
      (assign, ":y", 503),
      (assign, ":matches", 0),
      (assign, "$cc_following", 0),
      (store_mul, ":start", "$cc_page", 12),
      (store_add, ":stop", ":start", 12),
      (try_for_range, ":who", lords_begin, lords_end),
        (troop_set_slot, ":who", ROW, -1),
        (troop_get_slot, ":realm", ":who", REALM),
        # Cycle through populated factions in ID order, then back to all.
        (try_begin,),
          (gt, ":realm", "$cc_filter"),
          (this_or_next|eq, "$cc_following", 0),
          (lt, ":realm", "$cc_following"),
          (assign, "$cc_following", ":realm"),
        (try_end,),
        (this_or_next|eq, "$cc_filter", 0),
        (eq, ":realm", "$cc_filter"),
        (val_add, ":matches", 1),
        (gt, ":matches", ":start"),
        (le, ":matches", ":stop"),
        (str_store_troop_name, s1, ":who"),
] + cell("text",150,size=700,button=":row") + [
        (troop_set_slot, ":who", ROW, ":row"),
] + faction(REALM,346) + [
        (troop_get_slot, ":since", ":who", SINCE),
        (store_sub, reg(40), ":day", ":since"),
        (try_begin,),
          (is_between, ":fac", kingdoms_begin, kingdoms_end),
] + cell("num",472) + [(else_try,)] + cell("dash",472) + [(try_end,)] + numbers(
    [ATTACH,LOYAL,CREDIT,COUNT+EXILE,COUNT+DEFECT],columns[3:]) + [
        (val_sub, ":y", 27),
      (try_end,),
      (store_add, "$cc_pages", ":matches", 11),
      (val_div, "$cc_pages", 12),
      (store_add, reg(40), "$cc_page", 1),
      (assign, reg(41), "$cc_pages"),
      (assign, reg(42), ":matches"),
      (try_begin,),
        (eq, "$cc_filter", 0),
        (str_store_string, s1, "str_cc_all"),
      (else_try,),
        (eq, "$cc_filter", "fac_outlaws"),
        (str_store_string, s1, "str_cc_away"),
      (else_try,),
        (str_store_faction_name, s1, "$cc_filter"),
      (try_end,),
] + cell("filter",240,164,770,"$cc_choose") + cell("prev",525,164,800,"$cc_prev") + cell(
    "page",679,164) + cell("next",837,164,800,"$cc_next") + cell("hint",500,125,680) + [
    (else_try,),
      (eq, "$cc_tab", 2),
      (assign, ":who", "trp_player"),
      (assign, ":y", 490),
] + cell("totals",500,530,930)
for i in range(EVENTS):
    load_report += cell("event_"+str(i),410) + numbers([COUNT+i],[640]) + [(val_sub, ":y", 38)]
load_report += [
      (assign, reg(40), 0),
      (try_for_range, ":who", lords_begin, lords_end),
        (troop_slot_eq, ":who", REALM, "fac_outlaws"),
        (val_add, reg(40), 1),
      (try_end,),
] + cell("absent",500,160) + [
    (else_try,),
      (assign, ":who", "$cc_person"),
      (str_store_troop_name, s1, ":who"),
      (troop_get_slot, ":fac", ":who", HOME),
      (str_store_faction_name, s2, ":fac"),
] + cell("detail",500,528,940) + cell("recent",500,480) + [
      (assign, ":y", 435),
]
for i in range(LOG,LOG+25,5):
    load_report += [
      (try_begin,),
        (troop_slot_ge, ":who", i+1, 1),
    ] + numbers([i],[98]) + faction(i+1,271) + faction(i+2,536) + [
        (troop_get_slot, ":reason", ":who", i+3),
        (store_add, ":label", "str_cc_event_0", ":reason"),
        (str_store_string, s1, ":label"),
    ] + cell("text",810,size=740) + [
        (try_begin,),
          (eq, ":reason", EXILE),
          (troop_get_slot, ":king", ":who", i+4),
          (ge, ":king", 0),
          (str_store_troop_name, s1, ":king"),
          (val_sub, ":y", 22),
    ] + cell("text",810,size=640) + [
          (val_add, ":y", 22),
        (try_end,),
        (val_sub, ":y", 55),
      (try_end,),
    ]
load_report += cell("back",500,159,920,"$cc_prev") + [(try_end,)]

click_report = [(store_trigger_param_1, ":obj"), (try_begin,)]
for i,k in enumerate(tabs):
    click_report += [(eq, ":obj", "$cc_"+k), (assign, "$cc_tab", i), (else_try,)]
click_report += [
    (eq, ":obj", "$cc_close"), (presentation_set_duration, 0),
    (assign, ":obj", -1),
  (else_try,),
    (eq, "$cc_tab", 3), (eq, ":obj", "$cc_prev"), (assign, "$cc_tab", 1),
  (else_try,),
    (eq, "$cc_tab", 1),
    (try_begin,),
      (eq, ":obj", "$cc_choose"),
      (assign, "$cc_filter", "$cc_following"), (assign, "$cc_page", 0),
    (else_try,),
      (eq, ":obj", "$cc_prev"),
      (val_add, "$cc_page", "$cc_pages"), (val_sub, "$cc_page", 1),
      (val_mod, "$cc_page", "$cc_pages"),
    (else_try,),
      (eq, ":obj", "$cc_next"), (val_add, "$cc_page", 1), (val_mod, "$cc_page", "$cc_pages"),
    (else_try,),
      (try_for_range, ":who", lords_begin, lords_end),
        (troop_slot_eq, ":who", ROW, ":obj"),
        (assign, "$cc_person", ":who"), (assign, "$cc_tab", 3),
      (try_end,),
    (try_end,),
  (try_end,),
  (ge, ":obj", 0),
  (start_presentation, "prsnt_cc_politics"),
]
politics_report = ("cc_politics",0,mesh_note_window,[
    (ti_on_presentation_load,load_report),
    (ti_on_presentation_event_state_change,click_report),
    (ti_on_presentation_run,[
        (try_begin,),
          (key_clicked,key_escape), (presentation_set_duration,0),
        (else_try,),
          (eq, "$cc_tab", 1),
          (try_begin,),
            (key_clicked,key_left), (val_add, "$cc_page", "$cc_pages"), (val_sub, "$cc_page", 1),
          (else_try,),
            (key_clicked,key_right), (val_add, "$cc_page", 1),
          (try_end,),
          (this_or_next|key_clicked,key_left), (key_clicked,key_right),
          (val_mod, "$cc_page", "$cc_pages"),
          (start_presentation, "prsnt_cc_politics"),
        (try_end,),
    ]),
])
