"""Private recruiting. The real budget report settles the final bill."""
from header_common import *
from header_operations import *
from header_presentations import *
from header_triggers import *
from module_constants import towns_end
from cc_private import (P,N,slot,unit,get,gate,cases,slot_town_lord,
                        walled_centers_begin,walled_centers_end)
from cc_cost import saved_gear,old,rates
from cc_gallery import T,save,read,event,place,close
from cc_kit import base,escape

ORDER,ON,SPENT,USED,ACTUAL,WANTED=800,812,813,814,815,827
STAMP=2400
DRAFT=100
C="$current_town"
def call(k,*args):return (call_script,"script_cc_hire_"+k)+args
def tag(k):return "str_cc_hire_"+k
def site(k,v):return (party_set_slot,":center",k,v)
def load(v,k):return (party_get_slot,v,":center",k)
def start(key):return (start_presentation,"prsnt_cc_"+key)
limits=[(assign,":cap",12),(try_begin,),(lt,":center",towns_end),(assign,":cap",24),(try_end,)]

# reg13-16 = troop, level, points, price. Use formal records only.
info=[(store_script_param,":index",1)]+slot+unit+[
    (assign,reg13,":unit"),(assign,":tier",2),(try_begin,),(troop_slot_eq,P,":allocated",1),
    (assign,":tier",":saved_tier"),(try_end,),(store_mul,reg14,":tier",7),(val_add,reg14,8)]
info+=cases(":tier",[[(assign,reg15,points),(assign,reg16,fee)] for fee,points in rates])
info+=saved_gear+[(assign,":sum",0)]
for i in range(9):
    info+=[(try_begin,),(gt,old(i),0),(store_item_value,":v",old(i)),(val_add,":sum",":v"),(try_end,)]
info+=[(val_div,":sum",20),(val_add,reg16,":sum")]

# Cancel old instructions on loss. No private template data is touched.
has_orders=[(this_or_next|party_slot_ge,":center",ON,1),(party_slot_ge,":center",WANTED,1)]
clear=[(store_script_param,":center",1),(try_begin,),
    (is_between,":center",walled_centers_begin,walled_centers_end),
    ]+has_orders+[(try_for_range,":k",ORDER,WANTED+1),site(":k",0),(try_end,),(try_end,)]
cleanup=[(try_for_range,":center",walled_centers_begin,walled_centers_end),
    ]+has_orders+[(neg|party_slot_eq,":center",slot_town_lord,P),
    call("clear",":center"),(try_end,)]
# One pass per grade across ALL centers. reg10 bill, reg11 delivered, reg12 ordered.
totals=[(store_script_param,":cash",1),(assign,reg10,0),(assign,reg11,0),(assign,reg12,0)]
week=totals+[(try_begin,),(eq,"$g_apply_budget_report_to_gold",1),(gt,"$g_next_pay_time",0),
    (neg|troop_slot_ge,P,STAMP,"$g_next_pay_time"),(troop_set_slot,P,STAMP,"$g_next_pay_time"),
    (val_max,":cash",0),call("cleanup"),
    (try_for_range,":center",walled_centers_begin,walled_centers_end),
        ]+has_orders+[(try_for_range,":k",SPENT,WANTED+1),site(":k",0),(try_end,),
    (try_end,),
    ]
# Keep the preview separate from all persistent writes. T is the UI scratch array.
scratch=[(store_add,":tmp",":center",2300)]
reset=[(try_for_range,":center",walled_centers_begin,walled_centers_end)]+scratch+[
    (troop_set_slot,T,":tmp",0),(try_end,)]
preview=totals+[(val_max,":cash",0)]+reset
def orders(real):
    asked=[load(":asked",WANTED),(val_add,":asked",":want"),site(WANTED,":asked")] if real else []
    used=[load(":used",USED)] if real else scratch+[(troop_get_slot,":used",T,":tmp")]
    return [(try_for_range_backwards,":grade",1,5),
      (try_for_range,":center",walled_centers_begin,walled_centers_end),
        (party_slot_ge,":center",ON,1),(party_slot_eq,":center",slot_town_lord,P)]+limits+[
        (try_for_range,":index",0,N),
          (store_add,":key",ORDER,":index"),load(":want",":key"),(gt,":want",0)]+slot+[
          (troop_slot_ge,P,":slot",1),(store_add,":which",":slot",2),get(":tier",":which"),
          (store_mul,":flag",":index",16),(val_add,":flag",2215),
          (try_begin,),(neg|troop_slot_eq,P,":flag",1),(assign,":tier",2),(try_end,),
          (eq,":tier",":grade"),(val_add,reg12,":want")]+asked+[
          (gt,":cash",0)]+used+[(lt,":used",":cap"),call("info",":index"),
          (store_sub,":left",":cap",":used"),(val_div,":left",reg15),(val_min,":want",":left"),
          (store_div,":afford",":cash",reg16),(val_min,":want",":afford"),(gt,":want",0)]
deliver=[(party_count_members_of_type,":before",":center",reg13),
          (party_add_members,":center",reg13,":want"),
          (party_count_members_of_type,":added",":center",reg13),(val_sub,":added",":before"),
          (gt,":added",0),(val_min,":added",":want"),(store_add,":key",ACTUAL,":index"),site(":key",":added")]
account=[(val_add,reg11,":added"),(store_mul,":fee",reg16,":added"),(val_sub,":cash",":fee"),
          (val_add,reg10,":fee"),(val_mul,":added",reg15),(val_add,":used",":added")]
end_orders=[(try_end,),(try_end,),(try_end,)]
week+=orders(True)+deliver+account+[load(":paid",SPENT),(val_add,":paid",":fee"),
    site(SPENT,":paid"),site(USED,":used")]+end_orders+[(try_end,)]
preview+=orders(False)+[(assign,":added",":want")]+account+[
    (troop_set_slot,T,":tmp",":used")]+end_orders+reset

# Only the private ranges call this. Their fixed horse guarantee is not a wage flag.
mount=[(store_script_param,":u",1),(store_sub,":index",":u","trp_cc_private_01"),
    (try_begin,),(ge,":u","trp_cc_grade15_01"),(store_sub,":index",":u","trp_cc_grade15_01"),
    (val_mod,":index",N),(try_end,)]+slot+[
    (store_mul,":k",":index",12),(val_add,":k",2009),(assign,reg17,0),
    (try_begin,),(troop_slot_eq,P,":k",1),(store_sub,":horse",":k",1),(troop_slot_ge,P,":horse",1),(assign,reg17,1),
    (else_try,),(troop_slot_eq,P,":k",0),(troop_slot_eq,P,":slot",4),(assign,reg17,1),(try_end,)]

scripts=[("cc_hire_"+k,v) for k,v in [("info",info),("clear",clear),("cleanup",cleanup),("week",week),("mount",mount),("preview",preview)]]
strings=[("cc_hire_"+k,v) for k,v in [
    ("title","{s20}   Weekly private recruitment"),("head","Design"),("level","Level"),("points","Points each"),
    ("price","Cost each"),("order","Weekly order"),("last","Last delivery"),("name","{reg20}   {s21}"),
    ("lv","{reg14}"),("pt","{reg15}"),("fee","{reg16}"),("num","{reg21}"),("got","{reg22}"),
    ("total","Requested {reg23}   Points {reg24} / {reg25}   Full cost {reg26}   Cash {reg27}"),
    ("history","Last week {reg28} / {reg29} for {reg30}. Higher levels first. Unfilled orders do not carry over."),
    ("save","Save plan"),("clear","Clear orders"),("cancel","Discard"),
    ("bill","Private recruits {reg11} / {reg12}"),("poor","Insufficient cash to refit all serving troops."),
    ("paid","Paid {reg57} for equipment."),("ok","Weekly recruitment plan saved."),
    ("estimate","Expected private recruitment cost")]]
def label(k,x,y,size=870,h=None,color=0x372717):
    return [(create_button_overlay if h!=None else create_text_overlay,reg60,tag(k),tf_center_justify),
        (overlay_set_color,reg60,color)]+place(x,y,size)+([] if h==None else [save(h,reg60)])
opening=("cc_hire_open",gate,"Weekly recruitment",gate+[
    (try_for_range,":index",0,N),(store_add,":key",ORDER,":index"),(party_get_slot,":q",C,":key"),
    (store_add,":tmp",DRAFT,":index"),save(":tmp",":q"),(try_end,),start("hire")])
view=base+[(assign,":center",C),(str_store_party_name,s20,C)]+limits+label("title",500,703,1100)
for k,x in [("head",182),("level",360),("points",470),("price",582),("order",748),("last",909)]:
    view+=label(k,x,655,870)
view+=[(assign,reg23,0),(assign,reg24,0),(assign,reg25,":cap"),(assign,reg26,0),
    (store_troop_gold,reg27,P),load(reg29,WANTED),load(reg30,SPENT),(assign,reg28,0)]
click=[(store_trigger_param_1,":obj"),(assign,":center",C),(try_begin,),event(5)]+close+[
    (else_try,),event(6)]+gate+[(assign,":active",0)]
for i in range(N):
    click+=[read(":q",DRAFT+i),site(ORDER+i,":q"),(val_add,":active",":q")]
click+=[site(ON,":active"),(display_message,tag("ok"))]+close+[(else_try,),event(7)]+[
    save(DRAFT+i,0) for i in range(N)]+[start("hire")]
for i in range(N):
    y=613-i*37
    view+=[(assign,reg20,i+1),(str_store_string,s21,"str_cc_private_empty"),
        (try_begin,),(troop_slot_ge,P,1900+i*3,1),call("info",i),(str_store_troop_name,s21,reg13),
        read(reg21,DRAFT+i),load(reg22,ACTUAL+i),(val_add,reg28,reg22),(val_add,reg23,reg21),
        (store_mul,":n",reg21,reg15),(val_add,reg24,":n"),(store_mul,":n",reg21,reg16),(val_add,reg26,":n")]
    for k,x in [("lv",360),("pt",470),("fee",582),("num",748),("got",909)]: view+=label(k,x,y)
    for side,k in enumerate(["minus","plus"]):
        h=10+i*2+side
        view+=[(create_button_overlay,reg60,"str_cc_train_"+k,tf_center_justify),
               (overlay_set_color,reg60,0x183e74),save(h,reg60)]+place(680+136*side,y,1040)
        click+=[(else_try,),event(h),(troop_slot_ge,P,1900+i*3,1),read(":q",DRAFT+i)]
        if side: click+=limits+[call("info",i),(val_div,":cap",reg15),(lt,":q",":cap"),(val_add,":q",1)]
        else: click+=[(gt,":q",0),(val_sub,":q",1)]
        click+=[save(DRAFT+i,":q"),start("hire")]
    view+=[(else_try,),save(10+i*2,-1),save(11+i*2,-1),(try_end,)]+label("name",182,y,790)
view+=[(assign,":color",0x372717),(try_begin,),(this_or_next|gt,reg24,reg25),(gt,reg26,reg27),
    (assign,":color",0xa62010),(try_end,)]+label("total",500,151,900,None,":color")+label("history",500,104,810)
for k,h,x in [("save",6,250),("clear",7,500),("cancel",5,750)]:view+=label(k,x,35,960,h,0xffedb9)
hire=("cc_hire",0,0,[(ti_on_presentation_load,view),(ti_on_presentation_event_state_change,click+[(try_end,)]),escape])
