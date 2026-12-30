#include "cosdata.h"

#undef GetObject  // windows.h macro would turn Variable::GetObject into GetObjectA

namespace RF::CoSData
{
	namespace
	{
		constexpr std::uint32_t kPlayerFaction = 0x3E221D;  // CS_FactionPlayer (activator ref)
		constexpr std::uint32_t kEconomyQuest = 0xD6B243;   // CS_EconomyUpdaterNew
		constexpr std::uint32_t kFactionStarted = 0x28B902; // CS_FactionStarted (global)

		using ObjPtr = RE::BSTSmartPointer<RE::BSScript::Object>;
		constexpr auto kRefType = static_cast<RE::VMTypeID>(RE::FormType::Reference);

		RE::BSScript::Internal::VirtualMachine* VM() { return RE::BSScript::Internal::VirtualMachine::GetSingleton(); }

		ObjPtr BoundToHandle(RE::VMHandle h, const char* script)
		{
			ObjPtr obj;
			auto   vm = VM();
			if (vm && h) vm->FindBoundObject(h, script, obj);
			return obj;
		}

		ObjPtr Bound(RE::TESForm* form, const char* script)
		{
			auto vm = VM();
			if (!vm || !form) return {};
			auto policy = vm->GetObjectHandlePolicy();
			if (!policy) return {};
			const auto h = policy->GetHandleForObject(static_cast<RE::VMTypeID>(form->GetFormType()), form);
			if (h == policy->EmptyHandle()) return {};
			return BoundToHandle(h, script);
		}

		ObjPtr Bound(RE::BSScript::Object* other, const char* script)  // another script on the same form
		{
			return other ? BoundToHandle(other->GetHandle(), script) : ObjPtr{};
		}

		const RE::BSScript::Variable* Prop(const ObjPtr& o, const char* name)
		{
			return o ? o->GetProperty(name) : nullptr;
		}

		int Int(const ObjPtr& o, const char* name)
		{
			auto v = Prop(o, name);
			return v && v->IsInt() ? v->GetSInt() : 0;
		}

		float Float(const ObjPtr& o, const char* name)
		{
			auto v = Prop(o, name);
			return v && v->IsFloat() ? v->GetFloat() : 0.0f;
		}

		std::string Str(const ObjPtr& o, const char* name)
		{
			auto v = Prop(o, name);
			return v && v->IsString() ? std::string(v->GetString()) : std::string();
		}

		ObjPtr Object(const ObjPtr& o, const char* name)
		{
			auto v = Prop(o, name);
			return v && v->IsObject() ? v->GetObject() : ObjPtr{};
		}

		int Len(const ObjPtr& o, const char* name)
		{
			auto v = Prop(o, name);
			if (!v || !v->IsArray()) return 0;
			auto a = v->GetArray();
			return a ? static_cast<int>(a->size()) : 0;
		}

		RE::TESObjectREFR* Ref(const ObjPtr& o)
		{
			return o ? static_cast<RE::TESObjectREFR*>(o->Resolve(kRefType)) : nullptr;
		}

		// a ReferenceAlias property (CS_GovPosition etc.) -> the actor's name, "" when empty
		std::string AliasActorName(const ObjPtr& o, const char* name)
		{
			auto a = Object(o, name);
			if (!a) return {};
			auto alias = static_cast<RE::BGSRefAlias*>(a->Resolve(RE::BGSRefAlias::VMTYPEID));
			auto actor = alias ? alias->GetActorReference() : nullptr;
			return actor ? std::string(actor->GetDisplayFullName()) : std::string();
		}

		// all items in a storage actor; gold only when goldOnly
		int Count(RE::TESObjectREFR* storage, bool goldOnly)
		{
			if (!storage) return 0;
			int  n = 0;
			auto gold = RE::TESForm::LookupByID(0xF);
			for (auto& [item, data] : storage->GetInventoryCounts()) {
				if (!item || data <= 0) continue;
				if (goldOnly ? item == gold : item != gold) n += data;
			}
			return n;
		}

		std::string FactionName(RE::VMHandle h)
		{
			return Str(BoundToHandle(h, "CS_FactionManagementDiplomacy"), "FactionNameString");
		}

		RE::TESForm* Form(std::uint32_t local)
		{
			auto dh = RE::TESDataHandler::GetSingleton();
			return dh ? dh->LookupForm(local, CoSPlugin()) : nullptr;
		}

		RE::VMHandle FactionHandle(std::uint32_t local)
		{
			auto o = Bound(Form(local), "CS_FactionManagementEconomy");
			return o ? o->GetHandle() : 0;
		}

		RE::VMHandle PlayerFactionHandle()
		{
			auto o = Bound(Form(kPlayerFaction), "CS_FactionManagementEconomy");
			return o ? o->GetHandle() : 0;
		}
	}

	bool Present()
	{
		auto dh = RE::TESDataHandler::GetSingleton();
		return dh && dh->LookupModByName(CoSPlugin());
	}

	// Heartbound (optional): the player's consort, highest bond. Soft: export looked up once, empty without Heartbound.
	std::string ConsortName()
	{
		using Fn = std::uint32_t (*)();
		static Fn fn = [] {
			auto m = GetModuleHandleA("HerzensbandCore.dll");
			return m ? reinterpret_cast<Fn>(GetProcAddress(m, "Heartbound_GetConsort")) : nullptr;
		}();
		if (!fn) return {};
		const auto id = fn();
		auto who = id ? RE::TESForm::LookupByID(id) : nullptr;
		if (!who) return {};
		if (auto a = who->As<RE::Actor>()) return a->GetDisplayFullName() ? a->GetDisplayFullName() : "";
		if (auto n = who->As<RE::TESNPC>()) return n->GetName();
		return {};
	}

	std::string FactionJson()
	{
		if (!Present()) return R"({"present":false})";
		auto started = Form(kFactionStarted) ? Form(kFactionStarted)->As<RE::TESGlobal>() : nullptr;
		const bool founded = started && started->value >= 1.0f;
		auto econ = Bound(Form(kPlayerFaction), "CS_FactionManagementEconomy");
		const auto h = econ ? econ->GetHandle() : 0;
		return std::format(
			R"({{"present":true,"founded":{},"name":"{}","economy":{},"gold":{},"food":{},"materials":{},"equipment":{},"cities":{},"villages":{},"settlements":{},"consort":"{}"}})",
			founded ? "true" : "false", JsonEsc(FactionName(h)), econ && Object(econ, "StorageTreasury") ? "true" : "false",
			Count(Ref(Object(econ, "StorageTreasury")), true), Count(Ref(Object(econ, "StorageFood")), false),
			Count(Ref(Object(econ, "StorageMaterials")), false), Count(Ref(Object(econ, "StorageEquipment")), false),
			Len(econ, "Cities"), Len(econ, "Villages"), Len(econ, "Settlements"), JsonEsc(ConsortName()));
	}

	std::string CitiesJson()
	{
		if (!Present()) return "[]";
		auto upd = Bound(Form(kEconomyQuest), "CS_EconomyUpdaterNewScript");
		auto v = Prop(upd, "CityManagements");
		if (!v || !v->IsArray() || !v->GetArray()) return "[]";
		const auto player = PlayerFactionHandle();
		std::string out = "[";
		auto        arr = v->GetArray();
		for (std::size_t i = 0; i < arr->size(); ++i) {
			const auto& e = (*arr)[i];
			if (!e.IsObject() || !e.GetObject()) continue;
			auto any = e.GetObject();
			auto own = Bound(any.get(), "CS_CityManagementOwnership");
			auto pop = Bound(any.get(), "CS_CityManagementPopulation");
			auto eco = Bound(any.get(), "CS_CityManagementEconomy");
			auto mil = Bound(any.get(), "CS_CityManagementMilitary");
			auto ownerObj = Object(own, "FactionOwnerActivator");
			const auto ownerH = ownerObj ? ownerObj->GetHandle() : 0;
			std::string name = Str(own, "CityNameString");
			if (name.empty()) {
				auto r = Ref(any);
				name = r ? r->GetDisplayFullName() : "?";
			}
			out += std::format(
				R"({}{{"name":"{}","owner":"{}","player":{},"setup":{},"jarl":"{}","steward":"{}","housecarl":"{}","mage":"{}",)"
				R"("pop":{},"popMax":{},"commoners":{},"workers":{},"workersMax":{},"unemployed":{},"guards":{},"guardsMax":{},)"
				R"("happiness":{},"foodDeficit":{},"taxRate":{:.2f},"housingTax":{},"incomeTax":{},"wages":{},)"
				R"("prod":{{"farm":{},"hunting":{},"fishing":{},"mine":{},"lumber":{},"huntingMat":{}}},)"
				R"("bld":{{"farms":{},"hunting":{},"fishing":{},"camps":{},"mines":{},"mills":{},"tanneries":{},"smelters":{},"cookeries":{},"smiths":{},"shops":{},"houses":{},"guardposts":{}}},)"
				R"("barracks":{},"personnel":{},"regHome":{},"regOut":{}}})",
				out.size() > 1 ? "," : "", JsonEsc(name), JsonEsc(FactionName(ownerH)), ownerH && ownerH == player ? "true" : "false",
				Object(eco, "StorageTax") ? "true" : "false", JsonEsc(AliasActorName(own, "Jarl")), JsonEsc(AliasActorName(own, "Steward")),
				JsonEsc(AliasActorName(own, "HouseCarl")), JsonEsc(AliasActorName(own, "CourtMage")),
				Int(pop, "TotalPopulation"), Int(pop, "MaxPopulation"), Int(pop, "PopulationCommoners"), Int(pop, "TotalWorkers"),
				Int(pop, "MaxWorkers"), Int(pop, "Unemployed"), Int(pop, "Guards"), Int(pop, "MaxGuards"), Int(pop, "Happiness"),
				Int(pop, "FoodDeficit"), Float(eco, "IncomeTaxRate"), Int(eco, "HousingTax"), Int(eco, "TotalIncomeTax"), Int(eco, "TotalWages"),
				Int(eco, "ResourceChangeFarmFood"), Int(eco, "ResourceChangeHuntingFood"), Int(eco, "ResourceChangeFishingFood"),
				Int(eco, "ResourceChangeMineMaterials"), Int(eco, "ResourceChangeLumberMaterials"), Int(eco, "ResourceChangeHuntingMaterials"),
				Len(eco, "BuildingsFarms"), Len(eco, "BuildingsHunting"), Len(eco, "BuildingsFishing"), Len(eco, "BuildingsLoggingCamps"),
				Len(eco, "BuildingsMines"), Len(eco, "BuildingsLumberMills"), Len(eco, "BuildingsTanneries"), Len(eco, "BuildingsSmelters"),
				Len(eco, "BuildingsCookeries"), Len(eco, "BuildingsBlacksmiths"), Len(eco, "BuildingsShops"), Len(pop, "BuildingsHouses"),
				Len(eco, "BuildingsGuardPosts"), Int(mil, "BarracksLevel"), Int(mil, "MilitaryPersonnel"), Len(mil, "HomeRegiments"),
				Len(mil, "DeployedRegiments"));
		}
		return out + "]";
	}

	int HoldOf(RE::TESObjectREFR* city)
	{
		static constexpr std::pair<std::string_view, int> kHolds[] = {
			{ "Whiterun", 0 }, { "Falkreath", 1 }, { "Markarth", 2 }, { "Solitude", 3 }, { "Morthal", 4 },
			{ "Dawnstar", 5 }, { "Winterhold", 6 }, { "Windhelm", 7 }, { "Riften", 8 },
		};
		auto own = Bound(city, "CS_CityManagementOwnership");
		const std::string n = Str(own, "CityNameString");
		for (auto& [name, hold] : kHolds)
			if (n.find(name) != std::string::npos) return hold;
		return -1;
	}

	Ruler RulerOf(RE::TESObjectREFR* city)
	{
		Ruler r;
		auto  own = Bound(city, "CS_CityManagementOwnership");
		if (!own) return r;
		r.hold = HoldOf(city);
		auto owner = Object(own, "FactionOwnerActivator");
		const auto h = owner ? owner->GetHandle() : 0;
		if (h && h == PlayerFactionHandle()) r.kind = 1;
		else if (h && h == FactionHandle(0x232BD3)) r.kind = 2;  // CS_FactionMajorEmpireSkyrim
		else if (h && h == FactionHandle(0x232BD5)) r.kind = 3;  // CS_FactionMajorSons
		if (auto a = Object(own, "Jarl")) {
			auto alias = static_cast<RE::BGSRefAlias*>(a->Resolve(RE::BGSRefAlias::VMTYPEID));
			auto actor = alias ? alias->GetActorReference() : nullptr;
			r.jarl = actor ? actor->GetFormID() : 0;
		}
		return r;
	}

	std::vector<Ruler> PlayerRuled()
	{
		std::vector<Ruler> out;
		if (!Present()) return out;
		auto upd = Bound(Form(kEconomyQuest), "CS_EconomyUpdaterNewScript");
		auto v = Prop(upd, "CityManagements");
		if (!v || !v->IsArray() || !v->GetArray()) return out;
		auto arr = v->GetArray();
		for (std::size_t i = 0; i < arr->size(); ++i) {
			const auto& e = (*arr)[i];
			if (!e.IsObject() || !e.GetObject()) continue;
			auto r = RulerOf(Ref(e.GetObject()));
			if (r.kind == 1 && r.hold >= 0) out.push_back(r);
		}
		return out;
	}

	// ---- dragon garrison --------------------------------------------------------------------------------------------
	namespace
	{
		std::vector<RE::TESObjectREFR*> AllCities()
		{
			std::vector<RE::TESObjectREFR*> out;
			if (!Present()) return out;
			auto upd = Bound(Form(kEconomyQuest), "CS_EconomyUpdaterNewScript");
			auto v = Prop(upd, "CityManagements");
			if (!v || !v->IsArray() || !v->GetArray()) return out;
			auto arr = v->GetArray();
			for (std::size_t i = 0; i < arr->size(); ++i) {
				const auto& e = (*arr)[i];
				if (e.IsObject() && e.GetObject())
					if (auto r = Ref(e.GetObject())) out.push_back(r);
			}
			return out;
		}

		RE::BGSLocation* VanillaCity(RE::TESObjectREFR* city)
		{
			auto v = Prop(Bound(city, "CS_CityManagementOwnership"), "VanillaCity");
			if (!v || !v->IsObject() || !v->GetObject()) return nullptr;
			return static_cast<RE::BGSLocation*>(v->GetObject()->Resolve(static_cast<RE::VMTypeID>(RE::FormType::Location)));
		}

		RE::TESObjectREFR* RefProp(RE::TESObjectREFR* city, const char* name)
		{
			return Ref(Object(Bound(city, "CS_CityManagementOwnership"), name));
		}
	}

	bool IsPlayerCity(RE::TESObjectREFR* city) { return city && RulerOf(city).kind == 1; }

	RE::TESObjectREFR* CityGuardMarker(RE::TESObjectREFR* city)
	{
		if (!city) return nullptr;
		if (auto m = RefProp(city, "DefensiveExteriorMarker")) return m;
		return RefProp(city, "HQExteriorMarker");
	}

	std::string CityName(RE::TESObjectREFR* city)
	{
		std::string n = Str(Bound(city, "CS_CityManagementOwnership"), "CityNameString");
		if (n.empty())
			if (auto loc = VanillaCity(city)) n = loc->GetFullName();
		return n;
	}

	RE::TESObjectREFR* FirstPlayerCity()
	{
		for (auto c : AllCities())
			if (IsPlayerCity(c)) return c;
		return nullptr;
	}

	RE::TESObjectREFR* PlayerCityHere()
	{
		auto player = RE::PlayerCharacter::GetSingleton();
		if (!player) return nullptr;
		auto here = player->GetCurrentLocation();
		for (auto c : AllCities()) {
			if (!IsPlayerCity(c)) continue;
			// inside the city (its location or a child of it, e.g. a house) ...
			if (auto loc = VanillaCity(c))
				for (auto l = here; l; l = l->parentLoc)
					if (l == loc) return c;
			// ... or outside close to its walls (same worldspace, 80 m around the defence marker)
			auto m = CityGuardMarker(c);
			if (m && !player->GetParentCell()->IsInteriorCell() && m->GetWorldspace() == player->GetWorldspace() &&
				m->GetPosition().GetDistance(player->GetPosition()) < 6000.0f)
				return c;
		}
		return nullptr;
	}

	RE::TESFaction* PlayerArmyFaction()
	{
		auto mil = Bound(Form(kPlayerFaction), "CS_FactionManagementMilitary");
		auto v = Prop(mil, "ArmyFaction");
		if (!v || !v->IsObject() || !v->GetObject()) return nullptr;
		return static_cast<RE::TESFaction*>(v->GetObject()->Resolve(static_cast<RE::VMTypeID>(RE::FormType::Faction)));
	}
}

