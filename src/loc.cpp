#include "loc.h"
#include "PolyglotAPI.h"
#include "ui.h"

namespace RF::Loc
{
	namespace
	{
		Polyglot::IV1* g_tf = nullptr;
		constexpr auto kMod = "Realmforge";

		void OnLanguage(const char*, const char* language, void*)
		{
			logger::info("Polyglot: language {}", language ? language : "?");
			UI::Refresh();  // the window redraws with the new table (if it is open)
		}
	}

	void Init()
	{
		g_tf = Polyglot::Get();
		if (!g_tf) {
			logger::info("Polyglot not installed - English texts");
			return;
		}
		// the MCM page reads its texts through Polyglot at runtime, nothing needs a restart
		g_tf->Register(kMod, "Realmforge", "", OnLanguage, nullptr);
		logger::info("registered with Polyglot");
	}

	std::string T(const char* english)
	{
		if (g_tf)
			if (auto t = g_tf->Translate(kMod, english)) return t;
		return english;
	}

	std::string TableJson()
	{
		if (g_tf)
			if (auto j = g_tf->GetTableJson(kMod); j && *j) return j;
		return "{}";
	}
}
