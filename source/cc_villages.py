"""Read village ledgers on demand. All rows follow present ownership."""
from header_common import *
from header_operations import *
from header_triggers import *
from module_constants import *
from cc_guard import arg,get,v,call,BASE,STACKS,TOTAL,P,TARGET,branches

summary=[arg(":realm",1)]+[(assign,reg(i),0) for i in range(41,55)]+[
    (try_for_range,":v",villages_begin,villages_end),(store_faction_of_party,":side",":v"),(eq,":side",":realm"),
    (val_add,reg(41),1),get(":n",TOTAL),(val_add,reg(43),":n"),
    (try_begin,),(gt,":n",0),(val_add,reg(42),1),(try_end,)]
for i,k in enumerate([132,129,131],45):
    summary += [get(":lv",k),(val_mod,":lv",10),(try_begin,),(gt,":lv",0),(val_add,reg(i),1),(try_end,)]
for i in range(7):
    summary += [get(":n",730+i),(val_add,reg(48+i),":n")]
summary += [(try_end,),(try_begin,),(gt,reg(42),0),(store_div,reg(44),reg(43),reg(42)),(try_end,)]

tiers=["swadian_recruit vaegir_recruit khergit_tribesman nord_recruit rhodok_tribesman sarranid_recruit".split(),
       "swadian_militia vaegir_footman khergit_skirmisher nord_footman nord_huntsman rhodok_spearman rhodok_crossbowman sarranid_footman".split(),
       sorted(set(t for row in branches for t in row))]
detail=v+[get(":owner",slot_town_lord),get(":risk",719),(assign,":goal",0),
    (try_begin,),(eq,":owner",P),(party_slot_ge,":v",602,1),get(":goal",TARGET),
    (else_try,),(neq,":owner",P),(is_between,":owner",active_npcs_begin,active_npcs_end),
      (call_script,"script_cc_patrol_funds",":owner"),(call_script,"script_cc_patrol_target",":risk",reg0),
      (assign,":goal",reg0),(try_end,),
    call("wage",":v"),(assign,":wage",reg0),call("cap",":v"),(val_min,":goal",reg0),
    get(reg(41),TOTAL),(assign,reg(42),reg0),(assign,reg(47),":risk"),(assign,reg(48),":goal"),(assign,reg(49),":wage"),
    get(reg(50),722)]+[(assign,reg(i),0) for i in range(43,47)]+[
    get(":end",STACKS),(val_add,":end",BASE),(try_for_range,":i",BASE,":end"),
      get(":n",":i"),(store_div,":t",":n",128),(val_mod,":n",128),(try_begin,)]
for i,group in enumerate(tiers,43):
    detail += [(this_or_next|eq,":t","trp_"+t) for t in group[:-1]]+[(eq,":t","trp_"+group[-1]),(val_add,reg(i),":n"),(else_try,)]
detail += [(val_add,reg(46),":n"),(try_end,),(try_end,)]
works=v+[get(reg(46),499),(val_sub,reg(46),60),(val_max,reg(46),-1),(str_store_string,s2,"str_cc_vg_none")]
for i,k in enumerate(["manor","mill","tower","school","post"],41):
    works += [get(reg(i),129+i-41),(try_begin,),(gt,reg(i),10),(str_store_string,s2,"str_cc_vg_"+k),(try_end,),(val_mod,reg(i),10)]
village_scripts=[("cc_vg_summary",summary),("cc_vg_units",detail),("cc_vg_works",works)]

tab,off,debug="$cc_tab","$cc_offset","$cc_vg_debug"
ROW=1199 # transient faction button, beyond political history
def report_load(cell):
    out=[(overlay_set_color,"$cc_vg_open",0x882710),(assign,":y",489),(assign,":matches",0),
         (store_add,":stop",off,8),(try_begin,),(is_between,tab,12,14),(lt,"$cheat_mode",1),(assign,tab,10),(assign,debug,0),(assign,off,0),(assign,":stop",8),(try_end,)]
    for page,labels,xs,numbers,tip,switch in [
      (10,"realm villages staffed men avg school manor tower",[140,298,389,478,573,670,767,861],41,"basis","battles"),
      (11,"realm fight win loss flee cover wiped bandit",[140,298,389,478,573,670,767,861],48,"result","open"),
      (14,"realm deter starts armed won stopped live armed_rate bare_rate",[133,255,327,399,471,543,622,739,884],42,"raidnote","open"),
      (12,"place men cap one two three other risk goal wage trained",[139,272,339,406,473,540,607,674,741,816,906],41,"unitnote","build"),
      (13,"place manor mill tower school post raid job",[139,285,366,447,528,609,711,855],41,"worknote","units")]:
        out += [(try_begin,),(eq,tab,page)]
        for key,x in zip(labels.split(),xs):
            out += cell("vg_"+key,x,535,675 if page==14 else 740)
        if page in (10,11,14):
            out += [(try_for_range,":realm",kingdoms_begin,kingdoms_end),(faction_set_slot,":realm",ROW,-1),
                    (call_script,"script_cc_raid_ledger" if page==14 else "script_cc_vg_summary",":realm"),(gt,reg(41),0)]
        else:
            out += [(str_store_faction_name,s1,"$cc_country")]+cell("text",148,152,715)+[
                    (try_for_range,":v",villages_begin,villages_end),(store_faction_of_party,":realm",":v"),(eq,":realm","$cc_country")]
        out += [(val_add,":matches",1),(gt,":matches",off),(le,":matches",":stop")]
        if page in (10,11,14):
            out += [(str_store_faction_name,s1,":realm"),(try_begin,),(eq,debug,1),(ge,"$cheat_mode",1)]+cell("text",140,":y",670,":link")+[
                    (faction_set_slot,":realm",ROW,":link"),(else_try,)]+cell("text",140,size=670)+[(try_end,)]
        else:
            out += [(call_script,"script_cc_vg_units" if page==12 else "script_cc_vg_works",":v"),(str_store_party_name,s1,":v")]+cell("text",139,size=680)
        for i,x in enumerate(xs[1:],numbers):
            if page==14 and i>=48:
                out += [(try_begin,),(lt,reg(i),0)]+cell("vg_dash",x)+[(else_try,),(assign,reg(40),reg(i))]+cell("vg_percent",x,size=715)+[(try_end,)]
            elif page==13 and i==47:
                out += cell("vg_work",x,size=700)
            else:
                out += [(assign,reg(40),reg(i))]+cell("num",x,size=730)
        out += [(val_sub,":y",36),(try_end,)]+cell("vg_"+tip,500,192,660 if page==14 else 685)
        if page==14:
            out += cell("vg_raidhelp",500,165,640)
        if page in (10,11,14):
            out += cell("vg_"+switch,352,127,790,"$cc_vg_flip")
            out += cell("vg_battles" if page==14 else "vg_raids",618,127,790,"$cc_choose")
        else:
            out += cell("vg_"+switch,476,145,800,"$cc_vg_flip")
        out += [(try_end,)]
    return out+[(assign,"$cc_vg_total",":matches"),(try_begin,),(gt,":matches",8)]+cell("next",835,127,800,"$cc_next")+[
        (try_end,),(try_begin,),(is_between,tab,12,14)]+cell("back",300,145,800,"$cc_prev")+[(try_end,)]

report_click=[(try_begin,),(eq,tab,14),(eq,":obj","$cc_vg_flip"),(assign,tab,10),
    (else_try,),(eq,tab,14),(eq,":obj","$cc_choose"),(assign,tab,11),
    (else_try,),(lt,tab,12),(eq,":obj","$cc_choose"),(assign,tab,14),
    (else_try,),(eq,":obj","$cc_vg_flip"),(store_mod,":odd",tab,2),
    (try_begin,),(eq,":odd",1),(val_sub,tab,1),(else_try,),(val_add,tab,1),(try_end,),
    (else_try,),(eq,":obj","$cc_next"),(val_add,off,8),(try_begin,),(ge,off,"$cc_vg_total"),(assign,off,0),(try_end,),
    (else_try,),(eq,":obj","$cc_prev"),(assign,tab,"$cc_vg_parent"),(assign,off,"$cc_vg_first"),
    (else_try,),(neg|is_between,tab,12,14),(eq,debug,1),(ge,"$cheat_mode",1),
      (try_for_range,":realm",kingdoms_begin,kingdoms_end),(faction_slot_eq,":realm",ROW,":obj"),
        (assign,"$cc_country",":realm"),(assign,"$cc_vg_parent",tab),(assign,"$cc_vg_first",off),(assign,tab,12),(assign,off,0),
      (try_end,),(try_end,)]

village_strings=[
    ("cc_vg_open","Village development"),
    ("cc_vg_realm","Realm"),
    ("cc_vg_villages","Villages"),
    ("cc_vg_staffed","Guarded"),
    ("cc_vg_men","Guards"),
    ("cc_vg_avg","Average"),
    ("cc_vg_school","School"),
    ("cc_vg_manor","Manor"),
    ("cc_vg_tower","Tower"),
    ("cc_vg_fight","Sorties"),
    ("cc_vg_win","Held"),
    ("cc_vg_loss","Lost"),
    ("cc_vg_flee","Evacuated"),
    ("cc_vg_cover","Covered"),
    ("cc_vg_wiped","Overrun"),
    ("cc_vg_bandit","Repelled"),
    ("cc_vg_place","Village"),
    ("cc_vg_cap","Cap"),
    ("cc_vg_one","I"),
    ("cc_vg_two","II"),
    ("cc_vg_three","III"),
    ("cc_vg_other","Other"),
    ("cc_vg_risk","Risk"),
    ("cc_vg_goal","Goal"),
    ("cc_vg_wage","Pay"),
    ("cc_vg_trained","Trained"),
    ("cc_vg_mill","Mill"),
    ("cc_vg_post","Post"),
    ("cc_vg_raid","Raid day"),
    ("cc_vg_job","Building"),
    ("cc_vg_none","-"),
    ("cc_vg_work","{s2}"),
    ("cc_vg_basis","Mean per guarded village. Buildings count villages with completed facilities."),
    ("cc_vg_result","Village totals by current realm. Pending sorties have no result yet."),
    ("cc_vg_unitnote","Risk 0 to 2. Current recruitment goal. Promotions last week."),
    ("cc_vg_worknote","Completed levels. Raid day -1 means no record."),
    ("cc_vg_battles","Guard history"),
    ("cc_vg_units","Guard details"),
    ("cc_vg_build","Village works"),
]

village_strings += [
    ("cc_vg_raids","Raid statistics"),
    ("cc_vg_deter","Deterred"),
    ("cc_vg_starts","Started"),
    ("cc_vg_armed","Guarded"),
    ("cc_vg_won","Looted"),
    ("cc_vg_stopped","Stopped"),
    ("cc_vg_live","Active"),
    ("cc_vg_armed_rate","Guarded %"),
    ("cc_vg_bare_rate","Unguarded %"),
    ("cc_vg_percent","{reg40}%"),
    ("cc_vg_dash","-"),
    ("cc_vg_raidnote","NPC raids by current village realm. Guarded at start. Rates exclude active raids."),
    ("cc_vg_raidhelp","Deterred counts abandoned orders due to guards. A dash means no resolved raids."),
]
