"""5.5A: one isolated non-hero. Inspect actual values without restoring on load."""
from header_common import *
from header_operations import *
from header_troops import ca_strength, ca_agility, wpt_one_handed_weapon
from header_mission_templates import grc_infantry, grc_cavalry
from header_triggers import key_left_shift

T="trp_cc_probe"
P="p_main_party"
MODE=1 # slot on the probe only, never used to reconstruct observations
back=[(jump_to_menu,"mnu_cc_probe")]
gate=[(ge,"$cheat_mode",1)]
probe_open=("cc_probe_open",gate+[(key_is_down,key_left_shift)],"Private troop trial",back)
common=["sword_medieval_a","tab_shield_heater_cav_a"]
foot=common+["leather_jerkin","ankle_boots"]
horse=common+["mail_hauberk","iron_greaves","norman_helmet","lance","warhorse"]

def adjust(read,write,target):
    return [read,(store_sub,":delta",target,":now"),(try_begin,),(neq,":delta",0),
            write+(":delta",),(try_end,)]

def apply(mode,gear,strength,agility,strike,riding,skill,group,key):
    out=gate+[(str_store_string,s1,"str_cc_probe_"+key),(troop_set_name,T,s1),
              (str_store_string,s1,"str_cc_probe_"+key+"_pl"),(troop_set_plural_name,T,s1),
              (troop_set_class,T,group)]
    for attr,value in [(ca_strength,strength),(ca_agility,agility)]:
        out+=adjust((store_attribute_level,":now",T,attr),(troop_raise_attribute,T,attr),value)
    for k,value in [("skl_power_strike",strike),("skl_riding",riding)]:
        out+=adjust((store_skill_level,":now",k,T),(troop_raise_skill,T,k),value)
    out+=adjust((store_proficiency_level,":now",T,wpt_one_handed_weapon),
                (troop_raise_proficiency_linear,T,wpt_one_handed_weapon),skill)
    return out+[(troop_clear_inventory,T)]+[(troop_add_item,T,"itm_"+k,0) for k in gear]+[
        (troop_set_slot,T,MODE,mode)]+back

# Distinguish missing/extra gear from a correct inventory with an unexpected visual model.
inspect=[(troop_get_inventory_capacity,":cap",T),(assign,":count",0),(assign,":mask",0),
         (try_for_range,":i",0,":cap"),(troop_get_inventory_slot,":item",T,":i"),
         (gt,":item",0),(val_add,":count",1),(try_begin,)]
for i,k in enumerate(foot+horse[2:]):
    if i: inspect+=[(else_try,)]
    inspect+=[(eq,":item","itm_"+k),(val_or,":mask",1<<i)]
inspect+=[(try_end,),(try_end,),(assign,reg10,0),
    (try_begin,),(eq,":mask",15),(eq,":count",4),(assign,reg10,1),
    (else_try,),(eq,":mask",499),(eq,":count",7),(assign,reg10,2),(try_end,),
    (troop_get_slot,reg1,T,MODE),(str_store_troop_name,s1,T),(str_store_troop_name_plural,s2,T),
    (store_attribute_level,reg2,T,ca_strength),(store_attribute_level,reg3,T,ca_agility),
    (store_skill_level,reg4,"skl_power_strike",T),(store_skill_level,reg5,"skl_riding",T),
    (store_proficiency_level,reg6,T,wpt_one_handed_weapon),(troop_get_class,reg7,T),
    (store_character_level,reg8,T),(party_count_companions_of_type,reg9,P,T),(assign,reg11,":count")]

probe_menu=("cc_probe",0,
 "5.5A   Last order {reg1}   {s1} / {s2}   Level {reg8}   In party {reg9}^STR {reg2}   AGI {reg3}   Strike {reg4}   Riding {reg5}   One handed {reg6}^Class {reg7}   Kit {reg10}   Items {reg11}^1 Foot   15 15 3 1 100   Class 0   Kit 1^2 Horse   21 18 6 5 180   Class 2   Kit 2^Reload before applying again. Test saves only.",
 "none",inspect,[
 ("cc_probe_a",gate,"1   Light infantry",apply(1,foot,15,15,3,1,100,grc_infantry,"a")),
 ("cc_probe_b",gate,"2   Heavy cavalry",apply(2,horse,21,18,6,5,180,grc_cavalry,"b")),
 ("cc_probe_add",gate+[(party_count_companions_of_type,":n",P,T),(lt,":n",5),
     (party_get_free_companions_capacity,":room",P),(gt,":room",0)],"Add up to five test troops",
     gate+[(party_get_free_companions_capacity,":room",P),(party_count_companions_of_type,":n",P,T),
           (store_sub,":add",5,":n"),(val_min,":add",":room"),(gt,":add",0),
           (party_add_members,P,T,":add")]+back),
 ("cc_probe_remove",gate+[(party_count_companions_of_type,":n",P,T),(gt,":n",0)],"Dismiss test troops in party",
     gate+[(party_count_companions_of_type,":n",P,T),(party_remove_members,P,T,":n")]+back),
 ("cc_probe_back",[],"Return",[(jump_to_menu,"mnu_camp_cheat")])])
