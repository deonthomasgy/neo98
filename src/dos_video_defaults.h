// SPDX-License-Identifier: GPL-2.0-or-later
// S3 VESA defaults for DOS games. Set them before the core allocates video
// RAM and starts its CPU. Only the launch (including a saved launch) gets
// these options. The game's CFG and the PIF are left alone.
#pragma once
#include "dos_vm.h"
#include "win98_profile_buffer.h"
#include <string.h>

namespace DosVideoDefaults
{
enum class Game { Duke, Blood };

// The PIF's machine options are newline-delimited. Match whole keys so a
// custom value in another option cannot look like a setting.
inline bool Overridden(const char *options, const char *key, const char *standard = nullptr)
{
    const size_t n = strlen(key);
    for (const char *p = options; *p;)
    {
        size_t length = 0;
        while (p[length] && p[length] != '\n') ++length;
        if (length > n && p[n] == '=' && !strncmp(p, key, n))
            return !standard || length != n + 1 + strlen(standard) || strncmp(p + n + 1, standard, strlen(standard));
        p += length;
        if (*p) ++p;
    }
    return false;
}

// The caller provides a writable copy with space for Normalize's CR/LF/NUL.
inline const char *Apply(DosVm::Launch &launch, Game game, unsigned char *cfg, unsigned bytes)
{
    char *options = launch.options;
    if (Overridden(options, "machine", "svga") || Overridden(options, "svga", "svga_s3")) return nullptr;
    const unsigned size = Win98Profile::Normalize(cfg, bytes, bytes + 3);
    auto setting = [&](const char *key, const char *expected) {
        unsigned char value[16] = {};
        Win98Profile::String(cfg, size, (const unsigned char *)"Screen Setup", (const unsigned char *)key,
                             nullptr, value, sizeof value);
        return !strcmp((const char *)value, expected);
    };
    auto mode = [&](const char *width, const char *height) {
        return setting("ScreenWidth", width) && setting("ScreenHeight", height);
    };
    if (!setting("ScreenMode", "1")) return nullptr; // VESA 2.0
    const char *option = nullptr;
    if (game == Game::Duke && mode("800", "600") && !Overridden(options, "cycles_max") &&
        !Overridden(options, "cycles", "max") && !Overridden(options, "cycles_scale", "1.0"))
        option = "cycles_max=500000";
    if (game == Game::Blood && !Overridden(options, "svgamem"))
    {
        // Four complete 8-bit pages fit in 4 MB through 1152x864.
        // At 1280x1024 only three fit and the HUD flashes during turns.
        if (mode("1024", "768") || mode("1152", "864")) option = "svgamem=4";
        else if (mode("1280", "1024")) option = "svgamem=8";
    }
    if (!option) return nullptr;

    size_t used = strlen(options);
    const bool separate = used && options[used - 1] != '\n';
    const size_t length = strlen(option);
    if (used + separate + length + 2 > sizeof launch.options) return nullptr;
    if (separate) options[used++] = '\n';
    memcpy(options + used, option, length);
    options[used + length] = '\n';
    options[used + length + 1] = 0;
    return option;
}
} // namespace DosVideoDefaults
