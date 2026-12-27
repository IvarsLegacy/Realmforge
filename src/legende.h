#pragma once
// Optional link to Legende (LegendeCore.dll, Legende 1.3.0+; RecordActIn/GetStanding from 1.3.1). Agreed with the Legende
// chat 27.12.: Realmforge reports the player's deeds as a ruler and sends a change of ruler (SKSE message 'LGRR');
// it reads standing in its own daily step. Without Legende everything here does nothing and standing is neutral (0).
// Deeds (ids in Legende's deeds.json): realm_founded, city_conquered, city_negotiated, became_jarl, city_plundered,
// prisoner_executed, prisoner_pardoned, taxes_raised, taxes_lowered. Weights belong to Legende.

namespace RF::Legende
{
	bool Present();

	// hold: Legende's numbering (0 WR 1 FK 2 RE 3 HA 4 HJ 5 PA 6 WI 7 EM 8 RI 9 SO), -1 = where the player is
	std::uint32_t RecordAct(const std::string& act, float amount, int hold, std::uint32_t about);
	float         GetStanding(int hold);

	// rulerKind: 0 vanilla/other, 1 player, 2 Empire, 3 Stormcloaks
	void SendRuler(int hold, std::uint32_t kind, std::uint32_t jarl);

	void OnGameLoaded();

	// MCM: link on/off, standing effect 0..10 (GetStanding is scaled by strength/10; 0 when off)
	void Configure(bool enabled, int strength);  // kPostLoadGame / kNewGame: sends the holds the player rules (Legende keeps nothing)
}
