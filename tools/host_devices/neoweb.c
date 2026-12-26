/* SPDX-License-Identifier: GPL-2.0-or-later
 * The shell owns the frame, focus, taskbar button and minimize/restore.
 * The host web view owns the client area. No URL or script is passed
 * from the guest into the Mac. */
#include "guest_win32.h"
#define API(dll,ret,name,args) __declspec(dllimport) ret __stdcall name args
API(USER32,H,LoadIconA,(H,S));

static const char name[] = "NeoMeWebKitWindow";
static I __stdcall Browser(H hwnd, U message, U w, I l)
{
    if (message == 2) { PostQuitMessage(0); return 0; }
    if (message == 15) {
        PAINT paint;
        H dc = BeginPaint(hwnd, &paint);
        RECT r;
        GetClientRect(hwnd, &r);
        DrawTextA(dc, "Neo Web requires the NeoMe desktop in windowed or full screen mode.",
                  -1, &r, 0x25);
        EndPaint(hwnd, &paint);
        return 0;
    }
    return DefWindowProcA(hwnd, message, w, l);
}

void mainCRTStartup(void)
{
    H previous = FindWindowA(name, 0);
    if (previous) {
        ShowWindow(previous, 9);
        SetForegroundWindow(previous);
        ExitProcess(0);
    }
    H module = GetModuleHandleA(0);
    CLASS c = {0, Browser, 0, 0, module, LoadIconA(module, (S)1), LoadCursorA(0, (S)32512), (H)6, 0, name};
    RegisterClassA(&c);
    I w = GetSystemMetrics(0), h = GetSystemMetrics(1);
    H hwnd = CreateWindowExA(0, name, "Neo Web", 0x00cf0000, w/16, h/16, w*7/8, h*13/16, 0, 0, module, 0);
    if (!hwnd) ExitProcess(1);
    ShowWindow(hwnd, 3);
    UpdateWindow(hwnd);
    MSG m;
    while (GetMessageA(&m, 0, 0, 0) > 0) {
        TranslateMessage(&m);
        DispatchMessageA(&m);
    }
    ExitProcess(0);
}
