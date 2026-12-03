"""Gera retrato.png (card do Capitao America) para tools/retrato.py.
Desenho original: card azul, borda vermelha, escudo com estrela e o selo da classe Artes Marciais
recortado do retrato do Robin no atlas exportado pelo AssetRipper."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
ATLAS = AQUI.parent.parent / 'work/projeto_unity/ExportedProject/Assets/Texture2D/atlas0_101.png'
S = 512  # desenha grande e reduz depois

img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
m = 26  # margem
# card: borda vermelha + fundo azul com faixas diagonais
d.rounded_rectangle((m, m, S - m, S - m), radius=34, fill=(214, 32, 46, 255))
fundo = Image.new('RGBA', (S, S), (26, 58, 140, 255))
fd = ImageDraw.Draw(fundo)
for k in range(-S, 2 * S, 70):
    fd.polygon([(k, 0), (k + 34, 0), (k + 34 - S, S), (k - S, S)], fill=(40, 82, 178, 255))
mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle((m + 22, m + 22, S - m - 22, S - m - 22), radius=22, fill=255)
img.paste(fundo, (0, 0), mask)

# escudo: aneis vermelho/branco/vermelho, centro azul, estrela branca
cx, cy, r = S // 2 + 18, S // 2 - 8, 168
sombra = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ImageDraw.Draw(sombra).ellipse((cx - r + 10, cy - r + 14, cx + r + 10, cy + r + 14), fill=(0, 0, 30, 140))
img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(8)))
for raio, cor in ((r, (20, 20, 30)), (r - 6, (220, 30, 45)), (r - 40, (245, 245, 245)), (r - 72, (220, 30, 45)), (r - 104, (30, 70, 170))):
    d.ellipse((cx - raio, cy - raio, cx + raio, cy + raio), fill=cor + (255,))
pts = []
for i in range(10):
    ang = -math.pi / 2 + i * math.pi / 5
    rr = (r - 112) if i % 2 == 0 else (r - 112) * 0.42
    pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
d.polygon(pts, fill=(250, 250, 250, 255))
# brilho
brilho = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ImageDraw.Draw(brilho).pieslice((cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18), 200, 250, fill=(255, 255, 255, 70))
img.alpha_composite(brilho)

# selo da classe (Artes Marciais): sprite menu_classdescription_icon_martialarts do atlas (guardado girado)
w = 2048
u0, v0, u1, v1 = 0.78759813, 0.6835942, 0.82177687, 0.71826124
selo = Image.open(ATLAS).convert('RGBA').crop((round(u0 * w), round((1 - v1) * w), round(u1 * w), round((1 - v0) * w)))
selo = selo.rotate(90, expand=True).resize((150, 150), Image.LANCZOS)
img.alpha_composite(selo, (m - 4, S - m - 146))

img.save(AQUI / 'retrato.png')
img.resize((128, 128), Image.LANCZOS).save(AQUI / 'retrato_preview.png')
print('ok')
