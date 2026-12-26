// SPDX-License-Identifier: GPL-2.0-or-later
// clang++ -std=c++17 -fsanitize=address,undefined tools/test_dos_sound_defaults.cpp -o build/test-dos-sound
#include "../src/dos_sound_defaults.h"
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>

static std::string Apply(const std::string &input, bool expected)
{
    std::vector<char> cfg(input.begin(), input.end());
    unsigned size = (unsigned)cfg.size();
    cfg.resize(size + 3);
    assert(DosSoundDefaults::Configure(cfg.data(), size) == expected);
    assert(cfg[size] == 0);
    return std::string(cfg.data(), size);
}

int main()
{
    using namespace DosSoundDefaults;
    assert(StandardCard(""));
    assert(StandardCard("cycles=max\nsblaster_type=sb16\nsblaster_conf=A220 I5 D1 H5\n"));
    assert(!StandardCard("sblaster_type=none"));
    assert(!StandardCard("sblaster_conf=A220 I7 D1 H5"));

    const std::string before = std::string(Setup) + "[Screen Setup]\r\nScreenWidth = 800\r\n[Sound Setup]\r\n; \r\n; \r\n";
    const std::string after = std::string(Ports) + "[KeyDefinitions]\r\nFire = \"Space\"\r\n[Options]\r\nFxOn = ";
    const std::string tail = "\r\nMusicOn = 1\r\nPlayCD = 0\r\n";
    const auto factory = before + Silent + after + "0" + tail;
    const auto enabled = Apply(factory, true);
    assert(enabled == before + Sound + after + "1" + tail);
    assert(Apply(enabled, false) == enabled);
    for (const char *key : {"Shadow Warrior", "FXVolume", "MusicDevice", "NumBits", "BlasterInterrupt",
                            "FxOn", "MusicOn", "PlayCD"})
    {
        auto edited = factory;
        edited[edited.find(key) + (std::string(key) == "Shadow Warrior" ? 0 : strlen(key) + 3)] = '9';
        assert(Apply(edited, false) == edited);
    }
    for (size_t n = 0; n < factory.size(); ++n)
        assert(Apply(factory.substr(0, n), false) == factory.substr(0, n));
    puts("DOS SOUND DEFAULTS PASS");
}
