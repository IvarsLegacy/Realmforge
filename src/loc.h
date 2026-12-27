#pragma once
// Translations through Polyglot (optional, soft): registered as mod "Realmforge". Without Polyglot everything stays English.
// Files: Data\SKSE\Plugins\Polyglot\Realmforge\<LANGUAGE>.txt ("English<TAB>translation").

namespace RF::Loc
{
	void        Init();                    // kPostLoad
	std::string T(const char* english);    // translated text, or the English one
	std::string TableJson();               // {"English":"translation",...} for the page, "{}" without Polyglot
}
