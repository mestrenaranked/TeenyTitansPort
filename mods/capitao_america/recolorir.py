"""Gera textura_capitao.png: a textura do Robin (Robin_Texture-4x) com as cores do Capitao America.

Troca cada cor da paleta do Robin pela do Capitao (por proximidade de cor) e cobre o emblema "R"
do peito com uma estrela branca. Entrada: a textura decodificada do build (passada como argumento).
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent

# cor do Robin -> cor do Capitao
TROCAS = [
    ((255, 0, 60), (35, 70, 165)),      # camisa vermelha -> azul
    ((0, 197, 110), (205, 30, 45)),     # verde (luvas, botas, calca) -> vermelho
    ((18, 96, 70), (130, 18, 28)),      # verde escuro -> vermelho escuro
    ((245, 210, 20), (240, 240, 240)),  # amarelo (cinto, detalhes) -> branco
    ((210, 145, 50), (25, 40, 100)),    # capa dourada -> azul-marinho
]
TOL = 70


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def main():
    img = Image.open(sys.argv[1]).convert('RGBA')
    px = img.load()
    cache = {}
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            k = (r, g, b)
            if k not in cache:
                melhor = min(TROCAS, key=lambda t: dist(k, t[0]))
                cache[k] = melhor[1] if dist(k, melhor[0]) < TOL else None
            if cache[k]:
                px[x, y] = cache[k] + (a,)

    # estrela branca sobre o emblema "R" do peito (regiao da camisa na textura 1024)
    d = ImageDraw.Draw(img)
    cx, cy, r = 370 * img.width // 1024, 793 * img.height // 1024, 30 * img.width // 1024
    d.ellipse((cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), fill=(35, 70, 165, 255))
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=(245, 245, 245, 255))

    img.save(AQUI / 'textura_capitao.png')
    print('ok', len(cache), 'cores')


if __name__ == '__main__':
    main()
