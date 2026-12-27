Scriptname RF_RealmPowerEffect extends ActiveMagicEffect
{Lesser power "Realm": opens the realm window.}

Event OnEffectStart(Actor akTarget, Actor akCaster)
	If !Realmforge.OpenMenu()
		Debug.Notification(Realmforge.T("Realmforge needs Prisma UI or Magelight UI for its window."))
	EndIf
EndEvent
