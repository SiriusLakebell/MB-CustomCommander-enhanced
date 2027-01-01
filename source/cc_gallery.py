"""Armoury item grid using the native all_items slot geometry and tooltips."""
from header_common import *
from header_operations import *
from header_presentations import *
from header_triggers import *
from cc_armory import (scan,price,call,gate,put,get,GROUP,START,FILTER,SELECT,SAMPLE,
                       MOD,QUOTE,labels,modifier,state,culture_names,SPECIAL,COMMON,DARK,text)

# This scratch troop is used only while this presentation is open.
T="trp_temp_array_c"
COUNT,HOVER,CHOSEN,PENDING=0,1,2,3
EXIT,TOGGLE,MODEL,NAME,STATE,ORIGIN,BAG,COST,KEEP,USE,YES,NO,ASK=range(5,18)
# Per row: inventory item, actual bag position, modifier, button, icon.
FIRST,STRIDE=40,5
def save(k,v): return (troop_set_slot,T,k,v)
def read(v,k): return (troop_get_slot,v,T,k)
def event(k): return (troop_slot_eq,T,k,":obj")
def addr(i): return [(store_mul,":base",i,STRIDE),(val_add,":base",FIRST)]
def field(v,n): return [(store_add,":key",":base",n),read(v,":key")]
def write(n,v): return [(store_add,":key",":base",n),save(":key",v)]
rows=scan+addr(":count")+[save(":base",":item")]+write(1,":pos")+write(2,":mod")+[
    (val_add,":count",1),(try_end,),save(COUNT,":count")]
pick=[(store_script_param,":row",1),(try_begin,)]+gate+[read(":n",COUNT),(is_between,":row",0,":n")]+addr(":row")+[
    read(":item",":base")]+field(":pos",1)+field(":mod",2)+price+[
    put(SELECT,":item"),put(SAMPLE,":pos"),put(MOD,":mod"),put(QUOTE,":price"),
    save(CHOSEN,":row"),save(PENDING,-1),(try_end,)]
scripts=[("cc_arm_gallery_rows",rows),("cc_arm_gallery_pick",pick)]
strings=[("cc_gallery_"+k,v) for k,v in [
    ("title","Armoury   {reg25} items"),("tip","Hover for attributes. Click an item to preview it."),
    ("available","Unlocked / researched"),("all","Filter: all"),("locked","Filter: locked"),("back","Return"),
    ("name","{s22} {s20}"),("state","{s21}   #{reg26}"),
    ("origin","{s23} {s50}{s51}{s52}{s53}{s54}{s55}"),
    ("bag","Bag slot {reg27}   Cash {reg28}"),("cost","Retention fee {reg29}"),
    ("keep","Pay to keep sample"),("use","Consume sample for free"),
    ("pay","Pay {reg29} to retain it?"),("spend","Destroy sample in slot {reg27}?"),
    ("yes","Confirm"),("no","Cancel"),("hint","Use backpack samples for research.")]]
def key(k): return "str_cc_gallery_"+k
def pos(x,y): return [(position_set_x,pos1,x),(position_set_y,pos1,y)]
def place(x,y,size):
    return pos(size,size)+[(overlay_set_size,reg60,pos1)]+pos(x,y)+[(overlay_set_position,reg60,pos1)]
def label(k,x,y,size=900,h=None,button=False):
    op=create_button_overlay if button else create_text_overlay
    out=[(op,reg60,key(k),tf_center_justify),(overlay_set_color,reg60,0xffedb9 if y<70 else 0x183e74 if button else 0x372717)]
    return out+place(x,y,size)+([] if h is None else [save(h,reg60)])
def visible(handles,on):
    return [op for h in handles for op in [read(":h",h),(overlay_set_display,":h",on)]]
def update(h,label):
    return [read(":h",h),(overlay_set_text,":h",key(label)),(overlay_set_display,":h",1)]
def frame(x,y,size):
    return [(create_image_button_overlay,reg60,"mesh_mp_inventory_choose","mesh_mp_inventory_choose")]+place(x,y,size)
def icon(x,y,size):
    return [(create_mesh_overlay_with_item_id,reg60,":item")]+place(x,y,size)
reload_view=[(close_item_details,),(start_presentation,"prsnt_cc_arm_gallery")]
close=[(close_item_details,),(presentation_set_duration,0)]
load=[(presentation_set_duration,999999),(set_fixed_point_multiplier,1000),(close_item_details,),
    save(HOVER,-1),save(CHOSEN,-1),save(PENDING,-1),save(MODEL,-1),put(SAMPLE,-1),
    (create_mesh_overlay,reg60,"mesh_note_window")]+pos(0,0)+[(overlay_set_position,reg60,pos1),
    call("gallery_rows"),read(reg25,COUNT),get(":group",GROUP)]
# Fixed category buttons stay outside the model and never overlap inventory meshes.
for i in range(len(labels)):
    load+=[(assign,":color",0x183e74),(try_begin,),(eq,":group",i),(assign,":color",0x962c10),(try_end,),
           (create_button_overlay,reg60,"str_cc_arm_cat%d"%i,tf_center_justify),
           (overlay_set_color,reg60,":color"),save(20+i,reg60)]+place(721+112*(i%3),657-44*(i//3),780)
load+=label("title",833,708,1010)
TIP,NEED=18,19
from cc_private import REQ
strings+=[("cc_train_need%d"%i,"Private kit: "+t) for i,t in [
    (0,"No requirement"),(1,"Riding {reg38}"),(7,"Shield {reg38}"),(8,"Power draw {reg38}"),
    (10,"Power throw {reg38}"),(2,"Strength {reg38}")]]
requirement=[(create_text_overlay,reg60,"str_cc_train_need0",tf_center_justify),
    (overlay_set_color,reg60,0xffedb9),save(NEED,reg60),(overlay_set_display,reg60,0)]+place(340,36,960)
# Both the tooltip callback and the footer describe unmodified production gear.
need=[(store_script_param,":item",1),(item_get_difficulty,reg38,":item"),
      (item_get_type,":kind",":item"),(try_begin,),(eq,reg38,0),
      (str_store_string,s58,"str_cc_train_need0")]
for k in sorted(REQ):
    need+=[(else_try,),(eq,":kind",k),(str_store_string,s58,"str_cc_train_need%d"%k)]
need+=[(else_try,),(str_store_string,s58,"str_cc_train_need2"),(try_end,)]
show_need=visible([TIP],0)+[read(":note",NEED),call("requirement",":item"),
    (overlay_set_text,":note",s58),(overlay_set_display,":note",1)]
hide_need=visible([NEED],0)+visible([TIP],1)
load+=label("tip",340,37,840,TIP)+requirement+label("back",922,34,980,EXIT,True)
load+=label("all",757,34,880,TOGGLE,True)+[(try_begin,),(eq,":group",0)]+visible([TOGGLE],0)+[
    (else_try,),(troop_slot_eq,"trp_player",FILTER,1)]+update(TOGGLE,"locked")+[
    (else_try,),(troop_slot_eq,"trp_player",FILTER,2)]+update(TOGGLE,"available")+[(try_end,)]
load+=frame(738,355,1520)
for k,h,y in [("name",NAME,331),("state",STATE,298),("origin",ORIGIN,266),("bag",BAG,221),
              ("cost",COST,191),("keep",KEEP,143),("use",USE,97),("spend",ASK,145),("yes",YES,97),("no",NO,97)]:
    load+=label(k,767 if h==YES else 899 if h==NO else 833,y,820 if h in (NAME,ORIGIN,BAG,ASK) else 880,h,h in (KEEP,USE,YES,NO))
load+=visible(range(NAME,ASK+1),0)
grid=[(str_clear,s0),(create_text_overlay,":box",s0,tf_scrollable_style_2)]+pos(20,85)+[
    (overlay_set_position,":box",pos1)]+pos(645,642)+[(overlay_set_area_size,":box",pos1),
    (set_container_overlay,":box"),(store_add,":lines",reg25,7),(val_div,":lines",8),
    (val_max,":lines",8),(val_sub,":lines",1),(store_mul,":y",":lines",80),(assign,":x",0),
    (try_for_range,":row",0,reg25)]+addr(":row")+[read(":item",":base")]+frame(":x",":y",640)+write(3,reg60)+[
    (store_add,":cx",":x",40),(store_add,":cy",":y",40)]+icon(":cx",":cy",800)+write(4,reg60)+[
    (val_add,":x",80),(try_begin,),(ge,":x",640),(assign,":x",0),(val_sub,":y",80),
    (try_end,),(try_end,),(set_container_overlay,-1),(try_begin,),(eq,reg25,0),
    (create_text_overlay,reg60,"str_cc_arm_empty",tf_center_justify)]+place(338,402,950)+[(try_end,)]

load+=grid

# Match buttons rather than item IDs: two copies can have different modifiers.
find=[read(":n",COUNT),(try_for_range,":row",0,":n")]+addr(":row")+[
    (store_add,":key",":base",3),(troop_slot_eq,T,":key",":obj")]
hover=[(store_trigger_param_1,":obj"),(store_trigger_param_2,":leave")]+find+[
    (try_begin,),(eq,":leave",0),read(":item",":base")]+field(":mod",2)+field(":icon",4)+[
    ]+show_need+[(overlay_get_position,pos0,":icon"),(try_begin,),(gt,":mod",0),
    (show_item_details_with_modifier,":item",":mod",pos0,100),
    (else_try,),(show_item_details,":item",pos0,100),(try_end,),save(HOVER,":row"),
    (else_try,),(troop_slot_eq,T,HOVER,":row")]+hide_need+[(close_item_details,),save(HOVER,-1),(try_end,),(try_end,)]
actions=visible([KEEP,USE,YES,NO,ASK],0)+[(try_begin,),(troop_slot_eq,"trp_player",GROUP,0),
    (store_troop_gold,reg28,"trp_player"),get(reg29,QUOTE)]+visible([USE],1)+[
    (ge,reg28,reg29)]+visible([KEEP],1)+[(try_end,)]
preview=hide_need+[(close_item_details,),save(HOVER,-1),call("gallery_pick",":row"),get(":item",SELECT),get(":mod",MOD),
    (try_begin,),read(":old",MODEL),(ge,":old",0),(overlay_set_display,":old",0),(try_end,)]+icon(833,450,1900)+[
    save(MODEL,reg60),(assign,reg26,":item"),(str_store_item_name,s20,":item"),
    call("status",":item")]+modifier(s22,":mod")+state(s21)+[
    (assign,":mask",0),(str_clear,s23),(try_begin,),(eq,reg1,SPECIAL),text(s23,"special"),
    (else_try,),(eq,reg1,COMMON),text(s23,"common"),(else_try,),(eq,reg1,DARK),text(s23,"dark"),
    (else_try,),(assign,":mask",reg1),(try_end,)]+culture_names(":mask")
preview+=update(NAME,"name")+update(STATE,"state")+update(ORIGIN,"origin")+actions+[
    (try_begin,),(troop_slot_eq,"trp_player",GROUP,0),get(reg27,SAMPLE),(val_sub,reg27,9)]+update(BAG,"bag")+update(COST,"cost")+[
    (else_try,),(eq,reg0,2)]+update(BAG,"hint")+[(else_try,)]+visible([BAG],0)+[(try_end,)]
click=[(store_trigger_param_1,":obj"),(set_fixed_point_multiplier,1000),
    (assign,":value",-1),(try_for_range,":k",20,29),(troop_slot_eq,T,":k",":obj"),
    (store_sub,":value",":k",20),(try_end,),
    (try_begin,),event(EXIT)]+close+[(else_try,),(is_between,":value",0,9),
    (neg|troop_slot_eq,"trp_player",GROUP,":value"),put(GROUP,":value"),put(START,0),
    (assign,":filter",0),(try_begin,),(eq,":value",0),(assign,":filter",1),(try_end,),put(FILTER,":filter")]+reload_view+[
    (else_try,),event(TOGGLE),(troop_slot_ge,"trp_player",GROUP,1),get(":f",FILTER),
    (val_add,":f",1),(val_mod,":f",3),put(FILTER,":f")]+reload_view
ready=[(troop_slot_eq,"trp_player",GROUP,0),(troop_slot_ge,T,CHOSEN,0)]
for h,mode,k in [(KEEP,1,"pay"),(USE,0,"spend")]:
    click+=[(else_try,),event(h)]+ready+[(troop_slot_eq,T,PENDING,-1),save(PENDING,mode),
        get(reg29,QUOTE),get(reg27,SAMPLE),(val_sub,reg27,9)]+visible([KEEP,USE],0)+update(ASK,k)+visible([YES,NO],1)
click+=[(else_try,),event(NO),save(PENDING,-1)]+actions+[(else_try,),event(YES)]+ready+[
    read(":mode",PENDING),(is_between,":mode",0,2),save(PENDING,-1),call("research",":mode"),
    (display_message,s60)]+reload_view+[(else_try,)]+gate+find+preview+[(try_end,),(try_end,)]
gallery=("cc_arm_gallery",0,0,[(ti_on_presentation_load,load),
    (ti_on_presentation_mouse_enter_leave,hover),(ti_on_presentation_event_state_change,click),
    (ti_on_presentation_run,[(try_begin,),(key_clicked,key_escape)]+close+[(try_end,)])])
