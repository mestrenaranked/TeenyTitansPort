"""Remonta o APK do Teen Titans GO Figure com a libil2cpp.so modificada.

Uso:
    python tools/montar_apk.py <apk_original> <libil2cpp.so modificada> [--abi arm64-v8a] [-o work/ttgf_mod.apk]

O que faz:
  1. Copia o APK original, tirando a assinatura antiga (META-INF/*.SF/.RSA/MANIFEST.MF)
     e as pastas lib/ das outras ABIs, e trocando lib/<abi>/libil2cpp.so.
     As outras entradas mantem a compressao original.
     --abi armeabi-v7a serve para o emulador x86_64: em arm64 traduzido o Unity 2018
     quebra com "Using memoryadresses from more that 16GB of memory".
  2. zipalign -p 4
  3. Assina com uma chave de teste (work/debug.keystore, criada na primeira vez).

Precisa do Android SDK (build-tools) e de um JDK. Por padrao usa o SDK em
%LOCALAPPDATA%\\Android\\Sdk e o JBR do Android Studio; use ANDROID_HOME / JAVA_HOME para trocar.
"""
import argparse
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / 'work'
JOGO = WORK / 'jogo_completo'
ABIS = ('arm64-v8a', 'armeabi-v7a')
SIG = re.compile(r'^META-INF/([^/]+\.(SF|RSA|DSA|EC)|MANIFEST\.MF)$', re.I)
KS_PASS = 'android'
KS_ALIAS = 'ttgmod'


def build_tools():
    sdk = Path(os.environ.get('ANDROID_HOME') or Path(os.environ['LOCALAPPDATA']) / 'Android' / 'Sdk')
    versions = sorted((sdk / 'build-tools').glob('*'), key=lambda p: [int(x) for x in re.findall(r'\d+', p.name)])
    if not versions:
        sys.exit(f'build-tools nao encontrado em {sdk}')
    return versions[-1]


def java_bin():
    home = os.environ.get('JAVA_HOME')
    for cand in ([Path(home)] if home else []) + [Path(r'C:\Program Files\Android\Android Studio\jbr')]:
        if (cand / 'bin' / 'keytool.exe').exists():
            return cand / 'bin'
    sys.exit('JDK nao encontrado (defina JAVA_HOME)')


def run(*cmd, env=None):
    print('>', ' '.join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True, env=env)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('apk', type=Path)
    ap.add_argument('lib', type=Path)
    ap.add_argument('--abi', choices=ABIS, default='arm64-v8a')
    ap.add_argument('-o', '--out', type=Path, default=WORK / 'ttgf_mod.apk')
    a = ap.parse_args()
    lib_name = f'lib/{a.abi}/libil2cpp.so'
    drop = tuple(f'lib/{x}/' for x in ABIS if x != a.abi)

    bt, jbin = build_tools(), java_bin()
    WORK.mkdir(exist_ok=True)
    unaligned = a.out.with_suffix('.unaligned.apk')
    aligned = a.out.with_suffix('.aligned.apk')

    lib_bytes = a.lib.read_bytes()
    kept = skipped = 0
    with zipfile.ZipFile(a.apk) as src, zipfile.ZipFile(unaligned, 'w') as dst:
        for info in src.infolist():
            name = info.filename
            if SIG.match(name) or name.startswith(drop):
                skipped += 1
                continue
            zi = zipfile.ZipInfo(name, info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            editado = JOGO / name
            if name == lib_name:
                conteudo = lib_bytes
            elif name.startswith('assets/') and editado.with_name(editado.name + '.orig').exists():
                conteudo = editado.read_bytes()  # arquivo de dados editado (ex.: globalgamemanagers)
                print(f'trocado: {name}')
            else:
                conteudo = src.read(name)
            dst.writestr(zi, conteudo)
            kept += 1
    print(f'{kept} entradas copiadas, {skipped} removidas (assinatura antiga + outras ABIs), lib: {lib_name}')

    run(bt / 'zipalign.exe', '-p', '-f', '4', unaligned, aligned)

    ks = WORK / 'debug.keystore'
    if not ks.exists():
        run(jbin / 'keytool.exe', '-genkeypair', '-keystore', ks, '-storepass', KS_PASS, '-keypass', KS_PASS,
            '-alias', KS_ALIAS, '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000',
            '-dname', 'CN=TeenyTitansPort teste')

    env = dict(os.environ, JAVA_HOME=str(jbin.parent), PATH=f'{jbin};{os.environ["PATH"]}')
    run(bt / 'apksigner.bat', 'sign', '--ks', ks, '--ks-pass', f'pass:{KS_PASS}', '--ks-key-alias', KS_ALIAS,
        '--out', a.out, aligned, env=env)
    run(bt / 'apksigner.bat', 'verify', a.out, env=env)
    unaligned.unlink()
    aligned.unlink()
    print(f'\nAPK pronto: {a.out}')


if __name__ == '__main__':
    main()
