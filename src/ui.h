#pragma once
// The realm window (Prisma UI or Magelight UI, page view/Realmforge/realm.html).

namespace RF::UI
{
	void Init();              // kDataLoaded
	bool Available();         // a UI host is installed and the page is ready
	bool Open();              // false when no UI host / page not ready
	void Close();
	bool IsOpen();
	void Refresh();
	void SetHotkey(int dxScanCode);  // MCM: opens/closes the window, -1 = none           // redraw if open (language change)
}
