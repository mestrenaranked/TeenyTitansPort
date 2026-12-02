"""Aplica patches no libil2cpp.so (arm64-v8a) do Teen Titans GO Figure v1.1.10 (versionCode 198).

Uso:
    python tools/patch_debug.py <libil2cpp.so> [--gesto1] [--sempre-visivel] [--reverter]

Cada patch confere os bytes originais antes de escrever, entao nao corrompe
um arquivo de outra versao. Um backup <arquivo>.orig e criado na primeira vez.
"""
import argparse
import shutil
import sys
from pathlib import Path

PATCHES = {
    # PauseScreen.Update: 'cmp w8, #10' -> 'cmp w8, #1' (gesto secreto com 1 toque)
    'gesto1': [(0xC9AF80, '1f290071', '1f050071')],
    # PauseScreen.ShowPauseDebugButtons: 'and w1, w19, #1' -> 'mov w1, #1'
    'sempre-visivel': [
        (0xC9B148, '61020012', '21008052'),
        (0xC9B204, '61020012', '21008052'),
    ],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lib', type=Path)
    ap.add_argument('--gesto1', action='store_true')
    ap.add_argument('--sempre-visivel', action='store_true')
    ap.add_argument('--reverter', action='store_true', help='volta os bytes originais')
    a = ap.parse_args()

    chosen = [k for k in PATCHES if getattr(a, k.replace('-', '_'))]
    if not chosen:
        ap.error('escolha pelo menos um patch: --gesto1 e/ou --sempre-visivel')

    data = bytearray(a.lib.read_bytes())
    for name in chosen:
        for off, orig, new in PATCHES[name]:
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
