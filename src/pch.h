#pragma once

#pragma warning(push)
#include <RE/Skyrim.h>
#include <REL/Relocation.h>
#include <SKSE/SKSE.h>

#include <format>
#include <mutex>
#include <string>
#include <vector>

#include <spdlog/sinks/basic_file_sink.h>
#pragma warning(pop)

using namespace std::literals;

namespace logger = SKSE::log;

namespace RF
{
	inline constexpr auto kPlugin = "Realmforge.esp"sv;

	inline RE::BSScript::IVirtualMachine* PapyrusVM()
	{
		auto vm = RE::SkyrimVM::GetSingleton();
#ifdef REALMFORGE_BUILD17
		return vm ? vm->GetVMRuntimeData().impl.get() : nullptr;  // CommonLibSSE-NG 22.x: the member moved for 1.7
#else
		return vm ? vm->impl.get() : nullptr;
#endif
	}

	// The ported Conquest of Skyrim plugin. Released as "Realmforge - Conquest.esp"; the old name conquerskyrim.esp is still
	// found (a setup whose DynDOLOD was generated against it keeps working until DynDOLOD is rebuilt). Resolved once
	// after the data is loaded; "" when neither is loaded.
	inline std::string_view CoSPlugin()
	{
		static std::string name;
		static bool        done = false;
		if (!done) {
			auto dh = RE::TESDataHandler::GetSingleton();
			if (!dh) return {};
			for (auto n : { "Realmforge - Conquest.esp", "conquerskyrim.esp" })
				if (dh->LookupModByName(n)) { name = n; break; }
			done = true;
		}
		return name;
	}

	// JSON string escape for the pages
	inline std::string JsonEsc(const std::string& s)
	{
		std::string o;
		o.reserve(s.size());
		for (char c : s) {
			if (c == '"' || c == '\\') { o += '\\'; o += c; }
			else if (c == '\n') o += "\\n";
			else if (static_cast<unsigned char>(c) >= 0x20) o += c;
		}
		return o;
	}
}
