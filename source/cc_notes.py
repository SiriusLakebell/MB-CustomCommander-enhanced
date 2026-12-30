"""Filter the existing engine notebook for one visit."""
from header_operations import *
from header_common import *
from module_constants import *

P = "trp_player"
KIND, REALM, TIER, ACTIVE, KNOWN = range(1683,1688)
def put(i,v): return (troop_set_slot,P,i,v)
def get(v,i): return (troop_get_slot,v,P,i)
def eqs(i,v): return (troop_slot_eq,P,i,v)
def go(key="filter"): return (jump_to_menu,"mnu_cc_notes_"+key)
def invoke(mode): return (call_script,"script_cc_notes_scan",mode)

# mode 0 counts without touching note flags, 1 applies, 2 restores.
scan = [(store_script_param,":mode",1),get(":kind",KIND),get(":realm",REALM),get(":tier",TIER),
    (try_begin,),(eq,":mode",2),get(":kind",ACTIVE),(assign,":realm",-1),(assign,":tier",0),(try_end,),
    (assign,":n",0),(assign,":first",-1),(assign,":grade",0),
    (try_begin,),(eq,":kind",1),
      (store_sub,":start",companions_begin,1),
      (try_for_range,":id",":start",heroes_end),
        (assign,":who",":id"),
        (try_begin,),(eq,":id",":start"),(assign,":who",P),(try_end,),
        (neq,":who","trp_knight_1_1_wife"),
        # Do not expose unrecruited companions. Existing saves have no KNOWN flag.
        (this_or_next|eq,":who",P),
        (this_or_next|ge,":who",kings_begin),
        (this_or_next|troop_slot_eq,":who",KNOWN,1),
        (this_or_next|troop_slot_eq,":who",slot_troop_occupation,slto_player_companion),
        (this_or_next|troop_slot_eq,":who",slot_troop_occupation,slto_kingdom_hero),
        (troop_slot_ge,":who",slot_troop_playerparty_history,1),
        (store_faction_of_troop,":side",":who"),
        (try_begin,),
          (this_or_next|eq,":who",P),(troop_slot_eq,":who",slot_troop_occupation,slto_player_companion),
          (assign,":side","$players_kingdom"),
        (try_end,),
]
def match(show,obj):
    return [
        (try_begin,),(neg|is_between,":side",kingdoms_begin,kingdoms_end),(assign,":side",0),(try_end,),
        (assign,":yes",0),
        (try_begin,),
          (this_or_next|eq,":realm",-1),(eq,":side",":realm"),
          (this_or_next|eq,":kind",1),(this_or_next|eq,":tier",0),(eq,":grade",":tier"),
          (assign,":yes",1),(val_add,":n",1),
          (lt,":first",0),(assign,":first",obj),
        (try_end,),
        (gt,":mode",0),(show,obj,":yes"),
        (try_end,),
    ]

scan += match(troop_set_note_available,":who")+[
    (else_try,),(eq,":kind",3),
      (try_for_range,":place",centers_begin,centers_end),
        (store_faction_of_party,":side",":place"),
        (try_begin,),(lt,":place",towns_end),(assign,":grade",1),
        (else_try,),(lt,":place",castles_end),(assign,":grade",2),
        (else_try,),(assign,":grade",3),(try_end,),
]+match(party_set_note_available,":place")+[
    (try_end,),
    (try_begin,),(eq,":mode",1),put(ACTIVE,":kind"),
    (else_try,),(eq,":mode",2),put(ACTIVE,0),(try_end,),
    (assign,reg0,":n"),(assign,reg1,":first"),
]
notes_scripts = [("cc_notes_scan",scan)]
restore = [(troop_slot_ge,P,ACTIVE,1),invoke(2)]
notes_trigger = (0,[(troop_slot_ge,P,ACTIVE,1),(map_free,),invoke(2)])
notes_option = ("cc_notes_open",[],"Filter records",[
    put(KIND,1),put(REALM,-1),put(TIER,0),go()])
notes_strings = [("cc_notes_"+k,v) for k,v in [
    ("all","All factions"),("other","Unaffiliated"),("people","Characters"),
    ("any","All places"),("town","Towns"),("castle","Castles"),("village","Villages")]]
load = [(try_begin,)]+restore+[(try_end,),invoke(0),(assign,reg(40),reg0),
    get(":f",REALM),(try_begin,),(eq,":f",-1),(str_store_string,s1,"str_cc_notes_all"),
    (else_try,),(eq,":f",0),(str_store_string,s1,"str_cc_notes_other"),
    (else_try,),(str_store_faction_name,s1,":f"),(try_end,),
    (try_begin,),eqs(KIND,1),(str_store_string,s2,"str_cc_notes_people"),
    (else_try,),get(":grade",TIER),(val_add,":grade","str_cc_notes_any"),(str_store_string,s2,":grade"),(try_end,)]
choices = [
    ("cc_notes_view",[(gt,reg(40),0)],"Open {s2} ({reg40})",[
       invoke(1),get(":kind",KIND),(try_begin,),(ge,reg1,0),(change_screen_notes,":kind",reg1),
       (else_try,),invoke(2),go(),(try_end,)]),
    ("cc_notes_side",[],"Choose faction",[go("realm")]),
    ("cc_notes_people",[eqs(KIND,3)],"Characters",[put(KIND,1),go()]),
]
for i,key in enumerate(["All places","Towns","Castles","Villages"]):
    choices.append(("cc_notes_kind%d"%i,[],key,[put(KIND,3),put(TIER,i),go()]))
choices += [("cc_notes_reset",[],"Clear filters",[put(REALM,-1),put(TIER,0),go()]),
            ("cc_notes_exit",[],"Back to reports",[(jump_to_menu,"mnu_reports")])]
notes_menus = [("cc_notes_filter",0,
    "Records   {s2}^Faction: {s1}    Matches: {reg40}^Choose a faction and category. The full list returns on the world map.",
    "none",load,choices)]
for extra in [False,True]:
    options=[]
    if not extra:
        options.append(("cc_notes_all",[],"All factions",[put(REALM,-1),go()]))
    for i in range(1,7):
        faction = "fac_kingdom_%d"%i + ("_noble_rebels" if extra else "")
        options.append(("cc_notes_"+("reb" if extra else "realm")+str(i),
                        [(str_store_faction_name,s3,faction)],"{s3}",[put(REALM,faction),go()]))
    if extra:
        options.append(("cc_notes_other",[],"Other factions and unaffiliated",[put(REALM,0),go()]))
    else:
        options += [("cc_notes_player",[],"Player kingdom",[put(REALM,"fac_player_supporters_faction"),go()]),
                    ("cc_notes_more",[],"Rebels and others",[go("extra")])]
    key="extra" if extra else "realm"
    options.append(("cc_notes_back_"+key,[],"Back",[go("realm" if extra else "filter")]))
    notes_menus.append(("cc_notes_"+key,0,"Choose faction","none",[],options))
