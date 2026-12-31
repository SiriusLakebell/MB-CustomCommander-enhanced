"""Village regulars. The native village party remains exclusively for villagers."""
from header_common import *
from header_operations import *
from module_constants import *

P,M,V = "trp_player","p_main_party","$current_town"
TOTAL,STACKS,DUE,TARGET,LIMIT,MODE,STEP,LAST_N,LAST_COST,AWAY = range(600,610)
TAG = 738  # roster owner + 1, independent of transient title changes
SEEN = 720  # engine detect/undetect callbacks, independent of permanent map icons
BASE = 610  # dense stacks, troop * 128 + count
def call(n,*a): return (call_script,"script_cc_guard_"+n)+a
def arg(k,i): return (store_script_param,k,i)
def get(k,i): return (party_get_slot,k,":v",i)
def put(i,k): return (party_set_slot,":v",i,k)
v = [arg(":v",1)]
def held(c):
    return [(party_get_slot,":holder",c,slot_town_lord),(val_add,":holder",1),
            (this_or_next|party_slot_eq,c,TAG,0),(party_slot_eq,c,TAG,":holder")]
safe = [(is_between,":v",villages_begin,villages_end)]+held(":v")+[(party_slot_eq,":v",slot_town_lord,P),
        (party_slot_eq,":v",slot_village_state,svs_normal),
        (neg|party_slot_ge,":v",slot_village_infested_by_bandits,1),
        (neg|party_slot_ge,":v",slot_center_has_bandits,1),(party_slot_eq,":v",AWAY,0)]
scripts_guard = [
 ("cc_guard_cap",v+[
    get(":lv",slot_center_has_manor),(val_mod,":lv",10),
    (assign,reg0,30),(assign,reg1,100),
    (try_begin,),(eq,":lv",1),(assign,reg0,60),(assign,reg1,85),
    (else_try,),(ge,":lv",2),(assign,reg0,100),(assign,reg1,70),(try_end,),
 ]),
 ("cc_guard_wage",v+[
    get(":parent",slot_village_bound_center),get(":end",STACKS),(val_add,":end",BASE),
    (assign,":sum",0),
    (try_for_range,":i",BASE,":end"),
      get(":row",":i"),(store_div,":t",":row",128),(val_mod,":row",128),
      (call_script,"script_npc_get_troop_wage",":t",":parent"),
      (val_mul,":row",reg0),(val_add,":sum",":row"),
    (try_end,),
    call("cap",":v"),(val_mul,":sum",reg1),(store_div,reg0,":sum",100),
 ]),
 # Private mutation. Callers validate troop, capacity and actual engine transfer.
 ("cc_guard_change",v+[
    arg(":t",2),arg(":delta",3),
    (try_begin,),(gt,":delta",0),(party_slot_eq,":v",TAG,0),
      get(":tag",slot_town_lord),(val_add,":tag",1),put(TAG,":tag"),(try_end,),get(":count",STACKS),(store_add,":end",BASE,":count"),
    (assign,":at",":end"),(assign,":n",0),
    (try_for_range,":i",BASE,":end"),
      get(":row",":i"),(store_div,":id",":row",128),(eq,":id",":t"),
      (assign,":at",":i"),(store_mod,":n",":row",128),
    (try_end,),
    (val_add,":n",":delta"),
    (try_begin,),(gt,":n",0),
      (store_mul,":row",":t",128),(val_add,":row",":n"),put(":at",":row"),
      (try_begin,),(eq,":at",":end"),(val_add,":count",1),(try_end,),
    (else_try,),
      (val_sub,":end",1),get(":row",":end"),put(":at",":row"),put(":end",0),(val_sub,":count",1),
    (try_end,),
    put(STACKS,":count"),get(":total",TOTAL),(val_add,":total",":delta"),put(TOTAL,":total"),
    (try_begin,),(party_slot_eq,":v",SEEN,1),(party_slot_eq,":v",AWAY,0),call("hint",":v"),(try_end,),
 ]),
 ("cc_guard_swap",v+[arg(":b",2),
    get(":n",STACKS),(party_get_slot,":m",":b",STACKS),(val_max,":n",":m"),(val_add,":n",BASE),
    (try_for_range,":i",TOTAL,":n"),
      get(":x",":i"),(party_get_slot,":y",":b",":i"),put(":i",":y"),(party_set_slot,":b",":i",":x"),
    (try_end,),
    get(":tag",TAG),(party_get_slot,":other",":b",TAG),put(TAG,":other"),(party_set_slot,":b",TAG,":tag"),
    # New holdings always start with recruitment disabled.
    put(DUE,0),(party_set_slot,":b",DUE,0),
    (try_for_range,":slot",721,724),put(":slot",0),(party_set_slot,":b",":slot",0),(try_end,),
    (try_begin,),(party_slot_eq,":v",SEEN,1),call("hint",":v"),(try_end,),
    (try_begin,),(party_slot_eq,":b",SEEN,1),call("hint",":b"),(try_end,),
 ]),
 ("cc_guard_row",v+[arg(":out",2),arg(":i",3),(assign,reg0,-1),(assign,reg1,0),
    (try_begin,),(eq,":out",1),get(":n",STACKS),(is_between,":i",0,":n"),
      (val_add,":i",BASE),get(":row",":i"),(store_div,reg0,":row",128),(store_mod,reg1,":row",128),
    (else_try,),(eq,":out",0),(party_get_num_companion_stacks,":n",M),(is_between,":i",0,":n"),
      (party_stack_get_troop_id,":t",M,":i"),(neg|troop_is_hero,":t"),
      (party_stack_get_size,":n",M,":i"),(party_stack_get_num_wounded,":w",M,":i"),
      (assign,reg0,":t"),(store_sub,reg1,":n",":w"),
    (try_end,),
 ]),
 ("cc_guard_move",v+[arg(":out",2),arg(":i",3),arg(":want",4),(assign,":moved",0),
    (try_begin,)]+safe+[
      (eq,":v",V),(eq,":v","$g_encountered_party"),call("row",":v",":out",":i"),
      (gt,reg0,0),(assign,":t",reg0),(val_min,":want",reg1),
      (try_begin,),(eq,":out",1),
        (party_get_free_companions_capacity,":room",M),(val_min,":want",":room"),(gt,":want",0),
        (party_add_members,M,":t",":want"),(assign,":moved",reg0),(gt,":moved",0),
        (store_sub,":delta",0,":moved"),call("change",":v",":t",":delta"),
      (else_try,),(eq,":out",0),
        call("cap",":v"),get(":n",TOTAL),(val_sub,reg0,":n"),(val_min,":want",reg0),(gt,":want",0),
        (party_remove_members,M,":t",":want"),(assign,":moved",reg0),(gt,":moved",0),
        call("change",":v",":t",":moved"),
      (try_end,),
    (try_end,),(assign,reg0,":moved"),
 ]),
]

# The third slot is the local cavalry option, including novice horsemen.
branches = [
 ("swadian_footman","swadian_skirmisher","swadian_novice_horseman"),
 ("vaegir_veteran","vaegir_skirmisher","vaegir_novice_horseman"),
 ("khergit_horseman","khergit_horse_archer","khergit_horseman"),
 ("nord_trained_footman","nord_archer","nord_novice_horseman"),
 ("rhodok_trained_spearman","rhodok_trained_crossbowman","rhodok_novice_horseman"),
 ("sarranid_veteran_footman","sarranid_skirmisher","sarranid_novice_horseman"),
]
pick=[arg(":culture",1),arg(":mode",2),(assign,reg0,-1),(try_begin,),(eq,":mode",0),
      (call_script,"script_get_random_tier_3_troop_of_culture",":culture")]
for i,row in enumerate(branches,1):
    pick += [(else_try,),(eq,":culture","fac_culture_%d"%i),(try_begin,)]
    for j,t in enumerate(row,1):
        if j>1: pick.append((else_try,))
        pick += [(eq,":mode",j),(assign,reg0,"trp_"+t)]
    pick.append((try_end,))
scripts_guard += [
 ("cc_guard_pick",pick+[(try_end,)]),
 ("cc_guard_hire",v+[
    (store_current_hours,":now"),(assign,":added",0),(assign,":cost",0),
    (try_begin,),get(":due",DUE),(gt,":due",0),(ge,":now",":due"),
      (store_add,":due",":now",168),put(DUE,":due"),put(LAST_N,0),put(LAST_COST,0),
      (try_begin,)]+safe+[
        get(":mode",MODE),get(":limit",LIMIT),get(":target",TARGET),(store_troop_gold,":cash",P),
        (val_min,":limit",":cash"),call("batch",":v",":target",":limit",":mode"),
        (assign,":added",reg0),(assign,":cost",reg1),
        (gt,":added",0),(troop_remove_gold,P,":cost"),put(LAST_N,":added"),put(LAST_COST,":cost"),
      (try_end,),
    (try_end,),(assign,reg0,":added"),(assign,reg1,":cost"),
 ]),
 ("cc_guard_tick",[
    (try_for_range,":v",villages_begin,villages_end),
      (party_slot_ge,":v",TAG,1),(party_slot_eq,":v",AWAY,0),
      get(":old",TAG),(val_sub,":old",1),(neg|party_slot_eq,":v",slot_town_lord,":old"),
      (call_script,"script_cc_def_merge",":v",":old"),
    (try_end,),
    (try_for_range,":v",villages_begin,villages_end),
      (this_or_next|party_slot_ge,":v",TOTAL,1),(party_slot_ge,":v",DUE,1),
      (try_begin,),(party_slot_eq,":v",TAG,0),(party_slot_eq,":v",AWAY,0),
        get(":owner",slot_town_lord),(val_add,":owner",1),put(TAG,":owner"),(try_end,),
      get(":away",AWAY),(try_begin,),(gt,":away",0),(call_script,"script_cc_def_tick",":v"),(try_end,),
      get(":owner",slot_town_lord),
      (try_begin,),(party_slot_ge,":v",AWAY,1),get(":owner",712),(try_end,),
      (try_begin,),(eq,":away",0),(eq,":owner",P),(party_slot_ge,":v",DUE,1),call("hire",":v"),
      (else_try,),(neq,":owner",P),put(DUE,0),(try_end,),
      (party_slot_ge,":v",TOTAL,1),(this_or_next|eq,":owner",P),(is_between,":owner",active_npcs_begin,active_npcs_end),
      call("wage",":v"),(troop_get_slot,":w",":owner",slot_troop_accumulated_weekly_wage),
      (val_add,":w",reg0),(troop_set_slot,":owner",slot_troop_accumulated_weekly_wage,":w"),
    (try_end,),
    (try_begin,),(troop_slot_ge,P,1750,1),(call_script,"script_cc_def_release",P),(try_end,),
    (try_for_range,":lord",active_npcs_begin,active_npcs_end),(troop_slot_ge,":lord",1750,1),
      (call_script,"script_cc_def_release",":lord"),(try_end,),
 ]),
]

guard_strings = [
 ("cc_guard_here","^Village guard   {reg59}"),
 ("cc_guard_away","^Village guard away   {reg59}"),
 ("cc_guard_off","Off"),("cc_guard_on","On"),
 ("cc_guard_mix","Balanced"),("cc_guard_foot","Infantry"),
 ("cc_guard_shot","Ranged"),("cc_guard_horse","Cavalry"),
 ("cc_guard_in","Field party   /   Space {reg56}"),
 ("cc_guard_out","{s10}   /   Regulars {reg40} of {reg41}"),
 ("cc_guard_title","Transfer regulars    /    Weekly pay {reg42}"),
 ("cc_guard_amount","Maximum per click"),
 ("cc_guard_number","{reg52}"),
 ("cc_guard_send","< Station   {s8}   x {reg55}"),
 ("cc_guard_pull","{s8}   x {reg55}   Withdraw >"),
 ("cc_guard_empty","No eligible soldiers"),
 ("cc_guard_page","{reg53} / {reg54}"),
 ("cc_guard_prev","Previous"),("cc_guard_next","Next"),
 ("cc_guard_exit","Back"),
 ("cc_guard_tip","Click a blue or green row to transfer healthy regulars. Gold selects the batch size."),
 ("cc_guard_result","Transferred {reg0} troops."),
 ("cc_guard_failed","No transfer. Check capacity and available troops."),
 ("cc_guard_manor","Manor Lv.2"),
 ("cc_guard_manor_info","Rest here at half pay. House 100 regulars at 70% of castle wages."),
]
def go(n): return (jump_to_menu,"mnu_cc_guard_"+n)
def button(k,cond,title,ops): return ("cc_guard_"+k,cond,title,ops)
def read(r,i): return (party_get_slot,r,V,i)
def save(i,r): return (party_set_slot,V,i,r)
def install_guard(menus):
    menu = next(m for m in menus if m[0]=="village")
    village = menu[5]
    menu[4].extend([
        (str_clear,s57),(try_begin,),(party_slot_ge,V,TOTAL,1),read(reg(59),TOTAL),
          (try_begin,),(party_slot_ge,V,AWAY,1),(str_store_string,s57,"str_cc_guard_away"),
          (else_try,),(str_store_string,s57,"str_cc_guard_here"),(try_end,),
        (try_end,),
    ])
    pos = next(i for i,o in enumerate(village) if o[0]=="village_manage")
    village.insert(pos+1,button("open",[(assign,":v",V),(eq,V,"$g_encountered_party")]+safe,
        "Manage regulars", [go("home")]))
    status = [
        (str_store_party_name,s10,V),call("wage",V),(assign,reg(42),reg0),
        (assign,reg(43),reg1),call("cap",V),(assign,reg(41),reg0),read(reg(40),TOTAL),
        read(reg(44),TARGET),read(reg(45),LIMIT),read(reg(46),MODE),read(reg(47),DUE),
        read(reg(48),slot_center_has_school),(val_mod,reg(48),10),
        read(reg(49),LAST_N),read(reg(50),LAST_COST),(store_troop_gold,reg(51),P),
        (try_begin,),(eq,reg(44),0),(assign,reg(44),reg(41)),(try_end,),
        (val_min,reg(44),reg(41)),
        (try_begin,),(eq,reg(45),0),(assign,reg(45),1000),(try_end,),
        (store_add,":label","str_cc_guard_mix",reg(46)),(str_store_string,s11,":label"),
        read(reg(55),722),read(reg(56),723),(str_store_string,s13,"str_cc_guard_off"),
        (try_begin,),(party_slot_eq,V,721,1),(str_store_string,s13,"str_cc_guard_on"),(try_end,),
        (str_store_string,s12,"str_cc_guard_off"),
        (try_begin,),(gt,reg(47),0),(str_store_string,s12,"str_cc_guard_on"),
          (store_current_hours,":now"),(val_sub,reg(47),":now"),(val_max,reg(47),0),(try_end,),
    ]
    home=[
        button("transfer",[],"Move regulars",[
          (troop_set_slot,P,1720,0),(troop_set_slot,P,1721,0),(troop_set_slot,P,1722,5),
          (start_presentation,"prsnt_cc_guard_view")]),
        button("settings",[],"Recruitment settings   {s12}",[go("settings")]),
        button("school",[(ge,reg(48),1)],"Weekly paid training   {s13}",[
          (assign,":v",V)]+safe+[
          (try_begin,),(party_slot_eq,V,721,1),save(721,0),(else_try,),save(TAG,1),save(721,1),(try_end,),go("home")]),
        button("leave",[],"Back to village",[(jump_to_menu,"mnu_village")])]
    menus.append(("cc_guard_home",0,
        "{s10}   Regulars {reg40}/{reg41}   Weekly pay {reg42} ({reg43}% of castle)^Last check hired {reg49} for {reg50}. Wages are separate.^School {reg48}   Last week trained {reg55} for {reg56}.^Weekly upgrade limits I to II / II to III   Lv.1  2/0   Lv.2  3/1",
        "none",status,home))
    settings=[
        button("toggle",[],"Automatic recruitment   {s12}",[
          (try_begin,),(party_slot_ge,V,DUE,1),save(DUE,0),
          (else_try,),(store_current_hours,":now"),(val_add,":now",168),
            save(TARGET,reg(44)),save(LIMIT,reg(45)),save(TAG,1),save(DUE,":now"),(try_end,),go("settings")]),
        button("target",[],"Target   {reg44}   (+10, wraps)",[
          (val_add,reg(44),10),(try_begin,),(gt,reg(44),reg(41)),(assign,reg(44),10),(try_end,),
          save(TARGET,reg(44)),go("settings")]),
        button("limit",[],"Weekly hiring limit   {reg45}   (+500, wraps)",[
          (val_add,reg(45),500),(try_begin,),(gt,reg(45),3000),(assign,reg(45),500),(try_end,),
          save(LIMIT,reg(45)),go("settings")]),
        button("mode",[],"Tier III preference   {s11}",[
          (val_add,reg(46),1),(val_mod,reg(46),4),save(MODE,reg(46)),go("settings")]),
        button("back",[],"Back to regulars",[go("home")])]
    menus.append(("cc_guard_settings",0,
        "{s10}   Recruitment   {s12}^School {reg48}   Funds {reg51}   Hours to check (0 if off)   {reg47}^Weekly tiers I/II/III by school   5/0/0   4/3/0   4/4/2",
        "none",status,settings))

# Keep native farmers hidden. Only the popup is changed, never the village party.
hint_strings = [
 ("cc_guard_summary","Village guard   {reg60}"),
 ("cc_guard_absent","Village guard   0   (deployed)"),
 ("cc_guard_line","{s58}^  {s59}   {reg60}"),
 ("cc_guard_text","{s58}"),
 ("cc_guard_status","{s59}^{s58}"),
]
hint_scripts = [
 ("cc_guard_hint",v+[
    get(":state",slot_village_state),(str_clear,s59),
    (try_begin,),(eq,":state",svs_being_raided),(str_store_string,s59,"@(Being Raided)"),
    (else_try,),(eq,":state",svs_looted),(str_store_string,s59,"@(Looted)"),
    (else_try,),(eq,":state",svs_under_siege),(str_store_string,s59,"@(Under Siege)"),
    (try_end,),
    (try_begin,),(party_slot_eq,":v",SEEN,1),
      (assign,":saved",reg60),
      (try_begin,),(party_slot_ge,":v",AWAY,1),
        (str_store_string,s58,"str_cc_guard_absent"),
      (else_try,),get(reg60,TOTAL),(str_store_string,s58,"str_cc_guard_summary"),
      (try_end,),
      (try_begin,),(this_or_next|eq,":state",svs_being_raided),(this_or_next|eq,":state",svs_looted),
        (eq,":state",svs_under_siege),(str_store_string,s58,"str_cc_guard_status"),
      (try_end,),
      (try_begin,),(party_slot_eq,":v",AWAY,0),
        get(":end",STACKS),(val_add,":end",BASE),
        (try_for_range,":i",BASE,":end"),get(":row",":i"),
          (store_div,":t",":row",128),(store_mod,reg60,":row",128),
          (str_store_troop_name,s59,":t"),(str_store_string,s58,"str_cc_guard_line"),
        (try_end,),
      (try_end,),
      (party_set_extra_text,":v","str_cc_guard_text"),(assign,reg60,":saved"),
    (else_try,),
      (str_store_string_reg,s58,s59),(party_set_extra_text,":v","str_cc_guard_text"),
    (try_end,),
 ]),
]
