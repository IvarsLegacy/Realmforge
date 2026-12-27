#pragma once
// The whole state of the player's realm. Lives in the DLL and is saved in the SKSE co-save (not in quest variables),
// so new versions can read old saves through the record version.

namespace RF
{
	enum Resource : int { kGold, kFood, kMetal, kWood, kResourceCount };
	inline constexpr const char* kResourceKey[kResourceCount] = { "gold", "food", "metal", "wood" };

	inline constexpr std::uint32_t kColorCount = 6;
	inline constexpr const char*   kColorName[kColorCount] = { "Crimson", "Royal Blue", "Forest Green", "Gold", "Black", "White" };

	struct Realm
	{
		static constexpr std::uint32_t kSerialID = 'RLMF';
		static constexpr std::uint32_t kRecord = 'REAL';
		static constexpr std::uint32_t kVersion = 1;

		static Realm& Get();

		std::mutex lock;

		bool          founded = false;
		std::string   name;          // "The Iron Crown"
		std::string   prefix;        // troop name prefix, "Crown"
		std::uint32_t color = 0;     // index into kColorName
		float         foundedDay = 0.0f;  // Calendar days passed at founding
		std::int32_t  res[kResourceCount]{};
		bool          loadedRecord = false;  // this save had Realmforge data

		// returns an error text, empty on success
		std::string Found(std::string a_name, std::string a_prefix, std::uint32_t a_color);
		int         ResourceByKey(std::string_view key) const;

		void Save(SKSE::SerializationInterface* i);
		void Load(SKSE::SerializationInterface* i, std::uint32_t version, std::uint32_t length);
		void Revert();
	};
}
