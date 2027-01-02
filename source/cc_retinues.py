# ASCII, Python 2 module system. Nation, company, owners (0 ruler, -1 claimant),
# limits, label, variants and share of first variant (numerator, denominator).
companies = [
 (1,"lion",(0,),30,50,"Red Lions",("lion",),1,1),
 (1,"rose",(-1,),20,40,"White Roses",("rose_m","rose_f"),1,2),
 (1,"greywall",(3,15),20,40,"Greywall Guards",("greywall",),1,1),
 (1,"oak",(7,),15,30,"Oak Longbows",("oak",),1,1),
 (2,"mask",(0,),30,45,"Iron Masks",("mask",),1,1),
 (2,"nameless",(-1,),20,35,"Nameless",("nameless",),1,1),
 (2,"harbour",(3,15),25,40,"White Harbour Oathkeepers",("harbour",),1,1),
 (3,"cup",(0,),30,45,"Golden Cups",("cup_blade","cup_shield"),1,2),
 (3,"survey",(-1,),25,40,"Surveyors",("survey",),1,1),
 (3,"crescent",(2,14),20,35,"Crescent Hunters",("crescent",),1,1),
 (3,"foot",(4,16),15,30,"Dismounted",("foot",),1,1),
 (4,"blood",(0,),30,45,"Bloodsworn",("blood",),1,1),
 (4,"ink",(-1,),25,40,"Inkfingers",("ink",),1,1),
 (4,"oar",(3,15),20,40,"Broken Oars",("oar",),1,1),
 (4,"whale",(9,),15,30,"Whalers",("whale",),1,1),
 (5,"hedge",(0,),35,55,"Iron Hedge",("hedge",),1,1),
 (5,"sheath",(-1,),20,40,"Empty Scabbards",("sheath",),1,1),
 (5,"scale",(5,17),20,40,"Iron Scales",("scale",),1,1),
 (5,"valley",(8,20),10,20,"Green Vale Knights",("valley",),1,1),
 (6,"darklamp",(0,),30,45,"Lamp Snuffers",("snuff_hammer","snuff_shield"),2,3),
 (6,"lamp",(-1,),20,35,"Lamplighters",("lamp_m","lamp_f"),1,2),
 (6,"gate",(3,15),25,40,"Bronze Gate",("gate_shield","gate_blade"),2,5),
]

def shares(total,num,den):
    return (total*num+den//2)//den

def mixed_cheats():
    from header_operations import eq, this_or_next, party_add_members, str_store_string, else_try
    from header_common import s1
    ops=[]
    for nation,key,owners,low,high,title,units,num,den in companies:
        if len(units)==2:
            first=shares(20,num,den)
            a,b=["trp_cc_"+x for x in units]
            ops.extend([(this_or_next|eq,":selected_troop",a),(eq,":selected_troop",b),
                        (party_add_members,"p_main_party",a,first),(party_add_members,"p_main_party",b,20-first),
                        (str_store_string,s1,"str_cc_"+key+"_pair"),(else_try,)])
    return ops
