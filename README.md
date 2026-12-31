Realmforge 0.1.3
================
Copyright (C) 2026 LencevioX
Nexus Mods: https://www.nexusmods.com/skyrimspecialedition/mods/206017
Source: https://github.com/IvarsLegacy/Realmforge

Found your own realm in Skyrim, take cities by siege or by negotiation, rule them as jarl with your own court,
and wage war on the Empire and the Stormcloaks.

Realmforge is a remake of Conquest of Skyrim by Galvatron304, who released its source code and all material for
others to make their own version (Patreon, "Thank you (The Final Post)", 1 September 2025). Realmforge is built on
"Current", his last development build with all the newer systems, not on the last public release 0.3.9, which plays
fine. Realmforge completes what was unfinished in Current and reworks it: no hourly script timers any more, the
unfinished systems wired up, and a new realm window.

Requirements
- Skyrim Special Edition 1.5.97 or Anniversary Edition 1.6.x with Dawnguard, Hearthfire and Dragonborn (one DLL for
  both, not VR)
- SKSE64, Address Library for SKSE Plugins
- Prisma UI or Magelight UI (for the realm window; Realmforge takes whichever is installed)

Optional, detected at runtime (no hard masters)
- SkyUI or MCM Replacer: settings menu "Realmforge" (MCM Replacer saves the settings and keeps profiles)
- Polyglot (https://www.nexusmods.com/skyrimspecialedition/mods/206007): the window, the settings menu and the messages in your language; German is included
- Legende 1.3.0 or newer (https://www.nexusmods.com/skyrimspecialedition/mods/204665): your deeds as a ruler count for your reputation in each hold, and Legende knows who rules
  where. Your standing in a hold in turn makes your cities there happier or angrier.
- Heartbound 1.2.7 or newer (https://www.nexusmods.com/skyrimspecialedition/mods/204498): hears your deeds as a ruler (mod event "Realmforge_Deed")
- Mod Atlas: shows the in-game guide to Realmforge (SKSE\Plugins\SkyrimTutorials\Packs\lenceviox-realmforge.json)

Installation
- Remove Conquest of Skyrim first (both 0.3.9 and Current). Realmforge contains all of it.
- Install with Vortex or Mod Organizer 2. Plugins: "Realmforge - Conquest.esp" and "Realmforge.esp" (light plugin).
- Start a new game, or use a save that never had Conquest of Skyrim. Saves from the original (plugin name
  conquerskyrim.esp) do not carry over, because the plugin has a new name.
- LOD and patches made with conquerskyrim.esp as a master (DynDOLOD, Synthesis, xLODGen ...) must be generated again.

How to play
- Read the book "How to Start a Faction" from the Conquest of Skyrim book chest near Riverwood to found your faction:
  name, troop name, banner and colour, then the races you allow. After that the economy of your realm starts.
- The lesser power "Realm" (Powers in the magic menu) opens the realm window, or the hotkey from the settings menu.
  Tabs: Realm (treasury, stores, territory) and Cities (court, people, taxes, production, buildings and military of
  every city). Keyboard, mouse wheel and controller work.
- Everything else (diplomacy, armies, sieges, court, laws, religion, trade) runs through the Conquest menus and
  dialogues as in Conquest of Skyrim.
- Settings menu: hotkey of the realm window, Legende link on/off, effect of standing on happiness, battle size,
  reinforcement speed, enemy recovery and respawn time.
- Dragons: tame a dragon with Bend Will (Dragonborn), then use the lesser power "Command Dragons" to take it into
  your realm. Stand in one of your cities and station it there: it circles over the city and fights your enemies.
  Up to nine dragons; release them through the same power. Ride one with Bend Will as usual.

What was completed or fixed compared to the Current development build (selection; not about 0.3.9)
- No polling: the hourly timers are gone. Realmforge.dll calls the scripts once per game day and on each war tick;
  sleeping, waiting and fast travel catch up missed time.
- The economy starts at all (in Current nothing ever started it); the faction stores (treasury, food, materials,
  equipment) are created; all nine cities set up their economy, not only those claimed by banner.
- Founding: races could not be added to a new faction; the name window opened only by chance; the start question
  was lost while the book was open (Nexus bug number 1).
- In Current conquered cities did not change owner after a won battle, a lost defence or peace terms; a coup did not
  hand over the city; the coronation bonus did not arrive. Taking over a city without a steward, housecarl or court mage no
  longer breaks the handover.
- Ransom of prisoners, buying siege equipment, building upgrades (free by a debug leftover), withdrawing gold, and
  many "Back", "Done" and "Cancel" buttons that closed or reopened the wrong menu.
- Invasion planning with armies 6 to 10, catapults in small cities, old battle plans; laws applied to the whole
  faction; Daedra laws switching Aedra statues; equipment given to the wrong troop type; four equipment recipes that
  produced nothing; regiments that stopped following stood still.
- Most of these points were found while reading and porting the scripts of Current. If one of them is wrong for
  Current too, please report it on the Nexus page.
- Details: "Conquest of Skyrim - Rights and Changes.txt". The full source of every changed script is included.

Changelog
0.1.3
- Lumber mills, tanneries, smelters and cookeries now produce. Their input chest never got its recipe (the function
  that sets it was called nowhere), so every day the logs, hides, ores or raw food went in and straight back to the
  storage, and the daily output stayed at 0. Thanks to CaptPolak for the report. Existing saves work again from the
  next day on, nothing to do.
- Blacksmiths now craft the tasks you give them. The daily update skipped every building with more than one recipe.
- Fisheries now produce food. The plugin calls them "Fishery" while the scripts asked for "Fishing", so every fishery,
  in cities and in settlements, produced nothing, and one built in a settlement was never counted at all.
- Building a cookery no longer stops your smelters. It replaced the smelter list of the city with the cookery list, so
  neither the cookery nor any smelter there produced anything.
- Already affected in your save: open the ledger of each smelter, cookery and settlement fishery once. That files it
  under the right list again.
- Custom equipment for troops, commanders and guards no longer eats your items. The game only remembers which items
  you chose (your soldiers get copies) and then deleted the helper with your real items. They now go back to you
  when you close the window.
- The fishery and cookery bugs were found by a search over all Conquest of Skyrim scripts for copy-paste slips.
0.1.2
- Dragon garrison, the feature Conquest of Skyrim never finished: dragons tamed with Bend Will join your realm through
  the new power "Command Dragons" and guard your cities. Galvatron left only an unreachable draft of it in Current.
- In-game guide for Mod Atlas (optional): how to found your realm, run it and wage war, in 14 articles.
0.1.1
- Fixed black faces of settlers, farmers, hunters, lumberjacks, miners and bards: the 82 race presets they take their
  faces from (and two draugr) had no face data. The build now checks that every character that shows a face has it.
- Fixed purple textures that came from the original: saws and pickaxes of every material, the material crates, a
  dresser and an apple now use Skyrim's own textures, and map markers no longer point to the author's hard drive.
  The build now checks that every texture of every model exists.
- Works with patchers such as Reqtificator (Requiem): troops and settlers take their looks from leveled lists that
  the scripts only fill in game. The plugin left them empty, and patchers stopped on them. Each now has a placeholder
  that the game never picks once the scripts have filled the list.
- Descriptions corrected: Realmforge is built on the Current development build, not on the last release 0.3.9.
0.1.0
- First release.

For other mods
- Papyrus script "Realmforge": GetVersion, OpenMenu, IsFounded, GetRealmName, GetResource, GetStanding, T.
- Mod event "Realmforge_Deed": strArg = deed (realm_founded, city_conquered, city_negotiated, city_plundered,
  city_lost, became_jarl, taxes_raised, taxes_lowered, prisoner_executed, prisoner_pardoned), numArg = hold
  (0 Whiterun, 1 Falkreath, 2 the Reach, 3 Haafingar, 4 Hjaalmarch, 5 the Pale, 6 Winterhold, 7 Eastmarch,
  8 the Rift, -1 none), sender = the person concerned, or None.
- Translations: Data\SKSE\Plugins\Polyglot\Realmforge\<LANGUAGE>.txt, lines "English<TAB>translation".

Building: tools\build.ps1 (xmake + CommonLibSSE-NG, Papyrus compiler, esp\rf_build.py, tools\port_cos.py).

Rights and license
- Realmforge.dll, Realmforge.esp, the RF_* scripts, the window page and the tools are our own work under GPL-3.0
  (see "Realmforge - LICENSE.txt"). Source: https://github.com/IvarsLegacy/Realmforge
- The Conquest of Skyrim material (Realmforge - Conquest.esp, CS_* scripts, meshes, textures, sounds, music) is
  (c) Galvatron304, released by him for others' own versions. It is NOT under the GPL.
- Not included: the war camp tents by Simdrew and the banners by Incaendo that the original used. Realmforge brings its own: 12 tent colours from Skyrim's imperial tents and 62 heraldic banners (tools/own_assets.py).

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public
License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later
version. See LICENSE.txt.
