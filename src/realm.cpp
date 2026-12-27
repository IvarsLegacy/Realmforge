#include "realm.h"

namespace RF
{
	namespace
	{
		std::string Trim(std::string s, std::size_t maxLen)
		{
			while (!s.empty() && std::isspace(static_cast<unsigned char>(s.back()))) s.pop_back();
			std::size_t b = 0;
			while (b < s.size() && std::isspace(static_cast<unsigned char>(s[b]))) ++b;
			s.erase(0, b);
			if (s.size() > maxLen) s.resize(maxLen);
			return s;
		}

		bool WriteString(SKSE::SerializationInterface* i, const std::string& s)
		{
			auto n = static_cast<std::uint32_t>(s.size());
			return i->WriteRecordData(n) && (n == 0 || i->WriteRecordData(s.data(), n));
		}

		bool ReadString(SKSE::SerializationInterface* i, std::string& s)
		{
			std::uint32_t n = 0;
			if (!i->ReadRecordData(n) || n > 4096) return false;
			s.assign(n, '\0');
			return n == 0 || i->ReadRecordData(s.data(), n) == n;
		}
	}

	Realm& Realm::Get()
	{
		static Realm r;
		return r;
	}

	std::string Realm::Found(std::string a_name, std::string a_prefix, std::uint32_t a_color)
	{
		if (founded) return "Your realm already exists.";
		a_name = Trim(std::move(a_name), 40);
		a_prefix = Trim(std::move(a_prefix), 20);
		if (a_name.empty()) return "Give your realm a name.";
		if (a_prefix.empty()) a_prefix = a_name;
		founded = true;
		name = a_name;
		prefix = a_prefix;
		color = a_color < kColorCount ? a_color : 0;
		auto cal = RE::Calendar::GetSingleton();
		foundedDay = cal ? cal->GetDaysPassed() : 0.0f;
		for (auto& v : res) v = 0;
		logger::info("realm founded: '{}' (troops '{}'), colour {}, day {:.2f}", name, prefix, kColorName[color], foundedDay);
		return {};
	}

	int Realm::ResourceByKey(std::string_view key) const
	{
		for (int r = 0; r < kResourceCount; ++r)
			if (key == kResourceKey[r]) return res[r];
		return 0;
	}

	void Realm::Save(SKSE::SerializationInterface* i)
	{
		std::scoped_lock l(lock);
		if (!i->OpenRecord(kRecord, kVersion)) {
			logger::error("co-save: could not open record");
			return;
		}
		std::uint8_t f = founded ? 1 : 0;
		bool ok = i->WriteRecordData(f) && WriteString(i, name) && WriteString(i, prefix) && i->WriteRecordData(color) &&
		          i->WriteRecordData(foundedDay);
		auto count = static_cast<std::uint32_t>(kResourceCount);
		ok = ok && i->WriteRecordData(count);
		for (int r = 0; ok && r < kResourceCount; ++r) ok = i->WriteRecordData(res[r]);
		if (!ok) logger::error("co-save: writing the realm failed");
	}

	void Realm::Load(SKSE::SerializationInterface* i, std::uint32_t version, std::uint32_t)
	{
		std::scoped_lock l(lock);
		if (version < 1 || version > kVersion) {
			logger::error("co-save: realm record version {} unknown (this DLL knows up to {}) - starting without a realm", version, kVersion);
			return;
		}
		std::uint8_t f = 0;
		std::uint32_t count = 0;
		bool ok = i->ReadRecordData(f) && ReadString(i, name) && ReadString(i, prefix) && i->ReadRecordData(color) &&
		          i->ReadRecordData(foundedDay) && i->ReadRecordData(count);
		for (std::uint32_t r = 0; ok && r < count; ++r) {
			std::int32_t v = 0;
			ok = i->ReadRecordData(v);
			if (ok && r < static_cast<std::uint32_t>(kResourceCount)) res[r] = v;  // newer resource types of a later version are skipped
		}
		if (!ok) {
			logger::error("co-save: realm record damaged - starting without a realm");
			founded = false;
			return;
		}
		founded = f != 0;
		if (color >= kColorCount) color = 0;
		loadedRecord = true;
		logger::info("co-save: realm {} (v{})", founded ? std::format("'{}', founded day {:.2f}", name, foundedDay) : "not founded yet"s, version);
	}

	void Realm::Revert()
	{
		std::scoped_lock l(lock);
		founded = false;
		name.clear();
		prefix.clear();
		color = 0;
		foundedDay = 0.0f;
		for (auto& v : res) v = 0;
		loadedRecord = false;
	}
}
