#pragma once
// Reads the state of the ported Conquest of Skyrim scripts (conquerskyrim.esp) for the realm window: the player's faction
// and the nine cities. Read only, on the game thread (SKSE task), no polling: the window asks when it opens or changes tab.

namespace RF::CoSData
{
	bool Present();  // conquerskyrim.esp is loaded

	// JSON object: {"founded":bool,"name":"...","gold":n,"food":n,"materials":n,"equipment":n,"cities":n,...}
	std::string FactionJson();

	// JSON array of cities: [{"name":"Whiterun","owner":"...","player":bool,"jarl":"...","pop":n,...}, ...]
	std::string CitiesJson();

	// Legende's hold number for a city ref with CS_CityManagementOwnership (0 Whiterun ... 8 Riften), -1 when unknown
	int HoldOf(RE::TESObjectREFR* city);

	struct Ruler
	{
		int           hold = -1;
		std::uint32_t kind = 0;  // 0 other, 1 player, 2 Empire, 3 Stormcloaks
		std::uint32_t jarl = 0;  // form id of the jarl actor, 0 when none
	};
	Ruler RulerOf(RE::TESObjectREFR* city);
	std::vector<Ruler> PlayerRuled();  // all cities the player's faction holds
}
