// SPDX-License-Identifier: GPL-2.0-or-later
// clang++ -std=c++17 tools/test_moto_racer_compat.cpp -o /tmp/test-moto && /tmp/test-moto
#include "../src/moto_racer_compat.h"
#include <cassert>

int main()
{
    constexpr char path[] = "C:\\Program Files\\MotoRacer\\Moto.exe";
    constexpr char image[] = "MZ\0-noD3D\0data"; // no display check
    constexpr char game[] = "MZ\0-noD3D\0data\0" "16 bit screen mode required !";
    constexpr char sequel[] = "MZ\0-NoD3D\0data\0" "16 BIT SCREEN MODE REQUIRED !";
    constexpr char mixed[] = "MZ\0-noD3D\0data\0" "16 BIT SCREEN MODE REQUIRED !";
    assert(MotoRacer::Matches(path, game, sizeof game));
    assert(MotoRacer::Matches("C:\\Games\\MotoRacer2\\moto.exe", sequel, sizeof sequel));
    assert(!MotoRacer::Matches("moto.exe", mixed, sizeof mixed));
    assert(!MotoRacer::Matches("moto.exe", sequel, sizeof sequel - 1));
    assert(!MotoRacer::Matches("OTHER.EXE", sequel, sizeof sequel));
    assert(!MotoRacer::Matches(path, image, sizeof image));
    assert(!MotoRacer::Matches(path, game, sizeof game - 1));
    assert(!MotoRacer::Matches("OTHER.EXE", game, sizeof game));
    assert(MotoRacer::CommandLine(path, nullptr) == std::string("\"") + path + "\" -noD3D");
    assert(MotoRacer::CommandLine(path, "moto -us") == "moto -us -noD3D");
    assert(MotoRacer::CommandLine(path, "moto -D3Dextra") == "moto -D3Dextra -noD3D");
    for (const auto line : {"moto -D3D", "moto\t-D3D4M ", "moto -nod3d", "\"moto.exe\" \"-noD3D\" -us"})
        assert(MotoRacer::CommandLine(path, line) == line);
}
