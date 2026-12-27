#include "legende.h"
#include "cosdata.h"

namespace RF::Legende
{
	namespace
	{
		using RecordActFn = std::uint32_t (*)(const char*, float);
		using RecordActAboutFn = std::uint32_t (*)(const char*, float, std::uint32_t);
		using RecordActInFn = std::uint32_t (*)(const char*, float, std::int32_t, std::uint32_t);
		using GetStandingFn = float (*)(std::int32_t);

		constexpr std::uint32_t kRulerMsg = 0x4C475252;  // 'LGRR'

		struct RulerChanged
		{
			std::int32_t  hold;
			std::uint32_t rulerKind;
			std::uint32_t jarl;
		};
		static_assert(sizeof(RulerChanged) == 12);

		struct Api
		{
			bool             looked = false;
			HMODULE          mod = nullptr;
			RecordActFn      act = nullptr;
			RecordActAboutFn actAbout = nullptr;
			RecordActInFn    actIn = nullptr;
			GetStandingFn    standing = nullptr;
			void (*setRuler)(std::int32_t, std::uint32_t, std::uint32_t) = nullptr;  // Legende_SetRuler (newer Legende)
		};

		std::atomic_bool g_enabled{ true };
		std::atomic_int  g_strength{ 10 };

		Api& Get()
		{
			static Api a;
			if (!a.looked) {  // LegendeCore.dll is loaded by SKSE before any game is loaded; look once
				a.looked = true;
				a.mod = GetModuleHandleA("LegendeCore.dll");
				if (a.mod) {
					a.act = reinterpret_cast<RecordActFn>(GetProcAddress(a.mod, "Legende_RecordAct"));
					a.actAbout = reinterpret_cast<RecordActAboutFn>(GetProcAddress(a.mod, "Legende_RecordActAbout"));
					a.actIn = reinterpret_cast<RecordActInFn>(GetProcAddress(a.mod, "Legende_RecordActIn"));
					a.standing = reinterpret_cast<GetStandingFn>(GetProcAddress(a.mod, "Legende_GetStanding"));
					a.setRuler = reinterpret_cast<decltype(a.setRuler)>(GetProcAddress(a.mod, "Legende_SetRuler"));
					logger::info("Legende found (RecordActIn {}, GetStanding {}, SetRuler {})", a.actIn ? "yes" : "no", a.standing ? "yes" : "no", a.setRuler ? "yes" : "no");
				}
			}
			return a;
		}
	}

	bool Present() { return Get().mod != nullptr; }

	std::uint32_t RecordAct(const std::string& act, float amount, int hold, std::uint32_t about)
	{
		auto& a = Get();
		if (!g_enabled) return 0;
		std::uint32_t deed = 0;
		if (a.actIn) deed = a.actIn(act.c_str(), amount, hold, about);
		else if (a.actAbout) deed = a.actAbout(act.c_str(), amount, about);  // Legende 1.3.0: at the player's location
		else if (a.act) deed = a.act(act.c_str(), amount);
		else return 0;
		logger::info("Legende: act {} in hold {} (amount {}, about {:08X}) -> deed {}", act, hold, amount, about, deed);
		return deed;
	}

	float GetStanding(int hold)
	{
		auto& a = Get();
		if (!g_enabled || !a.standing) return 0.0f;
		return a.standing(hold) * static_cast<float>(g_strength.load()) / 10.0f;
	}

	void SendRuler(int hold, std::uint32_t kind, std::uint32_t jarl)
	{
		if (!Present() || !g_enabled || hold < 0 || hold > 9) return;
		auto& a = Get();
		bool  sent = false;
		if (a.setRuler) {  // direct call: works whatever the plugin load order
			a.setRuler(hold, kind, jarl);
			sent = true;
		} else if (auto m = SKSE::GetMessagingInterface()) {
			// SKSE message: arrives only if Legende registered a listener that covers Realmforge (a nullptr-sender
			// listener made in SKSEPluginLoad misses plugins loaded after LegendeCore)
			RulerChanged msg{ hold, kind, jarl };
			sent = m->Dispatch(kRulerMsg, &msg, sizeof(msg), "LegendeCore");
		}
		logger::info("Legende: hold {} ruled by kind {} (jarl {:08X}){}", hold, kind, jarl, sent ? "" : " - NOT delivered (Legende too old?)");
	}

	void OnGameLoaded()
	{
		if (!Present()) return;
		for (const auto& r : CoSData::PlayerRuled()) SendRuler(r.hold, r.kind, r.jarl);
	}

	void Configure(bool enabled, int strength)
	{
		const bool was = g_enabled.exchange(enabled);
		g_strength = std::clamp(strength, 0, 10);
		logger::info("Legende link {}, standing effect {}", enabled ? "on" : "off", g_strength.load());
		if (enabled && !was) OnGameLoaded();  // switched on again: tell Legende where the player rules
	}
}
