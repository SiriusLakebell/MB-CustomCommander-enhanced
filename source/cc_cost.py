"""5.5E. Read-only quotes. No payroll, orders, treasury or troop writes."""
from header_common import *
from header_operations import *
from module_constants import towns_end
from cc_private import (P,D,ROLE,ARMOR,TIER,INDEX,gate,slot,unit,gear_record,get,
                        cases,preset,slot_town_lord,walled_centers_begin,walled_centers_end)

# Saved template is authoritative. Count soldiers (including wounded), never prisoners.
# reg50-54: field, garrison, total, towns, castles. reg19: saved tier (legacy = level 22).
roster=[get(":index",INDEX)]+slot+unit+[
    (assign,reg50,0),(assign,reg51,0),(assign,reg53,0),(assign,reg54,0),(assign,reg19,0),
    (try_begin,),(troop_slot_ge,P,":slot",1),(assign,reg19,2),
    (party_count_members_of_type,reg50,"p_main_party",":unit"),
    (try_begin,),(troop_slot_eq,P,":allocated",1),(assign,reg19,":saved_tier"),(try_end,),(try_end,),
    (try_for_range,":center",walled_centers_begin,walled_centers_end),
        (party_slot_eq,":center",slot_town_lord,P),
        (try_begin,),(lt,":center",towns_end),(val_add,reg53,1),(else_try,),(val_add,reg54,1),(try_end,),
        (gt,reg19,0),(party_count_members_of_type,":n",":center",":unit"),(val_add,reg51,":n"),
    (try_end,),(store_add,reg52,reg50,reg51)]

# Match the old kit as a multiset. Changing slot order costs nothing.
def old(i): return ":old%d"%i
saved_gear=slot+gear_record+[
    get(":role",":slot"),(store_add,":armor_slot",":slot",1),get(":armor",":armor_slot"),
    (store_add,":flag",":rec",9),(try_begin,),(eq,":role",0)]
saved_gear+=[(assign,old(i),0) for i in range(9)]
saved_gear+=[(else_try,),(troop_slot_eq,P,":flag",1)]
for i in range(9):
    saved_gear+=[(store_add,":field",":rec",i),get(old(i),":field")]
saved_gear+=[(else_try,)]+preset(ROLE,old)+preset(ARMOR,old)+[(try_end,)]
gear=[get(":index",INDEX)]+saved_gear+[
    (assign,reg40,0),(assign,reg55,0),(try_for_range,":pos",D,D+9),
        get(":item",":pos"),(gt,":item",0),(store_item_value,":price",":item"),
        (val_add,reg40,":price"),(try_begin,)]
for i in range(9):
    if i: gear.append((else_try,))
    gear+=[(eq,":item",old(i)),(assign,old(i),0)]
gear+=[(else_try,),(val_add,reg55,":price"),(try_end,),(try_end,),
       (store_div,reg41,reg40,20),(store_div,reg56,reg55,20),(store_mul,reg57,reg56,reg52)]

# reg44-49: training, points, hire, field wage, garrison wage, leadership.
rates=[(60,1),(130,2),(260,3),(520,6)]
prices=[get(":tier",TIER)]+cases(":tier",[
    [(assign,reg44,cost),(assign,reg45,points)] for cost,points in rates])+[
    (store_add,reg46,reg44,reg41),(store_mul,":level",":tier",7),(val_add,":level",11),
    (store_mul,reg47,":level",":level"),(val_div,reg47,25),(store_div,reg48,reg47,2),
    (try_begin,),(troop_slot_ge,P,D+8,1),(val_mul,reg47,5),(val_div,reg47,3),(try_end,),
    (store_skill_level,reg49,"skl_leadership",P),(store_mul,":discount",reg49,5),
    (store_sub,":pct",100,":discount"),(val_mul,reg47,":pct"),(val_div,reg47,100),(val_max,reg47,1),
    (store_mul,reg58,reg50,reg47),(store_mul,":home",reg51,reg48),(val_add,reg58,":home"),
    (assign,reg59,12),(try_begin,),(lt,"$current_town",towns_end),(assign,reg59,24),(try_end,),
    (store_div,reg60,reg59,reg45),(store_mul,reg61,reg60,reg46),
    (store_div,":town_max",24,reg45),(store_div,":castle_max",12,reg45),
    (store_mul,reg62,reg53,":town_max"),(store_mul,":others",reg54,":castle_max"),
    (val_add,reg62,":others"),(store_mul,reg63,reg62,reg46)]
scripts=[("cc_cost_roster",roster),("cc_cost_quote",[(call_script,"script_cc_cost_roster")]+gear+prices)]
menus=[("cc_cost_detail",0,
    "Training and equipment   Level {reg30}^Kit value {reg40}   Training {reg44} + gear {reg41} = {reg46} per recruit"
    "^Field {reg47} (Leadership {reg49})   Garrison {reg48} per week"
    "^^Field {reg50}   Garrison {reg51}   Projected weekly pay {reg58}"
    "^New gear {reg55}   Refit {reg56} x {reg52} = {reg57}"
    "^^Points per recruit {reg45}   Local points {reg59}"
    "^Local weekly maximum {reg60} for {reg61}"
    "^{reg53} towns and {reg54} castles: {reg62} for {reg63}"
    "^^Assumes full capacity for this design. Weekly orders are set separately.",
    "none",gate+[(call_script,"script_cc_arm_kit_budget"),(call_script,"script_cc_cost_quote")],
    [("cc_cost_back",[],"Back to design",[(jump_to_menu,"mnu_cc_private_edit")])])]
