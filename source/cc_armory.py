"""5.5C. Shared equipment catalogue, cultural licences and exact-slot research."""
from header_common import *
from header_operations import *
from header_items import itp_merchandise
from module_constants import slot_faction_culture,slot_faction_leader,commom_kingdoms_begin,kingdoms_end
from cc_private import gate,roles,armor,P,put,get

# Item metadata and permanent research. SOURCE uses six bits or a distinct code.
SOURCE,CATEGORY,KNOWN=90,91,92
SPECIAL,COMMON,DARK=64,128,129
CULTURES,ROYAL,GROUP,START,TOTAL,SELECT,SAMPLE,MOD,QUOTE,FILTER=range(1950,1960)
ROWS=1960 # five triples (item, bag position, modifier)
K="$players_kingdom"
def call(key,*args): return (call_script,"script_cc_arm_"+key)+args
def jump(key): return (jump_to_menu,"mnu_cc_arm_"+key)
def text(dest,k): return (str_store_string,dest,"str_cc_arm_"+k)

def catalog():
    # Source inventories, not the dwindling special chests in a running campaign.
    from module_troops import troops
    from module_items import items
    # A fixed modifier in a troop inventory still licenses the plain item.
    units=dict((row[0],[e[0] if isinstance(e,(tuple,list)) else e for e in row[7]]) for row in troops)
    masks={}
    for bit,prefix in enumerate(("swadian","vaegir","khergit","nord","rhodok","sarranid")):
        start=prefix+("_tribesman" if bit in (2,4) else "_recruit")
        ids=[row[0] for row in troops]
        for row in troops[ids.index(start):ids.index(prefix+"_messenger")]:
            for item in units[row[0]]: masks[item]=masks.get(item,0)|(1<<bit)
    dark=set(i for key,gear in units.items() if key.startswith("dark_") for i in gear)
    rare=set(units["zendar_chest"]+units["zendar_chest_2"])
    starter=set(k for row in roles+armor for k in row[-1])
    groups={1:5,2:2,3:2,4:2,5:3,6:3,7:4,8:3,9:3,10:3,12:6,13:7,14:8,15:8}
    first=next(j for j,r in enumerate(items) if r[0]=="sumpter_horse")
    for i,row in enumerate(items):
        key,flags=row[0],row[3]
        typ=flags&255
        if key in ("black_helmet","black_armor","black_greaves") or typ not in groups: continue
        mask=masks.get(i,0)
        if i in rare: src=SPECIAL
        elif i in dark: src=DARK
        elif key in starter or bin(mask).count("1")>=3: src=COMMON
        elif mask: src=mask
        elif flags&itp_merchandise and i>=first:
            src=COMMON
        else: continue
        yield "itm_"+key,src,1 if src==SPECIAL else groups[typ]

# Also called by the existing oath, marriage and hourly service checks.
service=[(try_begin,),(eq,"$player_has_homage",1),(le,"$supported_pretender",0),
    (is_between,K,commom_kingdoms_begin,kingdoms_end),
    (faction_get_slot,":culture",K,slot_faction_culture),
    (ge,":culture","fac_culture_1"),(le,":culture","fac_culture_6"),
    (val_sub,":culture","fac_culture_1"),(assign,":bit",1),(val_lshift,":bit",":culture"),
    get(":mask",CULTURES),(val_or,":mask",":bit"),put(CULTURES,":mask"),(try_end,)]
royal=gate+[(eq,K,"fac_player_supporters_faction"),(le,"$supported_pretender",0),
    (faction_slot_eq,K,slot_faction_leader,P),(troop_slot_eq,P,ROYAL,0)]

# reg0: 0 excluded, 1 available, 2 locked, 3 researched. reg1: source.
status=[(store_script_param,":item",1),(assign,reg0,0),(assign,reg1,0),
    (try_begin,),(is_between,":item",1,"itm_items_end"),(item_get_slot,reg1,":item",SOURCE),
    (gt,reg1,0),(assign,reg0,2),(try_begin,),
        (item_slot_eq,":item",KNOWN,1),(assign,reg0,3),
    (else_try,),(ge,reg1,COMMON),(assign,reg0,1),
    (else_try,),(lt,reg1,SPECIAL),get(":mask",CULTURES),(val_and,":mask",reg1),
        (gt,":mask",0),(assign,reg0,1),
    (try_end,),(try_end,)]
def scripts():
    from module_items import items
    from header_items import get_difficulty, itp_cant_use_on_horseback
    specs=dict(("itm_"+row[0],row) for row in items)
    init=[(try_begin,),(neg|item_slot_eq,"itm_plate_armor",93,13)]
    for key,src,cat in catalog():
        row=specs[key]
        init.extend([(item_set_slot,key,SOURCE,src),(item_set_slot,key,CATEGORY,cat),
                     (item_set_slot,key,93,row[3]&255),(item_set_slot,key,94,get_difficulty(row[6])),
                     (item_set_slot,key,95,int(bool(row[3]&itp_cant_use_on_horseback)))])
    init.append((try_end,))
    return [("cc_arm_init",init),("cc_arm_service",service),("cc_arm_status",status),
            ("cc_arm_page",page),("cc_arm_research",research)]

labels=["Samples","Special loot","Melee","Ranged and ammunition","Shields","Horses","Head","Body","Boots and gloves"]
nations=["Swadia","Vaegir","Khergit","Nord","Rhodok","Sarranid"]
strings=[("cc_arm_cat%d"%i,v) for i,v in enumerate(labels)]
strings+=[("cc_arm_nat%d"%i,v) for i,v in enumerate(nations)]
strings+=[("cc_arm_"+k,v) for k,v in [
    ("open","Available"),("locked","Sample required"),("known","Researched"),
    ("common","Common"),("dark","Dark troops"),("special","Special loot"),
    ("all","All"),("only","Locked only"),("bag","Bag"),("empty","No matches"),
    ("spent","Research complete. Sample consumed."),("kept","Research complete. Original retained."),
    ("failed","No change. Check ownership, sample, funds and availability.")]]
def culture_names(mask):
    out=[]
    for i in range(6):
        out+=[(str_clear,s50+i),(assign,":bit",mask),(val_and,":bit",1<<i),
              (try_begin,),(gt,":bit",0),text(s50+i,"nat%d"%i),(try_end,)]
    return out
def state(dest):
    return [(try_begin,),(eq,reg0,1),text(dest,"open"),(else_try,),(eq,reg0,3),text(dest,"known"),
            (else_try,),text(dest,"locked"),(try_end,)]
def modifier(dest,mod):
    return [(str_clear,dest),(try_begin,),(is_between,mod,1,43),
        (store_add,":prefix","str_imod_plain",mod),(str_store_string,dest,":prefix"),(try_end,)]

# Bag view indexes physical backpack slots. Catalogue view indexes item kinds.
scan=[get(":group",GROUP),get(":filter",FILTER),
    (assign,":low",1),(assign,":high","itm_items_end"),(assign,":count",0),
    (try_begin,),(eq,":group",0),(assign,":low",10),(troop_get_inventory_capacity,":high",P),(try_end,),
    (try_for_range,":i",":low",":high"),
        (assign,":item",":i"),(assign,":pos",-1),(assign,":mod",0),
        (try_begin,),(eq,":group",0),(assign,":pos",":i"),(troop_get_inventory_slot,":item",P,":i"),(try_end,),
        (is_between,":item",1,"itm_items_end"),
        (this_or_next|eq,":group",0),(item_slot_eq,":item",CATEGORY,":group"),
        call("status",":item"),(gt,reg0,0),
        (this_or_next|neq,":filter",1),(eq,reg0,2),
        (this_or_next|neq,":filter",2),(neq,reg0,2),
        (try_begin,),(ge,":pos",10),(troop_get_inventory_slot_modifier,":mod",P,":pos"),(try_end,)]
# Both lists consume the same filtered stream and close its range loop.
page=[get(":start",START),(try_for_range,":i",ROWS,ROWS+15),put(":i",0),(try_end,)]+scan+[
        (store_sub,":row",":count",":start"),(val_add,":count",1),(is_between,":row",0,5),
        (val_mul,":row",3),(val_add,":row",ROWS),put(":row",":item"),
        (val_add,":row",1),put(":row",":pos"),(val_add,":row",1),put(":row",":mod"),
    (try_end,),put(TOTAL,":count")]

# Validate the physical sample again at confirmation. Never take a different copy.
price=[(store_item_value,":price",":item"),(val_max,":price",1)]
research=[(store_script_param,":keep",1),text(s60,"failed"),(try_begin,)]+gate+[
    (is_between,":keep",0,2),(troop_slot_eq,P,GROUP,0),get(":item",SELECT),get(":pos",SAMPLE),
    get(":mod",MOD),get(":quote",QUOTE),(troop_get_inventory_capacity,":cap",P),
    (is_between,":pos",10,":cap"),(troop_get_inventory_slot,":actual",P,":pos"),
    (eq,":actual",":item"),(troop_get_inventory_slot_modifier,":actual_mod",P,":pos"),
    (eq,":actual_mod",":mod"),call("service"),call("status",":item"),(eq,reg0,2)
]+price+[(eq,":quote",":price"),(store_troop_gold,":cash",P),
    (this_or_next|eq,":keep",0),(ge,":cash",":price"),
    (try_begin,),(eq,":keep",1),(troop_remove_gold,P,":price"),text(s60,"kept"),
    (else_try,),(troop_set_inventory_slot,P,":pos",-1),text(s60,"spent"),(try_end,),
    (item_set_slot,":item",KNOWN,1),put(SAMPLE,-1),put(START,0),(try_end,)]

def button(key,label,ops,conditions=None):
    return ("cc_arm_"+key,gate if conditions is None else conditions,label,ops)
def back(key,to):
    return button(key,"Back",[jump(to)],[])
def menu(key,title,ops,choices):
    return ("cc_arm_"+key,0,title,"none",ops,choices)
def browse(i):
    return button("cat%d"%i,labels[i],gate+[put(GROUP,i),put(START,0),put(FILTER,int(i==0)),jump("list")])
def gallery(i,label):
    return ("cc_gallery_%d"%i,gate,label,gate+[put(GROUP,i),put(START,0),put(FILTER,int(i==0)),
            (start_presentation,"prsnt_cc_arm_gallery")])
opening=button("open","Armoury",gate+[jump("home")])
overview=[call("init"),call("service"),get(":mask",CULTURES)]+culture_names(":mask")+[
    (assign,reg20,0),(assign,reg21,0),(assign,reg22,0),
    (try_for_range,":item",1,"itm_items_end"),call("status",":item"),(gt,reg0,0),
        (val_add,reg21,1),(neq,reg0,2),(val_add,reg20,1),(eq,reg0,3),(val_add,reg22,1),
    (try_end,)]
menus=[menu("home","Armoury   Available {reg20} / {reg21}   Researched {reg22}^Permanent cultures   {s50} {s51} {s52} {s53} {s54} {s55}^Sworn service unlocks cultural gear. Special loot always requires samples.^Use backpack samples only. Production uses plain equipment.",overview,
    [gallery(2,"Armoury guide"),gallery(0,"Research backpack samples"),gallery(1,"Special loot gallery"),
     button("royal","Choose royal culture",[jump("royal")],royal),
     button("exit","Back to private troop management",[(jump_to_menu,"mnu_cc_private_list")],[])]),
    menu("categories","Equipment categories",[],[browse(i) for i in range(9)]+[back("home_back","home")])]
# Royal choice only affects this armoury. No edits to the world culture.
choices=[]
for i,nation in enumerate(nations):
    no=royal+[get(":mask",CULTURES),(val_and,":mask",1<<i),(eq,":mask",0)]
    choices.append(button("pick%d"%i,nation,no+[put(SELECT,i),jump("confirm")],no))
menus.append(menu("royal","Choose one culture for the armoury. Previously unlocked cultures are omitted.",[],choices+[back("royal_back","home")]))
choice=royal+[get(":c",SELECT),(is_between,":c",0,6),(assign,":bit",1),(val_lshift,":bit",":c"),
    get(":mask",CULTURES),(assign,":check",":mask"),(val_and,":check",":bit"),(eq,":check",0)]
menus.append(menu("confirm","Permanently choose {s20}? This choice cannot be changed.",
    [get(":c",SELECT),(store_add,":name","str_cc_arm_nat0",":c"),(str_store_string,s20,":name")],
    [button("choose","Confirm",choice+[(val_or,":mask",":bit"),put(CULTURES,":mask"),put(ROYAL,":bit"),jump("home")],choice),
     back("choose_back","royal")]))

listing=[call("page"),get(":group",GROUP),get(":start",START),get(reg20,TOTAL),
    (store_add,":cat","str_cc_arm_cat0",":group"),(str_store_string,s20,":cat"),
    (store_div,reg21,":start",5),(val_add,reg21,1),(store_add,reg22,reg20,4),(val_div,reg22,5),(val_max,reg22,1),
    text(s21,"all"),(try_begin,),(troop_slot_eq,P,FILTER,1),text(s21,"only"),(try_end,),
    (str_clear,s22),(try_begin,),(eq,reg20,0),text(s22,"empty"),(try_end,)]
rows=[]
for i in range(5):
    slot=ROWS+3*i
    listing+=[(try_begin,),get(":item",slot),(gt,":item",0),get(":mod",slot+2),
              (str_store_item_name,s30+i,":item"),call("status",":item")]+state(s35+i)+modifier(s40+i,":mod")+[(try_end,)]
    cond=gate+[(troop_slot_ge,P,slot,1)]
    select=cond+[get(":item",slot),get(":pos",slot+1),get(":mod",slot+2),
        put(SELECT,":item"),put(SAMPLE,":pos"),put(MOD,":mod")]+price+[put(QUOTE,":price"),jump("detail")]
    rows.append(button("row%d"%i,"{s%d} {s%d}   {s%d}"%(40+i,30+i,35+i),select,cond))
prev=gate+[(troop_slot_ge,P,START,5)]
more=gate+[get(":start",START),(val_add,":start",5),get(":total",TOTAL),(lt,":start",":total")]
rows+=[button("prev","Previous",prev+[get(":start",START),(val_sub,":start",5),put(START,":start"),jump("list")],prev),
       button("next","Next",more+[put(START,":start"),jump("list")],more),
       button("filter","All / Locked",gate+[get(":f",FILTER),(store_sub,":f",1,":f"),put(FILTER,":f"),put(START,0),jump("list")],gate+[(neg|troop_slot_eq,P,GROUP,0)]),
       back("list_back","home")]
menus.append(menu("list","{s20}   {s21}   {reg20} items   Page {reg21} / {reg22}^{s22}",listing,rows))
detail=[get(":item",SELECT),get(":mod",MOD),get(reg20,QUOTE),get(reg21,SAMPLE),(val_sub,reg21,9),
    (store_troop_gold,reg22,P),(str_store_item_name,s20,":item"),call("status",":item")]+state(s21)+modifier(s22,":mod")+[
    (str_clear,s23),(assign,":mask",0),(try_begin,),(eq,reg1,SPECIAL),text(s23,"special"),
    (else_try,),(eq,reg1,COMMON),text(s23,"common"),(else_try,),(eq,reg1,DARK),text(s23,"dark"),
    (else_try,),(assign,":mask",reg1),(try_end,)]+culture_names(":mask")+[
    (str_clear,s24),(try_begin,),(troop_slot_eq,P,GROUP,0),text(s24,"terms"),(else_try,),
    (eq,reg0,2),text(s24,"hint"),(try_end,)]
strings+=[("cc_arm_terms","Bag slot {reg21}. Consume this exact sample for free, or pay {reg20} denars to retain it. Cash {reg22}."),
          ("cc_arm_hint","Bring a sample in your backpack and open Research samples.")]
ready=gate+[(troop_slot_eq,P,GROUP,0),(troop_slot_ge,P,SAMPLE,10),get(":item",SELECT),call("status",":item"),(eq,reg0,2)]
menus.append(menu("detail","{s22} {s20}   {s21}^{s23} {s50} {s51} {s52} {s53} {s54} {s55}^^{s24}",detail,
    [button("keep","Pay and retain original",[call("research",1),jump("result")],ready+[get(":price",QUOTE),(store_troop_gold,":cash",P),(ge,":cash",":price")]),
     button("consume","Confirm consumption of this sample",[call("research",0),jump("result")],ready),
     back("detail_back","list")]))
menus.append(menu("result","{s60}",[],[back("result_back","list")]))
