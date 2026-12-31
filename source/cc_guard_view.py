"""Side-by-side guard transfers. Rebuild both columns after each action."""
from header_common import *
from header_operations import *
from header_presentations import *
from header_triggers import *
from ID_meshes import mesh_load_window
from cc_guard import P, M, V, TOTAL, STACKS, read, call

BLUE, GREEN, INK, GOLD = 0x183E74, 0x18593E, 0x372717, 0x98400B
# Only presentation-local handles and main-party stack indices live here.
TMP = "trp_temp_array_c"
def place(x,y,size):
    return [(position_set_x,pos1,x),(position_set_y,pos1,y),(overlay_set_position,reg(60),pos1),
            (position_set_x,pos1,size),(position_set_y,pos1,size),(overlay_set_size,reg(60),pos1)]
def label(key,x,y,color=INK,size=980,handle=None):
    op=create_text_overlay if handle is None else create_button_overlay
    ops=[(op,reg(60),"str_cc_guard_"+key,tf_center_justify),(overlay_set_color,reg(60),color)]+place(x,y,size)
    if handle is not None: ops.append((troop_set_slot,TMP,handle,reg(60)))
    return ops

load=[(presentation_set_duration,999999),(set_fixed_point_multiplier,1000),
      (try_for_range,":i",0,19),(troop_set_slot,TMP,":i",-1),(try_end,),
      (str_store_party_name,s10,V),call("wage",V),(assign,reg(42),reg0),
      call("cap",V),(assign,reg(41),reg0),read(reg(40),TOTAL),
      (party_get_free_companions_capacity,reg(56),M)]
load+=label("title",500,690,INK,1180)+label("amount",338,631)
click=[(store_trigger_param_1,":obj"),(ge,":obj",0),(try_begin,),
       (troop_slot_eq,TMP,0,":obj"),(presentation_set_duration,0)]
for i,n in enumerate([1,5,10,100],1):
    load += [(assign,reg(52),n),(assign,":color",INK),(try_begin,),(troop_slot_eq,P,1722,n),
             (assign,":color",GOLD),(try_end,)]+label("number",400+63*i,630,":color",1130,i)
    click += [(else_try,),(troop_slot_eq,TMP,i,":obj"),(troop_set_slot,P,1722,n),
              (start_presentation,"prsnt_cc_guard_view")]
for out,x,color in [(0,745,BLUE),(1,255,GREEN)]:
    offset=1720+out
    base=5+7*out
    load+=label("out" if out else "in",x,575,color,1080)
    if out:
        load += [read(":count",STACKS)]
    else:
        load += [(assign,":count",0),(party_get_num_companion_stacks,":end",M),
                 (try_for_range,":i",0,":end"),call("row",V,0,":i"),(gt,reg1,0),
                   (store_add,":idx",":count",40),(troop_set_slot,TMP,":idx",":i"),(val_add,":count",1),
                 (try_end,)]
    load += [(troop_get_slot,":page",P,offset),(try_begin,),(ge,":page",":count"),
               (val_sub,":page",5),(val_max,":page",0),(troop_set_slot,P,offset,":page"),(try_end,),
             (store_div,reg(53),":page",5),(val_add,reg(53),1),
             (store_add,reg(54),":count",4),(val_div,reg(54),5),(val_max,reg(54),1),
             (try_begin,),(eq,":count",0)]+label("empty",x,342)+[(try_end,)]
    for i in range(5):
        h=base+i
        y=505-80*i
        load += [(try_begin,),(store_add,":row",":page",i),(lt,":row",":count")]
        if not out:
            load += [(val_add,":row",40),(troop_get_slot,":row",TMP,":row")]
        load += [(troop_set_slot,TMP,h+20,":row"),call("row",V,out,":row"),
                 (gt,reg0,0),(gt,reg1,0),(assign,reg(55),reg1),(str_store_troop_name,s8,reg0),
                 (store_mul,":model",reg0,2),
                 (create_mesh_overlay_with_tableau_material,reg(60),-1,"tableau_game_party_window",":model"),
                 (set_fixed_point_multiplier,1000)]
        load += place(40 if out else 892,y-21,225)
        load += label("pull" if out else "send",x+30 if out else x-30,y,color,940,h)+[(try_end,)]
        click += [(else_try,),(troop_slot_eq,TMP,h,":obj"),(troop_get_slot,":row",TMP,h+20),
                  (troop_get_slot,":batch",P,1722),call("move",V,out,":row",":batch"),
                  (try_begin,),(gt,reg0,0),(display_message,"str_cc_guard_result"),
                  (else_try,),(display_message,"str_cc_guard_failed"),(try_end,),
                  (start_presentation,"prsnt_cc_guard_view")]
    load+=label("page",x,119,INK,910)
    for j,key in enumerate(["prev","next"]):
        h=base+5+j
        load += [(try_begin,),(store_add,":following",":page",5),
                 (lt,":following",":count") if j else (gt,":page",0)]
        load += label(key,x+105 if j else x-105,119,color,910,h)+[(try_end,)]
        click += [(else_try,),(troop_slot_eq,TMP,h,":obj"),(troop_get_slot,":page",P,offset),
                  (val_add,":page",5 if j else -5),(troop_set_slot,P,offset,":page"),
                  (start_presentation,"prsnt_cc_guard_view")]
load+=label("tip",500,75,INK,875)+label("exit",500,25,BLUE,1050,0)
click += [(try_end,)]
guard_view=("cc_guard_view",0,mesh_load_window,[
    (ti_on_presentation_load,load),
    (ti_on_presentation_event_state_change,click),
    (ti_on_presentation_run,[(try_begin,),(key_clicked,key_escape),(presentation_set_duration,0),(try_end,)])])
