#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""A DPMI client of the DOS box's host, for what DOS extenders found broken.

tools/dos_dpmi_client_fixture.asm runs in the core alone (the probe of
tools/test_dosbox_pure_core.py), without Windows:

- as a 16-bit and as a 32-bit client: the BIOS timer through selectors
  0040h and 0043h after a real-mode call, every register a pattern, INT 21h
  AH=30h through 0300h, a far and an interrupt procedure through 0301h and
  0302h that change every register; all registers of the client have to come
  back as they were (DJGPP's __dpmi_int leaves its frame through EBP right
  after INT 31h; Holler 0.1.0 ended with exception 06h at 00A7:A700001Eh).
  Then 300 blocks of 4 KB through 0501h and back through 0502h (the host had
  room for 64; Watcom's runtime under DOS/4GW, PMODE/W and DOS32/A grows its
  heap by 64 KB, and malloc failed after 4 MB);
- "E" then "C" in one batch: a 32-bit client puts a pattern into the high
  word of every register and ends by INT 21h AH=4Ch in protected mode, and
  the program after it finds them 0 (a DOS/4GW program after another one,
  WCC386 twice or WCL386 calling WCC386 and WLINK, found the high word of
  the other's EBP and ended with a general protection fault).
- "F" reproduces a jump to unmapped memory with interrupts disabled.
  Both CPU cores must report the fault and return control to the host.
- VESA.COM checks S3 video modes at 1152x864 and their BIOS data area.

    build/analysis-venv/bin/python tools/test_dos_dpmi_client_native.py
"""
from __future__ import annotations
if __name__ == '__main__':
    import shutil as _shutil, sys as _sys
    _missing = [_t for _t in ['clang++', 'nasm'] if not _shutil.which(_t)]
    if _missing:
        print('SKIP: needs ' + ', '.join(_missing))
        _sys.exit(77)

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
from test_dosbox_pure_core import build_probe  # noqa: E402

PASS = 42
CALLS = ['0300h', '0301h', '0302h']
REGISTERS = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ES']
CODES = {1: 'no DPMI host', 2: 'no memory for the host', 3: 'the switch to protected mode failed',
         4: 'BIOS data area selector lost or timer mismatch',
         6: 'incorrect flags after reflected mouse interrupt or software service',
         0x40: '0501h refused a block before 300', 0x41: '0502h refused a block'}
RUNS = [('16-bit client', 'DPMICL.COM'), ('32-bit client', 'DPMICL.COM X'),
        ('the end of a client', 'ENDCHK.BAT'), ('S3 1152x864', 'VESA.COM')]


def meaning(code):
    if code == PASS:
        return 'all held'
    if code in CODES:
        return CODES[code]
    if 0x10 <= code < 0x10 + 8 * len(CALLS):
        call, register = divmod(code - 0x10, 8)
        return f'{CALLS[call]} changed {REGISTERS[register]}'
    if 0x30 <= code < 0x30 + len(CALLS):
        return f'{CALLS[code - 0x30]} failed or real mode did not answer'
    if 0x50 <= code < 0x57:
        return f'the high word of {REGISTERS[code - 0x50]} after the client was not 0'
    return f'exit code {code}'


def main():
    out = ROOT / 'build/dos-dpmi-client'
    drive = out / 'drive-c'
    drive.mkdir(parents=True, exist_ok=True)
    subprocess.run(['nasm', '-f', 'bin', '-o', str(drive / 'DPMICL.COM'),
                    str(ROOT / 'tools/dos_dpmi_client_fixture.asm')], check=True)
    subprocess.run(['nasm', '-f', 'bin', '-o', str(drive / 'VESA.COM'),
                    str(ROOT / 'tools/dos_vesa_1152_fixture.asm')], check=True)
    (drive / 'ENDCHK.BAT').write_bytes(b'@ECHO OFF\r\nDPMICL.COM E\r\nDPMICL.COM C\r\n')
    (ROOT / 'build/native-app').mkdir(parents=True, exist_ok=True)
    binary, _ = build_probe(ROOT / 'build/native-app')
    failures = []
    for label, command in RUNS:
        options = ['--option', 'svgamem=4'] if command == 'VESA.COM' else []
        result = subprocess.run([str(binary), '--drive', f'C={drive}', '--command', command, '--seconds', '30', *options],
                                capture_output=True, text=True, timeout=300, cwd=ROOT)
        (out / (re.sub(r'\W+', '-', label) + '.log')).write_text(result.stdout + result.stderr)
        run = re.search(r'^DOSBOX PROBE first .* finished=(\d) exit=(\d+) crashed=(\d)', result.stdout, re.M)
        if not run:
            failures.append(f'{label}: no run reported (probe exit {result.returncode}, see {out})')
            continue
        finished, code, crashed = run[1] == '1', int(run[2]), run[3] == '1'
        print(f'{label}: finished={int(finished)} crashed={int(crashed)} {meaning(code)}')
        if not finished or crashed or code != PASS:
            failures.append(f'{label}: {meaning(code)}' + (' (crashed)' if crashed else ''))
    for core in ('dynamic', 'normal'):
        log = out / f'unmapped-{core}.log'
        with log.open('w') as stream:
            try:
                result = subprocess.run([str(binary), '--drive', f'C={drive}', '--command', 'DPMICL.COM F',
                                         '--seconds', '5', '--option', f'cpu_core={core}'],
                                        stdout=stream, stderr=subprocess.STDOUT, timeout=15, cwd=ROOT)
            except subprocess.TimeoutExpired:
                failures.append(f'{core} hung on an unmapped instruction fetch')
                continue
        output = log.read_text()
        if (result.returncode or not re.search(r'DOSVM dpmi unmapped instruction fetch at [0-9a-f]+:ffffffff', output)
                or not re.search(r'DOSBOX PROBE first .* finished=1 exit=\d+ crashed=1', output)):
            failures.append(f'{core} did not stop the faulting DOS box (see {log})')
        else:
            print(f'{core}: unmapped instruction fetch stopped the DOS box')
    if failures:
        print('DOS DPMI CLIENT FAIL: ' + '; '.join(failures))
        return 1
    print('DOS DPMI CLIENT PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
