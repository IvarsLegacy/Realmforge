#include "cosfix.h"

#undef GetObject  // windows.h macro would turn Variable::GetObject into GetObjectA

namespace RF::CoSFix
{
	namespace
	{

		struct Fix
		{
			std::uint32_t owner;       // local form id in conquerskyrim.esp (the form the script sits on)
			const char*   ownerScript; // script on that form
			const char*   property;
			std::uint32_t value;       // local form id of the new value
			const char*   valueScript; // script of the value to bind (nullptr: a MiscObject without own script)
			const char*   why;
			bool          rebind = false;  // also replace a filled value when it is not exactly valueScript on value
		};

		// clang-format off
		constexpr Fix kFixes[] = {
			// recipes for troop equipment: OutputItem pointed to deleted items, crafting gave nothing
			{ 0x3818BF, "CS_RecipeScript", "OutputItem", 0x3818B7, nullptr, "recipe troop equipment iron" },
			{ 0x3818C2, "CS_RecipeScript", "OutputItem", 0x3818B8, nullptr, "recipe troop equipment elven" },
			{ 0x3818C4, "CS_RecipeScript", "OutputItem", 0x3818BA, nullptr, "recipe troop equipment glass" },
			{ 0x3818C6, "CS_RecipeScript", "OutputItem", 0x3818BC, nullptr, "recipe troop equipment daedric" },
			// hire commander dialogue (050A2B01): the player faction was never filled on the regiments quest
			{ 0x0D0672, "CS_FactionArmyRegimentsScript", "CS_FactionPlayer", 0x3E221D, "CS_FactionManagementMilitary", "regiments quest player faction" },
			// faction start: CS_FactionGovernment carries three scripts of type CS_Faction (CS_Faction, CS_FactionMajor,
			// CS_FactionPlayers) and only CS_Faction has Name filled. CS_StartUpScript.CS_FactionPlayer binds to any of them,
			// so the faction name prompt sometimes never opened ("SetNewName() on a None object", game test 27.12.).
			// Name (the player's CS_NamePlayer ref) goes on all three, whichever one the engine picks.
			{ 0x0095CA, "CS_Faction", "Name", 0x434853, "CS_Name", "faction name (CS_Faction)" },
			{ 0x0095CA, "CS_FactionMajor", "Name", 0x434853, "CS_Name", "faction name (CS_FactionMajor)" },
			{ 0x0095CA, "CS_FactionPlayers", "Name", 0x434853, "CS_Name", "faction name (CS_FactionPlayers)" },
		};
		// clang-format on

		RE::BSTSmartPointer<RE::BSScript::Object> Bound(RE::BSScript::IVirtualMachine* vm, RE::TESForm* form, const char* script)
		{
			RE::BSTSmartPointer<RE::BSScript::Object> obj;
			auto policy = vm->GetObjectHandlePolicy();
			if (!policy || !form) return obj;
			const auto h = policy->GetHandleForObject(static_cast<RE::VMTypeID>(form->GetFormType()), form);
			if (h == policy->EmptyHandle()) return obj;
			vm->FindBoundObject(h, script, obj);
			return obj;
		}
	}

	void OnGameLoaded()
	{
		auto dh = RE::TESDataHandler::GetSingleton();
		auto vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
		if (!dh || !vm || !dh->LookupModByName(CoSPlugin())) return;
		int set = 0;
		for (const auto& f : kFixes) {
			auto owner = dh->LookupForm(f.owner, CoSPlugin());
			auto value = dh->LookupForm(f.value, CoSPlugin());
			auto obj = Bound(vm, owner, f.ownerScript);
			if (!obj || !value) {
				logger::warn("cosfix: {} - form or script not found", f.why);
				continue;
			}
			auto var = obj->GetProperty(f.property);
			if (!var) {
				logger::warn("cosfix: {} - property {} not found", f.why, f.property);
				continue;
			}
			const bool filled = var->IsObject() && var->GetObject();  // IsNoneObject only checks the type
			if (filled && !f.rebind) continue;
			if (f.valueScript) {
				auto v = Bound(vm, value, f.valueScript);
				if (!v) {
					logger::warn("cosfix: {} - value script {} not bound", f.why, f.valueScript);
					continue;
				}
				if (filled && var->GetObject().get() == v.get()) continue;
				var->SetObject(v);
			} else {
				auto misc = value->As<RE::TESObjectMISC>();
				if (!misc) continue;
				RE::BSScript::PackValue(var, misc);
			}
			logger::info("cosfix: {} set", f.why);
			++set;
		}
		if (set) logger::info("cosfix: {} CoS propert{} repaired", set, set == 1 ? "y" : "ies");
	}
}
