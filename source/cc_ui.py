"""Navigation layer. Keep the original option checks, actions and menu IDs."""
from header_operations import *
from header_triggers import key_left_shift
from cc_notes import notes_menus, notes_option, restore

def link(key, label, target):
    return ("cc_ui_"+key, [], label, [(jump_to_menu,"mnu_"+target)])

def guide(key,source):
    return ("cc_ui_"+key,[],"Interface guide",[(troop_set_slot,"trp_player",1682,source),(jump_to_menu,"mnu_cc_ui_guide")])

def install(menus):
    next(m for m in menus if m[0]=="reports")[4].extend([(try_begin,)]+restore+[(try_end,)])
    index = dict((m[0],m[5]) for m in menus)
    reports, camp = index["reports"], index["camp"]
    def take(items,key):
        for i,item in enumerate(items):
            if item[0] == key:
                return items.pop(i)
        raise ValueError("Missing option "+key)
    def section(key,title,ids):
        options = [take(reports,k) for k in ids]
        options.append(link(key+"_back","Back to reports","reports"))
        menus.append(("cc_ui_"+key,0,title,"none",[],options))

    section("party","Character and company",["view_character_report","view_party_size_and_morale_report",
            "view_npc_mission_report","view_relations_report"])
    section("atlas","Maps and reference",["action_view_world_map","action_view_troop_trees","action_view_all_items"])
    order = [take(reports,k) for k in ("cc_politics","cc_merit","cc_royal_open","cc_read","view_weekly_budget_report")]
    order += [notes_option,link("party","Character and company","cc_ui_party"),link("atlas","Maps and reference","cc_ui_atlas"),
              guide("guide",0)]
    exit_report = take(reports,"resume_travelling")
    reports[:] = order + reports + [exit_report]

    order = [take(camp,k) for k in ("camp_wait_here","camp_recruit_prisoners","camp_manage_inventory",
                                    "camp_manage_bookcase","cc_land_open","camp_mod_opition","camp_action")]
    order.append(guide("camp_help",1))
    camp[:] = order + camp
    # Retain diagnostics for disposable saves only. Press Shift when entering the parent screen.
    hidden = set(["cc_lab_open","cc_test_camp","cc_skip_test","cc_fc_test","cc_visit_open",
                  "status_check","cheat_faction_orders"])
    for menu in menus:
        for i,item in enumerate(menu[5]):
            if item[0] in hidden:
                menu[5][i]=(item[0],[(ge,"$cheat_mode",1),(key_is_down,key_left_shift)]+item[1],item[2],item[3])
    pages = [
        ("guide","Interface guide^Reports: politics, service, crown and budget.^Camp: rest, prisoners, inventory, books and exchanges.^Choose a topic below."),
        ("realm","Realm reports^Political report: rulers, lords, changes, land, unrest and restoration.^Click colored entries for details. Choose a lord for their history.^Fief construction lists works and lets monarchs issue orders."),
        ("crown","The crown^Royal privileges appear for sworn vassals of the six realms.^First town: 550 renown, 30 relation, 21 days and 80 unspent merit.^Wait for a conquest or call volunteers. Approach within 3 to march.^Royal correspondence appears when available."),
        ("trade","Exchange fiefs^Camp, then exchange fiefs. Offer the same type within your realm.^Positive quotes cost money. A negative quote may be paid only in part.^Sieges and cooldowns block exchange. Both holdings lock for 30 days.^Garrison and contents move. Buildings and dependent villages stay."),
        ("travel","Party and travel^Character and company: morale, limits, companions and relations.^Maps and reference: world map, troop trees and equipment.^Camp: options, faction colors, import, export and retirement."),
    ]
    for key,body in pages:
        if key=="guide":
            options=[link("topic_"+k,t,"cc_ui_"+k) for k,t in
                     [("realm","Politics and reports"),("crown","Crown and first town"),
                      ("trade","Exchange rules"),("travel","Party and camp")]]
            options += [("cc_ui_reports",[(troop_slot_eq,"trp_player",1682,0)],"Back to reports",[(jump_to_menu,"mnu_reports")]),
                        ("cc_ui_camp",[(troop_slot_eq,"trp_player",1682,1)],"Back to camp",[(jump_to_menu,"mnu_camp")]),
                        ("cc_ui_exit",[],"Return to map",[(change_screen_return,)])]
        else:
            options=[link(key+"_back","Back to guide","cc_ui_guide")]
        menus.append(("cc_ui_"+key,0,body,"none",[],options))
    menus.extend(notes_menus)
