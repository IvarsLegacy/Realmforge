// Realmforge (working title) - found your own realm, conquer territory, become High King. SKSE part.
// Design rules (PLAN.md section 6): the whole state lives here and in the co-save, everything runs on events (no timers
// that poll), all partner mods are optional.
#include "legende.h"
#include "loc.h"
#include "cosfix.h"
#include "papyrus.h"
#include "realm.h"
#include "scheduler.h"
#include "ui.h"

namespace
{
	void SetupLog()
	{
		auto path = SKSE::log::log_directory();
		if (!path) return;
		*path /= "Realmforge.log";
		auto sink = std::make_shared<spdlog::sinks::basic_file_sink_mt>(path->string(), true);
		auto log = std::make_shared<spdlog::logger>("Realmforge", sink);
		log->set_pattern("[%H:%M:%S] [%l] %v");
		log->set_level(spdlog::level::info);
		log->flush_on(spdlog::level::info);
		spdlog::set_default_logger(log);
	}

	// the MCM quest (Realmforge.esp 0x803, RF_MCM extends SKI_ConfigBase) has no player alias: the DLL calls its
	// OnGameReload after every load (registers the menu with SkyUI / MCM Replacer, sends the settings back to the DLL)
	void ReloadMCM()
	{
		auto dh = RE::TESDataHandler::GetSingleton();
		auto quest = dh ? dh->LookupForm<RE::TESQuest>(0x803, RF::kPlugin) : nullptr;
		auto vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
		if (!quest || !vm) return;
		auto policy = vm->GetObjectHandlePolicy();
		const auto h = policy ? policy->GetHandleForObject(RE::TESQuest::FORMTYPE, quest) : 0;
		if (!h) return;
		RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> cb;
		auto args = RE::MakeFunctionArguments();
		if (vm->DispatchMethodCall(h, "RF_MCM", "OnGameReload", args, cb)) logger::info("MCM reloaded");
		else logger::warn("MCM: OnGameReload not dispatched (SkyUI or MCM Replacer missing?)");
	}

	// lesser powers every player gets: "Realm" (Realmforge.esp 0x800, opens the realm window) and "Command Dragons"
	// (0x805, dragon garrison, RF_DragonsScript)
	void GivePower(RE::FormID local, const char* name)
	{
		auto dh = RE::TESDataHandler::GetSingleton();
		auto spell = dh ? dh->LookupForm<RE::SpellItem>(local, RF::kPlugin) : nullptr;
		auto player = RE::PlayerCharacter::GetSingleton();
		if (!spell) {
			logger::warn("power {:X} not found in {} - is the plugin active?", local, RF::kPlugin);
			return;
		}
		if (player && !player->HasSpell(spell)) {
			player->AddSpell(spell);
			logger::info("power '{}' added", name);
		}
	}

	// the dragon quest (0x804) has no player alias: mod event registrations end with every load, the DLL re-arms them
	void ArmDragons()
	{
		auto dh = RE::TESDataHandler::GetSingleton();
		auto quest = dh ? dh->LookupForm<RE::TESQuest>(0x804, RF::kPlugin) : nullptr;
		auto vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
		if (!quest || !vm) return;
		auto policy = vm->GetObjectHandlePolicy();
		const auto h = policy ? policy->GetHandleForObject(RE::TESQuest::FORMTYPE, quest) : 0;
		if (!h) return;
		RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> cb;
		auto args = RE::MakeFunctionArguments();
		if (!vm->DispatchMethodCall(h, "RF_DragonsScript", "Arm", args, cb)) logger::warn("dragons: Arm not dispatched");
	}

	void OnMessage(SKSE::MessagingInterface::Message* m)
	{
		switch (m->type) {
		case SKSE::MessagingInterface::kPostLoad:
			RF::Loc::Init();
			break;
		case SKSE::MessagingInterface::kDataLoaded:
			RF::UI::Init();
			RF::Scheduler::Install();
			break;
		case SKSE::MessagingInterface::kPostLoadGame:
		case SKSE::MessagingInterface::kNewGame:
			GivePower(0x800, "Realm");
			GivePower(0x805, "Command Dragons");
			ArmDragons();
			{
				auto& r = RF::Realm::Get();
				std::scoped_lock l(r.lock);
				if (!r.loadedRecord && m->type == SKSE::MessagingInterface::kPostLoadGame)
					logger::info("this save has no Realmforge data yet");
			}
			RF::CoSFix::OnGameLoaded();
			if (m->type == SKSE::MessagingInterface::kPostLoadGame) {
				ReloadMCM();
				RF::Legende::OnGameLoaded();
			}
			RF::Scheduler::OnGameLoaded(m->type == SKSE::MessagingInterface::kNewGame);
			break;
		default:
			break;
		}
	}
}

SKSEPluginLoad(const SKSE::LoadInterface* skse)
{
	SKSE::Init(skse);
	SetupLog();
	const auto ver = REL::Module::get().version();
	logger::info("Realmforge 0.1.3 loaded, game {}.{}.{}", ver[0], ver[1], ver[2]);
	SKSE::GetMessagingInterface()->RegisterListener(OnMessage);
	SKSE::GetPapyrusInterface()->Register(RF::Papyrus::Register);
	auto s = SKSE::GetSerializationInterface();
	s->SetUniqueID(RF::Realm::kSerialID);
	s->SetSaveCallback([](SKSE::SerializationInterface* i) {
		RF::Realm::Get().Save(i);
		RF::Scheduler::Save(i);
	});
	s->SetLoadCallback([](SKSE::SerializationInterface* i) {
		std::uint32_t type, version, length;
		while (i->GetNextRecordInfo(type, version, length)) {
			if (type == RF::Realm::kRecord) RF::Realm::Get().Load(i, version, length);
			else if (type == RF::Scheduler::kRecord) RF::Scheduler::Load(i, version, length);
		}
	});
	s->SetRevertCallback([](SKSE::SerializationInterface*) {
		RF::Realm::Get().Revert();
		RF::Scheduler::Revert();
	});
	return true;
}
