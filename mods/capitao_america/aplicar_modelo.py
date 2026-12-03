"""Da ao Capitao America (slot 82) o modelo do Robin com a textura recolorida, sem mexer no Robin.

Uso: python mods/capitao_america/aplicar_modelo.py   (depois: montar_obb.py e montar_apk.py)

1. Textura nova (arquivo TEX_NOVA): copia do Robin_Texture-4x com textura_capitao.png, em ETC2.
2. Material novo (MAT_NOVO): copia do material do corpo do Robin apontando para TEX_NOVA.
3. No prefab Robin_Shadow (so usado pelo slot 82), o corpo troca o material de sombra
   (ShadowEnemy_Mat) por MAT_NOVO. O Robin_Shadow nao tem olhos/boca, entao fica sem rosto.
   (Tentativa anterior: trocar o arquivo inteiro por uma copia do prefab Robin e ajustar o
   pathID no globalgamemanagers. O prefab carrega, mas o BattleController.Start da
   NullReferenceException e a batalha trava.)
Os arquivos novos sao listados em work/jogo_completo/novos.txt (o montar_obb.py os adiciona).
"""
import shutil
import struct
import sys
from pathlib import Path

import etcpak
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'tools'))
from unityfile import SerializedFile  # noqa: E402

DATA = RAIZ / 'work' / 'jogo_completo' / 'assets' / 'bin' / 'Data'
TEX_ROBIN = '75af616854d8742098abc1dac676672a'   # Texture2D Robin_Texture-4x
MAT_ROBIN = '802fba96ed2c44967b38288986e63726'   # Material Robin_Texture-4x (corpo)
MAT_SOMBRA = 'a7cfa11812eba45e98f39192e3908c4d'  # Material ShadowEnemy_Mat
PREFAB_SHADOW = '84e4d1cad409a498ebca132f5ac9fa3e'  # Prefabs/Characters/Battle/Robin_Shadow (raiz 38)
TEX_NOVA = 'ca9a0a3e000000000000000000000001'
MAT_NOVO = 'ca9a0a3e000000000000000000000002'


def backup(p):
    b = p.with_name(p.name + '.orig')
    if not b.exists():
        shutil.copy2(p, b)


def trocar_externo(sf, antigo, novo):
    a, n = antigo.encode() + b'\0', novo.encode() + b'\0'
    assert len(a) == len(n)
    i = sf.raw.find(a, 0, sf.data_offset)
    if i < 0:
        sys.exit(f'{sf.path.name}: referencia {antigo} nao encontrada')
    sf.raw[i:i + len(n)] = n


def main():
    # 1. textura
    sf = SerializedFile(DATA / TEX_ROBIN)
    obj = bytearray(sf.data(1))
    nl, = struct.unpack_from('<i', obj, 0)
    o = (4 + nl + 3) & ~3
    _, _, w, h, size, fmt = struct.unpack_from('<iiiiii', obj, o)
    assert (w, h, size, fmt) == (1024, 1024, 1024 * 1024, 47)
    ini = obj.find(struct.pack('<i', size), o + 24) + 4
    img = Image.open(Path(__file__).with_name('textura_capitao.png')).convert('RGBA').transpose(Image.FLIP_TOP_BOTTOM)
    obj[ini:ini + size] = etcpak.compress_etc2_rgba(img.tobytes(), w, h)
    sf.set_data(1, obj)
    sf.save(DATA / TEX_NOVA)
    print('textura nova:', TEX_NOVA)

    # 2. material
    sf = SerializedFile(DATA / MAT_ROBIN)
    trocar_externo(sf, TEX_ROBIN, TEX_NOVA)
    sf.save(DATA / MAT_NOVO)
    print('material novo:', MAT_NOVO)

    # 3. prefab Robin_Shadow: corpo com o material novo
    destino = DATA / PREFAB_SHADOW
    orig = destino.with_name(destino.name + '.orig')
    backup(destino)
    sf = SerializedFile(orig)
    trocar_externo(sf, MAT_SOMBRA, MAT_NOVO)
    sf.save(destino)
    print('Robin_Shadow: corpo -> material novo')

    # desfaz a tentativa antiga no globalgamemanagers, se houver
    ggm = DATA / 'globalgamemanagers'
    if ggm.with_name('globalgamemanagers.orig').exists():
        shutil.copy2(ggm.with_name('globalgamemanagers.orig'), ggm)
        ggm.with_name('globalgamemanagers.orig').unlink()
        print('globalgamemanagers restaurado')

    novos = RAIZ / 'work' / 'jogo_completo' / 'novos.txt'
    linhas = set(novos.read_text().split()) if novos.exists() else set()
    linhas |= {f'assets/bin/Data/{TEX_NOVA}', f'assets/bin/Data/{MAT_NOVO}'}
    novos.write_text('\n'.join(sorted(linhas)) + '\n')


if __name__ == '__main__':
    main()
