Scriptname RF_DragonsScript extends Quest
{Realmforge: dragon garrison. A dragon tamed with Bend Will (Dragonborn) joins the realm through the power "Command
Dragons" and guards one of the player's cities: it circles over the city and fights the realm's enemies there.
Realmforge.esp 0x804. Aliases: 0 Candidate, 1 Choice, 2 ChoiceLoc (location), 3-11 Dragon0-8 (orbit package of their
post), 12-20 Post0-8 (the marker each dragon circles). Galvatron's draft (CS_DragonJoinFaction) was never reachable.}

int Property MaxDragons = 9 AutoReadOnly

ObjectReference[] cities  ; the city each slot guards, None = waits where it joined

; ---- setup ---------------------------------------------------------------------------------------------------------

Event OnInit()
	Arm()
EndEvent

; Realmforge.dll calls this after every load and on a new game: mod event registrations do not survive a load
Function Arm()
	if !cities
		cities = new ObjectReference[9]
	endif
	RegisterForModEvent("RF_NewDay", "OnRFNewDay")
EndFunction

ReferenceAlias Function DragonAlias(int i)
	return GetAlias(3 + i) as ReferenceAlias
EndFunction

ReferenceAlias Function PostAlias(int i)
	return GetAlias(12 + i) as ReferenceAlias
EndFunction

Message Function Msg(int localId)
	return Game.GetFormFromFile(localId, "Realmforge.esp") as Message
EndFunction

Function Say(string english)
	Debug.Notification(Realmforge.T(english))
EndFunction

string Function Fill(string text, string a, string b = "")
	; "{0}" and "{1}" in a translated text
	int p = StringUtil.Find(text, "{0}")
	if p >= 0
		text = StringUtil.Substring(text, 0, p) + a + StringUtil.Substring(text, p + 3)
	endif
	p = StringUtil.Find(text, "{1}")
	if p >= 0
		text = StringUtil.Substring(text, 0, p) + b + StringUtil.Substring(text, p + 3)
	endif
	return text
EndFunction

; ---- slots ---------------------------------------------------------------------------------------------------------

int Function SlotOf(Actor a)
	int i = 0
	while i < MaxDragons
		if a && DragonAlias(i).GetActorRef() == a
			return i
		endif
		i += 1
	endwhile
	return -1
EndFunction

int Function FreeSlot()
	int i = 0
	while i < MaxDragons
		if !DragonAlias(i).GetActorRef()
			return i
		endif
		i += 1
	endwhile
	return -1
EndFunction

int Function Count()
	int n = 0
	int i = 0
	while i < MaxDragons
		if DragonAlias(i).GetActorRef()
			n += 1
		endif
		i += 1
	endwhile
	return n
EndFunction

int Function NextFilled(int from)
	int k = 0
	while k < MaxDragons
		int i = (from + k) % MaxDragons
		if DragonAlias(i).GetActorRef()
			return i
		endif
		k += 1
	endwhile
	return -1
EndFunction

; ---- the power -----------------------------------------------------------------------------------------------------

Function OpenMenu()
	GlobalVariable started = Game.GetFormFromFile(0x28B902, "Realmforge - Conquest.esp") as GlobalVariable  ; CS_FactionStarted
	if !started || started.GetValue() < 1.0
		Say("Found your realm first: dragons serve a realm, not a wanderer.")
		return
	endif
	Cleanup()
	Actor cand = TamedCandidate()
	if cand
		if FreeSlot() < 0
			Say("Nine dragons already serve your realm.")
		else
			(GetAlias(0) as ReferenceAlias).ForceRefTo(cand)
			int r = Msg(0x80A).Show()
			(GetAlias(0) as ReferenceAlias).Clear()
			if r == 0
				Recruit(cand)
				return
			endif
		endif
	endif
	int n = Count()
	if n == 0
		Say("No dragon serves your realm yet. Tame one with Bend Will, then use Command Dragons.")
		return
	endif
	int b = Msg(0x80B).Show(n as float)
	if b == 0
		Station()
	elseif b == 1
		Dismiss()
	endif
EndFunction

; the dragon Dragonborn's Bend Will holds right now, if it is not ours yet
Actor Function TamedCandidate()
	DLC2TameDragonScript t = Game.GetFormFromFile(0x0179E2, "Dragonborn.esm") as DLC2TameDragonScript
	if !t
		return None
	endif
	Actor a = t.dragonAlias.GetActorRef()
	if a && !a.IsDead() && SlotOf(a) < 0 && a.GetActorValue("Variable01") != 99
		return a
	endif
	return None
EndFunction

Function Recruit(Actor a)
	if a.IsBeingRidden()
		Say("Land and dismount first, then take the dragon into your service.")
		return
	endif
	int i = FreeSlot()
	; take it out of Dragonborn's taming (what its own release does, without the flight away)
	DLC2TameDragonScript t = Game.GetFormFromFile(0x0179E2, "Dragonborn.esm") as DLC2TameDragonScript
	if t
		t.DLC2TameDragonScene1.Stop()
		t.DLC2TameDragonScene2.Stop()
		a.SetRestrained(false)
		a.RemoveSpell(t.DLC2TameDragonNoFlyAbility)
		a.RemoveSpell(t.DLC2abCalmDragon)
		if t.dragonAlias.GetActorRef() == a
			t.dragonAlias.Clear()
			t.UnregisterForUpdateGameTime()  ; its tame timer would release an empty alias later
		endif
	endif
	a.SetActorValue("Variable01", 0)
	SetUpDragon(a)
	ObjectReference post = Game.GetPlayer().PlaceAtMe(Game.GetFormFromFile(0x00003B, "Skyrim.esm"), 1, true)
	PostAlias(i).ForceRefTo(post)
	DragonAlias(i).ForceRefTo(a)
	cities[i] = None
	ObjectReference city = Realmforge.PlayerCityHere()
	if city
		Post(i, city)
	else
		a.EvaluatePackage()
		Say(Fill(Realmforge.T("{0} joins your realm. It waits here until you station it in one of your cities."), a.GetDisplayName()))
	endif
EndFunction

; a dragon of the realm: friend of the player and the realm's army, enemy of the realm's enemies, never of citizens
Function SetUpDragon(Actor a)
	a.SetPlayerTeammate(false)
	a.SetCrimeFaction(None)
	a.RemoveFromAllFactions()
	a.AddToFaction(Game.GetFormFromFile(0x000DB1, "Skyrim.esm") as Faction)  ; PlayerFaction
	Faction army = Realmforge.PlayerArmyFaction()
	if army
		a.AddToFaction(army)
	endif
	a.SetActorValue("Aggression", 1)  ; attacks enemies only
	a.SetActorValue("Confidence", 4)
	a.IgnoreFriendlyHits(true)
	a.SetAllowFlying(true)
	a.StopCombat()
EndFunction

Function Post(int i, ObjectReference city)
	Actor a = DragonAlias(i).GetActorRef()
	ObjectReference m = Realmforge.CityGuardMarker(city)
	if !a || !m
		return
	endif
	PostAlias(i).GetReference().MoveTo(m)
	cities[i] = city
	if !a.Is3DLoaded()
		a.MoveTo(m, 0.0, 0.0, 2000.0)  ; far away: it is there when the player arrives
	endif
	a.EvaluatePackage()
	Say(Fill(Realmforge.T("{0} now guards {1}."), a.GetDisplayName(), Realmforge.CityName(city)))
EndFunction

; lets the player step through the dragons: returns the slot, -1 = back
int Function Pick()
	int i = NextFilled(0)
	while i >= 0
		(GetAlias(1) as ReferenceAlias).ForceRefTo(DragonAlias(i).GetActorRef())
		LocationAlias loc = GetAlias(2) as LocationAlias
		Location l = PostAlias(i).GetReference().GetCurrentLocation()
		if l
			loc.ForceLocationTo(l)
		else
			loc.Clear()
		endif
		int b = Msg(0x80C).Show()
		if b == 0
			return i
		elseif b == 2
			(GetAlias(1) as ReferenceAlias).Clear()
			return -1
		endif
		i = NextFilled(i + 1)
	endwhile
	return -1
EndFunction

Function Station()
	ObjectReference city = Realmforge.PlayerCityHere()
	if !city
		Say("Stand in one of your cities to station a dragon there.")
		return
	endif
	int i = Pick()
	if i >= 0
		Post(i, city)
	endif
EndFunction

Function Dismiss()
	int i = Pick()
	if i < 0
		return
	endif
	if Msg(0x80D).Show() == 0
		Release(i)
	endif
	(GetAlias(1) as ReferenceAlias).Clear()
EndFunction

Function Release(int i)
	Actor a = DragonAlias(i).GetActorRef()
	string n = a.GetDisplayName()
	DragonAlias(i).Clear()
	FreePost(i)
	a.Disable(true)  ; it flies off for good
	a.Delete()
	Say(Fill(Realmforge.T("{0} has left your service."), n))
EndFunction

Function FreePost(int i)
	ObjectReference m = PostAlias(i).GetReference()
	PostAlias(i).Clear()
	if m
		m.Delete()
	endif
	cities[i] = None
EndFunction

; dead dragons leave their slot
Function Cleanup()
	int i = 0
	while i < MaxDragons
		Actor a = DragonAlias(i).GetActorRef()
		if a && a.IsDead()
			DragonAlias(i).Clear()
			FreePost(i)
			Say(Fill(Realmforge.T("{0}, dragon of your realm, has fallen."), a.GetDisplayName()))
		elseif !a && PostAlias(i).GetReference()
			FreePost(i)
		endif
		i += 1
	endwhile
EndFunction

; once a day: a dragon whose city was lost moves to another city of the realm
Event OnRFNewDay(string eventName, string strArg, float numArg, Form sender)
	Cleanup()
	int i = 0
	while i < MaxDragons
		if cities[i] && DragonAlias(i).GetActorRef() && !Realmforge.IsPlayerCity(cities[i])
			string lost = Realmforge.CityName(cities[i])
			ObjectReference other = Realmforge.FirstPlayerCity()
			if other
				Say(Fill(Realmforge.T("{0} was lost. Its dragon flies on to guard another of your cities."), lost))
				Post(i, other)
			else
				Say(Fill(Realmforge.T("{0} was lost. Its dragon stays and fights on."), lost))
			endif
		endif
		i += 1
	endwhile
EndEvent
