"""Player-wide roster. Only explicit saves change designs. No spawning or billing."""
from header_common import *
from header_operations import *
from header_troops import ca_strength, ca_agility, wpt_one_handed_weapon, wpt_polearm, wpt_crossbow
from header_mission_templates import grc_infantry, grc_archers, grc_cavalry
from header_triggers import ti_on_switch_to_map
from module_constants import slot_town_lord, walled_centers_begin, walled_centers_end

P,BASE,N="trp_player",1900,12
PAGE,INDEX,ROLE,ARMOR,TIER=range(1940,1945)
def put(k,v): return (troop_set_slot,P,k,v)
def get(v,k): return (troop_get_slot,v,P,k)
def call(i): return (call_script,"script_cc_private_apply",i)
def jump(k): return (jump_to_menu,"mnu_cc_private_"+k)
gate=[(is_between,"$current_town",walled_centers_begin,walled_centers_end),
      (party_slot_eq,"$current_town",slot_town_lord,P)]
slot=[(store_mul,":slot",":index",3),(val_add,":slot",BASE)]
fields=slot+[(store_add,":armor_slot",":slot",1),(store_add,":tier_slot",":slot",2)]
unit=[(store_add,":unit","trp_cc_private_01",":index")]
read=[get(":role",":slot"),get(":armor",":armor_slot"),get(":tier",":tier_slot")]
valid=[(is_between,":role",1,5),(is_between,":armor",1,4),(is_between,":tier",1,4)]
roles=[
 ("Sword and shield",grc_infantry,["sword_medieval_a","tab_shield_heater_cav_a"]),
 ("Spear and shield",grc_infantry,["spear","tab_shield_heater_cav_a"]),
 ("Crossbow",grc_archers,["crossbow","bolts","sword_medieval_a"]),
 ("Lancer",grc_cavalry,["lance","sword_medieval_a","tab_shield_heater_cav_a","hunter"])]
armor=[("Leather",["leather_jerkin","ankle_boots","leather_cap"]),
       ("Padded",["padded_cloth","leather_boots","footman_helmet"]),
       ("Mail",["mail_shirt","iron_greaves","norman_helmet"])]
tiers=["Regular","Veteran","Elite"]
strings=[("cc_private_empty","Empty")]
for prefix,labels in [("role",[r[0] for r in roles]),("armor",[a[0] for a in armor]),("tier",tiers)]:
    for i,label in enumerate(labels,1):
        strings.append(("cc_private_%s%d"%(prefix,i),label))
for i,(label,group,gear) in enumerate(roles,1):
    strings.append(("cc_private_name%d"%i,"Private {reg40} "+label))

def cases(var,options):
    out=[(try_begin,)]
    for i,ops in enumerate(options,1):
        if i>1: out.append((else_try,))
        out+=[(eq,var,i)]+ops
    return out+[(try_end,)]
def label(dest,prefix,value,n):
    return cases(value,[[(str_store_string,dest,"str_cc_private_%s%d"%(prefix,i))] for i in range(1,n+1)])
def add(items):
    return [(troop_add_item,":unit","itm_"+k,0) for k in items]
def adjust(read,op,key,target):
    return [read,(store_sub,":delta",target,":old"),(try_begin,),(neq,":delta",0),
            (op,":unit",key,":delta"),(try_end,)]
def scale(var,step,base):
    return [(store_mul,var,":tier",step),(val_add,var,base)]
plan=scale(":power",3,12)+scale(":agi",3,9)+scale(":strike",1,2)+scale(":skill",40,60)+[
    (assign,":ride",0),(try_begin,),(eq,":role",4),(store_add,":ride",":tier",2),(try_end,)]
apply=[(store_script_param,":index",1),(is_between,":index",0,N)]+fields+unit+read+valid+plan
apply+=[(store_add,reg40,":index",1),(troop_get_inventory_capacity,":cap",":unit"),
        (try_for_range,":i",0,":cap"),(troop_set_inventory_slot,":unit",":i",-1),(try_end,)]
apply+=cases(":role",[[(str_store_string,s40,"str_cc_private_name%d"%i),
    (troop_set_class,":unit",group)]+add(gear) for i,(_,group,gear) in enumerate(roles,1)])
apply+=[(troop_set_name,":unit",s40),(troop_set_plural_name,":unit",s40)]
apply+=cases(":armor",[add(gear) for _,gear in armor])
for key,target in [(ca_strength,":power"),(ca_agility,":agi")]:
    apply+=adjust((store_attribute_level,":old",":unit",key),troop_raise_attribute,key,target)
for key,target in [("skl_power_strike",":strike"),("skl_riding",":ride")]:
    apply+=adjust((store_skill_level,":old",key,":unit"),troop_raise_skill,key,target)
for key in [wpt_one_handed_weapon,wpt_polearm,wpt_crossbow]:
    apply+=adjust((store_proficiency_level,":old",":unit",key),troop_raise_proficiency_linear,key,":skill")
scripts=[("cc_private_apply",[(try_begin,)]+apply+[(try_end,)])]

# Unused templates have base strength 10. A normal reload can reset all 12.
loop=[(try_for_range,":index",0,N),(store_mul,":slot",":index",3),(val_add,":slot",BASE),
      (troop_slot_ge,P,":slot",1)]
end=[call(":index"),(try_end,)]
triggers=[(ti_on_switch_to_map,loop+end),(1,loop+[
    (store_add,":unit","trp_cc_private_01",":index"),
    (store_attribute_level,":power",":unit",ca_strength),(lt,":power",15)]+end)]

opening=("cc_private_open",gate,"Manage private troops",gate+[put(PAGE,0),jump("list")])
listing=[get(":page",PAGE),(store_add,reg30,":page",1),(store_mul,":first",":page",4)]
options=[]
for row in range(4):
    listing+=[(store_add,":index",":first",row),(store_add,reg(31+row),":index",1)]
    listing+=slot+unit+[(str_store_string,s31+row,"str_cc_private_empty"),
        (try_begin,),(troop_slot_ge,P,":slot",1),(str_store_troop_name,s31+row,":unit"),(try_end,)]
    select=gate+[get(":page",PAGE),(is_between,":page",0,3),(store_mul,":index",":page",4),
        (val_add,":index",row),put(INDEX,":index")]+fields+read+[
        (val_max,":role",1),(val_max,":armor",1),(val_max,":tier",1),
        put(ROLE,":role"),put(ARMOR,":armor"),put(TIER,":tier"),jump("edit")]
    options.append(("cc_private_row%d"%row,gate,"{reg%d}   {s%d}"%(31+row,31+row),select))
for key,step,cond in [("prev",-1,(troop_slot_ge,P,PAGE,1)),("next",1,(neg|troop_slot_ge,P,PAGE,2))]:
    options.append(("cc_private_"+key,gate+[cond],key.title(),gate+[cond,get(":page",PAGE),
                    (val_add,":page",step),put(PAGE,":page"),jump("list")]))
options.append(("cc_private_back",[],"Back",[(jump_to_menu,"mnu_town")]))
draft=[get(":index",INDEX),(is_between,":index",0,N),get(":role",ROLE),get(":armor",ARMOR),get(":tier",TIER)]+valid
preview=draft+slot+unit+plan+[(store_add,reg20,":index",1),
    (str_store_string,s20,"str_cc_private_empty"),(try_begin,),(troop_slot_ge,P,":slot",1),
    (str_store_troop_name,s20,":unit"),(try_end,)]
preview+=label(s21,"role",":role",4)+label(s22,"armor",":armor",3)+label(s23,"tier",":tier",3)
for i,v in enumerate([":power",":agi",":strike",":ride",":skill"],21): preview.append((assign,reg(i),v))
preview+=[(assign,reg26,0),(assign,reg27,0),(try_begin,),(troop_slot_ge,P,":slot",1),
    (store_attribute_level,reg26,":unit",ca_strength),
    (troop_get_inventory_capacity,":cap",":unit"),(try_for_range,":i",0,":cap"),
    (troop_get_inventory_slot,":item",":unit",":i"),(gt,":item",0),(val_add,reg27,1),(try_end,),(try_end,)]
edit=[]
for key,k,n in [("role",ROLE,4),("armor",ARMOR,3),("tier",TIER,3)]:
    edit.append(("cc_private_"+key,gate,"Change "+key,gate+[get(":v",k),(val_mod,":v",n),
        (val_add,":v",1),put(k,":v"),jump("edit")]))
edit+=[("cc_private_save",gate,"Save design",gate+draft+fields+[
    put(":slot",":role"),put(":armor_slot",":armor"),put(":tier_slot",":tier"),call(":index"),jump("list")]),
    ("cc_private_cancel",[],"Discard changes",[jump("list")])]
menus=[("cc_private_list",0,"Private troop management   {reg30} / 3^Twelve shared designs. Recruitment is not enabled.","none",listing,options),
       ("cc_private_edit",0,"Design {reg20}   Saved: {s20}^Current strength {reg26}   Items {reg27}^^Draft: {s21}   {s22}   {s23}^Strength {reg21}   Agility {reg22}   Strike {reg23}   Riding {reg24}^Sword / Polearm / Crossbow {reg25}^Saving replaces the shared design.","none",preview,edit)]
