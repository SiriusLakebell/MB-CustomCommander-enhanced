"""One player compact, bound to the ruler and to a particular league."""
from cc_crisis import *

PRESTIGE = 1550  # per sovereign, distinct from vassal credit
P = "trp_player"
STATE, SIDE, HEIR, LIEGE_ID, SESSION, OFFER, TARGET, SENT, COUNTER, NOTICE, GRANT, PATRON, EXPIRY, INJURY, INJURY_DAY, INJURY_KING, RESPONSE, COST, VERDICT, DUE = range(1551,1571)
IDLE, LETTER, SWORN, FIGHTING, CROWNED, BROKEN, CLOSED, LOYALIST, CONFLICT = range(9)
TAX, PAY, PRIORITY = 1,2,3
vassal = [(is_between, "$players_kingdom", commom_kingdoms_begin, commom_kingdoms_end),
          (eq, "$player_has_homage", 1), (le, "$supported_pretender", 0)]
contract_scripts = [
 ("cc_compact", [
    (store_script_param, ":reb", 1),
    (store_script_param, ":offer", 2),
    (store_script_param, ":target", 3),
    (store_add, ":realm", ":reb", num_kingdoms),
    (faction_get_slot, ":king", ":realm", slot_faction_leader),
    (faction_get_slot, ":heir", ":reb", slot_faction_leader),
    (faction_get_slot, ":session", ":reb", START),
    (store_current_day, ":day"),
    (troop_set_slot, P, STATE, LETTER), (troop_set_slot, P, SIDE, ":reb"),
    (troop_set_slot, P, HEIR, ":heir"), (troop_set_slot, P, LIEGE_ID, ":king"),
    (troop_set_slot, P, SESSION, ":session"), (troop_set_slot, P, SENT, ":day"),
    (troop_set_slot, P, OFFER, ":offer"), (troop_set_slot, P, TARGET, ":target"),
    (troop_set_slot, P, COUNTER, 0), (troop_set_slot, P, NOTICE, 1),
    (troop_set_slot, P, RESPONSE, 0), (troop_set_slot, P, VERDICT, 0),
    (troop_set_slot, P, DUE, 0),
 ]),
 ("cc_still_valid", [
    (assign, reg0, 0),
    (try_begin,),
 ] + vassal + [
      (troop_get_slot, ":reb", P, SIDE),
      (store_sub, ":expected", "$players_kingdom", num_kingdoms), (eq, ":expected", ":reb"),
      (faction_get_slot, ":session", ":reb", START), (gt, ":session", 0),
      (troop_slot_eq, P, SESSION, ":session"),
      (faction_get_slot, ":heir", ":reb", slot_faction_leader), (troop_slot_eq, P, HEIR, ":heir"),
      (faction_get_slot, ":king", "$players_kingdom", slot_faction_leader),
      (troop_slot_eq, P, LIEGE_ID, ":king"), (assign, reg0, 1),
    (try_end,),
 ]),
 ("cc_wronged", [
    (store_script_param, ":center", 1),
    (store_current_day, ":day"),
    (faction_get_slot, ":king", "$players_kingdom", slot_faction_leader),
    (troop_set_slot, P, INJURY, ":center"), (troop_set_slot, P, INJURY_DAY, ":day"),
    (troop_set_slot, P, INJURY_KING, ":king"),
 ]),
]

debug = [(ge, "$cheat_mode", 1)]
back = [(jump_to_menu, "mnu_cc_lab")]
lab = []
for i in range(1,7):
    realm = "fac_kingdom_%d"%i
    lab.append(("cc_join%d"%i, debug+[(le, "$players_kingdom", 0), (le, "$supported_pretender", 0),
        (faction_slot_eq, realm, slot_faction_state, sfs_active),
        (str_store_faction_name, s1, realm)], "Swear fealty to {s1}.",
        [(call_script, "script_player_join_faction", realm), (assign, "$player_has_homage", 1)] + back))
for key,delta in [('raise',30),('lower',-30)]:
    lab.append(("cc_"+key,debug+vassal, "Change royal relation by %+d."%delta, [
        (faction_get_slot, ":king", "$players_kingdom", slot_faction_leader),
        (call_script, "script_change_player_relation_with_troop", ":king", delta)] + back))
lab.append(("cc_injury",debug+vassal,"Record a disputed stronghold.", [
    (assign, ":chosen", -1),
    (try_for_range, ":p", walled_centers_begin, walled_centers_end),
      (eq, ":chosen", -1), (store_faction_of_party, ":f", ":p"), (eq, ":f", "$players_kingdom"),
      (party_slot_ge, ":p", slot_town_lord, 1), (assign, ":chosen", ":p"),
    (try_end,),
    (call_script, "script_cc_wronged", ":chosen")] + back))
lab.append(("cc_lab_back", [], "Back.", [(jump_to_menu, "mnu_camp_cheat")]))
contract_menus = [
 ("cc_lab",0,"Test save only. Day {reg40}. Pact {reg41}, privilege {reg42}.^King / claimant credibility {reg43} / {reg44}. Relation {reg45}.^Disputed fief: {s3}.","none",[
   (store_current_day, reg(40)), (troop_get_slot, reg(41), P, STATE), (troop_get_slot, reg(42), P, GRANT),
   (assign, reg(43), 0), (assign, reg(44), 0), (assign, reg(45), 0),
   (str_clear, s3), (troop_get_slot, ":p", P, INJURY),
   (try_begin,), (is_between, ":p", walled_centers_begin, walled_centers_end), (str_store_party_name, s3, ":p"), (try_end,),
   (try_begin,),
     (is_between, "$players_kingdom", commom_kingdoms_begin, commom_kingdoms_end),
     (store_sub, ":reb", "$players_kingdom", num_kingdoms),
     (faction_get_slot, ":king", "$players_kingdom", slot_faction_leader),
     (faction_get_slot, ":heir", ":reb", slot_faction_leader),
     (troop_get_slot, reg(43), ":king", PRESTIGE), (troop_get_slot, reg(44), ":heir", PRESTIGE),
     (troop_get_slot, reg(45), ":king", slot_troop_player_relation),
   (try_end,),
 ],lab),
]
