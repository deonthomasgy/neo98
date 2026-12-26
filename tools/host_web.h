// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <SDL.h>

namespace HostWeb
{
// In logical SDL window coordinates, before backing scale.
struct Placement {
    unsigned hwnd = 0;
    bool active = false;
    SDL_Rect client{};
    SDL_Rect visible[128]{};
    unsigned count = 0;
};
#ifdef __APPLE__
inline constexpr char Pictures[] = "C:\\My Documents\\My Pictures";
bool PictureSaved(const char *guestPath);
void OpenPictures();
void Present(SDL_Window *, const Placement &, const char *);
bool Pointer();
bool Focused();
bool Edit(unsigned key);
#else
inline void Present(SDL_Window *, const Placement &, const char *) {}
inline bool Pointer() { return false; }
inline bool Focused() { return false; }
inline bool Edit(unsigned) { return false; }
#endif
}
