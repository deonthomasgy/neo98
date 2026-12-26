// SPDX-License-Identifier: GPL-2.0-or-later
// clang++ -std=c++17 -fsanitize=address,undefined tools/test_dos_video_defaults.cpp -o build/test-dos-video
#include "../src/dos_video_defaults.h"
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>

using DosVideoDefaults::Game;

static std::string Options(Game game, const std::string &cfg, const std::string &pif = {})
{
    DosVm::Launch launch;
    assert(pif.size() < sizeof launch.options);
    strcpy(launch.options, pif.c_str());
    for (int i = 0; i < 2; ++i) // Reapplying must never duplicate a key.
    {
        std::vector<unsigned char> text(cfg.begin(), cfg.end());
        text.resize(cfg.size() + 3);
        DosVideoDefaults::Apply(launch, game, text.data(), (unsigned)cfg.size());
    }
    return launch.options;
}

int main()
{
    const std::string vesa = "[Screen Setup]\r\n;ScreenMode\r\nScreenMode = 1\r\n";
    const std::string duke = vesa + "ScreenWidth = 800\r\nScreenHeight = 600\r\n";
    const std::string blood = vesa + "ScreenWidth = 1024\r\nScreenHeight = 768\r\n";
    assert(Options(Game::Duke, duke) == "cycles_max=500000\n");
    assert(Options(Game::Duke, duke, "sblaster_type=sbpro1") == "sblaster_type=sbpro1\ncycles_max=500000\n");
    assert(Options(Game::Blood, blood) == "svgamem=4\n");
    assert(Options(Game::Blood, vesa + "ScreenHeight=864\nScreenWidth=1152") == "svgamem=4\n");
    assert(Options(Game::Blood, "[screen setup]\nscreenmode=1\nscreenwidth=1280\nscreenheight=1024") == "svgamem=8\n");

    assert(Options(Game::Blood, vesa + "ScreenWidth=1280\nScreenHeight=1024", "svgamem=4") == "svgamem=4");
    assert(Options(Game::Duke, blood).empty());
    assert(Options(Game::Blood, duke).empty());
    assert(Options(Game::Blood, "").empty());
    assert(Options(Game::Blood, vesa + "ScreenWidth=1024\n[Other]\nScreenHeight=768").empty());
    assert(Options(Game::Duke, "[Screen Setup]\nScreenMode=0\nScreenWidth=800\nScreenHeight=600").empty());
    assert(Options(Game::Duke, vesa + "ScreenWidth=800x\nScreenHeight=600").empty());
    for (auto pif : {"cycles_max=200000\n", "cycles=77000", "cycles_scale=2.0", "svga=vesa_nolfb"})
        assert(Options(Game::Duke, duke, pif) == pif);
    for (auto pif : {"svgamem=8\n", "svgamem=1", "machine=vga", "svga=svga_et4000"})
        assert(Options(Game::Blood, blood, pif) == pif);
    std::string full(sizeof(DosVm::Launch::options) - 1, 'x');
    assert(Options(Game::Blood, blood, full) == full);
    puts("DOS VIDEO DEFAULTS PASS");
}
