"""Adiciona ou troca entradas nos arquivos de idioma do jogo (TextAsset XML <entries>).

Uso:
    python tools/idioma.py ver PT CAPITAO_AMERICA
    python tools/idioma.py definir PT CAPITAO_AMERICA "CAPITÃO AMÉRICA"

Idiomas: PT e EN (personagens) e PT_GOLPES e EN_GOLPES (golpes).
Na primeira edicao de cada arquivo cria um <arquivo>.orig (o montar_obb.py usa isso).
"""
import argparse
import html
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from unityfile import SerializedFile, read_string, pack_string  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / 'work' / 'jogo_completo' / 'assets' / 'bin' / 'Data'
ARQUIVOS = {  # sheet NPCS_FIGS (nomes e Wiki dos personagens)
    'PT': 'a2172435735f24323905390f3a252110',
    'EN': '0c5683abe4620494ab50802af19a3e12',
    # sheet ABILS_CHIPS_ACHVS_LDBS (nomes e descricoes dos golpes, chips, conquistas)
    'PT_GOLPES': 'd557c33595134423ab1ed3895fd86477',
    'EN_GOLPES': '78de1793c34404d389f59adc4877efdf',
}


def abrir(lang):
    sf = SerializedFile(DATA / ARQUIVOS[lang])
    if len(sf.objects) != 1:
        sys.exit(f'{lang}: esperava 1 objeto, achei {len(sf.objects)}')
    pid = sf.objects[0][0]
    blob = sf.data(pid)
    nome, o = read_string(blob, 0)
    texto, o2 = read_string(blob, o)
    return sf, pid, nome, texto.decode('utf-8'), blob[o2:]


def definir(lang, chave, valor):
    sf, pid, nome, texto, resto = abrir(lang)
    entrada = f'<entry name="{chave}">{html.escape(valor, quote=False)}</entry>'
    padrao = re.compile(rf'<entry name="{re.escape(chave)}">.*?</entry>', re.S)
    if padrao.search(texto):
        novo = padrao.sub(lambda _: entrada, texto, count=1)
    else:
        novo = texto.replace('</entries>', entrada + '\n</entries>', 1)
    if novo == texto:
        print(f'{lang} {chave}: sem mudanca')
        return
    backup = sf.path.with_name(sf.path.name + '.orig')
    if not backup.exists():
        shutil.copy2(sf.path, backup)
    sf.set_data(pid, pack_string(nome) + pack_string(novo) + resto)
    sf.save()
    print(f'{lang} {chave} = {valor}')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    v = sub.add_parser('ver'); v.add_argument('lang', choices=ARQUIVOS); v.add_argument('chave')
    s = sub.add_parser('definir'); s.add_argument('lang', choices=ARQUIVOS); s.add_argument('chave'); s.add_argument('valor')
    a = ap.parse_args()
    if a.cmd == 'ver':
        texto = abrir(a.lang)[3]
        m = re.search(rf'<entry name="{re.escape(a.chave)}">(.*?)</entry>', texto, re.S)
        print(html.unescape(m.group(1)) if m else '(nao existe)')
    else:
        definir(a.lang, a.chave, a.valor)


if __name__ == '__main__':
    main()
