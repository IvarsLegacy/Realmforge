#pragma once
// Repairs of Conquest of Skyrim script properties that point to deleted records in conquerskyrim.esp
// (fault review 27.12., analysis/review_out_refs_g1.md). Done at runtime instead of a plugin override, so the CoS
// plugin stays untouched (DynDOLOD) and Realmforge.esp keeps Skyrim.esm as its only master.
// Only a property that is still None is set; a value the game or a later fix put there is never overwritten.

namespace RF::CoSFix
{
	void OnGameLoaded();  // kPostLoadGame / kNewGame
}
