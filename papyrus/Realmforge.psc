Scriptname Realmforge Hidden
{Realmforge (working title) - public functions. Other mods may call these; GetVersion tells which ones exist.}

; API version (1 = up to GetResource, 2 = ReportAct, ReportRuler, GetStanding, 3 = dragon garrison functions)
Int Function GetVersion() Global Native

; opens the realm window; False when neither Prisma UI nor Magelight UI is installed
Bool Function OpenMenu() Global Native

Bool Function IsFounded() Global Native
String Function GetRealmName() Global Native

; key: "gold", "food", "metal" or "wood"
Int Function GetResource(String key) Global Native

; internal: only RF_SchedulerScript calls this. Runs due jobs (mod events RF_NewDay, RF_WarTick), returns game hours
; until the next due time.
Float Function Tick() Global Native

; Legende link (optional, nothing happens without Legende). Conquest scripts call these.
; id: realm_founded, city_conquered, city_negotiated, became_jarl, city_plundered, prisoner_executed, prisoner_pardoned,
; taxes_raised, taxes_lowered. city: a city management ref, None = where the player is. Returns Legende's deed number.
Int Function ReportAct(String id, Float amount, ObjectReference city, Actor about) Global Native
; the owner or jarl of a city changed (Legende: SKSE message 'LGRR')
Function ReportRuler(ObjectReference city) Global Native
; Legende standing in the hold of a city, 0 = neutral (also without Legende)
Float Function GetStanding(ObjectReference city) Global Native

; internal: a form of the ported Conquest plugin ("Realmforge - Conquest.esp", formerly conquerskyrim.esp) by local id
Form Function CoSForm(Int localId) Global Native

; a Realmforge text in the player's language (Polyglot, optional); English without it
String Function T(String english) Global Native

; internal (RF_MCM): settings of the MCM. hotkey = DirectX scan code, -1 = none
Function ApplySettings(Bool legende, Int standingStrength, Int hotkey) Global Native
Bool Function HasLegende() Global Native

; API 3: dragon garrison (RF_DragonsScript). city = a Conquest city management ref.
; the player's own city the player stands in or near (80 m outside its walls), None when none
ObjectReference Function PlayerCityHere() Global Native
; any city the player's realm holds, None when none
ObjectReference Function FirstPlayerCity() Global Native
Bool Function IsPlayerCity(ObjectReference city) Global Native
; the marker outside the city the defence gathers at (the dragon circles it)
ObjectReference Function CityGuardMarker(ObjectReference city) Global Native
String Function CityName(ObjectReference city) Global Native
; the faction of the realm's army (enemies of the realm are its enemies)
Faction Function PlayerArmyFaction() Global Native
