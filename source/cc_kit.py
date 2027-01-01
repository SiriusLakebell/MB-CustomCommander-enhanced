"""Private troop draft picker and naming. No inventory transactions."""
from cc_gallery import *
from cc_private import P,D,MODE,NAMED,ACTIVE,TEMP,matches,kit

strings=[("cc_kit_"+k,t) for k,t in [
    ("name","Private {reg40}"),("auto","Automatic"),("custom","Custom kit"),("skills","Draw / Throw / Shield {reg23}"),("blank","-"),
    ("title","Select slot and item"),("clear","Clear slot"),("tip","Red slot is active. Save in the design menu."),
    ("rename","Enter troop name"),("accept","Use name"),("reset","Automatic name"),
    ("error1","Invalid slot or locked item."),("error2","{s45} needs {reg45}, current {reg46}. Change gear or training."),
    ("error3","Cannot use {s45} on horseback."),("error4","Pair bows with arrows and crossbows with bolts."),
    ("error5","Choose a weapon.")]]
for i,t in enumerate(["I","II","III","IV","Head","Body","Hands","Feet","Horse"]):
    strings.append(("cc_kit_slot%d"%i,t+"   {s20}"))

def button(k,x,y,h=None,size=900,color=0x183e74):
    return [(create_button_overlay if h!=None else create_text_overlay,reg60,"str_cc_kit_"+k,tf_center_justify),
            (overlay_set_color,reg60,color)]+place(x,y,size)+([] if h==None else [save(h,reg60)])

rows=[get(":part",ACTIVE),(assign,":count",0),(try_for_range,":item",1,"itm_items_end"),
    (item_get_slot,":kind",":item",93),(gt,":kind",0)]+matches()+[
    (eq,":fits",1),call("status",":item"),(gt,reg0,0),(neq,reg0,2)]+addr(":count")+[
    save(":base",":item")]+write(2,0)+[(val_add,":count",1),(try_end,),save(COUNT,":count")]
scripts=[("cc_arm_kit_rows",rows)]
base=[(presentation_set_duration,999999),(set_fixed_point_multiplier,1000),(close_item_details,),
    (create_mesh_overlay,reg60,"mesh_note_window")]+pos(0,0)+[(overlay_set_position,reg60,pos1)]
load=base+[save(HOVER,-1),kit("rows"),read(reg25,COUNT),get(":part",ACTIVE)]+grid
load+=button("title",832,695)+button("tip",342,35,None,850,0xffedb9)
for i in range(9):
    load+=[get(":gear",D+i),(str_store_string,s20,"str_cc_kit_blank"),
        (try_begin,),(gt,":gear",0),(str_store_item_name,s20,":gear"),(try_end,),
        (assign,":color",0x183e74),(try_begin,),(eq,":part",i),(assign,":color",0x982707),(try_end,)]
    load+=button("slot%d"%i,832,627-i*57,20+i,790,":color")
load+=button("clear",832,99,6)+label("back",832,35,960,EXIT,True)
refresh=[(close_item_details,),(start_presentation,"prsnt_cc_kit")]
click=[(store_trigger_param_1,":obj"),get(":part",ACTIVE),(store_add,":dest",":part",D),
    (try_begin,),event(EXIT)]+close+[(else_try,),event(6),put(":dest",0),put(MODE,1)]+refresh+[
    (else_try,),(try_for_range,":i",20,29),(troop_slot_eq,T,":i",":obj"),
    (store_sub,":new",":i",20),put(ACTIVE,":new")]+refresh+[(try_end,)]+find+[
    read(":gear",":base"),put(":dest",":gear"),put(MODE,1)]+refresh+[(try_end,),(try_end,)]
escape=(ti_on_presentation_run,[(try_begin,),(key_clicked,key_escape)]+close+[(try_end,)])
picker=("cc_kit",0,0,[(ti_on_presentation_load,load),(ti_on_presentation_mouse_enter_leave,hover),
    (ti_on_presentation_event_state_change,click),escape])

name_load=base+button("rename",500,510,None,1150)+[(str_clear,s7),(try_begin,),
    (troop_slot_eq,P,NAMED,1),(str_store_troop_name,s7,TEMP),(try_end,),
    (create_simple_text_box_overlay,reg60),save(5,reg60)]+pos(310,415)+[
    (overlay_set_position,reg60,pos1),(overlay_set_text,reg60,s7)]
name_load+=button("accept",320,300,6)+button("reset",500,300,7)+label("no",680,300,900,8,True)
name_click=[(store_trigger_param_1,":obj"),(try_begin,),event(5),(str_store_string,s7,s0),
    (else_try,),event(6),(neg|str_is_empty,s7),(troop_set_name,TEMP,s7),put(NAMED,1)]+close+[
    (else_try,),event(7),put(NAMED,0)]+close+[(else_try,),event(8)]+close+[(try_end,)]
rename=("cc_rename",0,0,[(ti_on_presentation_load,name_load),
    (ti_on_presentation_event_state_change,name_click),escape])
