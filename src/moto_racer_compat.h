// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <string>
#include <string.h>
#include <strings.h>

namespace MotoRacer
{
// Both games ship as MOTO.EXE. Match each one's renderer switch and
// display check together so unrelated executables keep their defaults.
inline bool Matches(const char *path, const void *image, unsigned length)
{
    const char *leaf = strrchr(path, '\\');
    if (strcasecmp(leaf ? leaf + 1 : path, "MOTO.EXE")) return false;
    const auto *first = static_cast<const char *>(image);
    const auto *last = first + length;
    auto contains = [&](const char *text) {
        return std::search(first, last, text, text + strlen(text) + 1) != last;
    };
    return (contains("-noD3D") && contains("16 bit screen mode required !")) ||
           (contains("-NoD3D") && contains("16 BIT SCREEN MODE REQUIRED !"));
}

// The Direct3D renderer stalls during context creation. Default to the
// game's software renderer, keeping an explicit renderer choice intact.
inline std::string CommandLine(const char *path, const char *command)
{
    std::string line = command && *command ? command : std::string("\"") + path + "\"";
    const char *p = line.c_str();
    while (*p)
    {
        p += strspn(p, " \t");
        const bool quoted = *p == '"';
        if (quoted) ++p;
        const size_t n = strcspn(p, quoted ? "\"" : " \t");
        if ((n == 6 && !strncasecmp(p, "-noD3D", n)) ||
            (n == 4 && !strncasecmp(p, "-D3D", n)) ||
            (n == 6 && !strncasecmp(p, "-D3D4M", n))) return line;
        p += n;
        if (quoted && *p) ++p;
    }
    return line + " -noD3D";
}
}
