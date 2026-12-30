"""Village regulars. The native village party remains exclusively for villagers."""
from header_common import *
from header_operations import *
from module_constants import *

P,M,V = "trp_player","p_main_party","$current_town"
TOTAL,STACKS,DUE,TARGET,LIMIT,MODE,STEP,LAST_N,LAST_COST,AWAY = range(600,610)
BASE = 610  # dense stacks, troop * 128 + count
def call(n,*a): return (call_script,"script_cc_guard_"+n)+a
def arg(k,i): return (store_script_param,k,i)
def get(k,i): return (party_get_slot,k,":v",i)
def put(i,k): return (party_set_slot,":v",i,k)
v = [arg(":v",1)]
safe = [(is_between,":v",villages_begin,villages_end),(party_slot_eq,":v",slot_town_lord,P),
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
    arg(":t",2),arg(":delta",3),get(":count",STACKS),(store_add,":end",BASE,":count"),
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
 ]),
 ("cc_guard_swap",v+[arg(":b",2),
    get(":n",STACKS),(party_get_slot,":m",":b",STACKS),(val_max,":n",":m"),(val_add,":n",BASE),
    (try_for_range,":i",TOTAL,":n"),
      get(":x",":i"),(party_get_slot,":y",":b",":i"),put(":i",":y"),(party_set_slot,":b",":i",":x"),
    (try_end,),
    # New holdings always start with recruitment disabled.
    put(DUE,0),(party_set_slot,":b",DUE,0),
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
        get(":culture",slot_center_culture),(ge,":culture","fac_culture_1"),(le,":culture","fac_culture_6"),
        get(":school",slot_center_has_school),(val_mod,":school",10),
        get(":step",STEP),get(":mode",MODE),get(":limit",LIMIT),(store_troop_gold,":cash",P),
        (val_min,":limit",":cash"),call("cap",":v"),get(":target",TARGET),(val_min,":target",reg0),
        get(":n",TOTAL),(val_sub,":target",":n"),
        (assign,":period",5),(try_begin,),(eq,":school",1),(assign,":period",7),
        (else_try,),(eq,":school",2),(assign,":period",10),(try_end,),
        (val_min,":target",":period"),(val_mod,":step",":period"),(assign,":stop",0),
        (try_for_range,":unused",0,":target"),(eq,":stop",0),
          (store_mod,":pos",":step",5),(store_mod,":odd",":step",2),
          (try_begin,),(eq,":school",2),(eq,":pos",4),call("pick",":culture",":mode"),(assign,":t",reg0),
          (else_try,),(this_or_next|eq,":school",0),
            (eq,":odd",0),
            (faction_get_slot,":t",":culture",slot_faction_tier_1_troop),
          (else_try,),(faction_get_slot,":t",":culture",slot_faction_tier_2_troop),(try_end,),
          (assign,":stop",1),(gt,":t",0),(neg|troop_is_hero,":t"),
          (call_script,"script_game_get_join_cost",":t"),(gt,reg0,0),(le,reg0,":limit"),
          (val_sub,":limit",reg0),(val_add,":cost",reg0),call("change",":v",":t",1),
          (val_add,":added",1),(val_add,":step",1),(val_mod,":step",":period"),(assign,":stop",0),
        (try_end,),
        (gt,":added",0),(troop_remove_gold,P,":cost"),put(STEP,":step"),put(LAST_N,":added"),put(LAST_COST,":cost"),
      (try_end,),
    (try_end,),(assign,reg0,":added"),(assign,reg1,":cost"),
 ]),
 ("cc_guard_tick",[
    (try_for_range,":v",villages_begin,villages_end),
      (this_or_next|party_slot_ge,":v",TOTAL,1),(party_slot_ge,":v",DUE,1),
      get(":owner",slot_town_lord),
      (try_begin,),(eq,":owner",P),(party_slot_ge,":v",DUE,1),call("hire",":v"),
      (else_try,),(neq,":owner",P),put(DUE,0),(try_end,),
      (party_slot_ge,":v",TOTAL,1),(this_or_next|eq,":owner",P),(is_between,":owner",active_npcs_begin,active_npcs_end),
      call("wage",":v"),(troop_get_slot,":w",":owner",slot_troop_accumulated_weekly_wage),
      (val_add,":w",reg0),(troop_set_slot,":owner",slot_troop_accumulated_weekly_wage,":w"),
    (try_end,),
 ]),
]

guard_strings = [
 ("cc_guard_off","Off"),("cc_guard_on","On"),
 ("cc_guard_mix","Balanced"),("cc_guard_foot","Infantry"),
 ("cc_guard_shot","Ranged"),("cc_guard_horse","Cavalry"),
 ("cc_guard_in","Station troops"),("cc_guard_out","Withdraw troops"),
 ("cc_guard_result","Transferred {reg0} troops."),
 ("cc_guard_failed","No transfer. Check capacity and available troops."),
 ("cc_guard_manor","Manor Lv.2"),
 ("cc_guard_manor_info","Rest here at half pay. House 100 regulars at 70% of castle wages."),
]
OUT,PAGE,AMOUNT = reg(57),reg(58),reg(59)
def keep():
    return [(troop_set_slot,P,1720+i,r) for i,r in enumerate((OUT,PAGE,AMOUNT))]
restore = [(troop_get_slot,r,P,1720+i) for i,r in enumerate((OUT,PAGE,AMOUNT))]
def go(n): return (jump_to_menu,"mnu_cc_guard_"+n)
def button(k,cond,title,ops): return ("cc_guard_"+k,cond,title,ops)
def read(r,i): return (party_get_slot,r,V,i)
def save(i,r): return (party_set_slot,V,i,r)
def install_guard(menus):
    village = next(m[5] for m in menus if m[0]=="village")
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
        (str_store_string,s12,"str_cc_guard_off"),
        (try_begin,),(gt,reg(47),0),(str_store_string,s12,"str_cc_guard_on"),
          (store_current_hours,":now"),(val_sub,reg(47),":now"),(val_max,reg(47),0),(try_end,),
    ]
    home=[]
    for n,key in enumerate(["deposit","take"]):
        home.append(button(key,[],["Station troops","Inspect or withdraw troops"][n],
            [(assign,OUT,n),(assign,PAGE,0),(assign,AMOUNT,5)]+keep()+[go("list")]))
    home += [
        button("toggle",[],"Automatic recruitment   {s12}",[
          (try_begin,),(party_slot_ge,V,DUE,1),save(DUE,0),
          (else_try,),(store_current_hours,":now"),(val_add,":now",168),
            save(TARGET,reg(44)),save(LIMIT,reg(45)),save(DUE,":now"),(try_end,),go("home")]),
        button("target",[],"Target   {reg44}   (+10, wraps)",[
          (val_add,reg(44),10),(try_begin,),(gt,reg(44),reg(41)),(assign,reg(44),10),(try_end,),
          save(TARGET,reg(44)),go("home")]),
        button("limit",[],"Weekly hiring limit   {reg45}   (+500, wraps)",[
          (val_add,reg(45),500),(try_begin,),(gt,reg(45),3000),(assign,reg(45),500),(try_end,),
          save(LIMIT,reg(45)),go("home")]),
        button("mode",[],"Tier III preference   {s11}",[
          (val_add,reg(46),1),(val_mod,reg(46),4),save(MODE,reg(46)),go("home")]),
        button("leave",[],"Back to village",[(jump_to_menu,"mnu_village")])]
    menus.append(("cc_guard_home",0,
        "{s10}   Regulars {reg40}/{reg41}   Weekly pay {reg42} ({reg43}% of castle)^School {reg48}   Funds {reg51}   Next check in {reg47} h^Last check hired {reg49} for {reg50}. Wages are separate.^Weekly tiers I/II/III by school   5/0/0   4/3/0   4/4/2",
        "none",status,home))
    rows=[]
    for i in range(5):
        select=[(store_add,":i",PAGE,i),(lt,":i",reg(53)),
                (try_begin,),(eq,OUT,0),(val_add,":i",1730),(troop_get_slot,":i",P,":i"),(try_end,)]
        rows.append(button("row%d"%i,select+[call("row",V,OUT,":i"),
            (gt,reg0,0),(gt,reg1,0),(str_store_troop_name,s8,reg0),(assign,reg(55),reg1)],
            "{s8}   {reg55}",select+[call("move",V,OUT,":i",AMOUNT),
            (try_begin,),(gt,reg0,0),(display_message,"str_cc_guard_result"),
            (else_try,),(display_message,"str_cc_guard_failed"),(try_end,)]+keep()+[go("list")]))
    rows += [
        button("batch",[],"Transfer up to {reg52}   (1 / 5 / 10 / 100)",[
          (try_begin,),(eq,AMOUNT,1),(assign,AMOUNT,5),
          (else_try,),(eq,AMOUNT,5),(assign,AMOUNT,10),
          (else_try,),(eq,AMOUNT,10),(assign,AMOUNT,100),
          (else_try,),(assign,AMOUNT,1),(try_end,)]+keep()+[go("list")]),
        button("prev",[(gt,PAGE,0)],"Previous",[(val_sub,PAGE,5)]+keep()+[go("list")]),
        button("next",[(store_add,":next",PAGE,5),(lt,":next",reg(53))],"Next",[(val_add,PAGE,5)]+keep()+[go("list")]),
        button("back",[],"Back to regulars",[go("home")])]
    menus.append(("cc_guard_list",0,
        "{s10}   {s13}   Page {reg54}^Regulars {reg40}/{reg41}   Weekly pay {reg42}   Party space {reg56}^Select a stack to transfer immediately. Only healthy regulars are listed.",
        "none",status+restore+[
          (party_get_free_companions_capacity,reg(56),M),(assign,reg(52),AMOUNT),
          (try_begin,),(eq,OUT,1),read(reg(53),STACKS),(str_store_string,s13,"str_cc_guard_out"),
          (else_try,),(assign,reg(53),0),(party_get_num_companion_stacks,":end",M),
            (try_for_range,":i",0,":end"),call("row",V,0,":i"),(gt,reg1,0),
              (store_add,":slot",1730,reg(53)),(troop_set_slot,P,":slot",":i"),(val_add,reg(53),1),
            (try_end,),(str_store_string,s13,"str_cc_guard_in"),(try_end,),
          (try_begin,),(ge,PAGE,reg(53)),(val_sub,PAGE,5),(val_max,PAGE,0),(try_end,),
          (store_div,reg(54),PAGE,5),(val_add,reg(54),1)]+keep(),rows))
