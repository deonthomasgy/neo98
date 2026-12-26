; SPDX-License-Identifier: GPL-2.0-or-later
; Check the S3 VBE modes and the BIOS data area after each mode switch.
; tools/test_dos_dpmi_client_native.py
bits 16
org 0x100

    mov ax, 0x40
    mov fs, ax
    mov si, modes
.next:
    mov cx, [si]
    mov di, info
    mov ax, 0x4f01
    int 0x10
    cmp ax, 0x004f
    jne .bad
    test byte [info], 1         ; supported by the adapter
    jz .bad
    cmp word [info + 18], 1152
    jne .bad
    cmp word [info + 20], 864
    jne .bad
    mov al, [si + 2]
    cmp [info + 25], al
    jne .bad
    mov bx, [si]
    or bx, 0x4000               ; linear framebuffer
    mov ax, 0x4f02
    int 0x10
    cmp ax, 0x004f
    jne .bad
    cmp word [fs:0x4a], 144    ; 1152 / 8
    jne .bad
    cmp byte [fs:0x84], 53     ; 864 / 16 - 1
    jne .bad
    add si, 3
    cmp si, info
    jb .next
    mov ax, 0x4c2a
    int 0x21
.bad:
    mov ax, 0x4c01
    int 0x21

modes:
    dw 0x207
    db 8
    dw 0x209
    db 15
    dw 0x20a
    db 16
info: times 256 db 0
