Scriptname RF_DragonPowerEffect extends ActiveMagicEffect
{Realmforge: the lesser power "Command Dragons" (Realmforge.esp 0x805) opens the dragon menu of RF_DragonsScript.}

Event OnEffectStart(Actor akTarget, Actor akCaster)
	RF_DragonsScript q = Game.GetFormFromFile(0x804, "Realmforge.esp") as RF_DragonsScript
	if q
		q.OpenMenu()
	endif
EndEvent
