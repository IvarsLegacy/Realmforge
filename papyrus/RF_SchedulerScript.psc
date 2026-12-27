Scriptname RF_SchedulerScript extends Quest
{Realmforge scheduler wake-up. Holds exactly ONE pending game-time update, set to the next due time the DLL reports.
 No polling: the engine calls OnUpdateGameTime once when it is due. All logic is in Realmforge.dll.}

Event OnInit()
	Arm()
EndEvent

Event OnUpdateGameTime()
	Arm()
EndEvent

Function Arm()
	Float hours = Realmforge.Tick()
	If hours > 0.0
		RegisterForSingleUpdateGameTime(hours)
	EndIf
EndFunction
