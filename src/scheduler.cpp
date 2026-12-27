#include "scheduler.h"

namespace RF::Scheduler
{
	namespace
	{
		std::mutex    g_lock;
		bool          g_init = false;       // the save has scheduler data / start values are set
		std::int32_t  g_lastDay = 0;        // whole day of the last daily settlement (floor of days passed)
		float         g_lastWarHour = 0.0f; // hours passed at the last war tick
		RE::TESGlobal* g_warInterval = nullptr;  // CoS: CS_EnemyRespawns (hours); absent -> no war tick

		// Bridges to the ported CoS scripts (PLAN.md 6c): a direct method call on the script of a fixed form of the CoS
		// plugin. No mod event, because those registrations would have to be renewed on every load. Fixed local form IDs
		// (our own fork of the plugin, tools/port_cos.py); form missing = CoS part not installed, skipped.
		struct Bridge
		{
			RE::FormID     local;
			const char*    script;
			const char*    method;
			RE::TESForm*   form = nullptr;
		};
		Bridge g_dayBridges[] = {
			{ 0x5D6B243, "CS_EconomyUpdaterNewScript", "RF_OnNewDay" },  // quest CS_EconomyUpdaterNew
			{ 0x5172A56, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },      // the 9 battle spaces (persistent refs)
			{ 0x5172A57, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
			{ 0x5172A58, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
			{ 0x5172A59, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
			{ 0x5172A5A, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
			{ 0x5172A5B, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
			{ 0x5172A5C, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
			{ 0x5172A5D, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
			{ 0x5172A5E, "CS_BattleSpaceRegionAll", "RF_OnNewDay" },
		};
		Bridge g_warBridges[] = {
			{ 0x5172A56, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A57, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A58, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A59, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A5A, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A5B, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A5C, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A5D, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
			{ 0x5172A5E, "CS_BattleSpaceRegionAll", "RF_OnWarTick" },
		};

		template <class T>
		T* FindByEditorID(const char* edid)
		{
			if (auto f = RE::TESForm::LookupByEditorID<T>(edid)) return f;
			auto dh = RE::TESDataHandler::GetSingleton();
			if (!dh) return nullptr;
			for (auto f : dh->GetFormArray<T>()) {
				if (f && _stricmp(f->GetFormEditorID(), edid) == 0) return f;
			}
			return nullptr;
		}

		std::size_t Resolve(Bridge* list, std::size_t n)
		{
			auto dh = RE::TESDataHandler::GetSingleton();
			std::size_t found = 0;
			for (std::size_t k = 0; k < n; ++k) {
				list[k].form = dh ? dh->LookupForm(list[k].local & 0x00FFFFFF, CoSPlugin()) : nullptr;
				if (list[k].form) ++found;
			}
			return found;
		}

		template <class A>
		void CallBridges(Bridge* list, std::size_t n, A arg)
		{
			auto vm = PapyrusVM();
			auto policy = vm ? vm->GetObjectHandlePolicy() : nullptr;
			if (!policy) return;
			std::size_t sent = 0;
			for (std::size_t k = 0; k < n; ++k) {
				auto& b = list[k];
				if (!b.form) continue;
				const auto h = policy->GetHandleForObject(static_cast<RE::VMTypeID>(b.form->GetFormType()), b.form);
				if (h == policy->EmptyHandle()) continue;
				RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> cb;
				auto args = RE::MakeFunctionArguments(A(arg));
				vm->DispatchMethodCall(h, b.script, b.method, args, cb);
				++sent;
			}
			if (sent) logger::info("scheduler: {} call(s) {}", sent, list[0].method);
		}

		float HoursNow()
		{
			auto cal = RE::Calendar::GetSingleton();
			return cal ? cal->GetDaysPassed() * 24.0f : 0.0f;
		}

		float WarInterval()
		{
			if (!g_warInterval) return 0.0f;
			const float h = g_warInterval->value;
			return h >= 1.0f ? h : 0.0f;
		}

		void Send(const char* name, float num)
		{
			SKSE::ModCallbackEvent ev{ name, "", num, nullptr };
			if (auto src = SKSE::GetModCallbackEventSource()) src->SendEvent(&ev);
		}

		void StartValues(float now)
		{
			g_lastDay = static_cast<std::int32_t>(std::floor(now / 24.0f));
			g_lastWarHour = now;
			g_init = true;
		}

		// catch-up points: the game reports these anyway, no checking in between
		template <class E>
		class Sink final : public RE::BSTEventSink<E>
		{
		public:
			explicit Sink(const char* a_why) : why(a_why) {}
			RE::BSEventNotifyControl ProcessEvent(const E*, RE::BSTEventSource<E>*) override
			{
				SKSE::GetTaskInterface()->AddTask([w = why] { Tick(w); });
				return RE::BSEventNotifyControl::kContinue;
			}
			const char* why;
		};
	}

	void Install()
	{
		g_warInterval = FindByEditorID<RE::TESGlobal>("CS_EnemyRespawns");
		const auto d = Resolve(g_dayBridges, std::size(g_dayBridges));
		const auto w = Resolve(g_warBridges, std::size(g_warBridges));
		logger::info("scheduler: CoS bridges {}/{} day, {}/{} war{}", d, std::size(g_dayBridges), w, std::size(g_warBridges),
			d ? "" : " (conquerskyrim.esp not loaded)");
		logger::info("scheduler: war tick {}", g_warInterval ? "from CS_EnemyRespawns" : "off (CS_EnemyRespawns not found)");
		auto holder = RE::ScriptEventSourceHolder::GetSingleton();
		if (!holder) return;
		static Sink<RE::TESSleepStopEvent>     sleep("sleep ended");
		static Sink<RE::TESWaitStopEvent>      wait("wait ended");
		static Sink<RE::TESFastTravelEndEvent> travel("fast travel ended");
		holder->AddEventSink<RE::TESSleepStopEvent>(&sleep);
		holder->AddEventSink<RE::TESWaitStopEvent>(&wait);
		holder->AddEventSink<RE::TESFastTravelEndEvent>(&travel);
	}

	void OnGameLoaded(bool newGame)
	{
		{
			std::scoped_lock l(g_lock);
			if (!g_init || newGame) {
				StartValues(HoursNow());
				logger::info("scheduler: start values set (day {})", g_lastDay);
			}
		}
		Tick(newGame ? "new game" : "game loaded");
	}

	float Tick(const char* why)
	{
		const float now = HoursNow();
		std::int32_t days = 0;
		float warHours = 0.0f;
		float next = 24.0f;
		{
			std::scoped_lock l(g_lock);
			if (!g_init) StartValues(now);
			const auto today = static_cast<std::int32_t>(std::floor(now / 24.0f));
			if (today > g_lastDay) {
				days = today - g_lastDay;
				g_lastDay = today;
			}
			next = (static_cast<float>(g_lastDay + 1) * 24.0f) - now;  // to the next midnight
			if (const float iv = WarInterval(); iv > 0.0f) {
				if (now - g_lastWarHour >= iv) {
					warHours = now - g_lastWarHour;
					g_lastWarHour = now;
				}
				next = (std::min)(next, g_lastWarHour + iv - now);
			}
		}
		if (days > 0) {
			logger::info("scheduler ({}): new day, {} day(s) to settle", why, days);
			Send("RF_NewDay", static_cast<float>(days));
			CallBridges(g_dayBridges, std::size(g_dayBridges), days);
		}
		if (warHours > 0.0f) {
			logger::info("scheduler ({}): war tick after {:.1f} h", why, warHours);
			Send("RF_WarTick", warHours);
			CallBridges(g_warBridges, std::size(g_warBridges), warHours);
		}
		return (std::max)(next, 0.05f);
	}

	void Save(SKSE::SerializationInterface* i)
	{
		std::scoped_lock l(g_lock);
		if (!i->OpenRecord(kRecord, kVersion)) return;
		std::uint8_t init = g_init ? 1 : 0;
		if (!(i->WriteRecordData(init) && i->WriteRecordData(g_lastDay) && i->WriteRecordData(g_lastWarHour)))
			logger::error("co-save: writing the scheduler failed");
	}

	void Load(SKSE::SerializationInterface* i, std::uint32_t version, std::uint32_t)
	{
		std::scoped_lock l(g_lock);
		if (version < 1 || version > kVersion) {
			logger::error("co-save: scheduler record version {} unknown", version);
			return;
		}
		std::uint8_t init = 0;
		if (!(i->ReadRecordData(init) && i->ReadRecordData(g_lastDay) && i->ReadRecordData(g_lastWarHour))) {
			logger::error("co-save: scheduler record damaged - start values on load");
			g_init = false;
			return;
		}
		g_init = init != 0;
		logger::info("co-save: scheduler last day {}, last war tick at {:.1f} h", g_lastDay, g_lastWarHour);
	}

	void Revert()
	{
		std::scoped_lock l(g_lock);
		g_init = false;
		g_lastDay = 0;
		g_lastWarHour = 0.0f;
	}
}
