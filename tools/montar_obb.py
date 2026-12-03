"""Remonta o OBB com os arquivos de dados modificados.

Uso:
    python tools/montar_obb.py <obb_original> [-o work/main.198.com.turner.ttgfigures2.obb]

Copia todas as entradas do OBB original, mantendo a compressao de cada uma, e troca
as que foram editadas em work/jogo_completo. Um arquivo conta como editado quando existe
um <arquivo>.orig ao lado dele (o backup que tools/personagem.py cria).
Entradas que so existem no APK (lib/, assets/bin/Data/Managed etc.) nao sao tocadas.

No final roda zipalign -f 4: o Unity le as entradas nao comprimidas direto do arquivo e
trava no splash (sem nenhum log) se elas nao estiverem alinhadas em 4 bytes.
"""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from montar_apk import build_tools  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JOGO = ROOT / 'work' / 'jogo_completo'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('obb', type=Path)
    ap.add_argument('-o', '--out', type=Path, default=ROOT / 'work' / 'main.198.com.turner.ttgfigures2.obb')
    a = ap.parse_args()

    trocas = {}
    for orig in (JOGO / 'assets').rglob('*.orig'):
        f = orig.with_suffix('')
        trocas[f.relative_to(JOGO).as_posix()] = f

    if not trocas:
        print('aviso: nenhum arquivo editado (sem .orig); o OBB sai igual ao original')

    usadas = set()
    tmp = a.out.with_suffix('.unaligned.obb')
    with zipfile.ZipFile(a.obb) as src, zipfile.ZipFile(tmp, 'w') as dst:
        for info in src.infolist():
            zi = zipfile.ZipInfo(info.filename, info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            if info.filename in trocas:
                dst.writestr(zi, trocas[info.filename].read_bytes())
                usadas.add(info.filename)
                print(f'trocado: {info.filename}')
            else:
                dst.writestr(zi, src.read(info.filename))

        novos = JOGO / 'novos.txt'  # arquivos que nao existem no OBB original
        for rel in (novos.read_text().split() if novos.exists() else []):
            if rel in usadas or rel in src.namelist():
                continue
            zi = zipfile.ZipInfo(rel, (2020, 10, 5, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_STORED
            dst.writestr(zi, (JOGO / rel).read_bytes())
            print(f'novo: {rel}')

    faltando = set(trocas) - usadas
    if faltando:
        print('aviso: editados mas nao estao no OBB (devem estar no APK):', *sorted(faltando), sep='\n  ')
    subprocess.run([str(build_tools() / 'zipalign.exe'), '-f', '4', str(tmp), str(a.out)], check=True)
    tmp.unlink()
    print(f'\nOBB pronto: {a.out}')


if __name__ == '__main__':
    main()
