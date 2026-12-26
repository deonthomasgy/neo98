#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Build the Windows Me launcher and links in build/neoweb/C. Copy into a NeoMe drive."""
import os
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_host_devices import import_libraries, shortcut


def globe():
    # Two sizes of a blue globe with pale cyan meridians.
    pieces = []
    for n in (16, 32):
        pixels, masks = bytearray(), bytearray()
        for y in range(n):
            mask = 0
            for x in range(n):
                a, b = (2*x+1-n)/n, (2*y+1-n)/n
                rr = a*a + b*b
                color = (112, 43, 0, 255)
                if rr > .96:
                    mask |= 1 << (31-x)
                    color = (0, 0, 0, 0)
                elif rr < .79:
                    glow = int(48 * (1 + b - a))
                    color = (203 + glow//3, 72 + glow, 10, 255)
                    if min(abs(a), abs(a*a/.35 + b*b - .8)/2, abs(b), abs(abs(b)-.5)) <= 1/n:
                        color = (255, 255, 174, 255)
                pixels += bytes(color)
            masks += struct.pack('>I', mask)
        pieces.append(struct.pack('<IiiHHIIiiII', 40, n, n*2, 1, 32, 0, len(pixels+masks), 0, 0, 0, 0)
                      + pixels + masks)
    header = struct.pack('<HHH', 0, 1, 2)
    for n, piece, offset in zip((16, 32), pieces, (38, 38 + len(pieces[0]))):
        header += struct.pack('<BBBBHHII', n, n, 0, 0, 1, 32, len(piece), offset)
    return header + b''.join(pieces)


def build():
    out = ROOT/'build/neoweb'
    windows = out/'C/WINDOWS'
    windows.mkdir(parents=True, exist_ok=True)
    source = ROOT/'tools/host_devices/neoweb.c'
    libs = import_libraries(out/'libs', os.environ, [source.with_name('guest_win32.h'), source])
    (out/'web.ico').write_bytes(globe())
    (out/'web.rc').write_text('1 ICON "web.ico"\n')
    subprocess.run(['llvm-rc', '/fo', 'web.res', 'web.rc'], cwd=out, check=True)
    subprocess.run(['clang', '--target=i686-pc-windows-msvc', '-O2', '-ffreestanding', '-fno-builtin',
                    '-fno-stack-protector', '-c', source, '-o', 'web.obj'], cwd=out, check=True)
    subprocess.run(['lld-link', '/entry:mainCRTStartup', '/subsystem:windows,4.0', '/osversion:4.0',
                    '/timestamp:0', '/nodefaultlib', '/machine:x86', '/out:C/WINDOWS/NEOWEB.EXE',
                    'web.obj', 'web.res', *libs], cwd=out, check=True)
    for directory in ('Desktop', 'Start Menu/Programs'):
        folder = windows/directory
        folder.mkdir(parents=True, exist_ok=True)
        depth = len(folder.relative_to(out/'C').parts)
        (folder/'Neo Web.lnk').write_bytes(shortcut(r'C:\WINDOWS\NEOWEB.EXE', r'C:\WINDOWS',
                                                   'Browse the web with WebKit', depth=depth))


if __name__ == '__main__':
    build()
