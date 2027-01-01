"""Private troop draft picker and naming. No inventory transactions."""
from cc_gallery import *
from cc_private import P,D,MODE,NAMED,ACTIVE,TEMP,matches,kit,POINTS,limits,FILTER_KIND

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

kinds=["All","One hand","Two hand","Pole","Arrows","Bolts","Shield","Bow","Crossbow","Thrown"]
strings+=[("cc_train_type%d"%i,t) for i,t in enumerate(kinds)]
rows=[get(":part",ACTIVE),get(":filter",FILTER_KIND),(try_begin,),(gt,":filter",0),(val_add,":filter",1),(try_end,),
    (assign,":count",0),(try_for_range,":item",1,"itm_items_end"),
    (item_get_slot,":kind",":item",93),(gt,":kind",0)]+matches()+[
    (eq,":fits",1),(this_or_next|ge,":part",4),(this_or_next|eq,":filter",0),(eq,":kind",":filter"),call("status",":item"),(gt,reg0,0),(neq,reg0,2)]+addr(":count")+[
    save(":base",":item")]+write(2,0)+[(val_add,":count",1),(try_end,),save(COUNT,":count")]
scripts=[("cc_arm_kit_rows",rows)]
base=[(presentation_set_duration,999999),(set_fixed_point_multiplier,1000),(close_item_details,),
    (create_mesh_overlay,reg60,"mesh_note_window")]+pos(0,0)+[(overlay_set_position,reg60,pos1)]
load=base+[save(HOVER,-1),kit("rows"),read(reg25,COUNT),get(":part",ACTIVE)]+grid
load+=button("tip",342,35,None,850,0xffedb9)+[save(TIP,reg60)]+requirement
load+=[(try_begin,),(ge,":part",4)]+button("title",832,679)+[(else_try,),get(":filter",FILTER_KIND)]
for i in range(10):
    load+=[(assign,":color",0x183e74),(try_begin,),(eq,":filter",i),(assign,":color",0x982707),(try_end,),
        (create_button_overlay,reg60,"str_cc_train_type%d"%i,tf_center_justify),
        (overlay_set_color,reg60,":color"),save(30+i,reg60)]+place(711+60*(i%5),696-40*(i//5),750)
load+=[(try_end,)]
for i in range(9):
    load+=[get(":gear",D+i),(str_store_string,s20,"str_cc_kit_blank"),
        (try_begin,),(gt,":gear",0),(str_store_item_name,s20,":gear"),(try_end,),
        (assign,":color",0x183e74),(try_begin,),(eq,":part",i),(assign,":color",0x982707),(try_end,)]
    load+=button("slot%d"%i,832,597-i*54,20+i,790,":color")
load+=button("clear",832,99,6)+label("back",832,35,960,EXIT,True)
refresh=[(close_item_details,),(start_presentation,"prsnt_cc_kit")]
click=[(store_trigger_param_1,":obj"),get(":part",ACTIVE),(store_add,":dest",":part",D),
    (try_begin,),event(EXIT)]+close+[(else_try,),event(6),put(":dest",0),put(MODE,1)]+refresh+[
    (else_try,),(try_for_range,":i",30,40),(lt,":part",4),(troop_slot_eq,T,":i",":obj"),
    (store_sub,":type",":i",30),put(FILTER_KIND,":type")]+refresh+[(try_end,),
    (try_for_range,":i",20,29),(troop_slot_eq,T,":i",":obj"),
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

# The two columns use separate pools. Reductions remain available after a downgrade.
strings += [("cc_train_"+k,t) for k,t in [
    ("error","Check point budgets and individual caps."),("plus"," + "),("minus"," - "),
    ("title","Level {reg30}   Skill points {reg31}   Proficiency points {reg32}"),
    ("caps","Strength skills cap {reg33} / Agility skills cap {reg34} / Weapons 60 - {reg35}"),
    ("clear","Reset points"),("warning","Over budget or above a cap. Reduce red values or change level.")]]
for i,t in enumerate(["Ironflesh","Power strike","Power draw","Power throw","Shield","Athletics","Riding",
    "Horse archery","Weapon master","One handed","Two handed","Polearms","Archery","Crossbow","Throwing"]):
    strings.append(("cc_train_stat%d"%i,t+"   {reg37}"))

def train_label(k,x,y,h=None,color=0x372717,size=960):
    return [(create_button_overlay if h!=None else create_text_overlay,reg60,"str_cc_train_"+k,tf_center_justify),
        (overlay_set_color,reg60,color)]+place(x,y,size)+([] if h==None else [save(h,reg60)])
train_load=base+[kit("budget")]+train_label("title",500,690,None,0x372717,1150)+train_label("caps",500,638)
train_click=[(store_trigger_param_1,":obj"),kit("budget"),(try_begin,),event(5)]+close+[(else_try,),event(6)]
again=[(start_presentation,"prsnt_cc_train")]
for i in range(15): train_click.append(put(POINTS+i,limits(i)[0]))
train_click+=again
for i in range(15):
    x,y=(265,573-55*i) if i<9 else (735,573-55*(i-9))
    floor,step,cap,left=limits(i)
    train_load+=[get(reg37,POINTS+i),(assign,":shade",0x372717),(try_begin,),(gt,reg37,cap),
                 (assign,":shade",0xa62010),(try_end,)]+train_label("stat%d"%i,x,y,None,":shade")
    for side,word in enumerate(["minus","plus"]):
        h=10+i*2+side
        train_load+=train_label(word,x+165*(2*side-1),y,h,0x183e74,1200)
        train_click+=[(else_try,),event(h),get(":score",POINTS+i)]
        if side: train_click+=[(ge,left,step),(val_add,":score",step),(le,":score",cap)]
        else: train_click+=[(val_sub,":score",step),(ge,":score",floor)]
        train_click+=[put(POINTS+i,":score")]+again
train_click+=[(try_end,)]
train_load+=train_label("clear",735,186,6,0x183e74)+label("back",500,36,980,5,True)
train_load+=[(try_begin,),(eq,reg36,1)]+train_label("warning",735,115,None,0xa62010,750)+[(try_end,)]
train=("cc_train",0,0,[(ti_on_presentation_load,train_load),(ti_on_presentation_event_state_change,train_click),escape])
