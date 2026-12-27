#pragma once
// Scheduler without polling (PLAN.md 6c). The DLL keeps the due times; exactly ONE game-time wake-up is pending at any
// time (quest RF_Scheduler, RegisterForSingleUpdateGameTime(hours until due)). Missed time is caught up whenever the game
// reports something anyway: sleep / wait / fast travel ended, game loaded. Everything downstream works on elapsed time,
// so a late or merged day is not an error.
// Due jobs are announced as SKSE mod events (any Papyrus script, CoS bridge or partner mod can listen):
//   RF_NewDay   numArg = days since the last daily settlement (>= 1), strArg = ""
//   RF_WarTick  numArg = hours since the last war tick

namespace RF::Scheduler
{
	inline constexpr std::uint32_t kRecord = 'SCHD';
	inline constexpr std::uint32_t kVersion = 1;

	void Install();                 // kDataLoaded: event sinks
	void OnGameLoaded(bool newGame);
	float Tick(const char* why);    // runs due jobs, returns hours until the next one (for the wake-up)

	void Save(SKSE::SerializationInterface* i);
	void Load(SKSE::SerializationInterface* i, std::uint32_t version, std::uint32_t length);
	void Revert();
}
