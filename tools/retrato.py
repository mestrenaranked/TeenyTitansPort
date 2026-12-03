"""Troca o retrato de um personagem desenhando por cima de um sprite do atlas da interface.

Uso:
    python tools/retrato.py <imagem.png> [--sprite icon_shadowcharacter]

O retrato fica no GUISpriteCollection (tk2d). O jogo carrega o atlas @1x ou @2x conforme
a resolucao, entao a imagem e colada nos dois. As texturas sao ETC2 RGBA8 (formato 47): o script
decodifica, cola a imagem (redimensionada para o tamanho do sprite) e recodifica SO os blocos 4x4
que mudaram (etcpak), sem tocar no resto do atlas. Cria <arquivo>.orig na primeira edicao.

Precisa de: pip install pillow texture2ddecoder etcpak
Use um sprite que so o seu personagem usa (o icon_shadowcharacter, do slot 82, e o caso).
"""
import argparse
import shutil
import struct
import sys
from pathlib import Path

import etcpak
import texture2ddecoder
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from unityfile import SerializedFile  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / 'work' / 'jogo_completo' / 'assets' / 'bin' / 'Data'
# atlas da interface (GUISpriteCollection) no build: arquivo e UVs (u0, v0, u1, v1) de cada sprite
ATLAS = {
    '1x': ('dce0d66a228b64ef9a1f8f07e26a90de', 1024),
    '2x': ('a0df761dc978b49efb441a37d8e395f1', 2048),
}
SPRITES = {
    'icon_shadowcharacter': {
        '1x': (0.9316416, 0.44531348, 0.98925686, 0.50292873),
        '2x': (0.9238286, 0.0009770507, 0.98095655, 0.05810498),
    },
}


def colar(arquivo, w, uv, imagem):
    path = DATA / arquivo
    sf = SerializedFile(path)
    obj = bytearray(sf.data(1))
    _, _, ww, hh, size, fmt = struct.unpack_from('<iiiiii', obj, 12)
    if (ww, hh, fmt) != (w, w, 47):
        sys.exit(f'{arquivo}: textura inesperada ({ww}x{hh}, formato {fmt})')
    ini = obj.find(struct.pack('<i', size), 36) + 4
    raw = bytes(obj[ini:ini + size])

    # imagem no sentido do arquivo (o Unity guarda de baixo para cima)
    atlas = Image.frombytes('RGBA', (w, w), texture2ddecoder.decode_etc2a8(raw, w, w), 'raw', 'BGRA')
    u0, v0, u1, v1 = uv
    x0, x1 = round(u0 * w), round(u1 * w)
    y0, y1 = round(v0 * w), round(v1 * w)
    atlas.paste(imagem.resize((x1 - x0, y1 - y0), Image.LANCZOS).transpose(Image.FLIP_TOP_BOTTOM), (x0, y0))

    # recodifica so os blocos 4x4 que cobrem a area
    bx0, by0 = x0 // 4, y0 // 4
    bx1, by1 = (x1 + 3) // 4, (y1 + 3) // 4
    sub = atlas.crop((bx0 * 4, by0 * 4, bx1 * 4, by1 * 4))
    blocos = etcpak.compress_etc2_rgba(sub.tobytes(), sub.width, sub.height)
    novo = bytearray(raw)
    nbx = bx1 - bx0
    for by in range(by1 - by0):
        dst = ((by0 + by) * (w // 4) + bx0) * 16
        novo[dst:dst + nbx * 16] = blocos[by * nbx * 16:(by + 1) * nbx * 16]

    obj[ini:ini + size] = novo
    backup = path.with_name(path.name + '.orig')
    if not backup.exists():
        shutil.copy2(path, backup)
    sf.set_data(1, obj)
    sf.save()
    print(f'{arquivo}: sprite {x1 - x0}x{y1 - y0} em ({x0},{w - y1}), {nbx * (by1 - by0)} blocos recodificados')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('imagem', type=Path)
    ap.add_argument('--sprite', default='icon_shadowcharacter', choices=SPRITES)
    a = ap.parse_args()
    imagem = Image.open(a.imagem).convert('RGBA')
    for escala, (arquivo, w) in ATLAS.items():
        colar(arquivo, w, SPRITES[a.sprite][escala], imagem)


if __name__ == '__main__':
    main()
