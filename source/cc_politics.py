"""Political records, reports and NPC loyalty decisions."""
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

REVIEW, HOSTILE, WRONG, PRIOR, LANDLESS, LIEGE, REPAIR = range(1300,1307)
TRIAL = 1320  # player slot plus realm ID

# Index, direction, target, mandatory. Keep one or two prominent traits
# selected by the original roll, including the shared endpoints 20 and 80.
RULER_PROFILES = (
    ("trp_kingdom_1_lord", ((4, ge, 45, False),)),
    ("trp_kingdom_2_lord", ((3, ge, 50, False),)),
    ("trp_kingdom_3_lord", ((3, ge, 65, True), (4, ge, 45, False), (5, ge, 45, False))),
    ("trp_kingdom_4_lord", ((4, ge, 75, True),)),
    ("trp_kingdom_5_lord", ((4, ge, 60, True),)),
    ("trp_kingdom_6_lord", ((3, ge, 65, True),)),
    ("trp_kingdom_3_pretender", ((0, ge, 60, False), (3, le, 60, False))),
    ("trp_kingdom_4_pretender", ((0, ge, 45, False),)),
    ("trp_kingdom_5_pretender", ((0, ge, 55, False), (3, le, 65, False))),
    # Arwa's generosity may move to a future welfare trait.
    ("trp_kingdom_6_pretender", ((1, ge, 45, False), (5, ge, 50, False))),
)

def ruler_profile_ops():
    ops = [(try_begin,)]
    for ruler, rules in RULER_PROFILES:
        if len(ops) > 1:
            ops.append((else_try,))
        ops.append((eq, ":r", ruler))
        for index, direction, target, mandatory in rules:
            lower = direction == ge
            lo, hi = (target, 80) if lower else (21, target + 1)
            ops += [(try_begin,), (eq, ":i", index),
                    (lt if lower else gt, ":v", target)]
            if not mandatory:
                ops += [(store_random_in_range, ":bias", 0, 3), (lt, ":bias", 2)]
            ops += [(try_begin,),
                      (this_or_next|eq, ":i", ":first"), (eq, ":i", ":second"),
                      (store_sub, ":v", 100, ":v"),
                    (else_try,),
                      (store_random_in_range, ":v", lo, hi),
                    (try_end,), (try_end,)]
    return ops + [(try_end,)]

politics_scripts = [
 ("cc_init_politics", [
    (try_begin,),
      (eq, "$cc_initialized", 0),
      (store_current_day, ":day"),
      (try_for_range, ":r", kings_begin, pretenders_end),
        (neg|is_between, ":r", lords_begin, lords_end),
        (troop_set_slot, ":r", 1550, 80), # sovereign credibility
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
        ] + ruler_profile_ops() + [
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
      (call_script,"script_cc_ret_align",":lord",":dest"),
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
      (try_begin,),
        (eq, ":why", EXILE),
        (store_add, ":slot", TRIAL, ":old"),
        (store_add, ":deadline", ":day", 90),
        (troop_set_slot, "trp_player", ":slot", ":deadline"),
      (else_try,),
        (eq, ":why", DEFECT),
        (troop_get_slot, ":credit", ":lord", CREDIT),
        (val_sub, ":credit", 25), (val_max, ":credit", 0),
        (troop_set_slot, ":lord", CREDIT, ":credit"),
      (try_end,),
      (try_for_range, ":slot", REVIEW, REPAIR+1),
        (troop_set_slot, ":lord", ":slot", 0),
      (try_end,),
      (troop_set_slot, ":lord", 1561, 0), (troop_set_slot, ":lord", 1562, 0),
      (troop_set_slot, ":lord", 1563, 0), (troop_set_slot, ":lord", 1606, 0),
      (troop_set_slot, ":lord", 1540, 0), # founder status is realm specific
      (troop_set_slot, ":lord", 1541, 0),
      (troop_set_slot, ":lord", 1610, 0), (troop_set_slot, ":lord", 1611, 0),
      (troop_set_slot, ":lord", 1361, 0), # cc_merit.BANK
      (try_for_range, ":center", walled_centers_begin, walled_centers_end),
        (store_add, ":slot", 1400, ":center"), # cc_merit.CAPTURE
        (troop_set_slot, ":lord", ":slot", 0),
      (try_end,),
      (troop_set_slot, ":lord", LOYAL, 55),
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
            (overlay_set_size, obj, pos2)] + ([(overlay_set_color,obj,0x244663)] if button else [])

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
    (assign, reg(44), ":day"),
 ] + cell("title",500,619,950) + cell("close",900,619,790,"$cc_close")
# Align all six sections and keep child views highlighted under their parent.
for key,x,views in [("rulers",143,[0]),("lords",306,[1,3]),("stats",448,[2]),
                    ("land",591,[5,6,7]),("situation",739,[4]),("return",865,[8,9])]:
    obj = "$cc_"+key
    load_report += cell(key,x,577,780,obj) + [(try_begin,)]
    for view in views[:-1]:
        load_report += [(this_or_next|eq,"$cc_tab",view)]
    load_report += [(eq,"$cc_tab",views[-1]),(overlay_set_color,obj,0x882710),(try_end,)]
from cc_villages import report_load, report_click
from cc_retinues import companies
from cc_retinue_start import owner_id
from cc_retinue_week import report as ret_week, snapshot as ret_snapshot

def retinue_table():
    xs=[102,240,367,453,530,612,695,781,888]
    out=heads("rt_unit rt_owner rt_size rt_pct rt_rate rt_state rt_last rt_number rt_paid",xs)
    for page in range(3):
        out += [(try_begin,),(eq,"$cc_offset",page)]
        y=501
        for nation,key,owners,lo,hi,title,units,num,den in companies:
            if (nation-1)//2!=page: continue
            for no in owners:
                t=owner_id(nation,no)
                out += [(call_script,"script_cc_ret_status",t)] + ret_week(t) + ret_snapshot(t)
                out += [(str_store_troop_name,s1,t)]
                for label,x,size in zip(["rt_"+key,"text","rt_count","rt_fill","rt_speed","rt_info","rt_n","rt_total","rt_cost"],xs,[655,590,680,680,680,630,690,690,680]):
                    out += cell(label,x,y,size)
                y-=34
        out += cell("rt_page%d"%page,500,111,750)+[(try_end,)]
    return out+cell("rt_note",500,68,625)+cell("prev",220,111,770,"$cc_prev")+cell("next",780,111,770,"$cc_next")

load_report += cell("vg_open",140,619,790,"$cc_vg_open")+cell("rt_title",285,619,790,"$cc_rt_open") + [
    (try_begin,),(eq,"$cc_tab",15),(overlay_set_color,"$cc_rt_open",0x882710),
] + retinue_table() + [
    (else_try,),(is_between,"$cc_tab",10,15),
] + report_load(cell) + [
    (else_try,),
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
      (eq, "$cc_tab", 4),
] + heads("realm core bloc assets power prep away_count state reset wars",
          [147,270,337,410,481,550,622,705,808,912]) + [
      (assign, ":y", 490),
      (try_for_range, ":reb", rebel_kingdoms_begin, rebel_kingdoms_end),
        (store_add, ":realm", ":reb", num_kingdoms),
        (str_store_faction_name, s1, ":realm"),
] + cell("text",147,size=650)
for slot,x in zip([317,318,319,320,321,324],[270,337,410,481,550,622]):
    load_report += [(faction_get_slot, reg(40), ":reb", slot)] + cell("num",x)
for slot,x in [(322,705),(323,808)]:
    load_report += [(faction_get_slot, ":why", ":reb", slot),
                    (store_add, ":label", "str_cc_reason0", ":why"),
                    (str_store_string, s1, ":label")] + cell("text",x,size=655)
load_report += [
        (faction_get_slot, reg(41), ":reb", 313),
        (faction_get_slot, reg(42), ":reb", 314),
        (faction_get_slot, reg(43), ":reb", 315),
] + cell("war_count",912,size=680) + [
        (val_sub, ":y", 50),
      (try_end,),
] + cell("limits",500,161,770) + [
    (else_try,), (eq, "$cc_tab", 5),
] + heads("realm vassals empty villageonly castleonly cityowner royal largest totalfort",
           [155,275,352,430,515,600,684,768,852]) + [
      (assign, ":y", 485),
      (try_for_range, ":realm", commom_kingdoms_begin, commom_kingdoms_end),
        (call_script, "script_cc_census", ":realm"),
        (str_store_faction_name, s1, ":realm"),
] + cell("text",155,size=650)
for i,x in enumerate([275,352,430,515,600,684,768,852]):
    load_report += [(faction_get_slot, reg(40), ":realm", 350+i)] + cell("num",x)
load_report += cell("inspect",925,size=715,button="$cc_inspect") + [
        (faction_set_slot, ":realm", 359, "$cc_inspect"), (val_sub, ":y", 49),
      (try_end,),
] + cell("census_note",500,164,710) + [
    (else_try,), (eq, "$cc_tab", 6),
      (assign, ":realm", "$cc_country"), (call_script, "script_cc_census", ":realm"),
      (store_sub, ":reb", ":realm", num_kingdoms), (str_store_faction_name, s1, ":realm"),
]
for title,y,fields in [
    ("trend",530,[381,382,351]), ("sample",487,[360,361,362,363,364]),
    ("means",448,[365,366,367,368]), ("more",409,[369,370,371,372]),
    ("history",360,[])]:
    load_report += [(faction_get_slot, reg(40+i), ":realm", k) for i,k in enumerate(fields)] + cell(title,500,y,765)
load_report += [
    (faction_get_slot, ":count", ":reb", 313),
    (store_sub, ":end", ":count", "$cc_offset"), (store_sub, ":begin", ":end", 5),
    (val_max, ":begin", 0), (assign, ":y", 323),
    (try_for_range, ":i", ":begin", ":end"),
      (store_mul, ":k", ":i", 3), (val_add, ":k", 800),
      (faction_get_slot, reg(40), ":reb", ":k"), (val_add, ":k", 1),
      (faction_get_slot, reg(41), ":reb", ":k"), (val_add, ":k", 1),
      (faction_get_slot, ":out", ":reb", ":k"), (val_add, ":out", "str_cc_war0"),
      (str_store_string, s1, ":out"),
] + cell("dates",500,size=745) + [
      (val_sub, ":y", 30),
    (try_end,),
    (try_begin,), (gt, ":count", 5),
] + cell("older",710,142,780,"$cc_next") + [(try_end,)] + cell("back",295,142,780,"$cc_prev") + cell("royal_list",500,142,780,"$cc_choose") + [
    (else_try,), (eq, "$cc_tab", 7),
      (assign, ":realm", "$cc_country"), (str_store_faction_name,s1,":realm"),
      (call_script,"script_cc_count_grants",":realm"), (assign,reg(40),reg0),
      (faction_get_slot,reg(41),":realm",394), (faction_get_slot,reg(42),":realm",393),
] + cell("royal_summary",500,524,780) + [
      (assign,":y",430), (store_sub, ":first", lords_begin, 1),
      (try_for_range,":index",":first",lords_end),
        (assign,":t",":index"),
        (try_begin,), (eq,":index",":first"), (assign,":t","trp_player"), (try_end,),
        (troop_slot_ge,":t",1561,1),
        (assign,":valid",0),
        (try_begin,), (eq,":t","trp_player"), (eq,"$players_kingdom",":realm"),
          (eq,"$player_has_homage",1), (assign,":valid",1),
        (else_try,), (neq,":t","trp_player"),
          (call_script,"script_cc_noble_active",":t",":realm"), (assign,":valid",reg0),
        (try_end,),
        (eq,":valid",1),
        (str_store_troop_name,s1,":t"), (troop_get_slot,":type",":t",1561),
        (store_add,":label","str_cc_gift0",":type"), (str_store_string,s2,":label"),
        (troop_get_slot,reg(40),":t",1563), (troop_get_slot,reg(41),":t",1607),
] + cell("royal_row",500,size=755) + [
        (val_sub,":y",66),
      (try_end,),
] + cell("royal_note",500,214,720) + cell("back",500,152,800,"$cc_prev") + [
    (else_try,), (eq,"$cc_tab",8),
 ] + heads("realm fall_day age pool ready cash army points", [147,268,360,450,542,657,774,850]) + [
    (assign,":y",492),
    (try_for_range,":bank",commom_kingdoms_begin,commom_kingdoms_end),
      (str_store_faction_name,s1,":bank"),
 ] + cell("text",147,size=650) + [
      (try_begin,), (faction_slot_eq,":bank",slot_faction_state,sfs_defeated),
        (faction_slot_eq,":bank",410,":bank"),
 ]
for k,x in zip([411,413,414,415,416,417,418],[268,360,450,542,657,774,850]):
    load_report += [(faction_get_slot,reg(40),":bank",k)] + cell("num",x,size=695)
load_report += cell("inspect",923,size=690,button="$cc_inspect") + [
        (faction_set_slot,":bank",420,"$cc_inspect"),
      (else_try,),
        (faction_get_slot,reg(40),":bank",450), (gt,reg(40),0),
        (faction_get_slot,":restorer",":bank",451), (str_store_troop_name,s1,":restorer"),
        (faction_get_slot,reg(41),":bank",453), (faction_get_slot,reg(42),":bank",455),
 ] + cell("returned",590,size=660) + [
      (else_try,),
 ] + cell("living",450,size=700) + [
      (try_end,), (val_sub,":y",47),
    (try_end,),
 ] + cell("return_note",500,174,700) + [
    (else_try,), (eq,"$cc_tab",9),
    (assign,":bank","$cc_country"), (faction_get_slot,":f",":bank",410),
    (str_store_faction_name,s1,":f"), (faction_get_slot,":last",":bank",412),
    (str_store_string,s2,"str_cc_none"),
    (try_begin,), (gt,":last",0), (str_store_troop_name,s2,":last"), (try_end,),
    (faction_get_slot,reg(40),":bank",413), (faction_get_slot,reg(41),":bank",414),
    (faction_get_slot,reg(42),":bank",419),
    (try_begin,), (eq,":bank","fac_neutral"),
 ] + cell("mock",160,513,760) + [(try_end,)] + cell("return_title",535,513,735) + [
    (faction_get_slot,":stage",":bank",421), (val_add,":stage","str_cc_phase0"),
    (str_store_string,s1,":stage"),
    (faction_get_slot,":candidate",":bank",422), (str_store_string,s2,"str_cc_none"),
    (try_begin,), (gt,":candidate",0), (str_store_troop_name,s2,":candidate"), (try_end,),
 ]
for i,k in enumerate([423,424,425,427,426,428,430,432]):
    load_report += [(faction_get_slot,reg(40+i),":bank",k)]
load_report += cell("election",500,477,695) + [
    (try_begin,), (neq,":bank","fac_neutral"),(faction_get_slot,":state",":bank",480),
      (is_between,":state",1,7),
      (faction_get_slot,reg20,":bank",481),(faction_get_slot,reg21,":bank",483),
      (faction_get_slot,reg22,":bank",482),(faction_get_slot,reg23,":bank",470),
      (faction_get_slot,reg24,":bank",468),(faction_get_slot,reg25,":bank",469),
      (faction_get_slot,reg26,":bank",499),(faction_get_slot,reg27,":bank",496),
      (try_begin,), (eq,":state",1),
        (faction_get_slot,reg22,":bank",489),
        (store_troop_gold,":cash","trp_player"),(assign,":offer",reg21),
        (try_begin,), (lt,":cash",":offer"),(assign,":offer",0),(try_end,),
        (call_script,"script_cc_budget",":bank",":offer",1),(assign,":target",reg45),
        (call_script,"script_cc_ret_muster",":bank",reg48,reg44),(assign,reg28,reg34),
      (else_try,), (faction_get_slot,":target",":bank",485),(try_end,),
      (str_store_string,s4,"str_cc_none"),
      (try_begin,), (gt,":target",0),(str_store_party_name,s4,":target"),(try_end,),
      (try_begin,), (eq,":state",4),(is_between,reg27,1,5),
        (store_add,":reason","str_cc_h_cause1",reg27),(val_sub,":reason",1),
        (str_store_string,s3,":reason"),
      (try_end,),
      (store_add,":plan","str_cc_h_state0",":state"),
    (else_try,),
      (faction_get_slot,":plan",":bank",433), (val_add,":plan","str_cc_plan0"),
    (try_end,), (str_store_string,s1,":plan"),
 ] + cell("text",500,449,660) + [
    (assign,":y",394), (assign,":index",0), (store_add,":limit","$cc_offset",8),
 ]
for mode,labels,fields,xs,note,toggle in [
  (0,"name will cash army points origin bound",[1200,1400,1600,1800,2000,2200],
   [185,350,461,575,668,767,866],"return_help","ballots"),
  (1,"name old_rating new_rating vote signed_role bound",[2800,3000,2400,2600,2200],
   [185,372,498,630,757,866],"vote_help","ledger"),
  (8,"name wallet income wages recruiting works net promise settled",[11,1622,1623,1624,1692,1625,0,1626],
   [180,302,386,466,546,626,706,786,868],"ledger_help","resources")]:
    load_report += [(try_begin,), (eq,"$cc_votes",mode)]
    load_report += sum([cell(k,x,421,695) for k,x in zip(labels.split(),xs)],[]) + [
      (try_for_range,":t",lords_begin,lords_end),
        (store_add,":key",1200,":t"), (faction_get_slot,reg(40),":bank",":key"), (ge,reg(40),0),
        (val_add,":index",1), (gt,":index","$cc_offset"), (le,":index",":limit"),
        (str_store_troop_name,s1,":t"),
    ] + cell("text",185,size=655)
    for field,x in zip(fields,xs[1:]):
        if mode==8:
            if field:
                load_report += [(troop_get_slot,reg(40),":t",field)]
            else:
                load_report += [(call_script,"script_cc_pledge",":bank",":t"),(assign,reg(40),reg0)]
        else:
            load_report += [(store_add,":key",field,":t"), (faction_get_slot,reg(40),":bank",":key")]
        if field in (2400,2600):
            label="str_cc_ballot0" if field==2400 else "str_cc_signed0"
            load_report += [(store_add,":label",label,reg(40)),(str_store_string,s1,":label")] + cell("text",x,size=680)
        else:
            load_report += cell("num",x,size=685)
    load_report += [(val_sub,":y",25),(try_end,)] + cell(note,500,183,645)
    load_report += cell(toggle,480,142,765,"$cc_toggle") + [(try_end,)]
# Modes 0/1 are the roster and council. 2..4 and 5..7 compare three gifts without/with aid.
load_report += [
    (try_begin,), (is_between,"$cc_votes",2,8),
      (store_sub,":gift","$cc_votes",2),(val_mod,":gift",3),
      (try_begin,), (eq,":gift",1),(assign,":gift",2000),
      (else_try,), (eq,":gift",2),(assign,":gift",5000),(try_end,),
      (assign,reg62,0),
      (try_begin,), (ge,"$cc_votes",5),(assign,reg62,1),(try_end,),
      (call_script,"script_cc_budget",":bank",":gift",reg62),
      (str_store_string,s3,"str_cc_none"),
      (try_begin,), (gt,reg49,0),(str_store_faction_name,s3,reg49),(try_end,),
      (try_begin,), (gt,reg45,0),
        (str_store_party_name,s1,reg45),(str_store_faction_name,s2,reg46),
        (store_add,":label","str_cc_budget_zone0",reg47),(str_store_string,s4,":label"),
        (store_faction_of_party,":actual",reg45),
        (try_begin,), (neq,":actual",reg46),
 ] + cell("budget_proxy",500,416,710) + [(else_try,)] + cell("budget_target",500,416,710) + [
        (try_end,),
      (else_try,),
 ] + cell("budget_empty",500,416,730) + [(try_end,)] + cell("budget_cash",500,383,720) + cell("budget_aid",500,352,710)
for x,k,a,b in [(176,"kind","home","mix"),(361,"price",50,54),(510,"men",51,55),(660,"ratio",52,56),(818,"gap",53,57)]:
    load_report += cell("budget_"+k,x,315,720)
    for row,y in [(a,283),(b,253)]:
        if isinstance(row,int):
            load_report += [(assign,reg39,reg(row))] + cell("budget_number",x,y,745)
        else:
            load_report += cell("budget_"+row,x,y,715)
load_report += [
      (store_add,":label","str_cc_budget_state0",reg58),(str_store_string,s1,":label"),
 ] + cell("text",500,222,650) + [
      (faction_get_slot,":realm",":bank",410),
      (try_begin,), (gt,reg45,0),
        (call_script,"script_cc_ret_muster",":realm",reg48,reg44),
 ] + cell("muster_plan",500,199,610) + [(try_end,)] + cell("budget_note",500,176,600) + cell("budget_gift",125,142,720,"$cc_choose") + cell("resources",480,142,765,"$cc_toggle") + cell("budget_switch",665,142,720,"$cc_next") + [
    (else_try,),
 ] + cell("budget_open",125,142,735,"$cc_choose") + [(try_end,)] + cell("budget_back",285,142,765,"$cc_prev") + [
    (try_begin,), (gt,":index",8),
 ] + cell("return_next",665,142,765,"$cc_next") + [(try_end,),
    (assign,"$cc_step",-1),
    (try_begin,), (eq,":bank","fac_neutral"), (ge,"$cheat_mode",1),
 ] + cell("advance",840,142,735,"$cc_step") + [
    (else_try,), (neq,":bank","fac_neutral"),(faction_slot_eq,":bank",480,1),(neg|is_between,"$cc_votes",2,8),
 ] + cell("h_gift",840,142,645,"$cc_step") + [(try_end,),
    (else_try,),
      (assign, ":who", "$cc_person"),
      (str_store_troop_name, s1, ":who"),
      (troop_get_slot, ":fac", ":who", HOME),
      (str_store_faction_name, s2, ":fac"),
      (troop_get_slot, ":current", ":who", REALM),
      (faction_get_slot, ":king", ":current", slot_faction_leader),
      (call_script, "script_cc_grievances", ":who", ":king"),
      (assign, reg(41), reg0),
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
    (eq, ":obj","$cc_return"), (assign,"$cc_tab",8),
  (else_try,),
    (eq, ":obj", "$cc_land"), (assign, "$cc_tab", 5),
  (else_try,),
    (eq, ":obj", "$cc_situation"), (assign, "$cc_tab", 4),
  (else_try,),
    (eq, ":obj", "$cc_close"), (presentation_set_duration, 0),
    (assign, ":obj", -1),
  (else_try,),(eq,":obj","$cc_rt_open"),(assign,"$cc_tab",15),(assign,"$cc_offset",0),
  (else_try,),(eq,"$cc_tab",15),
    (try_begin,),(eq,":obj","$cc_prev"),(val_add,"$cc_offset",2),
    (else_try,),(eq,":obj","$cc_next"),(val_add,"$cc_offset",1),(try_end,),
    (val_mod,"$cc_offset",3),
  (else_try,),(eq,":obj","$cc_vg_open"),(assign,"$cc_tab",10),(assign,"$cc_offset",0),
    (assign,"$cc_vg_debug",0),(try_begin,),(ge,"$cheat_mode",1),(key_is_down,key_left_shift),
    (assign,"$cc_vg_debug",1),(try_end,),
  (else_try,),(is_between,"$cc_tab",10,15),
] + report_click + [
  (else_try,), (eq,"$cc_tab",8),
    (try_for_range,":bank",commom_kingdoms_begin,commom_kingdoms_end),
      (faction_slot_eq,":bank",slot_faction_state,sfs_defeated),
      (faction_slot_eq,":bank",410,":bank"), (faction_slot_eq,":bank",420,":obj"),
      (assign,"$cc_country",":bank"), (assign,"$cc_votes",0), (assign,"$cc_offset",0), (assign,"$cc_tab",9),
    (try_end,),
  (else_try,), (eq,"$cc_tab",9),
    (try_begin,), (eq,":obj","$cc_prev"), (assign,"$cc_tab",8),
    (else_try,), (eq,":obj","$cc_choose"),
      (try_begin,), (this_or_next|eq,"$cc_votes",8),(lt,"$cc_votes",2), (assign,"$cc_votes",2),
      (else_try,), (this_or_next|eq,"$cc_votes",4), (eq,"$cc_votes",7), (val_sub,"$cc_votes",2),
      (else_try,), (val_add,"$cc_votes",1), (try_end,),
    (else_try,), (eq,":obj","$cc_toggle"),
      (try_begin,), (eq,"$cc_votes",0),(assign,"$cc_votes",1),
      (else_try,), (eq,"$cc_votes",1),(assign,"$cc_votes",8),
      (else_try,), (assign,"$cc_votes",0),(try_end,),
    (else_try,), (is_between,"$cc_votes",2,8), (eq,":obj","$cc_next"),
      (try_begin,), (ge,"$cc_votes",5),(val_sub,"$cc_votes",3),
      (else_try,), (val_add,"$cc_votes",3),(try_end,),
    (else_try,), (neq,"$cc_country","fac_neutral"), (eq,":obj","$cc_step"),
      (faction_slot_eq,"$cc_country",480,1),(call_script,"script_cc_campaign_gift","$cc_country"),
    (else_try,), (eq,"$cc_country","fac_neutral"), (eq,":obj","$cc_step"), (ge,"$cheat_mode",1),
      (call_script,"script_cc_mock_tick"), (assign,"$cc_offset",0),
    (else_try,), (eq,":obj","$cc_next"), (val_add,"$cc_offset",8),
      (faction_get_slot,":n","$cc_country",414), (ge,"$cc_offset",":n"), (assign,"$cc_offset",0),
    (try_end,),
  (else_try,),
    (eq, "$cc_tab", 5),
    (try_for_range, ":realm", commom_kingdoms_begin, commom_kingdoms_end),
      (faction_slot_eq, ":realm", 359, ":obj"), (assign, "$cc_country", ":realm"),
      (assign, "$cc_offset", 0), (assign, "$cc_tab", 6),
    (try_end,),
  (else_try,),
    (eq, "$cc_tab", 7), (eq, ":obj", "$cc_prev"), (assign, "$cc_tab", 6),
  (else_try,),
    (eq, "$cc_tab", 6),
    (try_begin,), (eq, ":obj", "$cc_choose"), (assign, "$cc_tab", 7),
    (else_try,), (eq, ":obj", "$cc_prev"), (assign, "$cc_tab", 5),
    (else_try,), (eq, ":obj", "$cc_next"), (val_add, "$cc_offset", 5),
      (store_sub, ":reb", "$cc_country", num_kingdoms),
      (faction_get_slot, ":n", ":reb", 313), (ge, "$cc_offset", ":n"), (assign, "$cc_offset", 0),
    (try_end,),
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
politics_scripts.extend([
 ("cc_can_enter", [
    (store_script_param, ":lord", 1),
    (store_script_param, ":dest", 2),
    (assign, reg0, 1),
    (try_begin,),
      (is_between, ":lord", lords_begin, lords_end),
      (is_between, ":dest", kingdoms_begin, kingdoms_end),
      (store_add, ":slot", BAN, ":dest"),
      (faction_get_slot, ":king", ":dest", slot_faction_leader),
      (ge, ":king", 0),
      (val_add, ":king", 1),
      (troop_slot_eq, ":lord", ":slot", ":king"),
      (assign, reg0, 0),
    (try_end,),
 ]),
 # Check the last two qualifying awards under this ruler, including expiry
 # between reviews. A single poor relationship never meets this test.
 ("cc_grievances", [
    (store_script_param, ":lord", 1),
    (store_script_param, ":king", 2),
    (store_current_day, ":day"),
    (store_sub, ":cutoff", ":day", 178),
    (val_max, ":cutoff", 1),
    (assign, reg0, 0),
    (try_begin,),
      (troop_slot_eq, ":lord", LIEGE, ":king"),
      (troop_slot_ge, ":lord", WRONG, ":cutoff"),
      (assign, reg0, 1),
      (troop_slot_ge, ":lord", PRIOR, ":cutoff"),
      (assign, reg0, 2),
    (try_end,),
 ]),
 ("cc_can_leave", [
    (store_script_param, ":lord", 1),
    (store_script_param, ":dest", 2),
    (store_script_param, ":claim", 3),
    (call_script, "script_cc_can_enter", ":lord", ":dest"),
    (try_begin,),
      (eq, reg0, 1),
      (is_between, ":lord", lords_begin, lords_end),
      (eq, ":claim", 0),
      (neg|is_between, ":dest", rebel_kingdoms_begin, rebel_kingdoms_end),
      (store_faction_of_troop, ":realm", ":lord"),
      (neq, ":dest", ":realm"),
      (is_between, ":realm", kingdoms_begin, kingdoms_end),
      (faction_slot_eq, ":realm", slot_faction_state, sfs_active),
      (troop_slot_eq, ":lord", slot_lord_reputation_type, lrep_upstanding),
      (faction_get_slot, ":king", ":realm", slot_faction_leader),
      (call_script, "script_cc_grievances", ":lord", ":king"),
      (try_begin,),
        (eq, reg0, 2), (assign, reg0, 1),
      (else_try,),
        (assign, reg0, 0),
      (try_end,),
    (try_end,),
 ]),
 # Only formal awards to an already substantial landholder. Check ownership
 # again at decision time so a recent grant immediately ends deprivation.
 ("cc_observe_award", [
    (store_script_param, ":realm", 1),
    (store_script_param, ":winner", 2),
    (store_current_day, ":day"),
    (val_add, ":day", 1),
    (faction_get_slot, ":king", ":realm", slot_faction_leader),
    (assign, ":rich", 0),
    (try_for_range, ":p", walled_centers_begin, walled_centers_end),
      (party_slot_eq, ":p", slot_town_lord, ":winner"),
      (val_add, ":rich", 1),
    (try_end,),
    (try_begin,),
      (ge, ":winner", 0),
      (ge, ":rich", 1),
      (troop_get_slot, ":threshold", ":winner", 1361), # cc_merit.BANK before redemption
      (val_add, ":threshold", 300),
      (faction_get_slot, ":issue", ":realm", slot_faction_political_issue),
      (try_for_range, ":lord", lords_begin, lords_end),
        (neq, ":lord", ":winner"),
        (troop_slot_eq, ":lord", REALM, ":realm"),
        (troop_slot_eq, ":lord", LIEGE, ":king"),
        (troop_slot_ge, ":lord", LANDLESS, 1),
        (troop_get_slot, ":since", ":lord", LANDLESS),
        (store_sub, ":duration", ":day", ":since"),
        (ge, ":duration", 60),
        # Two strongholds, or one plus a large disparity in unredeemed service.
        (this_or_next|ge, ":rich", 2),
        (troop_slot_ge, ":lord", 1361, ":threshold"),
        (this_or_next|neg|is_between, ":issue", walled_centers_begin, walled_centers_end),
        (troop_slot_ge, ":lord", CREDIT, 40),
        (troop_get_slot, ":previous", ":lord", WRONG),
        (neq, ":previous", ":day"),
        (assign, ":has_land", 0),
        (try_for_range, ":p", centers_begin, centers_end),
          (party_slot_eq, ":p", slot_town_lord, ":lord"),
          (assign, ":has_land", 1),
        (try_end,),
        (eq, ":has_land", 0),
        (troop_set_slot, ":lord", PRIOR, ":previous"),
        (troop_set_slot, ":lord", WRONG, ":day"),
      (try_end,),
    (try_end,),
 ]),
 # Inputs are deliberately separate from the native relationship.
 ("cc_target_loyalty", [
    (store_script_param, ":lord", 1),
    (store_script_param, ":realm", 2),
    (store_script_param, ":rel", 3),
    (store_script_param, ":land", 4),
    (store_script_param, ":abuse", 5),
    (store_script_param, ":family", 6),
    (troop_get_slot, ":kind", ":lord", slot_lord_reputation_type),
    (assign, ":target", 57),
    (try_begin,),
      (troop_slot_eq, ":lord", HOME, ":realm"),
      (troop_get_slot, ":home", ":lord", ATTACH),
      (val_mul, ":home", 15), (val_div, ":home", 100),
      (val_add, ":target", ":home"),
    (try_end,),
    (assign, ":weight", 48),
    (assign, ":penalty", 10),
    (try_begin,),
      (eq, ":kind", lrep_upstanding),
      (assign, ":weight", 10), (assign, ":penalty", 26),
    (else_try,),
      (eq, ":kind", lrep_goodnatured),
      (assign, ":weight", 67), (val_add, ":target", ":family"),
    (else_try,),
      (eq, ":kind", lrep_martial),
      (assign, ":weight", 35),
      (troop_get_slot, ":dispute", ":lord", slot_troop_controversy),
      (val_div, ":dispute", 5), (val_min, ":dispute", 20),
      (val_sub, ":target", ":dispute"),
    (else_try,),
      (eq, ":kind", lrep_cunning),
      (assign, ":weight", 23),
      (val_mul, ":family", 2), (val_add, ":target", ":family"),
      (try_begin,), (eq, ":land", 0), (val_sub, ":target", 14), (try_end,),
    (else_try,),
      (eq, ":kind", lrep_debauched),
      (assign, ":weight", 24),
      (val_min, ":land", 4), (val_mul, ":land", 5),
      (val_add, ":target", ":land"), (val_sub, ":target", 18),
    (else_try,),
      (eq, ":kind", lrep_quarrelsome),
      (assign, ":weight", 78), (val_sub, ":target", 8),
    (else_try,),
      (eq, ":land", 0), (val_sub, ":target", 16),
    (try_end,),
    (val_mul, ":rel", ":weight"), (val_div, ":rel", 100),
    (val_add, ":target", ":rel"),
    (val_mul, ":penalty", ":abuse"), (val_sub, ":target", ":penalty"),
    (val_clamp, ":target", 0, 101),
    (assign, reg0, ":target"),
 ]),

 ("cc_hostility_limit", [
    (store_script_param, ":king", 1),
    (store_script_param, ":credit", 2),
    (assign, ":threshold", -55),
    (try_begin,),
      (is_between, ":king", kings_begin, pretenders_end),
      (neg|is_between, ":king", lords_begin, lords_end),
      (troop_get_slot, ":tolerant", ":king", TRAITS+1),
      (troop_get_slot, ":suspicious", ":king", TRAITS+2),
      (val_sub, ":tolerant", 50), (val_mul, ":tolerant", 16),
      (val_sub, ":suspicious", 50), (val_mul, ":suspicious", 18),
      (val_sub, ":suspicious", ":tolerant"), (val_div, ":suspicious", 50),
      (val_add, ":threshold", ":suspicious"),
    (try_end,),
    (val_sub, ":credit", 80), (val_div, ":credit", 5),
    (val_sub, ":threshold", ":credit"), (val_min, ":threshold", -45),
    (assign, reg0, ":threshold"),
 ]),
 # 0: no action, 1: seek an alternative, 2: indictment. Retain the native
 # party, captivity and battle checks in the caller before acting.
 ("cc_review_lord", [
    (store_script_param, ":lord", 1),
    (store_script_param, ":realm", 2),
    (store_script_param, ":king", 3),
    (store_script_param, ":rel", 4),
    (assign, ":action", 0),
    (store_current_day, ":day"),
    (store_add, ":now", ":day", 1),
    (try_begin,),
      (neg|troop_slot_eq, ":lord", LIEGE, ":king"),
      (troop_set_slot, ":lord", LIEGE, ":king"),
      (troop_set_slot, ":lord", HOSTILE, 0),
      (troop_set_slot, ":lord", WRONG, 0),
      (troop_set_slot, ":lord", PRIOR, 0),
      (troop_set_slot, ":lord", LANDLESS, 0),
    (try_end,),
    (troop_get_slot, ":credit", ":lord", CREDIT),
    (call_script, "script_cc_hostility_limit", ":king", ":credit"),
    (try_begin,),
      (gt, ":rel", reg0),
      (troop_set_slot, ":lord", HOSTILE, 0),
    (else_try,),
      (troop_slot_eq, ":lord", HOSTILE, 0),
      (troop_set_slot, ":lord", HOSTILE, ":now"),
    (try_end,),
    (try_begin,),
      (neg|troop_slot_ge, ":lord", REVIEW, ":now"),
      (store_add, ":next", ":day", 10),
      (troop_set_slot, ":lord", REVIEW, ":next"),
      (assign, ":land", 0),
      (try_for_range, ":p", centers_begin, centers_end),
        (party_slot_eq, ":p", slot_town_lord, ":lord"),
        (val_add, ":land", 1),
      (try_end,),
      (try_begin,),
        (gt, ":land", 0), (troop_set_slot, ":lord", LANDLESS, 0),
      (else_try,),
        (troop_slot_eq, ":lord", LANDLESS, 0),
        (troop_set_slot, ":lord", LANDLESS, ":now"),
      (try_end,),
      (assign, ":family", 0),
      (troop_get_slot, ":father", ":lord", slot_troop_father),
      (try_for_range, ":kin", lords_begin, lords_end),
        (neq, ":kin", ":lord"),
        (troop_get_slot, ":parent", ":kin", slot_troop_father),
        (this_or_next|eq, ":kin", ":father"),
        (this_or_next|eq, ":parent", ":lord"),
        (eq, ":parent", ":father"),
        (this_or_next|eq, ":parent", ":lord"),
        (gt, ":father", 0),
        (try_begin,),
          (troop_slot_eq, ":kin", REALM, ":realm"),
          (val_add, ":family", 5),
        (else_try,),
          (store_add, ":slot", BAN, ":realm"),
          (store_add, ":encoded", ":king", 1),
          (troop_slot_eq, ":kin", ":slot", ":encoded"),
          (val_sub, ":family", 9),
        (try_end,),
      (try_end,),
      (val_clamp, ":family", -10, 11),
      (call_script, "script_cc_grievances", ":lord", ":king"),
      (assign, ":abuse", reg0),
      (call_script, "script_cc_target_loyalty", ":lord", ":realm", ":rel", ":land", ":abuse", ":family"),
      (troop_get_slot, ":loyal", ":lord", LOYAL),
      (store_sub, ":delta", reg0, ":loyal"),
      (try_begin,),
        (gt, ":delta", 0), (val_add, ":delta", 3),
      (else_try,),
        (lt, ":delta", 0), (val_sub, ":delta", 3),
      (try_end,),
      (val_div, ":delta", 4), (val_add, ":loyal", ":delta"),
      (troop_set_slot, ":lord", LOYAL, ":loyal"),
      (troop_get_slot, ":since", ":lord", SINCE),
      (store_sub, ":service", ":day", ":since"),
      (try_begin,),
        (ge, ":service", 30),
        (neg|troop_slot_ge, ":lord", REPAIR, ":now"),
        (val_add, ":credit", 1), (val_min, ":credit", 100),
        (troop_set_slot, ":lord", CREDIT, ":credit"),
        (store_add, ":next", ":day", 30),
        (troop_set_slot, ":lord", REPAIR, ":next"),
      (try_end,),
      (store_add, ":slot", TRIAL, ":realm"),
      (troop_get_slot, ":start", ":lord", HOSTILE),
      (store_sub, ":duration", ":now", ":start"),
      (store_random_in_range, ":trial", 0, 100),
      (store_random_in_range, ":leave", 0, 100),
      (try_begin,),
        (neq, ":king", "trp_player"),
        (gt, ":start", 0), (ge, ":duration", 60),
        (neg|troop_slot_ge, "trp_player", ":slot", ":now"),
        (lt, ":trial", 18),
        (assign, ":action", 2),
      (else_try,),
        (ge, ":service", 30), (lt, ":loyal", 38), (lt, ":leave", 30),
        (assign, ":action", 1),
      (try_end,),
    (try_end,),
    (assign, reg0, ":action"),
 ]),
])

# Faction 350..359 census, 360..374 supporter snapshot, 380..382 window,
# Regular kingdoms reserve 410..499 for restoration. Rebel war logs are separate.
FORT_HISTORY, LOSS_HISTORY, CITY_HISTORY = 600, 780, 1000
assert 499 < FORT_HISTORY and FORT_HISTORY+180 <= LOSS_HISTORY
assert LOSS_HISTORY+180 <= CITY_HISTORY and CITY_HISTORY+180 <= 1200
def metric(key):
    return [(store_add, ":k", ":kind", key),
            (troop_get_slot, ":n", ":owner", ":k"), (val_add, ":n", 1),
            (troop_set_slot, ":owner", ":k", ":n")]

politics_scripts += [
 ("cc_census", [
    (store_script_param, ":realm", 1),
    (faction_get_slot, ":king", ":realm", slot_faction_leader),
    (try_for_range, ":k", 350,360), (faction_set_slot, ":realm", ":k", 0), (try_end,),
    (try_for_range, ":t", lords_begin,lords_end),
      (try_for_range, ":k", 1580,1583), (troop_set_slot, ":t", ":k", 0), (try_end,),
    (try_end,),
    (assign, ":royal", 0), (assign, ":total", 0),
    (try_for_range, ":p", centers_begin,centers_end),
      (store_faction_of_party, ":side", ":p"), (eq, ":side", ":realm"),
      (party_get_slot, ":owner", ":p", slot_town_lord),
      (assign, ":kind", 0),
      (try_begin,), (lt, ":p", walled_centers_end),
        (val_add, ":total", 1), (assign, ":kind", 1),
        (try_begin,), (lt, ":p", towns_end), (assign, ":kind", 2), (try_end,),
        (try_begin,), (eq, ":owner", ":king"), (val_add, ":royal", 1), (try_end,),
      (try_end,),
      (is_between, ":owner", lords_begin,lords_end),
 ] + metric(1580) + [
    (try_end,),
    (assign, ":largest", 0), (assign, ":lords", 0),
    (try_for_range, ":t", lords_begin,lords_end),
      (store_faction_of_troop, ":side", ":t"), (eq, ":side", ":realm"),
      (troop_slot_eq, ":t", slot_troop_occupation, slto_kingdom_hero),
      (val_add, ":lords", 1),
      (troop_get_slot, ":forts", ":t", 1581), (troop_get_slot, ":cities", ":t", 1582),
      (val_add, ":forts", ":cities"), (val_max, ":largest", ":forts"),
      (assign, ":k", 351),
      (try_begin,), (gt, ":cities", 0), (assign, ":k", 354),
      (else_try,), (gt, ":forts", 0), (assign, ":k", 353),
      (else_try,), (troop_slot_ge, ":t", 1580, 1), (assign, ":k", 352), (try_end,),
      (faction_get_slot, ":n", ":realm", ":k"), (val_add, ":n", 1),
      (faction_set_slot, ":realm", ":k", ":n"),
    (try_end,),
    (faction_set_slot, ":realm", 350, ":lords"), (faction_set_slot, ":realm", 355, ":royal"),
    (faction_set_slot, ":realm", 356, ":largest"), (faction_set_slot, ":realm", 357, ":total"),
 ]),
 ("cc_window", [
    (store_current_day, ":day"),
    (assign, ":k", ":day"), (val_mod, ":k", 180), (val_add, ":k", FORT_HISTORY),
    (store_add, ":j", ":k", LOSS_HISTORY-FORT_HISTORY),
    (try_for_range, ":realm", commom_kingdoms_begin, commom_kingdoms_end),
      (assign, ":now", 0), (assign, ":cities", 0),
      (try_for_range, ":p", walled_centers_begin,walled_centers_end),
        (store_faction_of_party, ":side", ":p"), (eq, ":side", ":realm"), (val_add, ":now", 1),
        (lt, ":p", towns_end), (val_add, ":cities", 1),
      (try_end,),
      (faction_get_slot, ":lost", ":realm", 380),
      (assign, ":base", ":k"), (try_begin,), (lt, ":day", 180), (assign, ":base", FORT_HISTORY), (try_end,),
      (faction_get_slot, ":past", ":realm", ":base"), (store_sub, ":net", ":now", ":past"),
      # Regular kingdoms only. City history 1000..1179 mirrors the fort ring.
      (store_add, ":read", ":base", CITY_HISTORY-FORT_HISTORY), (store_add, ":write", ":k", CITY_HISTORY-FORT_HISTORY),
      (faction_get_slot, ":oldcities", ":realm", ":read"),
      (store_sub, ":change", ":cities", ":oldcities"),
      (faction_set_slot, ":realm", 383, ":change"),
      (faction_set_slot, ":realm", ":write", ":cities"),
      (faction_get_slot, ":old", ":realm", ":j"), (store_sub, ":losses", ":lost", ":old"),
      (faction_set_slot, ":realm", ":k", ":now"), (faction_set_slot, ":realm", ":j", ":lost"),
      (faction_set_slot, ":realm", 381, ":losses"), (faction_set_slot, ":realm", 382, ":net"),
    (try_end,),
 ]),
 ("cc_war_date", [
    (store_script_param, ":reb", 1), (store_script_param, ":result", 2),
    (faction_get_slot, ":n", ":reb", 313), (val_mul, ":n", 3), (val_add, ":n", 797),
    (store_current_day, ":day"),
    (try_begin,), (gt, ":result", 0),
      (store_add, ":until", ":day", 180),
      (try_begin,), (eq, ":result", 2), (val_add, ":until", 120), (try_end,),
      (faction_set_slot, ":reb", 325, ":until"),
    (try_end,),
    (try_begin,), (eq, ":result", 0), (faction_set_slot, ":reb", ":n", ":day"),
    (else_try,), (val_add, ":n", 1), (faction_set_slot, ":reb", ":n", ":day"),
      (val_add, ":n", 1), (faction_set_slot, ":reb", ":n", ":result"), (try_end,),
 ]),
]
