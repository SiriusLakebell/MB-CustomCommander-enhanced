"""5.6F. Transfer existing non-hero stacks; never commission a replacement."""
from header_common import *
from header_operations import *
from module_constants import walled_centers_begin,walled_centers_end,slot_town_lord
from cc_retinue_start import FIRST,SECOND

def noble(u):
    return [(ge,u,"trp_cc_hedge"),(le,u,"trp_cc_gate_blade")]

def transfer(source_captive,target_captive):
    # Rescue sources are healthy members staged on p_temp_party, never wounded
    # field formations. Conversion uses the same party but different rosters.
    count=party_count_prisoners_of_type if source_captive else party_count_companions_of_type
    remove=party_remove_prisoners if source_captive else party_remove_members
    restore=party_force_add_prisoners if source_captive else party_force_add_members
    receive=party_count_prisoners_of_type if target_captive else party_count_companions_of_type
    add=party_add_prisoners if target_captive else party_add_members
    return [
        (store_script_param,":src",1),(store_script_param,":dst",2),
        (store_script_param,":u",3),(store_script_param,":n",4),(assign,":moved",0),
        (try_begin,),
    ]+noble(":u")+([] if source_captive!=target_captive else [(neq,":src",":dst")])+[
            (count,":before",":src",":u"),(val_min,":n",":before"),
    ]+([] if target_captive or not source_captive else [
            (try_begin,),(eq,":dst","p_main_party"),
                (party_get_free_companions_capacity,":free",":dst"),(val_min,":n",":free"),
            (try_end,),
    ])+[
            (gt,":n",0),(remove,":src",":u",":n"),
            (count,":remaining",":src",":u"),(store_sub,":sent",":before",":remaining"),(gt,":sent",0),
            (receive,":old",":dst",":u"),(add,":dst",":u",":sent"),
            (receive,":new",":dst",":u"),(store_sub,":moved",":new",":old"),
            (val_sub,":sent",":moved"),(gt,":sent",0),(restore,":src",":u",":sent"),
        (try_end,),(assign,reg0,":moved"),
    ]

# Wrap only noble retinues. Preserve hero, regular and quest handling.
def route(mode,src,dst,u,n,original):
    return [(try_begin,)]+noble(u)+[
        (call_script,"script_cc_ret_"+mode,src,dst,u,n),
    ]+([(assign,n,reg0)] if mode=="convert" else [])+[(else_try,)]+original+[(try_end,)]

# Both variants, including personal holdings which are not in the commander's cap.
player=[
    (store_script_param,":owner",1),(assign,reg50,0),(assign,reg51,0),(assign,reg52,0),(assign,reg53,0),
    (try_for_range,":k",FIRST,SECOND+1),(troop_get_slot,":u",":owner",":k"),(gt,":u",0),
        (party_count_companions_of_type,":n","p_main_party",":u"),(val_add,reg50,":n"),
        (party_count_prisoners_of_type,":n","p_main_party",":u"),(val_add,reg52,":n"),
        (party_get_num_companion_stacks,":end","p_main_party"),
        (try_for_range,":i",0,":end"),
            (party_stack_get_troop_id,":id","p_main_party",":i"),(eq,":id",":u"),
            (party_stack_get_num_wounded,":w","p_main_party",":i"),(val_add,reg51,":w"),
        (try_end,),
        (try_for_range,":p",walled_centers_begin,walled_centers_end),
            (party_slot_eq,":p",slot_town_lord,"trp_player"),
            (party_count_companions_of_type,":n",":p",":u"),(val_add,reg53,":n"),
        (try_end,),
    (try_end,),
]
scripts=[("cc_ret_rescue",transfer(False,False)),("cc_ret_capture",transfer(True,True)),
         ("cc_ret_convert",transfer(True,False)),("cc_ret_player",player)]
