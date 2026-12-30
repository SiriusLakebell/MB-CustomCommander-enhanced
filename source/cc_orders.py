"""Royal building orders and a read-only realm works directory."""
from cc_works import *

REALM,OFFSET,SITE,LORD,ITEM,QUOTE,LEVEL,FILTER,ROW=1700,1701,1702,1703,1704,1705,1706,1707,1708
def put(slot,v): return (troop_set_slot,P,slot,v)
def get(var,slot): return (troop_get_slot,var,P,slot)
def go(k): return (jump_to_menu,"mnu_cc_order_"+k)
def button(k,cond,title,ops): return ("cc_order_"+k,cond,title,ops)
def menu(k,title,init,options): return ("cc_order_"+k,0,title,"none",init,options)

order_scripts=[
 ("cc_order_check",[
    arg(":t",1),arg(":c",2),arg(":i",3),
    (assign,":reason",4),(assign,":cost",0),(assign,":budget",0),
    (try_begin,),
      (is_between,":t",active_npcs_begin,active_npcs_end),
      (is_between,":c",centers_begin,centers_end),
      work("price",":t",":c",":i"),(assign,":cost",reg0),
      work("budget",":t"),(assign,":budget",reg0),(assign,":status",reg1),
      (is_between,K,kingdoms_begin,kingdoms_end),(faction_slot_eq,K,slot_faction_leader,P),
      (store_faction_of_troop,":side",":t"),(eq,":side",K),
      (assign,":reason",":status"),(eq,":reason",0),
      (assign,":reason",5),work("site",":t",":c"),(eq,reg0,1),(gt,":cost",0),
      (assign,":reason",6),(ge,":budget",":cost"),(assign,":reason",0),
    (try_end,),
    (assign,reg0,":reason"),(assign,reg1,":cost"),(assign,reg2,":budget"),
 ]),
 ("cc_order_sign",[
    get(":t",LORD),get(":c",SITE),get(":i",ITEM),get(":price",QUOTE),get(":lv",LEVEL),
    (assign,":ok",0),
    (try_begin,),
      (call_script,"script_cc_order_check",":t",":c",":i"),(eq,reg0,0),(eq,reg1,":price"),
      (party_slot_eq,":c",":i",":lv"),work("start",":t",":c",":i",":price"),(assign,":ok",reg0),
    (try_end,),put(QUOTE,0),(assign,reg0,":ok"),
 ]),
 ("cc_order_list",[
    get(":f",REALM),get(":offset",OFFSET),get(":only",FILTER),(assign,":n",0),
    (try_for_range,":j",ROW,ROW+5),put(":j",0),(try_end,),
    (try_for_range,":c",centers_begin,centers_end),
      (store_faction_of_party,":side",":c"),(eq,":side",":f"),
      (party_get_slot,":t",":c",slot_town_lord),(is_between,":t",active_npcs_begin,active_npcs_end),
      (this_or_next|eq,":only",0),(party_slot_ge,":c",PROJECT,1),
      (store_sub,":j",":n",":offset"),(val_add,":n",1),(is_between,":j",0,5),
      (val_add,":j",ROW),put(":j",":c"),
    (try_end,),
    (assign,reg(50),":n"),(store_div,reg(51),":offset",5),(val_add,reg(51),1),
 ]),
]
order_strings=[
 ("cc_order_reason0","Ready to order. The vassal pays immediately."),
 ("cc_order_reason1","Requires an active lord, day 14 and a settled weekly ledger."),
 ("cc_order_reason2","Captive, no field army or below 70% of ideal strength."),
 ("cc_order_reason3","The lord already funds a project."),
 ("cc_order_reason4","Only the reigning monarch may order their own vassals."),
 ("cc_order_reason5","Site unavailable, project active or fully upgraded."),
 ("cc_order_reason6","Insufficient budget after military reserves."),
 ("cc_order_ok","Order issued. The vassal paid and work has begun."),
 ("cc_order_fail","Order expired. No money taken."),
 ("cc_order_active","Building"),
 ("cc_order_filter0","Lord-funded works only"),
 ("cc_order_filter1","Show all"),
 ("cc_order_idle","No lord-funded project"),
 ("cc_order_running","{s0}   {s5}   {reg48} h left"),
 ("cc_order_building","{s0}   In progress   {reg48} h left"),
 ("cc_order_max","{s0}   Max level"),
 ("cc_order_ready","{s0}   Upgrade to {reg47}   {reg46} denars"),
]
def install_orders(menus):
    reports=next(m[5] for m in menus if m[0]=="reports")
    reports.insert(4,button("open",[],"Fief construction",[go("realm")]))
    realms=[]
    for j,f in enumerate(["fac_player_supporters_faction"]+["fac_kingdom_%d"%i for i in range(1,7)]):
        cond=[(str_store_faction_name,s6,f)]
        if not j: cond.insert(0,(faction_slot_eq,f,slot_faction_state,sfs_active))
        realms.append(button("realm%d"%j,cond,"{s6}",[put(REALM,f),put(OFFSET,0),put(FILTER,0),go("list")]))
    realms.append(button("return",[],"Back to reports",[(jump_to_menu,"mnu_reports")]))
    menus.append(menu("realm","Fief construction^Inspect lords and their holdings. Monarchs may order their vassals to build.^Each lord funds one project at a time. Military reserves are protected.",[],realms))
    rows=[]
    for j in range(5):
        rows.append(button("row%d"%j,[get(":c",ROW+j),(gt,":c",0),
          (party_get_slot,":t",":c",slot_town_lord),(str_store_party_name,s6,":c"),(str_store_troop_name,s7,":t"),
          (str_clear,s11),(try_begin,),(party_slot_ge,":c",PROJECT,1),(str_store_string,s11,"str_cc_order_active"),(try_end,)],
          "{s6}   {s7}   {s11}",[get(":c",ROW+j),put(SITE,":c"),
          (party_get_slot,":t",":c",slot_town_lord),put(LORD,":t"),go("site")]))
    rows += [
      button("prev",[(troop_slot_ge,P,OFFSET,5)],"Previous",[get(":n",OFFSET),(val_sub,":n",5),put(OFFSET,":n"),go("list")]),
      button("next",[get(":n",OFFSET),(val_add,":n",5),(lt,":n",reg(50))],"Next",[get(":n",OFFSET),(val_add,":n",5),put(OFFSET,":n"),go("list")]),
      button("filter",[],"{s12}",[(store_sub,":v",1,reg(52)),put(FILTER,":v"),put(OFFSET,0),go("list")]),
      button("back",[],"Choose realm",[go("realm")])]
    menus.append(menu("list","{s8}   {reg50} holdings   Page {reg51}^Select a holding to inspect its buildings and finances.",
        [(call_script,"script_cc_order_list"),get(":f",REALM),(str_store_faction_name,s8,":f"),get(reg(52),FILTER),(store_add,":label","str_cc_order_filter0",reg(52)),(str_store_string,s12,":label")],rows))
    site=[get(":c",SITE),get(":t",LORD)]
    projects=[]
    for i in range(129,134):
        cond=[get(":c",SITE),get(":t",LORD)]
        if i==129: cond.append((ge,":c",villages_begin))
        cond += [(party_get_slot,":data",":c",i),(store_mod,reg(47),":data",10),(val_add,reg(47),1),
          work("price",":t",":c",i),(assign,reg(46),reg0),
          (try_begin,),(gt,reg(46),0),(str_store_string,s6,"str_cc_order_ready"),
          (else_try,),(gt,":data",10),(call_script,"script_get_improvement_details",i,":c",reg(47)),
            (store_current_hours,":now"),(store_sub,reg(48),":data",":now"),(val_max,reg(48),0),
            (str_store_string,s6,"str_cc_order_building"),
          (else_try,),(call_script,"script_get_improvement_details",i,":c",":data"),(str_store_string,s6,"str_cc_order_max"),
          (try_end,)]
        projects.append(button("job%d"%i,cond,"{s6}",[get(":c",SITE),get(":t",LORD),work("price",":t",":c",i),
          (try_begin,),(gt,reg0,0),put(ITEM,i),go("quote"),(else_try,),go("site"),(try_end,)]))
    projects.append(button("directory",[],"Back to holdings",[go("list")]))
    menus.append(menu("site","{s8}   {s9}^Wealth {reg40}   Budget {reg41}   Last week works/relief {reg42}^ {s10}^Select a project to review costs and authority.",
      site+[work("budget",":t"),(assign,reg(41),reg0),(troop_get_slot,reg(40),":t",slot_troop_wealth),
        (troop_get_slot,reg(42),":t",LAST),(str_store_party_name,s8,":c"),(str_store_troop_name,s9,":t"),
        (str_store_string,s10,"str_cc_order_idle"),(party_get_slot,":ticket",":c",PROJECT),
        (try_begin,),(gt,":ticket",0),(store_div,":payer",":ticket",1000),(str_store_troop_name,s5,":payer"),
          (store_mod,":job",":ticket",1000),(party_get_slot,":due",":c",":job"),
          (store_mod,":lv",":due",10),(val_add,":lv",1),
          (call_script,"script_get_improvement_details",":job",":c",":lv"),
          (store_current_hours,":now"),(store_sub,reg(48),":due",":now"),(val_max,reg(48),0),
          (str_store_string,s10,"str_cc_order_running"),(try_end,)],projects))
    menus.append(menu("quote","{s8}   {s9}   {s0}^Lord pays {reg40}   Budget {reg41}   Duration {reg42} days^ {s1}^ {s10}",
      site+[get(":i",ITEM),(call_script,"script_cc_order_check",":t",":c",":i"),
        (assign,reg(43),reg0),(assign,reg(40),reg1),(assign,reg(41),reg2),put(QUOTE,reg1),
        (party_get_slot,":lv",":c",":i"),put(LEVEL,":lv"),(val_add,":lv",1),
        (call_script,"script_get_improvement_details",":i",":c",":lv"),
        (store_div,reg(42),reg(40),200),(val_add,reg(42),3),
        (str_store_party_name,s8,":c"),(str_store_troop_name,s9,":t"),
        (store_add,":msg","str_cc_order_reason0",reg(43)),(str_store_string,s10,":msg")],[
        button("sign",[(eq,reg(43),0)],"Issue order at the lord's expense",[
          (call_script,"script_cc_order_sign"),(try_begin,),(eq,reg0,1),(display_message,"str_cc_order_ok"),
          (else_try,),(display_message,"str_cc_order_fail"),(try_end,),go("site")]),
        button("cancel",[],"Back to buildings",[go("site")])]))
