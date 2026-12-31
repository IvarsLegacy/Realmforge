"""Bug fixes for Conquest of Skyrim scripts (Realmforge fix pass, 27.12.2026).
Each fix is a literal text replacement on the untouched upstream source; port_cos.py applies them (exactly one hit
each, or the build stops). Findings and reasoning: analysis/review_out_menus.md (F.., L.. numbers below).
"""

FIXES = {}


PLUGIN = 'Realmforge - Conquest.esp'  # released name; conquerskyrim.esp until 27.12.


def cos_forms(text):
    """Game.GetFormFromFile(x, "@PLUGIN@") -> Realmforge.CoSForm(x): the DLL finds the Conquest plugin under its new
    and its old name, so the same scripts work before and after a DynDOLOD rebuild."""
    import re
    text = re.sub(r'Game\.GetFormFromFile\(([^,()]+), "@PLUGIN@"\)', r'Realmforge.CoSForm(\1)', text)
    if '@PLUGIN@' in text:
        raise SystemExit('@PLUGIN@ left over: ' + text[:200])
    return text


def fix(script, why, old, new, count=1):
    FIXES.setdefault(script, {'why': [], 'edits': [], 'append': ''})
    if why not in FIXES[script]['why']:
        FIXES[script]['why'].append(why)
    if old is None:  # append new functions at the end of the script
        FIXES[script]['append'] += cos_forms(new) + '\n'
    else:
        FIXES[script]['edits'].append((old, cos_forms(new), count))


TREASURY_HELPERS = '''
; Realmforge: the old economy quest (CS_EconomyUpdater) is gone in this CoS version; money and materials now live
; in the player faction's storages (CS_FactionPlayer, REFR 053E221D), as in CS_ResourceBarrelScript.
CS_FactionManagementEconomy Function RF_PlayerFaction()
    return Game.GetFormFromFile(0x003E221D, "@PLUGIN@") as CS_FactionManagementEconomy
EndFunction

Function RF_AddTreasuryGold(int amount)
    CS_FactionManagementEconomy pf = RF_PlayerFaction()
    if pf && pf.StorageTreasury && amount > 0
        pf.StorageTreasury.AddItem(Game.GetForm(0x0000000F), amount)
    endif
EndFunction
'''


# ------------------------------------------------------------------------------------------- faction report
R = 'CS_FactionManagementReport'
fix(R, 'F21/F22 Vassals: "Back" was index 4 (does not exist), it is 2; "Minor Factions" (placeholder) now says so',
    '''    if Response == 0
        MenuDiplomacyVassalsHolds()
    elseif Response == 4
        MenuDiplomacy()
    endif''',
    '''    if Response == 0
        MenuDiplomacyVassalsHolds()
    elseif Response == 1
        Debug.Notification("No minor factions yet.")
        MenuDiplomacyVassals()
    elseif Response == 2
        MenuDiplomacy()
    endif''')
fix(R, 'F17 Diplomacy: "Owning Faction" did nothing, now opens the overlord\'s report',
    '''    elseif Response == 2
        MenuDiplomacyTradeAgreements()
    elseif Response == 4
        MenuStart(FactionManagementActivator)
    endif''',
    '''    elseif Response == 2
        MenuDiplomacyTradeAgreements()
    elseif Response == 3 && OwnershipScript.FactionOwnerActivator
        MenuStart(OwnershipScript.FactionOwnerActivator)
    elseif Response == 4
        MenuStart(FactionManagementActivator)
    endif''')
fix(R, 'F19/F20 Trade agreements: "Done" reopened the agreement list, now it closes',
    '''        TradeAgreementNum = Response
        MenuTradeAgreement()
        MenuDiplomacyTradeAgreements()''',
    '''        TradeAgreementNum = Response
        RF_MenuDone = false
        MenuTradeAgreement()
        if !RF_MenuDone
            MenuDiplomacyTradeAgreements()
        endif''')
fix(R, 'F19/F20', '''        MenuTradeAgreementImportsList((TradeAgreementFaction as CS_ManagementReserves).JewelryReserves, (PlayerFactionActivator.GetRef() as CS_ManagementReserves).JewelryReserves)
    elseif Response == 5
        MenuTradeAgreement()
    endif''', '''        MenuTradeAgreementImportsList((TradeAgreementFaction as CS_ManagementReserves).JewelryReserves, (PlayerFactionActivator.GetRef() as CS_ManagementReserves).JewelryReserves)
    elseif Response == 5
        MenuTradeAgreement()
    elseif Response == 6
        RF_MenuDone = true
    endif''')
fix(R, 'F19/F20', '''        MenuTradeAgreementExportsList((TradeAgreementFaction as CS_ManagementReserves).JewelryReserves, (PlayerFactionActivator.GetRef() as CS_ManagementReserves).JewelryReserves)
    elseif Response == 5
        MenuTradeAgreement()
    endif''', '''        MenuTradeAgreementExportsList((TradeAgreementFaction as CS_ManagementReserves).JewelryReserves, (PlayerFactionActivator.GetRef() as CS_ManagementReserves).JewelryReserves)
    elseif Response == 5
        MenuTradeAgreement()
    elseif Response == 6
        RF_MenuDone = true
    endif''')
fix(R, 'F19/F20', 'Function MenuStart(ObjectReference FactionManagement=None, int Response = 0)\n',
    'bool RF_MenuDone = false ; Realmforge: "Done" pressed deep in the trade agreement menus\n\n'
    'Function MenuStart(ObjectReference FactionManagement=None, int Response = 0)\n')
fix(R, 'L11 Start menu: "Intelligence" did nothing, now opens the intelligence report',
    '''    if Response == 0
        MenuDiplomacy()
    elseif Response == 2
        MenuMilitary()''',
    '''    if Response == 0
        MenuDiplomacy()
    elseif Response == 1
        CS_IntelReportScript rfIntel = Quest.GetQuest("CS_IntelReport") as CS_IntelReportScript
        if rfIntel
            if !rfIntel.IsRunning()
                rfIntel.Start()
            endif
            rfIntel.MenuStart()
        endif
        MenuStart(FactionManagementActivator)
    elseif Response == 2
        MenuMilitary()''')
fix(R, 'L12 Holdings: "Back" opened the debug text field "Enter citynum"',
    '''        MenuHoldingsSettlements()
    elseif Response == 2
        MenuStart()
    endif''',
    '''        MenuHoldingsSettlements()
    elseif Response == 2
        MenuStart(FactionManagementActivator)
    endif''')
fix(R, 'L12 no debug text field at all: no activator means the player faction',
    '''        int factionnum = ((self as Form) as UILIB_1).ShowTextInput(asTitle="Enter citynum") as int  ;DELETE WHEN DONE''',
    '''        int factionnum = -3 ; Realmforge: was a debug text input ("Enter citynum")''')
fix(R, 'F27 Equipment: "Mages" and "Grand Army Commanders" did nothing',
    '''    elseif Response == 4
        MenuMilitaryEquipmentCommander(2)
    elseif Response == 6
        MenuMilitary()''',
    '''    elseif Response == 1
        Debug.Notification("Mage troops wear the robes of their school.")
        MenuMilitaryEquipment()
    elseif Response == 4
        MenuMilitaryEquipmentCommander(2)
    elseif Response == 5
        MenuMilitaryEquipmentCommander(3)
    elseif Response == 6
        MenuMilitary()''')
fix(R, 'L14 Troop types: "Back" jumped two levels up',
    '''        MenuMilitaryEquipmentTroop(Response)
    elseif Response == 4
        MenuMilitary()''',
    '''        MenuMilitaryEquipmentTroop(Response)
    elseif Response == 4
        MenuMilitaryEquipment()''')
fix(R, 'L13 Custom equipment went to the wrong troop type / commander rank (passed Response instead of the type)',
    '        GetTroopEquipment(Response', '        GetTroopEquipment(trooptype', 3)
fix(R, 'L13', '        GetCommanderEquipment(Response', '        GetCommanderEquipment(unittype', 3)
fix(R, 'L15 Military: "Training" did nothing; armies/divisions opened a regiment of the same list index',
    '''    elseif Response == 3
        MenuMilitaryEquipment()
    elseif Response == 5''',
    '''    elseif Response == 3
        MenuMilitaryEquipment()
    elseif Response == 4
        Debug.Notification("Training is not available yet.")
        MenuMilitary()
    elseif Response == 5''')
fix(R, 'L15', '''    elseif Response < NumUnits
        ObjectReference CityManagementActivator = (MilitaryScript.Regiments[Response] as CS_RegimentScript).CityManagementActivator.GetRef()''',
    '''    elseif Response < NumUnits && unittype != 2
        MenuMilitaryUnit(unittype) ; Realmforge: armies and divisions have no regiment report (was: wrong regiment)
    elseif Response < NumUnits
        ObjectReference CityManagementActivator = (MilitaryScript.Regiments[Response] as CS_RegimentScript).CityManagementActivator.GetRef()''')
fix(R, 'L16 Line of succession: "Back" closed everything',
    '''    Response = (CS_FactionManagementReportMenuGovernmentLoS.GetAt(numsuccession) as Message).show()
EndFunction''',
    '''    Response = (CS_FactionManagementReportMenuGovernmentLoS.GetAt(numsuccession) as Message).show()
    MenuGovernment()
EndFunction''')

# ------------------------------------------------------------------------------------------- intelligence report
I = 'CS_IntelReportScript'
fix(I, 'L18 Villages: "Minor Cities" reopened the village menu',
    '''        MenuStart()
    elseif Response == 7
        MenuStartVillages()''',
    '''        MenuStart()
    elseif Response == 7
        MenuStartMinorCities()''')
fix(I, 'F32 Spy network: "Done" reopened the city menu',
    '''        TreasuryPerDay.Mod(-10000)
    endif
    MenuCity(citynum)''',
    '''        TreasuryPerDay.Mod(-10000)
    endif
    if Response != 4
        MenuCity(citynum)
    endif''')
fix(I, 'F32/L19 Kidnap: "Done" reopened the mission menu; Stormcloak cities and empty slots kidnapped nobody or an old target',
    '''    if Response < 5 
        IntelCityLoc.SetKeywordData(SpyNetworkMission, 6)
        CS_StoryKidnapping.SendStoryEvent(akLoc = IntelCityVanilla, akRef1 = KidnapTargets[Response].GetActorRef())
    else
        MenuCityMission(citynum)
    endif''',
    '''    if Response < 5 && Response < KidnapTargets.Length && KidnapTargets[Response].GetActorRef()
        IntelCityLoc.SetKeywordData(SpyNetworkMission, 6)
        CS_StoryKidnapping.SendStoryEvent(akLoc = IntelCityVanilla, akRef1 = KidnapTargets[Response].GetActorRef())
    elseif Response < 5
        Debug.Notification("There is no one to kidnap there.")
        MenuCityMissionKidnap(citynum)
    elseif Response == 5
        MenuCityMission(citynum)
    endif''')
fix(I, 'L19', '''Function GetKidnapTargets(int citynum)
    if (AllHoldings.GetAt(citynum) as GlobalVariable).GetValue() == 11''',
    '''Function GetKidnapTargets(int citynum)
    int rfK = 0
    while rfK < KidnapTargets.Length
        KidnapTargets[rfK].Clear()
        rfK += 1
    endwhile
    if (AllHoldings.GetAt(citynum) as GlobalVariable).GetValue() == 12 ; Realmforge: Stormcloak cities too
        if (GovPositions.JarlsSons[citynum] as Actor) && !(GovPositions.JarlsSons[citynum] as Actor).IsInFaction(KidnappedFaction)
            KidnapTargets[0].ForceRefTo(GovPositions.JarlsSons[citynum])
        endif
        if (GovPositions.StewardsSons[citynum] as Actor) && !(GovPositions.StewardsSons[citynum] as Actor).IsInFaction(KidnappedFaction)
            KidnapTargets[1].ForceRefTo(GovPositions.StewardsSons[citynum])
        endif
        if (GovPositions.HousecarlsSons[citynum] as Actor) && !(GovPositions.HousecarlsSons[citynum] as Actor).IsInFaction(KidnappedFaction)
            KidnapTargets[2].ForceRefTo(GovPositions.HousecarlsSons[citynum])
        endif
    endif
    if (AllHoldings.GetAt(citynum) as GlobalVariable).GetValue() == 11''')

# ------------------------------------------------------------------------------------------- invasion planning
A = 'CS_AttackPlanningNewScript'
fix(A, 'L1 Armies 6-10 added the troop count of the wrong army',
    '''            InvasionCommanders[ChosenArmies] = Commanders[Response + 4].GetActorRef()
            CS_ArmyTroopDeath ArmyScript = (CommanderScript.ArmyQuests.GetAt(CommanderScript.GetCommanderArmyNum(Commanders[Response].GetActorRef())) as Quest) as CS_ArmyTroopDeath''',
    '''            InvasionCommanders[ChosenArmies] = Commanders[Response + 4].GetActorRef()
            CS_ArmyTroopDeath ArmyScript = (CommanderScript.ArmyQuests.GetAt(CommanderScript.GetCommanderArmyNum(Commanders[Response + 4].GetActorRef())) as Quest) as CS_ArmyTroopDeath''')
fix(A, 'L2 Small cities: "Remove Catapult" ended the whole invasion planning',
    '''                UpdateCurrentInstanceGlobal(CatapultsAvailable)
            elseif Response == 2
                InvasionStartMenu()''',
    '''                UpdateCurrentInstanceGlobal(CatapultsAvailable)
                InvasionSiegeMenu()
            elseif Response == 2
                InvasionStartMenu()''')
fix(A, 'L3 A new plan kept the armies, battle plan and double attack of the last invasion',
    '''        InvasionCommanders[i] = None
        i += 1
    endwhile
    ChosenArmies = 0
    AvailableArmies = 0''',
    '''        InvasionCommanders[i] = None
        i += 1
    endwhile
    ChosenArmies = 0
    AvailableArmies = 0
    ; Realmforge: forget the last invasion's choices (they survive quest stop/start)
    AttackArmy1 = false
    AttackArmy2 = false
    AttackArmy3 = false
    AttackArmy4 = false
    AttackArmy5 = false
    AttackArmy6 = false
    AttackArmy7 = false
    AttackArmy8 = false
    AttackArmy9 = false
    AttackArmy10 = false
    HasPlan = false
    DoubleAttack = false
    NorthEntrance = false
    SouthEntrance = false
    EastEntrance = false
    WestEntrance = false
    NorthSouthEntrance = false
    EastWestEntrance = false''')

# cheat menu: not fixed. Its holding transfer calls CS_TransferOwnershipScript functions that are missing in the
# shipped .pex too (the script is empty), so the debug menu cannot work either way; left as shipped.

# ------------------------------------------------------------------------------------------- races and genders
fix('CS_ChooseTroopRacesScript', 'T1 (Spieltest) Neue Spielerfraktion: AllowedRaces/AllowedRacesSettlers sind None, weil SetUp() nie laeuft -> Rasse hinzufuegen tut nichts',
    """    EconomyScript = FactionManagementActivator as CS_FactionManagementEconomy
    """,
    """    EconomyScript = FactionManagementActivator as CS_FactionManagementEconomy
    (Game.GetFormFromFile(0x00D6B243, "@PLUGIN@") as CS_EconomyUpdaterNewScript).RF_StartEconomy() ; T2, safe to repeat
    if EconomyScript.AllowedRaces.Length == 0
        EconomyScript.AllowedRaces = CS_CommonFunctions.GetNewIntArray(EconomyScript.CS_RacePresetsAllMale.GetSize())
    endif
    if EconomyScript.AllowedRacesSettlers.Length == 0
        EconomyScript.AllowedRacesSettlers = CS_CommonFunctions.GetNewIntArray(EconomyScript.CS_RacePresetsAllMale.GetSize())
    endif
    """)

fix('CS_ChooseTroopRacesScript', 'L7 Only the first gender global was ever reset (GetAt(0) instead of GetAt(i))',
    '        (AllowedGendersGlobals.GetAt(0) as GlobalVariable).SetValue(0)\n        AllowedGenders[i].ForceRefTo(NoneObject)',
    '        (AllowedGendersGlobals.GetAt(i) as GlobalVariable).SetValue(0)\n        AllowedGenders[i].ForceRefTo(NoneObject)')

# ------------------------------------------------------------------------------------------- economy start (Spieltest T2)
fix('CS_EconomyUpdaterNewScript', 'T2 (Spieltest) Nichts im Original startet CS_EconomyUpdaterNew, und CS_FactionActivatorsMajor bleibt leer (AddForm ist auskommentiert): '
    'die Wirtschaft aller Fraktionen blieb fuer immer "NotSetUp". Wird jetzt bei der Fraktionsgruendung (und in alten Spielstaenden am naechsten Tag) gestartet.',
    None,
    """
; Realmforge: starts the economy once the player has a faction. Safe to call more than once.
Function RF_StartEconomy()
    ObjectReference rf_player = Game.GetFormFromFile(0x003E221D, "@PLUGIN@") as ObjectReference
    if CS_FactionActivatorsMajor.Find(rf_player) < 0
        CS_FactionActivatorsMajor.AddForm(rf_player)
    endif
    int rf_i = 0
    while rf_i < FactionManagements.Length
        if FactionManagements[rf_i] && CS_FactionActivatorsMajor.Find(FactionManagements[rf_i]) < 0
            CS_FactionActivatorsMajor.AddForm(FactionManagements[rf_i])
        endif
        rf_i += 1
    endwhile
    if (rf_player as CS_FactionManagementMilitary).GetState() == ""
        (rf_player as CS_FactionManagementMilitary).SetUp()
    endif
    ; T3: the faction storages (treasury, food, materials, equipment) were never created in Current
    ; (SetUpStorage is commented out), so taxes, wages, trade and all treasury fixes had no container.
    RF_EnsureStorage(rf_player)
    rf_i = 0
    while rf_i < FactionManagements.Length
        RF_EnsureStorage(FactionManagements[rf_i])
        rf_i += 1
    endwhile
    rf_i = 0
    while rf_i < HoldManagements.Length
        RF_EnsureStorage(HoldManagements[rf_i])
        rf_i += 1
    endwhile
    if (rf_player as CS_FactionManagementEconomy).GetState() == "NotSetUp"
        (rf_player as CS_FactionManagementEconomy).RegisterForSingleUpdate(0.1)
        if !RF_FoundedReported
            RF_FoundedReported = true
            Realmforge.ReportAct("realm_founded", 1.0, None, None) ; Legende link (deed once, end of the founding)
        endif
    endif
    RF_EnsureCities()
    ; the quest is event scoped (Start() outside the story manager fails), so SetUp() runs from our own update
    if GetState() == ""
        GoToState("RF_Starting")
        RegisterForSingleUpdate(0.5)
    endif
EndFunction

Function RF_EnsureStorage(ObjectReference rf_faction)
    CS_FactionManagementEconomy rf_econ = rf_faction as CS_FactionManagementEconomy
    if !rf_econ
        return
    endif
    if !rf_econ.StorageTreasury
        rf_econ.StorageTreasury = rf_faction.PlaceAtMe(Game.GetFormFromFile(0x002990FA, "@PLUGIN@"))
    endif
    if !rf_econ.StorageFood
        rf_econ.StorageFood = rf_faction.PlaceAtMe(Game.GetFormFromFile(0x00284C23, "@PLUGIN@"))
    endif
    if !rf_econ.StorageMaterials
        rf_econ.StorageMaterials = rf_faction.PlaceAtMe(Game.GetFormFromFile(0x00284C24, "@PLUGIN@"))
    endif
    if !rf_econ.StorageEquipment
        rf_econ.StorageEquipment = rf_faction.PlaceAtMe(Game.GetFormFromFile(0x00284C25, "@PLUGIN@"))
    endif
EndFunction

; T8: a city only got its economy set up when the player claimed it with a banner (CS_ClaimAreaScript). Cities taken by
; battle, negotiation or at the start never did, so their storages stayed None and every daily pass logged errors.
; Starts the missing setups one after another. Returns true while any city is still setting up.
bool Function RF_EnsureCities()
    bool rf_busy = false
    int rf_i = 0
    float rf_delay = 0.5
    while rf_i < CityManagements.Length
        CS_CityManagementEconomy rf_city = CityManagements[rf_i] as CS_CityManagementEconomy
        if rf_city
            if rf_city.GetState() == "StartSetUp"
                rf_busy = true
            elseif !rf_city.StorageTax
                rf_city.GoToState("StartSetUp")
                rf_city.RegisterForSingleUpdate(rf_delay)
                rf_delay += 5.0
                rf_busy = true
            endif
        endif
        rf_i += 1
    endwhile
    return rf_busy
EndFunction

State RF_Starting
    Event OnUpdate()
        SetUp()
    EndEvent
EndState

; Realmforge: a save that founded its faction before this fix never started the economy
Function RF_EnsureEconomy()
    if (GetState() == "" || GetState() == "RF_Starting") && (Game.GetFormFromFile(0x0028B902, "@PLUGIN@") as GlobalVariable).GetValue() == 1
        RF_StartEconomy()
        if GetState() == "RF_Starting"
            RegisterForSingleUpdate(0.5) ; an update lost with an older save
        endif
    endif
EndFunction
""")

# T2: CS_StartUpScript is NOT recompiled: compiled from source, CS_FactionPlayer.Name resolved to None in the game test and
# the faction name prompt disappeared. The economy starts from the race menu at the end of the founding instead (and from
# RF_OnNewDay for old saves).

fix('CS_MessagingSystem', 'T5 (Spieltest) Antwort auf eine Botschaft: ohne Verwalter (Steward-Alias leer) brach OnUpdateGameTime mit "EvaluatePackage() on None" ab',
    '    Steward.GetActorRef().EvaluatePackage()\nEndEvent',
    '    if Steward.GetActorRef()\n        Steward.GetActorRef().EvaluatePackage()\n    endif\nEndEvent')

fix('CS_GovPosition', 'T7 (Spieltest) Stadtuebergabe ohne Verwalter/Hauskerl/Hofmagier: Recruit(None) wollte den Vanilla-Alias auf None zwingen (Fehler, Vanilla-Alias blieb sowieso)',
    '        VanillaPosition.GetOwningQuest().UnRegisterForUpdate()\n        VanillaPosition.ForceRefTo(NewActor)',
    '        if NewActor\n            VanillaPosition.GetOwningQuest().UnRegisterForUpdate()\n            VanillaPosition.ForceRefTo(NewActor)\n        endif')

# ------------------------------------------------------------------------------------------- laws
L = 'CS_LawMenuScript'
fix(L, 'L8 "Back" lost the chosen city: the next change applied to the whole faction',
    '''		LawMenuMilitaryConscription()
	elseif Response == 1
		LawMenuStart()''',
    '''		LawMenuMilitaryConscription()
	elseif Response == 1
		LawMenuStart(holding=holdingnum)''')
fix(L, 'L8', '''	elseif Response == PunishmentBarrels.GetSize()
		LawMenuStart()''', '''	elseif Response == PunishmentBarrels.GetSize()
		LawMenuStart(holding=holding)''')
fix(L, 'L9 "Cancel" in Illegal/Allowed/Required reopened the same menu',
    '''	elseif Response == ReligionChangeBarrels.GetSize() + 1
		LawMenuReligionChange(holding=holding)
	endif''',
    '''	endif''')
fix(L, 'L10 Daedra laws switched the statues of the last chosen Aedra god',
    '''	ChosenShrine = None
	Response = MenuReligion1.show()''',
    '''	ChosenShrine = None
	ChosenStatue = None
	Response = MenuReligion1.show()''')
for n in '345':
    fix(L, 'L10', f'''		LawAlias0.ForceRefTo(ReligionBarrels{n}.GetAt(Response - 1) as ObjectReference)
		LawMenuReligionChange(holding=holding)''', f'''		LawAlias0.ForceRefTo(ReligionBarrels{n}.GetAt(Response - 1) as ObjectReference)
		ChosenShrine = None ; Realmforge: no Daedra shrine/statue lists, do not touch the last Aedra's
		ChosenStatue = None
		LawMenuReligionChange(holding=holding)''')

# ------------------------------------------------------------------------------------------- treasury text
fix('CS_FactionEconomyReportScript', 'L20 Withdrawing said "Gold Added"',
    '            debug.notification(amounttoremove + " Gold Added")',
    '            debug.notification(amounttoremove + " Gold withdrawn")')

# ------------------------------------------------------------------------------------------- start book
fix('CS_StartFactionMenu', 'Nexus bug #1: the start question was shown while the book was still open (often lost); '
    'wait until the book closes, and never start twice',
    '''Function MenuStart(int Response = 0)
    Response = CS_StartFaction.show()
    if Response == 0
        CS_StartUp.Start()
    endif
endFunction''',
    '''Function MenuStart(int Response = 0)
    Utility.Wait(0.1) ; Realmforge: returns only after the book menu has closed, so the question is not lost
    if CS_StartUp.IsRunning()
        Debug.Notification("Your faction is already being founded.")
        return
    endif
    Response = CS_StartFaction.show()
    if Response == 0
        CS_StartUp.Start()
    endif
endFunction''')

# ------------------------------------------------------------------------------------------- building upgrades
B = 'CS_BuildingManagementMenu'
fix(B, 'L5/L6 Upgrades were free: a debug line forced CanConstruct = 1 and nothing was ever paid; cost list and '
    'material count used different indices; material refs with zero cost were never deleted',
    '''    CanConstruct = 1 ;DELETE WHEN DONE!!!!!!!!!!!!!
    Message ConstructionCostMessage''',
    '''    Message ConstructionCostMessage''')
fix(B, 'L5/L6', '''    ClearResourceMenu()
    
    if Response == 0
        return true''', '''    ClearResourceMenu()
    
    if Response == 0 && CanConstruct == 1
        RF_PayCosts()
        return true''')
fix(B, 'L5/L6', '''        int Amount = ConstructionCostScript.Amounts[i]*(BuildingScript.Level)
        if Amount > 0
            ResourceAmounts[nummaterials] = Amount
            Resources[nummaterials].ForceRefTo(MaterialRef)
            nummaterials += 1
        endif''', '''        int Amount = ConstructionCostScript.Amounts[i]*(BuildingScript.Level)
        if Amount > 0 && nummaterials < 4
            ResourceAmounts[nummaterials] = Amount
            RF_CostMaterials[nummaterials] = Materials.GetAt(i)
            Resources[nummaterials].ForceRefTo(MaterialRef)
            nummaterials += 1
        else
            MaterialRef.Delete() ; Realmforge: was left in the world
        endif''')
fix(B, 'L5/L6', '''    int i = 0
    while i < Materials.GetSize()
        Form Material = Materials.GetAt(i)
        MaterialAmounts[i] = PlayerRef.GetItemCount(Material) + CityStorage.GetItemCount(Material)''',
    '''    int i = 0
    while i < nummaterials ; Realmforge: same (packed) order as ResourceAmounts and the cost message
        Form Material = RF_CostMaterials[i]
        MaterialAmounts[i] = PlayerRef.GetItemCount(Material) + CityStorage.GetItemCount(Material)''')
fix(B, 'L5/L6', '''Function SetResourceConstructionCostMenu()
    FormList Materials = ConstructionCostScript.Materials
''', '''Form[] RF_CostMaterials ; Realmforge: material of each shown cost line

Function RF_PayCosts()
    ; Realmforge: take the shown costs, city storage first, then the player
    ObjectReference PlayerRef = Game.GetPlayer()
    ObjectReference CityStorage = (BuildingScript.City as CS_CityManagementEconomy).StorageMaterials
    int i = 0
    while i < nummaterials
        int need = ResourceAmounts[i]
        int fromCity = CityStorage.GetItemCount(RF_CostMaterials[i])
        if fromCity > need
            fromCity = need
        endif
        if fromCity > 0
            CityStorage.RemoveItem(RF_CostMaterials[i], fromCity)
        endif
        if need - fromCity > 0
            PlayerRef.RemoveItem(RF_CostMaterials[i], need - fromCity)
        endif
        i += 1
    endwhile
EndFunction

Function SetResourceConstructionCostMenu()
    FormList Materials = ConstructionCostScript.Materials
    RF_CostMaterials = new Form[4]
''')

S = 'CS_SettlementManagementScript'
fix(S, 'Settlement buildings: a debug line forced CanConstruct = 1, so a building could be bought without the materials',
    '''    CanConstruct = 1 ;DELETE WHEN DONE!!!!!!!!!!!!!
    Message ConstructionCostMessage''',
    '''    GetPlayerConstructionMaterials(Materials) ; Realmforge: sets CanConstruct (was forced to 1)
    Message ConstructionCostMessage''')
fix(S, 'Settlement buildings', '''    int[] PlayerConstructionMaterials = GetPlayerConstructionMaterials(Materials)
    
    CanConstruct = 1 ;DELETE WHEN DONE!!!!!!!!!!!!!
    if CanConstruct == 1''', '''    int[] PlayerConstructionMaterials = GetPlayerConstructionMaterials(Materials)
    
    if CanConstruct == 1''')

# ------------------------------------------------------------------------------------------- compile compatibility
# The released source of the faction report is newer than the shipped .pex of the scripts it uses (no Divisions /
# NPCTradeItems properties there, CS_RegimentScript is a Quest). These edits keep exactly what the shipped game does
# at runtime (missing property = None/0, impossible cast = None), so the script compiles against the real interfaces.
CW = 'compile compatibility with the shipped scripts (same runtime result as the original)'
fix(R, CW, 'MilitaryScript.Divisions.Length', '0', 2)
fix(R, CW, '(TradeAgreementFaction as CS_FactionManagementEconomy).NPCTradeItems\n', 'None\n')
fix(R, CW, '(TradeAgreementFaction as CS_FactionManagementEconomy).NPCTradeItemAmounts\n', 'None\n')
fix(R, CW, '(MilitaryScript.Regiments[i] as CS_RegimentScript)', '((MilitaryScript.Regiments[i] as Form) as CS_RegimentScript)')
fix(R, CW, '(MilitaryScript.Regiments[Response] as CS_RegimentScript)', '((MilitaryScript.Regiments[Response] as Form) as CS_RegimentScript)')

# ------------------------------------------------------------------------------------------- treasury (round 2)
fix('CS_POWScript', 'E1 Ransoming prisoners of war deleted them but the gold never arrived (economy quest gone)',
    '\tEconomyScript.AddToTreasury(GoldToAdd)', '\tRF_AddTreasuryGold(GoldToAdd)')
fix('CS_POWScript', 'E1', None, TREASURY_HELPERS)
P = 'CS_PrisonerQuestScript'
for g in ('1000', '5000', '500'):
    fix(P, 'E2 Ransoming prisoners said "gold added to the treasury" but added nothing',
        f'        EconomyScript.CoinTotalPlayer.Mod({g})\n        EconomyScript.CoinSound.Play(Game.GetPlayer())\n',
        f'        RF_AddTreasuryGold({g})\n')
fix(P, 'E2', None, TREASURY_HELPERS)

G = 'CS_GovScriptFunctions'
GW = 'E3 Buying siege equipment always said "not enough coin and wood" (economy quest gone): now gold from the treasury, wood logs from the faction storage'
fix(G, GW, 'EconUpdater.CoinTotalPlayer.GetValue()', 'RF_Coins()', 9)
fix(G, GW, 'EconUpdater.WoodTotalPlayer.GetValue()', 'RF_Wood()', 9)
fix(G, GW, '    UpdateCurrentInstanceGlobal(EconUpdater.CoinTotalPlayer)\n    UpdateCurrentInstanceGlobal(EconUpdater.WoodTotalPlayer)\n',
    '    RF_ShowResources()\n', 2)
fix(G, GW, '''    EconUpdater.CoinTotalPlayer.Mod(-coinamount)
    EconUpdater.WoodTotalPlayer.Mod(-woodamount)
    EconUpdater.CoinSound.Play(Game.GetPlayer())
''', '''    CS_FactionManagementEconomy pf = RF_PlayerFaction()
    pf.StorageTreasury.RemoveItem(Game.GetForm(0x0000000F), coinamount)
    pf.StorageMaterials.RemoveItem(Game.GetFormFromFile(0x00390C70, "@PLUGIN@"), woodamount) ; CS_ResourceWoodLog
''')
fix(G, GW, None, TREASURY_HELPERS + '''
int Function RF_Coins()
    CS_FactionManagementEconomy pf = RF_PlayerFaction()
    if pf && pf.StorageTreasury
        return pf.StorageTreasury.GetItemCount(Game.GetForm(0x0000000F))
    endif
    return 0
EndFunction

int Function RF_Wood()
    CS_FactionManagementEconomy pf = RF_PlayerFaction()
    if pf && pf.StorageMaterials
        return pf.StorageMaterials.GetItemCount(Game.GetFormFromFile(0x00390C70, "@PLUGIN@"))
    endif
    return 0
EndFunction

Function RF_ShowResources()
    ; the menu text shows CS_ResourceCoinPlayer / CS_ResourceWoodPlayer
    GlobalVariable coins = Game.GetFormFromFile(0x002449E1, "@PLUGIN@") as GlobalVariable
    GlobalVariable wood = Game.GetFormFromFile(0x002449F8, "@PLUGIN@") as GlobalVariable
    coins.SetValue(RF_Coins())
    wood.SetValue(RF_Wood())
    UpdateCurrentInstanceGlobal(coins)
    UpdateCurrentInstanceGlobal(wood)
EndFunction
''')

# ------------------------------------------------------------------------------------------- known player reports (round 2)
fix('CS_ClaimAreaScript', 'Nexus bug #3 "Place Banner stops working": with enemies left the claim quest stayed running forever, '
    'so the story event could never start it again. Now it ends; kill the enemies and place the banner again',
    '''                debug.notification("Can not claim this area while there are still " + totalenemies as string + " enemies alive!")
                SetObjectiveDisplayed(0, true, true)
''', '''                debug.notification("Can not claim this area while there are still " + totalenemies as string + " enemies alive!")
                Stop()
''')
fix('CS_AttackFort', 'Nexus bug #2 "fort sieges do not start" (Fort Amol): the trigger switched itself off even when the '
    'battle quest did not start, so there was never a second try. Now only after a successful start',
    '''        CS_StoryAttackFort.SendStoryEvent(akLoc = FortLoc, akRef1 = self)
        self.disable()''', '''        if CS_StoryAttackFort.SendStoryEvent(akLoc = FortLoc, akRef1 = self)
            self.disable()
        endif''')
fix('CS_MeetingScript', 'Nexus bug #6 "moot hangs": RandomInt(0, JarlsAttending) could pick the empty slot after the last jarl, '
    'then no jarl nominates/opens and the scene never starts',
    'utility.randomint(0, JarlsAttending)', 'RF_RandomJarl()', 2)
fix('CS_MeetingScript', 'Nexus bug #6', None, '''int Function RF_RandomJarl()
    ; Realmforge: index of an attending jarl (0 .. JarlsAttending - 1)
    if JarlsAttending <= 1
        return 0
    endif
    return Utility.RandomInt(0, JarlsAttending - 1)
EndFunction
''')

# ------------------------------------------------------------------------------------------- dead references (round 2)
CITY_HELPER = '''
; Realmforge: city management activator of a hold (FLST CS_CityManagementActivators, order = hold numbers 0..8,
; Markarth .. Winterhold, checked against CS_AllHolds and AllLocations 27.12.)
ObjectReference Function RF_CityManagement(int rf_hold)
    FormList rf_list = Game.GetFormFromFile(0x001E690F, "@PLUGIN@") as FormList
    if rf_list && rf_hold >= 0 && rf_hold < rf_list.GetSize()
        return rf_list.GetAt(rf_hold) as ObjectReference
    endif
    return None
EndFunction
'''

C = 'CS_CourtScript'
fix(C, 'G1-1 Court: bounty hunter pay and fines said "gold removed/added to the treasury" but changed nothing '
    '(old economy quest gone): now the player faction treasury',
    '    Economy.CoinTotalPlayer.Mod(-amount)\n', '    RF_RemoveTreasuryGold(amount)\n')
fix(C, 'G1-1', '    Economy.CoinTotalPlayer.Mod(CourtFine.GetValue() as int)\n',
    '    RF_AddTreasuryGold(CourtFine.GetValue() as int)\n')
fix(C, 'G1-1 Court: verdicts never changed the loyalty of the city (old loyalty quest gone): now commoner influence',
    'LoyaltyScript.AdjustLoyalty(CourtCity.GetLocation(), ', 'RF_CourtInfluence(', 15)
fix(C, 'G1-1', None, TREASURY_HELPERS + CITY_HELPER + '''
Function RF_RemoveTreasuryGold(int amount)
    CS_FactionManagementEconomy pf = RF_PlayerFaction()
    if pf && pf.StorageTreasury && amount > 0
        pf.StorageTreasury.RemoveItem(Game.GetForm(0x0000000F), amount)
    endif
EndFunction

Function RF_CourtInfluence(int change)
    CS_CityManagementPopulation rf_city = RF_CityManagement(AllLocations.Find(CourtCity.GetLocation())) as CS_CityManagementPopulation
    if rf_city && change != 0
        rf_city.AdjustInfluence("Player", "Commoner", change)
    endif
EndFunction
''')

fix('CS_CoronationScript', 'G1-3 Coronation: the promised +30 loyalty of a jarl never arrived (old loyalty quest gone): '
    'now +30 influence with that jarl',
    '    LoyaltyCheck.AdjustLoyalty((AllLocations.GetAt(holdingnum) as Location), 30)\n',
    '''    CS_CityManagementPopulation rf_city = RF_CityManagement(holdingnum) as CS_CityManagementPopulation
    if rf_city
        rf_city.AdjustInfluence("Player", "Jarl", 30)
    endif
''')
fix(C, 'T4 (Spieltest) Stewards[0..8] zeigen auf Aliase 68-78, die es im Quest CS_FactionGovernment nicht mehr gibt ("<nullptr alias>"): '
       'das Gericht fand nie den Stadtverwalter. Jetzt aus der neuen Stadtverwaltung (CS_CityManagementOwnership.Steward).',
    'Stewards[citynum].GetActorRef()', 'RF_CitySteward(citynum)', count=3)
fix(C, 'T4', None, """
; Realmforge: the steward of a city from the new city management (the old Stewards aliases are gone)
Actor Function RF_CitySteward(int rf_city)
    CS_CityManagementOwnership rf_own = RF_CityManagement(rf_city) as CS_CityManagementOwnership
    if rf_own && rf_own.Steward
        return rf_own.Steward.GetActorRef()
    endif
    return None
EndFunction
""")

fix('CS_CoronationScript', 'G1-3', None, CITY_HELPER)

fix('CS_CoupScript', 'G1-2 Coup: when the jarl surrendered, the city stayed with its old owner (old transfer quest gone): '
    'now it goes to the player faction like every other conquest',
    '    TransferCity.TakeCity(holdnum, nofaction=true)\n', '''    CS_CityManagementOwnership rf_city = RF_CityManagement(holdnum) as CS_CityManagementOwnership
    ObjectReference rf_pf = Game.GetFormFromFile(0x003E221D, "@PLUGIN@") as ObjectReference ; CS_FactionPlayer
    if rf_city && rf_pf && rf_city.FactionOwnerActivator != rf_pf
        rf_city.ChangeOwnerFaction(rf_pf)
    endif
''')
fix('CS_CoupScript', 'G1-2', None, CITY_HELPER)

fix('CS_ArmyRegimentOrders', 'G1-4 Regiment "stop following": the way home had no target (marker never set), the regiment '
    'stood still. Now it marches to the HQ of its home city',
    'akRef1 = CommanderIdleMarker, akRef2', 'akRef1 = RF_HomeMarker(), akRef2')
fix('CS_ArmyRegimentOrders', 'G1-4', None, '''ObjectReference Function RF_HomeMarker()
    if CommanderIdleMarker
        return CommanderIdleMarker
    endif
    ObjectReference m = (HomeStation as CS_CityManagementOwnership).HQExteriorMarker
    if m
        return m
    endif
    return HomeStation
EndFunction
''')

fix('CS_RaidVillageTriggerBoxScript', 'E6 Village raid quest never started: it waited for a follower alias of a deleted quest. '
    'Now: a regiment follows the player (order "follow me" on the regiments quest)',
    'if IsEnabled() && FollowerCommander.GetActorRef()',
    'if IsEnabled() && RF_RegimentFollows()')
fix('CS_RaidVillageTriggerBoxScript', 'E6', None, '''bool Function RF_RegimentFollows()
    if FollowerCommander && FollowerCommander.GetActorRef()
        return true
    endif
    CS_FactionArmyRegimentsScript regiments = Game.GetFormFromFile(0x000D0672, "@PLUGIN@") as CS_FactionArmyRegimentsScript
    return regiments && regiments.RegimentOrders == 2
EndFunction
''')

# the older influence system (coup, city and guard quests) read a property the shipped economy script does not have,
# so every change went nowhere. Rerouted to the influence of the city management (CS_CityManagementPopulation).
CO = 'CS_CoupScript'
fix(CO, 'Coup: chance and crowd size read the influence of a missing updater (always None)',
    '    InfluenceHold = CS_EconomyUpdaterNew.InfluenceHoldUpdaters[holdnum]\n    maxcitizens = math.floor(InfluenceHold.InfluenceCommoner/8)\n',
    '    maxcitizens = math.floor(RF_Pop().InfluenceCommoner/8)\n')
fix(CO, 'Coup: chance and crowd size read the influence of a missing updater (always None)',
    'InfluenceHold.InfluenceGuards', 'RF_Pop().InfluenceGuard', 3)
fix(CO, 'Coup', None, '''CS_CityManagementPopulation Function RF_Pop()
    return RF_CityManagement(holdnum) as CS_CityManagementPopulation
EndFunction
''')

IC = 'CS_InfluenceChangesScript'
ICW = 'Influence from coups, city and guard quests changed nothing (missing updater property): now the city management influence'
fix(IC, ICW, 'Function AdjustInfluence(int citynum, string group, int change)', 'Function RF_OldAdjustInfluence(int citynum, string group, int change)')
fix(IC, ICW, 'Function SetInfluence(int citynum, string group, int newinfluence, bool onlyiflower = false)',
    'Function RF_OldSetInfluence(int citynum, string group, int newinfluence, bool onlyiflower = false)')
fix(IC, ICW, '    CS_InfluenceHoldUpdaterScript InfluenceHold = CS_EconomyUpdaterNew.InfluenceHoldUpdaters[citynum]\n',
    '    CS_InfluenceHoldUpdaterScript InfluenceHold = None\n', 2)
fix(IC, ICW, None, CITY_HELPER + '''
string Function RF_Group(string group)
    if group == "Commoners"
        return "Commoner"
    elseif group == "Guards"
        return "Guard"
    endif
    return group ; Nobility, Jarl
EndFunction

int Function RF_Get(CS_CityManagementPopulation rf_pop, string rf_g)
    if rf_g == "Commoner"
        return rf_pop.InfluenceCommoner
    elseif rf_g == "Guard"
        return rf_pop.InfluenceGuard
    elseif rf_g == "Nobility"
        return rf_pop.InfluenceNobility
    elseif rf_g == "Jarl"
        return rf_pop.InfluenceJarl
    endif
    return 0
EndFunction

Function AdjustInfluence(int citynum, string group, int change)
    CS_CityManagementPopulation rf_pop = RF_CityManagement(citynum) as CS_CityManagementPopulation
    if !rf_pop || change == 0
        return
    endif
    rf_pop.AdjustInfluence("Player", RF_Group(group), change)
    string rf_word = "increased"
    if change < 0
        rf_word = "decreased"
    endif
    debug.notification("Influence with the " + group + " of " + (RF_CityManagement(citynum) as CS_CityManagementOwnership).CityNameString + " has " + rf_word + "!")
EndFunction

Function SetInfluence(int citynum, string group, int newinfluence, bool onlyiflower = false)
    ; as in the original: only ever raises the influence to the new value
    CS_CityManagementPopulation rf_pop = RF_CityManagement(citynum) as CS_CityManagementPopulation
    if !rf_pop
        return
    endif
    int rf_now = RF_Get(rf_pop, RF_Group(group))
    if rf_now < newinfluence
        rf_pop.AdjustInfluence("Player", RF_Group(group), newinfluence - rf_now)
    endif
EndFunction
''')

# ------------------------------------------------------------------------------------------- city handover (round 2)
TRANSFER_HELPER = CITY_HELPER + '''
; Realmforge: the story event CS_StoryTransferHoldingCity has had no receiving quest since the author's ownership rebuild
; (SMQN CS_TransferHoldingNode is empty), so won battles and peace terms never handed a city over. Done directly now,
; the same way as diplomacy does it (CS_DiplomacyFactionLeaderScript: ChangeOwnerFaction).
; rf_to as in the old event: 69 player, 11 Empire, 12 Sons
Function RF_TransferCity(int rf_hold, int rf_to)
    int rf_id = 0x003E221D ; CS_FactionPlayer
    if rf_to == 11
        rf_id = 0x00232BD3 ; CS_FactionMajorEmpireSkyrim
    elseif rf_to == 12
        rf_id = 0x00232BD5 ; CS_FactionMajorSons
    elseif rf_to != 69
        return
    endif
    CS_CityManagementOwnership rf_city = RF_CityManagement(rf_hold) as CS_CityManagementOwnership
    ObjectReference rf_new = Game.GetFormFromFile(rf_id, "@PLUGIN@") as ObjectReference
    if rf_city && rf_new && rf_city.FactionOwnerActivator && rf_city.FactionOwnerActivator != rf_new
        rf_city.ChangeOwnerFaction(rf_new)
        rf_city.ChangeGovernments(rf_new) ; new jarl, steward, housecarl, court mage (as CS_AttackCityFinalScript does)
    endif
EndFunction
'''
TW = 'Won city battles, lost defences and peace terms never handed the city over (story event without receiver): now directly'
L = '    CS_StoryTransferHoldingCity.SendStoryEvent(aiValue1 = citynum, aiValue2 = 69)\n'
fix('CS_AttackCityScript', TW, L, L + '    RF_TransferCity(citynum, 69)\n', 2)
fix('CS_AttackCityScript', TW, None, TRANSFER_HELPER)
L = '    CS_StoryTransferHoldingCity.SendStoryEvent(aiValue1 = holdnum, aiValue2 = enemyfactionnum)\n'
fix('CS_DefendCityScript', TW, L, L + '    RF_TransferCity(holdnum, enemyfactionnum)\n')
fix('CS_DefendCityScript', TW, None, TRANSFER_HELPER)
N = 'CS_NegotiationScript'
for ind, loc, who in (('            ', 'FirstConcessionCity', '69'), ('                ', 'FirstConcessionCounter', '12'),
                      ('                ', 'FirstConcessionCounter', '11')):
    L = f'{ind}CS_StoryTransferHoldingCity.SendStoryEvent(aiValue1 = AllLocations.Find({loc}.GetLocation()), aiValue2 = {who})\n'
    fix(N, TW, L, L + f'{ind}RF_TransferCity(AllLocations.Find({loc}.GetLocation()), {who})\n')
fix(N, TW, None, TRANSFER_HELPER)

# ------------------------------------------------------------------------------------------- sieges (round 2, review_out_frieden_belagerung.md)
F = 'CS_AttackFortCampScript'
W1 = 'Nexus bug #2 "defenders stop at 70 %": the 5 s reinforcement tick was registered on a script without OnUpdate; now on the reinforcement controller itself, its lock released at battle start'
fix(F, W1, '    RegisterForUpdate(5)\n\nEndFunction\n\nFunction SpawnDefenders()',
    '    ; Realmforge: OnUpdate (RespawnAliases) lives in CS_ReinforcementControllerA, register that script itself\n'
    '    ReinforcementController.Respawning = false\n    ReinforcementController.RegisterForUpdate(5)\n\nEndFunction\n\nFunction SpawnDefenders()')
fix(F, W1, 'Function TroopsSurrender()\n    UnRegisterForUpdate()',
    'Function TroopsSurrender()\n    UnRegisterForUpdate()\n    ((self as Quest) as CS_ReinforcementControllerA).UnregisterForUpdate()')
fix(F, W1, '    FailingQuest = 1\n    UnRegisterForUpdate()',
    '    FailingQuest = 1\n    UnRegisterForUpdate()\n    ((self as Quest) as CS_ReinforcementControllerA).UnregisterForUpdate()')
W3 = 'Sieges "stuck at 100 %": PreBattle could run twice, respawning all defenders (old ones no longer counted) and resetting the count'
fix(F, W3, 'Function PreBattle()\n\n    AttackersInitial = AttackTroops.GetSize()',
    'Function PreBattle()\n    if RF_PreBattleDone\n        return ; Realmforge: see header\n    endif\n    RF_PreBattleDone = true\n\n    AttackersInitial = AttackTroops.GetSize()')
W2 = 'Sieges "horn but no attack, starts only after reload": stage 5 / PreBattle came only from OnCellAttach; if the cell was already attached the battle was never set up'
fix(F, W2, '        debug.notification("Invasion Launched!")\n\n        SetObjectiveDisplayed(0)\n',
    '        debug.notification("Invasion Launched!")\n\n        SetObjectiveDisplayed(0)\n        RF_StartIfAlreadyAttached()\n')
W5 = 'Fort held by no enemy army: no defender could spawn and the battle stayed at 100 %; now it ends with a message'
fix(F, W5, '        elseif FortLoc.GetLocation().GetKeywordData(CWOwner) == 2\n            enemyfactionnum = 12\n        endif\n',
    '        elseif FortLoc.GetLocation().GetKeywordData(CWOwner) == 2\n            enemyfactionnum = 12\n        endif\n'
    '        if enemyfactionnum != 11 && enemyfactionnum != 12\n            debug.notification("No enemy army holds this fort.")\n            FailQuest()\n            return\n        endif\n')
WN = 'Conquered fort stayed with the enemy (fort transfer story node is empty too): war owner set to the player'
fix(F, WN, '        CS_StoryTransferHoldingFort.SendStoryEvent(aiValue1 = holdnum, aiValue2 = 1)\n',
    '        CS_StoryTransferHoldingFort.SendStoryEvent(aiValue1 = holdnum, aiValue2 = 1)\n        FortLoc.GetLocation().SetKeywordData(CWOwner, 69)\n')
fix(F, W2, None, '''bool RF_PreBattleDone

Function RF_StartIfAlreadyAttached()
    if type == "Fort"
        ReferenceAlias rf_a = GetAlias(46) as ReferenceAlias ; ACStartOne001 (CS_AttackFortCampCellAttach)
        ReferenceAlias rf_b = GetAlias(57) as ReferenceAlias ; ACStartTwo001
        bool rf_attached = (rf_a && rf_a.GetReference() && rf_a.GetReference().GetParentCell().IsAttached())
        rf_attached = rf_attached || (rf_b && rf_b.GetReference() && rf_b.GetReference().GetParentCell().IsAttached())
        if rf_attached && GetStage() < 5
            SetStage(5)
        endif
    elseif type == "Camp"
        if AttackMarker.GetReference() && AttackMarker.GetReference().GetParentCell().IsAttached() && GetStage() < 10
            PreBattle()
            SetStage(10)
        endif
    endif
EndFunction
''')
fix('CS__QF_CS_AttackFortNew_055A3874', W2, ';END AUTOCAST\n;BEGIN CODE\nSetObjectiveCompleted(5)\n',
    ';END AUTOCAST\n;BEGIN CODE\nkmyQuest.PreBattle() ; Realmforge: stage 5 may never have come; no-op if it ran already\nSetObjectiveCompleted(5)\n')
fix('CS_AttackCampCellAttach', W3, '''Event OnCellAttach()
\t(GetOwningQuest() as CS_AttackFortCampScript).PreBattle()
\tGetOwningQuest().SetStage(10)
EndEvent''', '''Event OnCellAttach()
\tif GetOwningQuest().GetStage() < 10
\t\t(GetOwningQuest() as CS_AttackFortCampScript).PreBattle()
\t\tGetOwningQuest().SetStage(10)
\tendif
EndEvent''')
CY = 'CS_AttackCityScript'
fix(CY, W1, '    RegisterForUpdate(5)\n    RegisterForUpdateGameTime(0.5)', '    ((self as Quest) as CS_ReinforcementControllerACity).RegisterForUpdate(5)\n    RegisterForUpdateGameTime(0.5)')
fix(CY, W1, '    RegisterForUpdate(5)\nEndFunction\n\nFunction MoveTroopsToInterior()', '    ((self as Quest) as CS_ReinforcementControllerACity).RegisterForUpdate(5)\nEndFunction\n\nFunction MoveTroopsToInterior()')
fix(CY, W1, '    UnRegisterForUpdate()\n    ClearDefenders()', '    UnRegisterForUpdate()\n    ((self as Quest) as CS_ReinforcementControllerACity).UnregisterForUpdate()\n    ClearDefenders()')
fix('CS__QF_CS_AttackCityNew_0552ED88', W1, ';BEGIN CODE\nUnRegisterForUpdate()\n', ';BEGIN CODE\nUnRegisterForUpdate()\n((self as Quest) as CS_ReinforcementControllerACity).UnregisterForUpdate()\n')
R = 'CS_ReinforcementControllerA'
fix(R, 'Reinforcements never reached six forts (Fort Amol among them): spawn index 3-5 on lists with only 3 markers',
    'SpawnPoint = AttackerMarkers.GetAt(randomspawn) as ObjectReference', 'SpawnPoint = RF_FortSpawn(randomspawn)', 2)
fix(R, 'Healers and casters (no weapon) were pulled out of combat every 5 s',
    '''        if !TroopAlias.GetActorRef().IsWeaponDrawn() || !TroopAlias.GetActorRef().GetEquippedWeapon()
            
            TroopAlias.GetActorRef().StopCombat()
            TroopAlias.GetActorRef().DrawWeapon()
            
        endif''', '''        if TroopAlias.GetActorRef().GetEquippedWeapon() && !TroopAlias.GetActorRef().IsWeaponDrawn() && !TroopAlias.GetActorRef().IsInCombat()
            TroopAlias.GetActorRef().DrawWeapon()
        endif''', 2)
fix(R, 'Empty reserve: calls on None every 5 s', '''                Actor Troop = GetTroopFromList(TroopAlias.GetActorRef())
                ;if Troop.IsDisabled() == 1''', '''                Actor Troop = GetTroopFromList(TroopAlias.GetActorRef())
                if !Troop
                    return ; Realmforge: reserve empty
                endif
                ;if Troop.IsDisabled() == 1''')
fix(R, 'Reinforcements never reached six forts', None, '''ObjectReference Function RF_FortSpawn(int rf_index)
    int rf_n = AttackerMarkers.GetSize()
    if rf_n <= 0
        return None
    endif
    return AttackerMarkers.GetAt(rf_index % rf_n) as ObjectReference
EndFunction
''')
fix(F, W3, 'Function SetUp()\n    \n', 'Function SetUp()\n    RF_PreBattleDone = false ; Realmforge: new battle\n')

# ------------------------------------------------------------------------------------------- governments (game test 27.12.)
fix('CS_CityManagementOwnership', 'Found in the game log: jarl, steward, housecarl and court mage of all 9 cities could not be '
    'bound (the aliases carry CS_GovPosition/CS_Leader/CS_Steward/CS_ASIC/CS_CourtMage, the properties wanted CS_Jarl etc.), '
    'so they were None and ChangeGovernments broke on its first line (faction setup, city conquest). Typed as the common '
    'base CS_GovPosition, which holds all the logic',
    'CS_Jarl Property Jarl Auto\nCS_StewardHold Property Steward Auto\nCS_Housecarl Property HouseCarl Auto\nCS_CourtMageHold Property CourtMage Auto\n',
    'CS_GovPosition Property Jarl Auto\nCS_GovPosition Property Steward Auto\nCS_GovPosition Property HouseCarl Auto\nCS_GovPosition Property CourtMage Auto\n')
fix('CS_AttackCityFinalScript', 'Conquered city (final battle) got the new government but stayed in the old faction\'s lists: ownership handed over too',
    '    (CityRef.GetRef() as CS_CityManagementOwnership).ChangeGovernments(CS_FactionPlayer)\n',
    '''    CS_CityManagementOwnership rf_city = CityRef.GetRef() as CS_CityManagementOwnership
    if rf_city.FactionOwnerActivator && rf_city.FactionOwnerActivator != CS_FactionPlayer
        rf_city.ChangeOwnerFaction(CS_FactionPlayer)
    endif
    rf_city.ChangeGovernments(CS_FactionPlayer)
''')

# ------------------------------------------------------------------------------------------- Legende link (27.12., agreed with the Legende chat)
# Deeds of the player as a ruler go to Legende (Realmforge.ReportAct, DLL -> LegendeCore.dll); a change of ruler as SKSE
# message 'LGRR' (Realmforge.ReportRuler). Without Legende the calls do nothing.
fix('CS_EconomyUpdaterNewScript', 'Legende: flag for realm_founded', None, '\nbool RF_FoundedReported\n')
fix('CS_CityManagementOwnership', 'Legende: city_conquered (siege, set by CS_AttackCityFinalScript) or city_negotiated (all other hand-overs) when the player\'s faction takes a city',
    '    endif\n    \n    FactionOwnerActivator = FactionActivator\n',
    '''    endif
    
    ObjectReference rf_oldOwner = FactionOwnerActivator
    FactionOwnerActivator = FactionActivator
    ObjectReference rf_pf = Game.GetFormFromFile(0x003E221D, "@PLUGIN@") as ObjectReference ; CS_FactionPlayer
    if FactionActivator && FactionActivator == rf_pf
        string rf_act = "city_negotiated"
        if RF_TakeAct != ""
            rf_act = RF_TakeAct
        endif
        Realmforge.ReportAct(rf_act, 1.0, self as ObjectReference, None)
    elseif rf_oldOwner && rf_oldOwner == rf_pf
        Realmforge.ReportAct("city_lost", 1.0, self as ObjectReference, None) ; Heartbound (Legende ignores unknown deeds)
    endif
    RF_TakeAct = ""
''')
fix('CS_CityManagementOwnership', 'Legende: how the city is being taken (set right before ChangeOwnerFaction)', None,
    '\nString Property RF_TakeAct Auto Hidden\n')
fix('CS_CityManagementOwnership', 'Legende: remember the old jarl for became_jarl', '    ExileGovernment()\n',
    '    Actor rf_oldJarl = Jarl.GetActorRef()\n    ExileGovernment()\n')
fix('CS_CityManagementOwnership', 'Legende: change of ruler (LGRR) and became_jarl',
    '    CourtMage.Recruit(FactionOwnership.HoldMages[holdnum])\nEndFunction',
    '''    CourtMage.Recruit(FactionOwnership.HoldMages[holdnum])
    Realmforge.ReportRuler(self as ObjectReference)
    if Jarl.GetActorRef() && Jarl.GetActorRef() == Game.GetPlayer() && rf_oldJarl != Game.GetPlayer()
        Realmforge.ReportAct("became_jarl", 1.0, self as ObjectReference, rf_oldJarl)
    endif
EndFunction''')
fix('CS_AttackCityFinalScript', 'Legende: a city taken in the final battle counts as city_conquered',
    '''    CS_CityManagementOwnership rf_city = CityRef.GetRef() as CS_CityManagementOwnership
    if rf_city.FactionOwnerActivator && rf_city.FactionOwnerActivator != CS_FactionPlayer
        rf_city.ChangeOwnerFaction(CS_FactionPlayer)
    endif
    rf_city.ChangeGovernments(CS_FactionPlayer)
''',
    '''    CS_CityManagementOwnership rf_city = CityRef.GetRef() as CS_CityManagementOwnership
    rf_city.RF_TakeAct = "city_conquered"
    if rf_city.FactionOwnerActivator && rf_city.FactionOwnerActivator != CS_FactionPlayer
        rf_city.ChangeOwnerFaction(CS_FactionPlayer)
    endif
    rf_city.RF_TakeAct = ""
    rf_city.ChangeGovernments(CS_FactionPlayer)
''')
fix('CS_SettlementManagementScript', 'Legende: taxes_raised / taxes_lowered when the player changes the housing tax',
    '            Economy.HousingTax = 10*Response\n',
    '            int rf_oldHousing = Economy.HousingTax\n            Economy.HousingTax = 10*Response\n'
    '            RF_TaxAct(rf_oldHousing as float, Economy.HousingTax as float, Economy.HousingTax as float)\n')
fix('CS_SettlementManagementScript', 'Legende: taxes_raised / taxes_lowered when the player changes the income tax',
    '            Economy.IncomeTaxRate = 0.1*(Response as float)\n',
    '            float rf_oldRate = Economy.IncomeTaxRate\n            Economy.IncomeTaxRate = 0.1*(Response as float)\n'
    '            RF_TaxAct(rf_oldRate, Economy.IncomeTaxRate, 100.0*Economy.IncomeTaxRate)\n')
fix('CS_SettlementManagementScript', 'Legende: tax deed helper', None, '''
Function RF_TaxAct(float rf_old, float rf_new, float rf_amount)
    if rf_new > rf_old
        Realmforge.ReportAct("taxes_raised", rf_amount, Economy as ObjectReference, None)
    elseif rf_new < rf_old
        Realmforge.ReportAct("taxes_lowered", rf_amount, Economy as ObjectReference, None)
    endif
EndFunction
''')
fix('CS_CourtScript', 'Legende: prisoner_executed',
    '    CalculateHarshness(Prisoner, 5)\n    StartExecution(Prisoner)\n',
    '    CalculateHarshness(Prisoner, 5)\n    Realmforge.ReportAct("prisoner_executed", 1.0, None, Prisoner)\n    StartExecution(Prisoner)\n')
fix('CS_CourtScript', 'Legende: prisoner_pardoned',
    '    CalculateHarshness(Prisoner, 0)\nEndFunction',
    '    CalculateHarshness(Prisoner, 0)\n    Realmforge.ReportAct("prisoner_pardoned", 1.0, None, Prisoner)\nEndFunction')
fix('CS_RaidVillageTriggerBoxScript', 'Legende: city_plundered when the player starts a village raid',
    '    if IsEnabled() && RF_RegimentFollows()\n        StoryRaidVillage.SendStoryEvent(Village)\n',
    '    if IsEnabled() && RF_RegimentFollows()\n        if RaidVillageQuest && !RaidVillageQuest.IsRunning()\n'
    '            Realmforge.ReportAct("city_plundered", 1.0, None, None)\n        endif\n        StoryRaidVillage.SendStoryEvent(Village)\n')
fix('CS_CityManagementPopulation', 'Legende: standing in the hold (-100..100) moves the happiness of the player\'s own cities by at most 10 points; without Legende 0',
    '        Happiness = math.floor(100*(DefenseScore + EconomyScore + 3*FoodScore + TaxScore)/6) as int\n',
    '''        Happiness = math.floor(100*(DefenseScore + EconomyScore + 3*FoodScore + TaxScore)/6) as int
        CS_CityManagementOwnership rf_own = (self as ObjectReference) as CS_CityManagementOwnership
        if rf_own && rf_own.FactionOwnerActivator && rf_own.FactionOwnerActivator == Game.GetFormFromFile(0x003E221D, "@PLUGIN@")
            Happiness += (Realmforge.GetStanding(self as ObjectReference) / 10.0) as int
            if Happiness > 100
                Happiness = 100
            elseif Happiness < 0
                Happiness = 0
            endif
        endif
''')

# --- 0.1.1: errors the Creation Kit reports in Galvatron's Current plugin (30.12.) -------------------------------------
SIEGE_WHY = ('0.1.1 CK: 5 dialogue lines check ::CancellingAttack_var != 1, but Current dropped the conditional property '
             '(0.3.9 had it); restored, set while a siege is called off')
fix('CS_AttackCitySiegeScript', SIEGE_WHY,
    'Scriptname CS_AttackCitySiegeScript extends Quest conditional\n',
    'Scriptname CS_AttackCitySiegeScript extends Quest conditional\n\n'
    '; Realmforge: read by dialogue conditions (GetVMQuestVariable CancellingAttack), 1 while the siege is called off\n'
    'int Property CancellingAttack Auto conditional\n')
fix('CS_AttackCitySiegeScript', SIEGE_WHY,
    '    debug.trace("Started Siege Initialization")\n',
    '    debug.trace("Started Siege Initialization")\n    CancellingAttack = 0\n')
fix('CS_AttackCitySiegeScript', SIEGE_WHY,
    '    ;Remove Unit Orders\n    Stop()\n',
    '    ;Remove Unit Orders\n    CancellingAttack = 1\n    Stop()\n')

CITY_JARL = CITY_HELPER + '''
; Realmforge: the jarl of a hold from the city management (Current removed the jarl aliases of CS_FactionGovernment)
Actor Function RF_CityJarl(int rf_hold)
    CS_CityManagementOwnership rf_own = RF_CityManagement(rf_hold) as CS_CityManagementOwnership
    if rf_own && rf_own.Jarl
        return rf_own.Jarl.GetActorRef()
    endif
    return None
EndFunction
'''
GOV_WHY = ('0.1.1 CK: Current removed the jarl, steward and housecarl aliases of CS_FactionGovernment, the property '
           'still pointed at them ("<nullptr alias>"); now the city management of the hold')
fix('CS_ChooseStewardScript', GOV_WHY,
    '    if Steward.GetActorRef() && !GovSteward[citynum].GetActorRef()\n'
    '        GovSteward[citynum].ForceRefTo(Steward.GetActorRef())\n',
    '    CS_CityManagementOwnership rf_own = RF_CityManagement(citynum) as CS_CityManagementOwnership\n'
    '    if rf_own && rf_own.Steward && Steward.GetActorRef() && !rf_own.Steward.GetActorRef()\n'
    '        rf_own.Steward.Recruit(Steward.GetActorRef())\n')
fix('CS_ChooseStewardScript', GOV_WHY,
    '    if Housecarl.GetActorRef() && !GovHousecarl[citynum].GetActorRef()\n'
    '        GovHousecarl[citynum].ForceRefTo(Housecarl.GetActorRef())\n',
    '    if rf_own && rf_own.HouseCarl && Housecarl.GetActorRef() && !rf_own.HouseCarl.GetActorRef()\n'
    '        rf_own.HouseCarl.Recruit(Housecarl.GetActorRef())\n')
fix('CS_ChooseStewardScript', GOV_WHY, None, CITY_HELPER)
fix('CS_TIF__020316ED', GOV_WHY,
    '\t\tif PrisonerNew.GetActorRef() == JarlTrue[i].GetActorRef()\n',
    '\t\tif PrisonerNew.GetActorRef() && PrisonerNew.GetActorRef() == RF_CityJarl(i)\n')
fix('CS_TIF__020316ED', GOV_WHY, None, CITY_JARL)
fix('CS_TeleportToChill', GOV_WHY + ' (JarlTrue was the jarl of Winterhold, hold 8)',
    '\tif akTarget == JarlTrue.GetActorRef()\n',
    '\tif akTarget && akTarget == RF_CityJarl(8)\n')
fix('CS_TeleportToChill', GOV_WHY + ' (JarlTrue was the jarl of Winterhold, hold 8)', None, CITY_JARL)
# CS_ArmyMissionMovingScript (CK: property CS_SettlementWorkersQuest -> deleted form) is NOT ported: its released
# source calls AssignRegimentToMission/DeleteTroops, which the shipped CS_ArmyMissionScript.pex does not have, so
# the source does not match the shipped script. The shipped .pex stays; fix_plugin.py clears the dangling property.

# ------------------------------------------------------------------------------------------- production (0.1.3)
# Found by a copy-paste scan over all CoS sources (31.12.2026, after a Discord report about a settlement lumber mill).
PW = ('P1 Building a cookery replaced the whole smelter list with the (empty) cookery list: from then on neither '
      'the cookery nor any smelter of that city produced anything')
fix('CS_CityManagementEconomy', PW,
    '        BuildingsSmelters = AddToArray(Building, BuildingsCookeries)\n',
    '        BuildingsCookeries = AddToArray(Building, BuildingsCookeries)\n')
fix('CS_CityManagementEconomy', PW + ' (city setup also set the smelters up twice instead of the cookeries)',
    '    debug.trace("City " + holdnum + " setting up Cookeries...")\n    SetUpInitialBuildings(BuildingsSmelters)\n',
    '    debug.trace("City " + holdnum + " setting up Cookeries...")\n    SetUpInitialBuildings(BuildingsCookeries)\n')
FW = ('P2 Fisheries never produced food: the plugin names them "Fishery", the scripts asked for "Fishing", so the '
      'output was always 0 and a fishery built in a settlement was never added to its building list')
fix('CS_CityManagementEconomy', FW,
    '    elseif BuildingType == "Fishing"\n',
    '    elseif BuildingType == "Fishing" || BuildingType == "Fishery"\n')
fix('CS_BuildingManagementScript', FW,
    '    elseif BuildingType == "Fishing"\n',
    '    elseif BuildingType == "Fishing" || BuildingType == "Fishery"\n')
fix('CS_CityManagementEconomy', 'P1/P2 repair for existing saves: opening a building\'s ledger files it under the right list', None, '''
; Realmforge (P1/P2): repairs a building that CoS filed wrongly - a cookery that landed in the smelter list, a smelter
; that the cookery bug dropped, a fishery that was never listed. Called when the player opens the building's ledger.
Function RF_RepairBuildingList(ObjectReference akBuilding)
    CS_BuildingManagementScript rf_b = akBuilding as CS_BuildingManagementScript
    if !rf_b
        return
    endif
    string rf_type = rf_b.BuildingType
    if rf_type == "Cookery"
        if BuildingsCookeries.Find(akBuilding) < 0
            if BuildingsSmelters.Find(akBuilding) >= 0
                BuildingsSmelters = RemoveFromArray(akBuilding, BuildingsSmelters)
            endif
            BuildingsCookeries = AddToArray(akBuilding, BuildingsCookeries)
            debug.trace("Realmforge: cookery " + akBuilding + " moved to the cookery list")
        endif
    elseif rf_type == "Smelter"
        if BuildingsSmelters.Find(akBuilding) < 0
            BuildingsSmelters = AddToArray(akBuilding, BuildingsSmelters)
            debug.trace("Realmforge: smelter " + akBuilding + " back in the smelter list")
        endif
    elseif rf_type == "Fishing" || rf_type == "Fishery"
        if BuildingsFishing.Find(akBuilding) < 0
            BuildingsFishing = AddToArray(akBuilding, BuildingsFishing)
            debug.trace("Realmforge: fishery " + akBuilding + " added to the fishing list")
        endif
    endif
EndFunction''')
fix(B, 'P1/P2 repair for existing saves: opening a ledger files the building under the right list',
    '''    Building = BuildingToUse
    BuildingScript = BuildingToUse as CS_BuildingManagementScript
''', '''    Building = BuildingToUse
    BuildingScript = BuildingToUse as CS_BuildingManagementScript
    if BuildingScript && (BuildingScript.City as CS_CityManagementEconomy)
        (BuildingScript.City as CS_CityManagementEconomy).RF_RepairBuildingList(BuildingToUse) ; Realmforge P1/P2
    endif
''')

RW = ('P3 Lumber mills, tanneries, smelters and cookeries never produced anything (Discord report, 31.12.): their input '
      'chest never got its recipe (SetAllCraftingSources is called nowhere), so every day the inputs went into the chest '
      'and straight back to the storage. Now the recipe and the storages are set on the chest at setup and before '
      'every production pass, which also repairs existing saves on the next day')
fix('CS_BuildingManagementScript', RW,
    '        (InputChest as CS_BuildingManagementCraftingScript).Building = self\n',
    '        (InputChest as CS_BuildingManagementCraftingScript).Building = self\n'
    '        (InputChest as CS_BuildingManagementCraftingScript).CraftingType = CraftingType ; Realmforge P3\n')
fix('CS_BuildingManagementScript', RW,
    '''    if CraftingType
        (InputChest as CS_BuildingManagementCraftingScript).CraftedItemsAmount = new int[20]
''', '''    if CraftingType
        RF_PrepareInputChest() ; Realmforge P3
        (InputChest as CS_BuildingManagementCraftingScript).CraftedItemsAmount = new int[20]
''')
fix('CS_BuildingManagementScript', RW, None, '''
; Realmforge P3: the input chest needs the recipe, else OnItemAdded hands every input straight back
Function RF_PrepareInputChest()
    CS_BuildingManagementCraftingScript rf_chest = InputChest as CS_BuildingManagementCraftingScript
    if rf_chest
        rf_chest.Building = self
        rf_chest.CraftingType = CraftingType
        rf_chest.StorageFood = GetStorageDestination("Food")
        rf_chest.StorageMaterials = GetStorageDestination("Materials")
        rf_chest.StorageEquipment = GetStorageDestination("Equipment")
    endif
EndFunction''')
BW = ('P4 Blacksmiths never crafted: they have several recipes and no single input chest, and the daily pass only '
      'crafted for buildings with a single input chest. Now buildings with chosen crafting tasks craft too')
fix('CS_BuildingManagementScript', BW,
    '''        if InputChest
            ;(InputChest as CS_BuildingManagementCraftingScript).AddCraftingResults()
''', '''        if InputChest || CraftingSelections.Length > 0 ; Realmforge P4
            ;(InputChest as CS_BuildingManagementCraftingScript).AddCraftingResults()
''')
fix('CS_BuildingManagementScript', BW,
    '''    if InputChest
        TotalOutput = CraftingOutput
''', '''    if InputChest || CraftingSelections.Length > 0 ; Realmforge P4
        TotalOutput = CraftingOutput
''')

# ------------------------------------------------------------------------------------------- custom equipment (0.1.3)
EW = ('#10 Custom troop/commander/guard equipment ate what the player put in: only the item types are remembered '
      '(troops get copies through leveled lists) and the helper actor was deleted with the real items. The given '
      'items are a pattern only, so they now go back to the player when the window closes')
fix('CS_CustomEquipmentTroopActorScript', EW, None, '''
Form[] RF_SnapForms
int[] RF_SnapCounts

; Realmforge #10: what the helper holds before the player opens it (copies of the current custom equipment)
Function RF_Snapshot()
    int rf_n = GetNumItems()
    RF_SnapForms = Utility.CreateFormArray(rf_n)
    RF_SnapCounts = Utility.CreateIntArray(rf_n)
    int rf_i = 0
    while rf_i < rf_n
        Form rf_f = GetNthForm(rf_i)
        RF_SnapForms[rf_i] = rf_f
        RF_SnapCounts[rf_i] = GetItemCount(rf_f)
        rf_i += 1
    endwhile
EndFunction

; Realmforge #10: the equipment is only a pattern (troops get copies), so what the player put in goes back to them
Function RF_ReturnGiven()
    if !RF_SnapForms
        return
    endif
    GoToState("") ; no item events: the custom equipment lists stay as they are
    Actor rf_player = Game.GetPlayer()
    int rf_i = GetNumItems() - 1
    while rf_i >= 0
        Form rf_f = GetNthForm(rf_i)
        int rf_before = 0
        int rf_k = RF_SnapForms.Find(rf_f)
        if rf_k >= 0
            rf_before = RF_SnapCounts[rf_k]
        endif
        int rf_given = GetItemCount(rf_f) - rf_before
        if rf_f && rf_given > 0
            RemoveItem(rf_f, rf_given, true, rf_player)
        endif
        rf_i -= 1
    endwhile
EndFunction''')
for rs, n in (('CS_FactionMilitaryReportScript', 3), ('CS_FactionManagementReport', 2)):
    fix(rs, EW, '    EquipmentActor.OpenInventory(true)\n',
        '    (EquipmentActor as CS_CustomEquipmentTroopActorScript).RF_Snapshot() ; Realmforge #10\n'
        '    EquipmentActor.OpenInventory(true)\n', n)
    fix(rs, EW, '    EquipmentActor.delete()\n',
        '    (EquipmentActor as CS_CustomEquipmentTroopActorScript).RF_ReturnGiven() ; Realmforge #10\n'
        '    EquipmentActor.delete()\n', n)
