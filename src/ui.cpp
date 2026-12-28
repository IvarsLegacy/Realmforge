// Realmforge - realm window in the house style of the user's Prisma menus (Delicious, Heartbound, Legende): tabs for the
// realm overview and the cities; the data comes from the ported Conquest of Skyrim scripts (cosdata.cpp).
// The page does the layout; the DLL sends the state as JSON (render({...})) and gets the player's choices back through
// JS listeners. Input: mouse on the page; Esc or controller B closes. Under Magelight UI the page sends keys itself (rfKey).
#include "ui.h"
#include "PrismaUI_API.h"
#include "cosdata.h"
#include "loc.h"
#include "realm.h"
#include "uihost.h"

namespace RF::UI
{
	namespace
	{
		PRISMA_UI_API::IVPrismaUI1* g_prisma = nullptr;
		PrismaView                  g_view = 0;
		std::atomic_bool            g_ready{ false };
		std::atomic_bool            g_open{ false };
		std::atomic_int             g_hotkey{ -1 };
		std::atomic_bool            g_openWhenReady{ false };  // the first Open() creates the view and opens it once the page is loaded
		void ShowNow();
		void OnRefresh(const char*);
		void OnKey(const char*);
		void OnClose(const char*);

		void Render()
		{
			if (!g_prisma || !g_view || !g_ready) return;
			const std::string json = std::format(R"({{"faction":{},"cities":{},"tr":{},"version":"0.1.0"}})", CoSData::FactionJson(), CoSData::CitiesJson(), Loc::TableJson());
			g_prisma->Invoke(g_view, std::format("render({});", json).c_str());
		}

		void Nav(const char* action)
		{
			if (!g_open || !g_prisma || !g_view) return;
			g_prisma->Invoke(g_view, std::format("nav(\"{}\");", action).c_str());
		}

		void DoClose()
		{
			if (!g_open) return;
			g_open = false;
			if (g_prisma && g_view) {
				g_prisma->Unfocus(g_view);
				g_prisma->Hide(g_view);
			}
		}

		// Prisma UI: Esc / controller B close the window (keyboard text goes to the page itself)
		class Input final : public RE::BSTEventSink<RE::InputEvent*>
		{
		public:
			RE::BSEventNotifyControl ProcessEvent(RE::InputEvent* const* a_event, RE::BSTEventSource<RE::InputEvent*>*) override
			{
				if (!a_event) return RE::BSEventNotifyControl::kContinue;
				if (!g_open) {  // MCM hotkey: open the window in the game world (no menu, not paused)
					const int hk = g_hotkey;
					if (hk <= 0) return RE::BSEventNotifyControl::kContinue;
					for (auto e = *a_event; e; e = e->next) {
						auto b = e->AsButtonEvent();
						if (!b || !b->IsDown() || b->GetDevice() != RE::INPUT_DEVICE::kKeyboard || static_cast<int>(b->GetIDCode()) != hk) continue;
						auto ui = RE::UI::GetSingleton();
						if (ui && !ui->GameIsPaused() && !ui->IsMenuOpen(RE::Console::MENU_NAME)) Open();
					}
					return RE::BSEventNotifyControl::kContinue;
				}
				for (auto e = *a_event; e; e = e->next) {
					auto b = e->AsButtonEvent();
					if (!b || !b->IsDown()) continue;
					if (b->GetDevice() == RE::INPUT_DEVICE::kKeyboard && static_cast<int>(b->GetIDCode()) == g_hotkey) {  // the hotkey closes it again
						SKSE::GetTaskInterface()->AddTask([] { DoClose(); });
						continue;
					}
					if (UIHost::IsMagelight() && b->GetDevice() != RE::INPUT_DEVICE::kGamepad) continue;  // the page sends them (rfKey)
					const auto code = b->GetIDCode();
					const auto dev = b->GetDevice();
					if (dev == RE::INPUT_DEVICE::kKeyboard && code == 1) {  // Esc (Prisma UI; the page handles the other keys)
						SKSE::GetTaskInterface()->AddTask([] { DoClose(); });
						continue;
					}
					if (dev != RE::INPUT_DEVICE::kGamepad) continue;
					const char* a = nullptr;
					switch (code) {
					case 0x0001: a = "up"; break;
					case 0x0002: a = "down"; break;
					case 0x0004: a = "left"; break;
					case 0x0008: a = "right"; break;
					case 0x0100: a = "left"; break;   // LB: previous tab
					case 0x0200: a = "right"; break;  // RB: next tab
					case 0x1000: a = "accept"; break;
					case 0x2000: a = "back"; break;
					default: break;
					}
					if (!a) continue;
					if (std::string_view(a) == "back") SKSE::GetTaskInterface()->AddTask([] { DoClose(); });
					else SKSE::GetTaskInterface()->AddTask([a] { Nav(a); });
				}
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		void OnDomReady(PrismaView v)
		{
			if (g_prisma) g_prisma->Hide(v);
			g_ready = true;
			logger::info("realm window ready");
			if (g_openWhenReady.exchange(false)) SKSE::GetTaskInterface()->AddTask([] { ShowNow(); });
		}

		// The view is created on the first opening, in the running game on the main thread - not at kDataLoaded:
		// two Prisma/Magelight views created while the engine's job threads load (Legende does the same there) are
		// the suspect of two crashes at the first start (EXCEPTION_BREAKPOINT in a job thread, 27.12.).
		void CreateViewNow()
		{
			if (g_view || !g_prisma) return;
			g_view = g_prisma->CreateView("Realmforge/realm.html", OnDomReady);
			g_prisma->Hide(g_view);
			g_prisma->RegisterJSListener(g_view, "rfRefresh", OnRefresh);
			g_prisma->RegisterJSListener(g_view, "rfKey", OnKey);
			g_prisma->RegisterJSListener(g_view, "rfClose", OnClose);
			logger::info("realm window created on {}", UIHost::Name());
		}

		void ShowNow()
		{
			if (g_open || !g_ready) return;
			Render();
			g_prisma->Show(g_view);
			if (!g_prisma->Focus(g_view, true) && UIHost::IsMagelight()) {
				g_prisma->Hide(g_view);
#ifdef REALMFORGE_BUILD17
				RE::SendHUDMessage::ShowHUDMessage(Loc::T("Another menu is open - close it first.").c_str(), nullptr, true);
#else
				RE::DebugNotification(Loc::T("Another menu is open - close it first.").c_str());
#endif
				return;
			}
			g_open = true;
		}

		// the page asks for fresh data (tab change)
		void OnRefresh(const char*)
		{
			SKSE::GetTaskInterface()->AddTask([] { Render(); });
		}

		void OnClose(const char*)
		{
			SKSE::GetTaskInterface()->AddTask([] { DoClose(); });
		}

		// Magelight UI: keys from the page ("up:1" pressed, "up:0" released)
		void OnKey(const char* arg)
		{
			std::string s = arg ? arg : "";
			const auto  c = s.rfind(':');
			if (c == std::string::npos || s.substr(c + 1) != "1") return;
			std::string a = s.substr(0, c);
			if (a.size() > 2 && a.compare(0, 2, "dx") == 0) {  // a key as DirectX scan code: only the MCM hotkey matters (closes)
				int code = 0;
				try { code = std::stoi(a.substr(2)); } catch (...) { return; }
				if (code > 0 && code == g_hotkey) SKSE::GetTaskInterface()->AddTask([] { DoClose(); });
				return;
			}
			if (a == "wheelup") a = "up";
			else if (a == "wheeldown") a = "down";
			if (a == "back") SKSE::GetTaskInterface()->AddTask([] { DoClose(); });
			else SKSE::GetTaskInterface()->AddTask([a] { Nav(a.c_str()); });
		}
	}

	void Init()
	{
		g_prisma = UIHost::Acquire();
		if (!g_prisma) {
			logger::info("neither Prisma UI nor Magelight UI installed - no realm window");
			return;
		}
		logger::info("realm window will run on {} (view created at the first opening)", UIHost::Name());
		static Input input;
		if (auto mgr = RE::BSInputDeviceManager::GetSingleton()) mgr->AddEventSink(&input);
	}

	bool Available() { return g_prisma != nullptr; }

	bool IsOpen() { return g_open; }

	bool Open()
	{
		if (!Available()) return false;
		SKSE::GetTaskInterface()->AddTask([] {
			if (g_open) return;
			if (!g_ready) {  // first opening: create the page, it opens itself when loaded
				g_openWhenReady = true;
				CreateViewNow();
				return;
			}
			ShowNow();
		});
		return true;
	}

	void Close()
	{
		SKSE::GetTaskInterface()->AddTask([] { DoClose(); });
	}

	void Refresh()
	{
		SKSE::GetTaskInterface()->AddTask([] {
			if (g_open) Render();
		});
	}

	void SetHotkey(int dxScanCode)
	{
		g_hotkey = dxScanCode;
	}
}
