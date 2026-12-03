"""Aplica patches no libil2cpp.so do Teen Titans GO Figure v1.1.10 (versionCode 198).

Uso:
    python tools/patch_debug.py <libil2cpp.so> [--gesto1] [--sempre-visivel] [--reverter]

Funciona com arm64-v8a e armeabi-v7a: a arquitetura e detectada pelo cabecalho ELF.
Cada patch confere os bytes originais antes de escrever, entao nao corrompe
um arquivo de outra versao. Um backup <arquivo>.orig e criado na primeira vez.
"""
import argparse
import shutil
import sys
from pathlib import Path

PATCHES = {
    'arm64-v8a': {
        # PauseScreen.Update: 'cmp w8, #10' -> 'cmp w8, #1' (gesto secreto com 1 toque)
        'gesto1': [(0xC9AF80, '1f290071', '1f050071')],
        # PauseScreen.ShowPauseDebugButtons: 'and w1, w19, #1' -> 'mov w1, #1'
        'sempre-visivel': [
            (0xC9B148, '61020012', '21008052'),
            (0xC9B204, '61020012', '21008052'),
        ],
        # DebugEditorOnly.Awake: 'stp x20, x19, [sp,#-0x20]!' -> 'ret' (nao destroi mais os objetos de debug)
        'sem-editor-only': [(0xE8B320, 'f44fbea9', 'c0035fd6')],
    },
    'armeabi-v7a': {  # codigo em modo ARM (nao Thumb)
        # PauseScreen.Update (0x61B22C): 'cmp r0, #0xa' -> 'cmp r0, #1'
        'gesto1': [(0x61B3E4, '0a0050e3', '010050e3')],
        # PauseScreen.ShowPauseDebugButtons (0x61B60C): 'mov r1, r8' -> 'mov r1, #1'
        'sempre-visivel': [
            (0x61B6A8, '0810a0e1', '0110a0e3'),
            (0x61B778, '0810a0e1', '0110a0e3'),
        ],
        # PauseScreen.Awake (0x61854C): os debugButtonGroups ja nascem ativos
        # (SetActive(showDebugButtonsAtStart ? isDebugVisible : false) -> SetActive(true))
        'awake-debug': [
            (0x6188F4, '0060d0e5', '0160a0e3'),  # ldrb r6, [r0] -> mov r6, #1
            (0x6188FC, '0060a0e3', '0160a0e3'),  # mov r6, #0   -> mov r6, #1
        ],
        # DebugEditorOnly.Awake (0x861434) so faz Destroy(gameObject) no build final, e e isso
        # que apaga os grupos 'Debug' da pausa. 'push {r4, sl, fp, lr}' -> 'bx lr'
        'sem-editor-only': [(0x861434, '104c2de9', '1eff2fe1')],
    },
}
ELF_MACHINE = {0xB7: 'arm64-v8a', 0x28: 'armeabi-v7a'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lib', type=Path)
    ap.add_argument('--gesto1', action='store_true')
    ap.add_argument('--sempre-visivel', action='store_true')
    ap.add_argument('--awake-debug', action='store_true', help='so armeabi-v7a por enquanto')
    ap.add_argument('--sem-editor-only', action='store_true', help='impede o DebugEditorOnly de destruir os objetos de debug')
    ap.add_argument('--reverter', action='store_true', help='volta os bytes originais')
    a = ap.parse_args()

    all_names = sorted({k for p in PATCHES.values() for k in p})
    chosen = [k for k in all_names if getattr(a, k.replace('-', '_'))]
    if not chosen:
        ap.error('escolha pelo menos um patch: ' + ', '.join('--' + k for k in all_names))

    data = bytearray(a.lib.read_bytes())
    if data[:4] != b'\x7fELF':
        sys.exit('nao e um arquivo ELF')
    abi = ELF_MACHINE.get(int.from_bytes(data[0x12:0x14], 'little'))
    if not abi:
        sys.exit('arquitetura nao suportada')
    print(f'arquitetura: {abi}')
    missing = [k for k in chosen if k not in PATCHES[abi]]
    if missing:
        sys.exit(f'patch ainda nao existe para {abi}: {", ".join(missing)}. Nada foi gravado.')
    for name in chosen:
        for off, orig, new in PATCHES[abi][name]:
            want_from, want_to = (new, orig) if a.reverter else (orig, new)
            cur = data[off:off + 4].hex()
            if cur == want_to:
                print(f'{name} @ {off:#x}: ja aplicado')
            elif cur == want_from:
                data[off:off + 4] = bytes.fromhex(want_to)
                print(f'{name} @ {off:#x}: {cur} -> {want_to}')
            else:
                sys.exit(f'{name} @ {off:#x}: bytes inesperados ({cur}). Versao diferente? Nada foi gravado.')

    backup = a.lib.with_name(a.lib.name + '.orig')
    if not backup.exists():
        shutil.copy2(a.lib, backup)
        print(f'backup: {backup}')
    a.lib.write_bytes(data)
    print('ok')


if __name__ == '__main__':
    main()
