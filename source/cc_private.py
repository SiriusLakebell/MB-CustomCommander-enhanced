"""Player-wide roster. Only explicit saves change designs. No spawning or billing."""
from header_common import *
from header_operations import *
from header_troops import ca_strength, ca_agility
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
# Each record stores nine items, a custom gear flag, a name flag and the class.
D,MODE,NAMED,ACTIVE=1980,1989,1990,1991
TEMP="trp_cc_label_13"
record=[(store_mul,":rec",":index",12),(val_add,":rec",2000),
        (store_add,":holder","trp_cc_label_01",":index")]
def keys(i):
    return [(store_add,":key",":rec",i)]
def kit(k): return (call_script,"script_cc_arm_kit_"+k)
def preset(group):
    if group==ROLE:
        opts=[dict(enumerate(r[2][:3])) for r in roles]
        opts[3][8]="hunter"
        indices=[0,1,2,3,8]
    else:
        opts=[dict(zip([5,7,4],r[1])) for r in armor]
        indices=[4,5,6,7]
    return [get(":choice",group)]+cases(":choice",[
        [put(D+i,"itm_"+row[i] if i in row else 0) for i in indices] for row in opts])

begin=[get(":index",INDEX)]+record+keys(10)+[get(":named",":key"),put(NAMED,":named"),
    (try_begin,),(eq,":named",1),(str_store_troop_name,s41,":holder"),(troop_set_name,TEMP,s41),(try_end,)]
begin+=keys(9)+[get(":mode",":key"),put(MODE,":mode"),(try_begin,),(eq,":mode",1)]
for i in range(9): begin+=keys(i)+[get(":piece",":key"),put(D+i,":piece")]
begin+=[(else_try,)]+preset(ROLE)+preset(ARMOR)+[(try_end,)]
commit=[get(":index",INDEX)]+record
for i in range(11): commit+=keys(i)+[get(":piece",D+i),put(":key",":piece")]
commit+=keys(11)+[put(":key",reg43),(try_begin,),(troop_slot_eq,P,NAMED,1),
    (str_store_troop_name,s41,TEMP),(troop_set_name,":holder",s41),(try_end,)]

# Return reg42 error, reg43 class. Incomplete pairs are allowed during editing.
def matches():
    return [(assign,":fits",0),(try_begin,),(lt,":part",4),(is_between,":kind",2,11),
        (assign,":fits",1)]+[op for i,k in enumerate([12,13,15,14,1],4)
        for op in [(else_try,),(eq,":part",i),(eq,":kind",k),(assign,":fits",1)]]+[(try_end,)]
check=[(assign,reg42,0),(assign,reg43,0),(try_begin,),(troop_slot_eq,P,MODE,1),
       (call_script,"script_cc_arm_init"),get(":tier",TIER),(store_mul,":str",":tier",3),
       (val_add,":str",12),(store_add,":level",":tier",2),get(":horse",D+8)]
pairs=[":arrows",":bolts",":bow",":xbow"]
check+=[(assign,v,0) for v in pairs+[":weapon"]]
check+=[(try_for_range,":part",0,9),(store_add,":k",":part",D),get(":item",":k"),
    (neq,":item",0),(eq,reg42,0),(call_script,"script_cc_arm_status",":item"),
    (try_begin,),(this_or_next|eq,reg0,0),(eq,reg0,2),(assign,reg42,1),
    (else_try,),(item_get_slot,":kind",":item",93)]+matches()+[
    (item_get_slot,":need",":item",94),(assign,":limit",":str"),
    (try_begin,),(this_or_next|eq,":kind",1),(this_or_next|eq,":kind",7),
    (this_or_next|eq,":kind",8),(eq,":kind",10),(assign,":limit",":level"),(try_end,),
    (try_begin,),(eq,":fits",0),(assign,reg42,1),
    (else_try,),(gt,":need",":limit"),(assign,reg42,2),
    (str_store_item_name,s45,":item"),(assign,reg45,":need"),(assign,reg46,":limit"),
    (else_try,),(gt,":horse",0),(item_slot_eq,":item",95,1),(assign,reg42,3),
    (str_store_item_name,s45,":item"),(try_end,)]
for kind,var in zip([5,6,8,9],pairs):
    check+=[(try_begin,),(eq,":kind",kind),(assign,var,1),(try_end,)]
check+=[(try_begin,),(this_or_next|is_between,":kind",2,5),(is_between,":kind",8,11),
    (assign,":weapon",1),(try_end,),(try_end,),(try_end,),
    (eq,reg42,0),(try_begin,),(this_or_next|neq,":bow",":arrows"),(neq,":xbow",":bolts"),
    (assign,reg42,4),(else_try,),(eq,":weapon",0),(assign,reg42,5),
    (else_try,),(gt,":horse",0),(assign,reg43,2),(else_try,),(this_or_next|eq,":bow",1),
    (eq,":xbow",1),(assign,reg43,1),(try_end,),(try_end,)]
kit_scripts=[("cc_arm_kit_"+k,ops) for k,ops in [
    ("begin",begin),("role",preset(ROLE)),("armor",preset(ARMOR)),("commit",commit),("check",check)]]

apply=[(store_script_param,":index",1),(is_between,":index",0,N)]+fields+unit+read+valid+plan
apply+=[(store_add,reg40,":index",1),(troop_get_inventory_capacity,":cap",":unit"),
        (try_for_range,":i",0,":cap"),(troop_set_inventory_slot,":unit",":i",-1),(try_end,)]
apply+=record+keys(9)+[get(":custom",":key"),(assign,":trained",0),(try_begin,),(eq,":custom",1)]
apply+=keys(11)+[get(":group",":key"),(troop_set_class,":unit",":group"),
    (assign,":ride",0),(store_add,":trained",":tier",2),(try_begin,),(eq,":group",2),
    (assign,":ride",":trained"),(try_end,),(str_store_string,s40,"str_cc_kit_name"),
    (try_for_range,":i",0,9),(store_add,":key",":rec",":i"),get(":piece",":key"),
    (gt,":piece",0),(troop_add_item,":unit",":piece",0),(try_end,),(else_try,)]
apply+=cases(":role",[[(str_store_string,s40,"str_cc_private_name%d"%i),
    (troop_set_class,":unit",group)]+add(gear) for i,(_,group,gear) in enumerate(roles,1)])
apply+=cases(":armor",[add(gear) for _,gear in armor])+[(try_end,)]
apply+=keys(10)+[(try_begin,),(troop_slot_eq,P,":key",1),(str_store_troop_name,s40,":holder"),(try_end,),
    (troop_set_name,":unit",s40),(troop_set_plural_name,":unit",s40)]
for key,target in [(ca_strength,":power"),(ca_agility,":agi")]:
    apply+=adjust((store_attribute_level,":old",":unit",key),troop_raise_attribute,key,target)
for key,target in [("skl_power_strike",":strike"),("skl_riding",":ride"),("skl_shield",":trained"),("skl_power_draw",":trained"),("skl_power_throw",":trained")]:
    apply+=adjust((store_skill_level,":old",key,":unit"),troop_raise_skill,key,target)
for key in range(6):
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
        put(ROLE,":role"),put(ARMOR,":armor"),put(TIER,":tier"),kit("begin"),jump("edit")]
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
preview+=[(str_store_string,s24,"str_cc_kit_auto"),(try_begin,),(troop_slot_eq,P,NAMED,1),
    (str_store_troop_name,s24,TEMP),(try_end,),(try_begin,),(troop_slot_eq,P,MODE,1),
    (str_store_string,s21,"str_cc_kit_custom"),(str_store_string,s22,"str_cc_kit_skills"),(assign,reg24,0),
    (troop_slot_ge,P,D+8,1),(assign,reg24,reg23),(try_end,)]
edit=[("cc_kit_edit",gate,"Choose equipment",gate+[(call_script,"script_cc_arm_init"),
    (call_script,"script_cc_arm_service"),put(ACTIVE,0),(start_presentation,"prsnt_cc_kit")]),
    ("cc_kit_rename",gate,"Name troop",gate+[(start_presentation,"prsnt_cc_rename")])]
for key,k,n in [("role",ROLE,4),("armor",ARMOR,3),("tier",TIER,3)]:
    edit.append(("cc_private_"+key,gate,"Change "+key,gate+[get(":v",k),(val_mod,":v",n),
        (val_add,":v",1),put(k,":v")]+([] if k==TIER else [kit(key)])+[jump("edit")]))
custom_gate=gate+[(troop_slot_eq,P,MODE,1)]
edit+=[("cc_kit_default",custom_gate,"Restore preset gear",custom_gate+[
    kit("role"),kit("armor"),put(MODE,0),jump("edit")]),
    ("cc_private_save",gate,"Save design",gate+draft+fields+[kit("check"),(try_begin,),(eq,reg42,0),kit("commit"),
    put(":slot",":role"),put(":armor_slot",":armor"),put(":tier_slot",":tier"),call(":index"),jump("list"),
    (else_try,)]+cases(reg42,[[(display_message,"str_cc_kit_error%d"%i)] for i in range(1,6)])+[
    (try_end,)]),
    ("cc_private_cancel",[],"Discard changes",[jump("list")])]
menus=[("cc_private_list",0,"Private troop management   {reg30} / 3^Twelve shared designs. Recruitment is not enabled.","none",listing,options),
       ("cc_private_edit",0,"Design {reg20}   Saved: {s20}^Current strength {reg26}   Items {reg27}^^Draft: {s24}   {s21}   {s22}   {s23}^Strength {reg21}   Agility {reg22}   Strike {reg23}   Riding {reg24}^All weapon proficiencies {reg25}^Saving replaces the shared design.","none",preview,edit)]
