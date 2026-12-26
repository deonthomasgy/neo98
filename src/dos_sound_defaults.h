// SPDX-License-Identifier: GPL-2.0-or-later
// Shadow Warrior 1.2 saves "no card" even when DOS has BLASTER set.
// Only initialize the factory state. In particular, muting a configured
// device in the game must survive subsequent launches.
#pragma once
#include "dos_video_defaults.h"
#include <string.h>

namespace DosSoundDefaults
{
inline bool StandardCard(const char *options)
{
    using DosVideoDefaults::Overridden;
    return !Overridden(options, "sblaster_type", "sb16") &&
           !Overridden(options, "sblaster_conf", "A220 I5 D1 H5");
}

constexpr char Setup[] = "[Setup]\r\n;Setup File for Shadow Warrior\r\nSetupVersion = \"1.2\"\r\n";
constexpr char Silent[] =
    "FXDevice = 13\r\nMusicDevice = 13\r\nFXVolume = 0\r\nMusicVolume = 255\r\n"
    "NumVoices = 8\r\nNumChannels = 2\r\nNumBits = 1\r\nMixRate = 11000\r\n";
constexpr char Sound[] =
    "FXDevice = 0\r\nMusicDevice = 13\r\nFXVolume = 192\r\nMusicVolume = 255\r\n"
    "NumVoices = 8\r\nNumChannels = 2\r\nNumBits = 16\r\nMixRate = 22000\r\n";
constexpr char Ports[] =
    "MidiPort = 0x330\r\nBlasterAddress = 0x220\r\nBlasterType = 6\r\n"
    "BlasterInterrupt = 5\r\nBlasterDma8 = 1\r\nBlasterDma16 = 5\r\n"
    "BlasterEmu = 0x620\r\nReverseStereo = 0\r\n";

// A sound-only file would disable keyboard controls and leave the RTS
// filename empty, causing SW to quit at startup. Supply the DOS defaults
// only when Setup has never saved a file.
constexpr char Bindings[] =
    "[KeyDefinitions]\r\nMove_Forward = \"Up\" \"Kpad8\"\r\nMove_Backward = \"Down\" \"Kpad2\"\r\n"
    "Turn_Left = \"Left\" \"Kpad4\"\r\nTurn_Right = \"Right\" \"KPad6\"\r\nStrafe = \"LAlt\" \"RAlt\"\r\n"
    "Fire = \"LCtrl\" \"RCtrl\"\r\nOpen = \"Space\" \"\"\r\nRun = \"LShift\" \"RShift\"\r\n"
    "AutoRun = \"CapLck\" \"\"\r\nJump = \"A\" \"/\"\r\nCrouch = \"Z\" \"\"\r\n"
    "Look_Up = \"PgUp\" \"Kpad9\"\r\nLook_Down = \"PgDn\" \"Kpad3\"\r\nStrafe_Left = \",\" \"\"\r\n"
    "Strafe_Right = \".\" \"\"\r\nAim_Up = \"Home\" \"KPad7\"\r\nAim_Down = \"End\" \"Kpad1\"\r\n"
    "Weapon_1 = \"1\" \"\"\r\nWeapon_2 = \"2\" \"\"\r\nWeapon_3 = \"3\" \"\"\r\nWeapon_4 = \"4\" \"\"\r\n"
    "Weapon_5 = \"5\" \"\"\r\nWeapon_6 = \"6\" \"\"\r\nWeapon_7 = \"7\" \"\"\r\nWeapon_8 = \"8\" \"\"\r\n"
    "Weapon_9 = \"9\" \"\"\r\nWeapon_10 = \"0\" \"\"\r\nInventory = \"Enter\" \"KpdEnt\"\r\n"
    "Inventory_Left = \"[\" \"\"\r\nInventory_Right = \"]\" \"\"\r\nMed_Kit = \"M\" \"\"\r\n"
    "Smoke_Bomb = \"S\" \"\"\r\nNight_Vision = \"N\" \"\"\r\nGas_Bomb = \"G\" \"\"\r\n"
    "Flash_Bomb = \"F\" \"\"\r\nCaltrops = \"C\" \"\"\r\nTurnAround = \"BakSpc\" \"\"\r\n"
    "SendMessage = \"T\" \"\"\r\nMap = \"Tab\" \"\"\r\nShrink_Screen = \"-\" \"Kpad-\"\r\n"
    "Enlarge_Screen = \"=\" \"Kpad+\"\r\nCenter_View = \"KPad5\" \"\"\r\nHolster_Weapon = \"ScrLck\" \"\"\r\n"
    "Map_Follow_Mode = \"F\" \"\"\r\nSee_Co_Op_View = \"K\" \"\"\r\nMouse_Aiming = \"U\" \"\"\r\n"
    "Toggle_Crosshair = \"I\" \"\"\r\nNext_Weapon = \"'\" \"\"\r\nPrevious_Weapon = \";\" \"\"\r\n"
    "[Controls]\r\nControllerType = 1\r\nJoystickPort = 0\r\nMouseSensitivity = 32768\r\n"
    "ExternalFilename = \"EXTERNAL.EXE\"\r\nEnableRudder = 0\r\nMouseAiming = 0\r\nMouseAimingFlipped = 0\r\n"
    "MouseButton0 = \"Fire\"\r\nMouseButtonClicked0 = \"\"\r\nMouseButton1 = \"Strafe\"\r\n"
    "MouseButtonClicked1 = \"Open\"\r\nMouseButton2 = \"Move_Forward\"\r\nMouseButtonClicked2 = \"\"\r\n"
    "MouseAnalogAxes0 = \"analog_turning\"\r\nMouseDigitalAxes0_0 = \"\"\r\nMouseDigitalAxes0_1 = \"\"\r\n"
    "MouseAnalogScale0 = 65536\r\nMouseAnalogAxes1 = \"analog_moving\"\r\nMouseDigitalAxes1_0 = \"\"\r\n"
    "MouseDigitalAxes1_1 = \"\"\r\nMouseAnalogScale1 = 65536\r\n";

// The caller provides room for a trailing NUL and the two extra bytes
// in Sound. Leave all bytes outside the factory sound settings untouched.
inline bool Configure(char *cfg, unsigned &size)
{
    cfg[size] = 0;
    if (strlen(cfg) != size || strncmp(cfg, Setup, sizeof Setup - 1)) return false;
    char *section = strstr(cfg, "\r\n[Sound Setup]\r\n");
    char *device = section ? strstr(section, Silent) : nullptr;
    if (!device || strncmp(device + sizeof Silent - 1, Ports, sizeof Ports - 1)) return false;
    char *options = strstr(device, "\r\n[Options]\r\n");
    char *effects = options ? strstr(options, "\r\nFxOn = 0\r\nMusicOn = 1\r\n") : nullptr;
    if (!effects || !strstr(options, "\r\nPlayCD = 0\r\n")) return false;
    effects[sizeof "\r\nFxOn = " - 1] = '1';
    char *tail = device + sizeof Silent - 1;
    memmove(device + sizeof Sound - 1, tail, size + 1 - (tail - cfg));
    memcpy(device, Sound, sizeof Sound - 1);
    size += sizeof Sound - sizeof Silent;
    return true;
}
} // namespace DosSoundDefaults
