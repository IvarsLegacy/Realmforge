// Papyrus natives, script "Realmforge" (Global Native). Also the public API for other mods.
#include "papyrus.h"
#include "cosdata.h"
#include "legende.h"
#include "loc.h"
#include "realm.h"
#include "scheduler.h"
#include "ui.h"

namespace RF::Papyrus
{
	using VM = RE::BSScript::IVirtualMachine;
	using Tag = RE::StaticFunctionTag;

	std::int32_t GetVersion(Tag*) { return 3; }  // API version, raised when functions are added

	bool OpenMenu(Tag*) { return UI::Open(); }

	// the player's faction exists (Conquest's CS_FactionStarted); the old own founding of the window is not used any more
	bool IsFounded(Tag*)
	{
		auto dh = RE::TESDataHandler::GetSingleton();
		auto g = dh ? dh->LookupForm<RE::TESGlobal>(0x28B902, RF::CoSPlugin()) : nullptr;
		return g && g->value >= 1.0f;
	}

	RE::BSFixedString GetRealmName(Tag*)
	{
		auto& r = Realm::Get();
		std::scoped_lock l(r.lock);
		return r.name;
	}

	// "gold", "food", "metal", "wood"
	std::int32_t GetResource(Tag*, RE::BSFixedString key)
	{
		auto& r = Realm::Get();
		std::scoped_lock l(r.lock);
		return r.ResourceByKey(key.c_str() ? key.c_str() : "");
	}

	// called only by RF_SchedulerScript: runs due jobs, returns game hours until the next wake-up
	float Tick(Tag*) { return Scheduler::Tick("wake-up"); }

	// a Realmforge text in the player's language (Polyglot), English without it
	RE::BSFixedString T(Tag*, RE::BSFixedString english)
	{
		return Loc::T(english.c_str() ? english.c_str() : "");
	}

	// MCM (RF_MCM): settings after every load and on every change
	void ApplySettings(Tag*, bool legende, std::int32_t standingStrength, std::int32_t hotkey)
	{
		Legende::Configure(legende, standingStrength);
		UI::SetHotkey(hotkey);
	}

	bool HasLegende(Tag*) { return Legende::Present(); }

	// a form of the ported Conquest plugin by its local id, whatever the plugin file is called (pch.h CoSPlugin)
	RE::TESForm* CoSForm(Tag*, std::int32_t local)
	{
		auto dh = RE::TESDataHandler::GetSingleton();
		const auto n = CoSPlugin();
		return dh && !n.empty() ? dh->LookupForm(static_cast<RE::FormID>(local) & 0x00FFFFFF, n) : nullptr;
	}

	// Legende link (Conquest scripts call these). city: a city management ref or None (= where the player is)
	std::int32_t ReportAct(Tag*, RE::BSFixedString id, float amount, RE::TESObjectREFR* city, RE::Actor* about)
	{
		if (!id.c_str() || !*id.c_str()) return 0;
		const int hold = city ? CoSData::HoldOf(city) : -1;
		// for every mod (Heartbound listens): ModEvent "Realmforge_Deed", strArg = deed id, numArg = hold, sender = about
		SKSE::GetTaskInterface()->AddTask([act = std::string(id.c_str()), hold, about] {
			SKSE::ModCallbackEvent ev{ "Realmforge_Deed", act.c_str(), static_cast<float>(hold), about };
			if (auto src = SKSE::GetModCallbackEventSource()) src->SendEvent(&ev);
		});
		return static_cast<std::int32_t>(Legende::RecordAct(id.c_str(), amount, hold, about ? about->GetFormID() : 0));
	}

	void ReportRuler(Tag*, RE::TESObjectREFR* city)
	{
		if (!city) return;
		const auto r = CoSData::RulerOf(city);
		Legende::SendRuler(r.hold, r.kind, r.jarl);
	}

	// Legende standing in the city's hold, 0 (neutral) without Legende
	float GetStanding(Tag*, RE::TESObjectREFR* city)
	{
		const int hold = city ? CoSData::HoldOf(city) : -1;
		return Legende::GetStanding(hold);
	}

	// dragon garrison (RF_DragonsScript)
	RE::TESObjectREFR* PlayerCityHere(Tag*) { return CoSData::PlayerCityHere(); }
	RE::TESObjectREFR* FirstPlayerCity(Tag*) { return CoSData::FirstPlayerCity(); }
	bool               IsPlayerCity(Tag*, RE::TESObjectREFR* city) { return CoSData::IsPlayerCity(city); }
	RE::TESObjectREFR* CityGuardMarker(Tag*, RE::TESObjectREFR* city) { return CoSData::CityGuardMarker(city); }
	RE::BSFixedString  CityName(Tag*, RE::TESObjectREFR* city) { return CoSData::CityName(city); }
	RE::TESFaction*    PlayerArmyFaction(Tag*) { return CoSData::PlayerArmyFaction(); }

	bool Register(VM* vm)
	{
		constexpr auto cls = "Realmforge"sv;
		vm->RegisterFunction("GetVersion"sv, cls, GetVersion, true);
		vm->RegisterFunction("OpenMenu"sv, cls, OpenMenu);
		vm->RegisterFunction("IsFounded"sv, cls, IsFounded, true);
		vm->RegisterFunction("GetRealmName"sv, cls, GetRealmName);
		vm->RegisterFunction("GetResource"sv, cls, GetResource);
		vm->RegisterFunction("Tick"sv, cls, Tick);
		vm->RegisterFunction("CoSForm"sv, cls, CoSForm);
		vm->RegisterFunction("T"sv, cls, T);
		vm->RegisterFunction("ApplySettings"sv, cls, ApplySettings);
		vm->RegisterFunction("HasLegende"sv, cls, HasLegende);
		vm->RegisterFunction("ReportAct"sv, cls, ReportAct);
		vm->RegisterFunction("ReportRuler"sv, cls, ReportRuler);
		vm->RegisterFunction("GetStanding"sv, cls, GetStanding);
		vm->RegisterFunction("PlayerCityHere"sv, cls, PlayerCityHere);
		vm->RegisterFunction("FirstPlayerCity"sv, cls, FirstPlayerCity);
		vm->RegisterFunction("IsPlayerCity"sv, cls, IsPlayerCity);
		vm->RegisterFunction("CityGuardMarker"sv, cls, CityGuardMarker);
		vm->RegisterFunction("CityName"sv, cls, CityName);
		vm->RegisterFunction("PlayerArmyFaction"sv, cls, PlayerArmyFaction);
		return true;
	}
}
