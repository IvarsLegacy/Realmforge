Scriptname RF_MCM extends SKI_ConfigBase
{Realmforge settings (SkyUI MCM; MCM Replacer saves them and keeps profiles). Texts through Polyglot (Realmforge.T),
so a language change shows the next time the menu opens. The DLL calls OnGameReload after every load.}

; Realmforge
Int Hotkey = -1
Bool LegendeOn = true
Int StandingStrength = 10   ; 0..10: Legende standing (-100..100) moves city happiness by at most this many points

; Conquest globals (local ids in the Conquest plugin)
Int Property kBattleSize = 0xD00C60 AutoReadOnly
Int Property kBattleSpeed = 0xD00C5F AutoReadOnly
Int Property kEnemyRespawns = 0xD0AE6D AutoReadOnly
Int Property kEnemyRecovery = 0xD0AE6E AutoReadOnly

Int[] SizeValues
Int[] SpeedValues
Int[] HourValues

String Function T(String s)
	return Realmforge.T(s)
EndFunction

GlobalVariable Function G(Int id)
	return Realmforge.CoSForm(id) as GlobalVariable
EndFunction

Function Setup()
	ModName = "Realmforge"
	Pages = new String[2]
	Pages[0] = T("Realm")
	Pages[1] = T("Battles and war")
	SizeValues = new Int[4]
	SizeValues[0] = 5
	SizeValues[1] = 10
	SizeValues[2] = 15
	SizeValues[3] = 20
	SpeedValues = new Int[3]
	SpeedValues[0] = 1
	SpeedValues[1] = 2
	SpeedValues[2] = 4
	HourValues = new Int[6]
	HourValues[0] = 12
	HourValues[1] = 24
	HourValues[2] = 36
	HourValues[3] = 48
	HourValues[4] = 60
	HourValues[5] = 72
EndFunction

Function Apply()
	Realmforge.ApplySettings(LegendeOn, StandingStrength, Hotkey)
EndFunction

Event OnConfigInit()
	Setup()
EndEvent

Event OnGameReload()
	parent.OnGameReload()
	Setup()
	Apply()
EndEvent

Event OnConfigOpen()
	Setup()  ; page names in the current language
EndEvent

Int Function IndexOf(Int[] values, Float v)
	Int i = 0
	While i < values.Length
		If values[i] == v as Int
			Return i
		EndIf
		i += 1
	EndWhile
	Return -1
EndFunction

String Function GlobalText(Int id, Int[] values, String unit)
	GlobalVariable g = G(id)
	If !g
		Return "-"
	EndIf
	Return (g.GetValue() as Int) + unit
EndFunction

Event OnPageReset(String a_page)
	SetCursorFillMode(TOP_TO_BOTTOM)
	If a_page == "" || a_page == Pages[0]
		AddHeaderOption(T("Realm window"), 0)
		AddKeyMapOptionST("RF_Hotkey", T("Hotkey for the realm window"), Hotkey, OPTION_FLAG_WITH_UNMAP)
		AddTextOptionST("RF_Open", T("The lesser power Realm opens it too."), "", 0)
		AddEmptyOption()
		AddHeaderOption(T("Legende"), 0)
		Int flags = OPTION_FLAG_NONE
		If !Realmforge.HasLegende()
			flags = OPTION_FLAG_DISABLED
		EndIf
		AddToggleOptionST("RF_Legende", T("Report deeds as a ruler to Legende"), LegendeOn, flags)
		AddSliderOptionST("RF_Standing", T("Effect of standing on happiness"), StandingStrength, "{0}", flags)
	ElseIf a_page == Pages[1]
		AddHeaderOption(T("Battles"), 0)
		AddMenuOptionST("RF_BattleSize", T("Battle size (soldiers per side)"), GlobalText(kBattleSize, SizeValues, ""), 0)
		AddMenuOptionST("RF_BattleSpeed", T("Reinforcement speed"), GlobalText(kBattleSpeed, SpeedValues, "x"), 0)
		AddEmptyOption()
		AddHeaderOption(T("War"), 0)
		AddMenuOptionST("RF_Recovery", T("Enemy recovery time"), GlobalText(kEnemyRecovery, HourValues, " h"), 0)
		AddMenuOptionST("RF_Respawns", T("Enemy respawn time"), GlobalText(kEnemyRespawns, HourValues, " h"), 0)
	EndIf
EndEvent

; ------------------------------------------------------------------------------------------------ Realm page
State RF_Hotkey
	Event OnKeyMapChangeST(Int a_keyCode, String a_conflictControl, String a_conflictName)
		Hotkey = a_keyCode
		SetKeyMapOptionValueST(Hotkey, false, "")
		Apply()
	EndEvent
	Event OnDefaultST()
		Hotkey = -1
		SetKeyMapOptionValueST(Hotkey, false, "")
		Apply()
	EndEvent
	Event OnHighlightST()
		SetInfoText(T("A key that opens and closes the realm window. Unmapped: only the lesser power Realm opens it."))
	EndEvent
EndState

State RF_Open
	Event OnHighlightST()
		SetInfoText(T("Realm is in the Powers section of your magic menu."))
	EndEvent
EndState

State RF_Legende
	Event OnSelectST()
		LegendeOn = !LegendeOn
		SetToggleOptionValueST(LegendeOn, false, "")
		Apply()
	EndEvent
	Event OnDefaultST()
		LegendeOn = true
		SetToggleOptionValueST(LegendeOn, false, "")
		Apply()
	EndEvent
	Event OnHighlightST()
		SetInfoText(T("Founding your realm, taking cities, becoming jarl, executing or pardoning prisoners and changing taxes count for your reputation in Legende. Off: Legende hears nothing from Realmforge."))
	EndEvent
EndState

State RF_Standing
	Event OnSliderOpenST()
		SetSliderDialogStartValue(StandingStrength)
		SetSliderDialogDefaultValue(10.0)
		SetSliderDialogRange(0.0, 10.0)
		SetSliderDialogInterval(1.0)
	EndEvent
	Event OnSliderAcceptST(Float a_value)
		StandingStrength = a_value as Int
		SetSliderOptionValueST(StandingStrength, "{0}", false, "")
		Apply()
	EndEvent
	Event OnDefaultST()
		StandingStrength = 10
		SetSliderOptionValueST(StandingStrength, "{0}", false, "")
		Apply()
	EndEvent
	Event OnHighlightST()
		SetInfoText(T("How much your standing in a hold (Legende) changes the happiness of your cities there, at most this many points up or down. 0 = no effect."))
	EndEvent
EndState

; ------------------------------------------------------------------------------------------------ Battles and war page
Function MenuOpen(Int id, Int[] values, String unit)
	String[] labels = Utility.CreateStringArray(values.Length)
	Int i = 0
	While i < values.Length
		labels[i] = values[i] + unit
		i += 1
	EndWhile
	SetMenuDialogOptions(labels)
	GlobalVariable g = G(id)
	Int cur = 0
	If g
		cur = IndexOf(values, g.GetValue())
	EndIf
	SetMenuDialogStartIndex(cur)
	SetMenuDialogDefaultIndex(1)
EndFunction

Function MenuAccept(Int id, Int[] values, String unit, Int a_index)
	GlobalVariable g = G(id)
	If g && a_index >= 0 && a_index < values.Length
		g.SetValue(values[a_index])
		SetMenuOptionValueST(values[a_index] + unit, false, "")
	EndIf
EndFunction

State RF_BattleSize
	Event OnMenuOpenST()
		MenuOpen(kBattleSize, SizeValues, "")
		SetMenuDialogDefaultIndex(3)
	EndEvent
	Event OnMenuAcceptST(Int a_index)
		MenuAccept(kBattleSize, SizeValues, "", a_index)
	EndEvent
	Event OnDefaultST()
		MenuAccept(kBattleSize, SizeValues, "", 3)
	EndEvent
	Event OnHighlightST()
		SetInfoText(T("How many soldiers fight on each side at the same time in sieges and battles. Fewer is easier on weaker computers."))
	EndEvent
EndState

State RF_BattleSpeed
	Event OnMenuOpenST()
		MenuOpen(kBattleSpeed, SpeedValues, "x")
		SetMenuDialogDefaultIndex(0)
	EndEvent
	Event OnMenuAcceptST(Int a_index)
		MenuAccept(kBattleSpeed, SpeedValues, "x", a_index)
	EndEvent
	Event OnDefaultST()
		MenuAccept(kBattleSpeed, SpeedValues, "x", 0)
	EndEvent
	Event OnHighlightST()
		SetInfoText(T("How fast fallen soldiers are replaced during a battle."))
	EndEvent
EndState

State RF_Recovery
	Event OnMenuOpenST()
		MenuOpen(kEnemyRecovery, HourValues, " h")
	EndEvent
	Event OnMenuAcceptST(Int a_index)
		MenuAccept(kEnemyRecovery, HourValues, " h", a_index)
	EndEvent
	Event OnDefaultST()
		MenuAccept(kEnemyRecovery, HourValues, " h", 1)
	EndEvent
	Event OnHighlightST()
		SetInfoText(T("Game hours an enemy army needs to recover after a battle."))
	EndEvent
EndState

State RF_Respawns
	Event OnMenuOpenST()
		MenuOpen(kEnemyRespawns, HourValues, " h")
	EndEvent
	Event OnMenuAcceptST(Int a_index)
		MenuAccept(kEnemyRespawns, HourValues, " h", a_index)
	EndEvent
	Event OnDefaultST()
		MenuAccept(kEnemyRespawns, HourValues, " h", 1)
	EndEvent
	Event OnHighlightST()
		SetInfoText(T("Game hours until defeated enemy troops are replaced."))
	EndEvent
EndState
