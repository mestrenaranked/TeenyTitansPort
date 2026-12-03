"""Le e edita CharacterDefinition (personagens) direto nos arquivos serializados do jogo.

Uso:
    python tools/personagem.py listar
    python tools/personagem.py ver "Shadow Fig"
    python tools/personagem.py editar "Shadow Fig" --ativo 1 --batalha 1
    python tools/personagem.py editar "Shadow Fig" --nome "Capitão América" --chave-nome CAPITAO_AMERICA \
        --chave-wiki WIKI_CAPITAO_AMERICA --vida 28 --ataque 13 --sorte 2 --esquiva 6

Trabalha em work/jogo_completo/assets/bin/Data (arquivos que vem do OBB). Os campos seguem a
ordem do dump (CharacterDefinition, TypeDefIndex 8136). Status, no jogo:
  vida    = _baseHitPoints      (13..28 nos personagens originais, mediana 20)
  ataque  = _baseAttackOffset   (8..14; e esse que define o dano, _baseAttack e quase sempre 0)
  sorte   = _baseLuck           (0..16, mediana 5.5)
  esquiva = _baseDodge          (0..18, mediana 6)
Na primeira edicao de cada arquivo cria um <arquivo>.orig (o montar_obb.py usa isso).
"""
import argparse
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from unityfile import SerializedFile, read_string, pack_string  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / 'work' / 'jogo_completo' / 'assets' / 'bin' / 'Data'
SCRIPT_PATHID = 0x500  # MonoScript CharacterDefinition
INTS = ('classe', 'raridade', 'faccao',
        'baseHP', 'baseAtaque', 'baseSorte', 'baseEsquiva',
        'maxHP', 'maxAtaque', 'maxVelocidade', 'maxSorte', 'maxEsquiva',
        'offHP', 'offAtaque', 'offVelocidade', 'offSorte', 'offEsquiva', 'baseDefesa', 'baseVelocidade')
BOOLS = ('ativo', 'batalha', 'secreto')
# opcao de linha de comando -> campo interno
OPCOES_INT = {'vida': 'baseHP', 'ataque': 'offAtaque', 'sorte': 'baseSorte', 'esquiva': 'baseEsquiva',
              'classe': 'classe', 'raridade': 'raridade', 'max_vida': 'maxHP', 'max_ataque': 'maxAtaque',
              'max_sorte': 'maxSorte', 'max_esquiva': 'maxEsquiva'}
STRINGS = ('nome', 'chave_nome')
STRINGS2 = ('wiki', 'chave_wiki', 'loja', 'chave_loja')
MODELOS = ('modelo_batalha', 'modelo_batalha_p2', 'figura_loja', 'caixa_loja')  # caminhos em Resources/


def parse(blob):
    """Devolve dict com todos os campos ate _shopDescriptionKey e o resto do objeto em bytes."""
    if len(blob) < 48 or blob[:12] != b'\x00' * 12:
        return None
    script_pid, = struct.unpack_from('<q', blob, 20)
    if script_pid != SCRIPT_PATHID:
        return None
    m_name, o = read_string(blob, 28)
    c = {'_head': blob[:28], 'm_Name': m_name}
    c['uid'], = struct.unpack_from('<i', blob, o); o += 4
    for k in STRINGS:
        s, o = read_string(blob, o); c[k] = s.decode('utf-8')
    for k, v in zip(INTS, struct.unpack_from(f'<{len(INTS)}i', blob, o)):
        c[k] = v
    o += 4 * len(INTS)
    for k in BOOLS:
        c[k] = blob[o]; o += 4
    c['_levelTable'] = blob[o:o + 12]; o += 12
    c['biblioteca'], = struct.unpack_from('<i', blob, o); o += 4
    for k in STRINGS2:
        s, o = read_string(blob, o); c[k] = s.decode('utf-8')
    n, = struct.unpack_from('<i', blob, o); o += 4
    c['tags'] = []
    for _ in range(n):
        s, o = read_string(blob, o); c['tags'].append(s.decode('utf-8'))
    c['barra_tamanho'], c['barra_velocidade'], n = struct.unpack_from('<iii', blob, o); o += 12
    c['habilidades'] = [struct.unpack_from('<ii', blob, o + 8 * i) for i in range(n)]  # (posicao, abilityId)
    o += 8 * n
    s, o = read_string(blob, o); c['retrato'] = s.decode('utf-8')
    c['retrato_id'], = struct.unpack_from('<i', blob, o); o += 4
    s, o = read_string(blob, o); c['icone_iap'] = s.decode('utf-8')
    c['icone_iap_id'], = struct.unpack_from('<i', blob, o); o += 4
    c['_cameras'] = blob[o:o + 19 * 12]; o += 19 * 12  # 19 Vector3 de camera/retrato
    for k in MODELOS:
        s, o = read_string(blob, o); c[k] = s.decode('utf-8')
    c['_tail'] = blob[o:]
    return c


def build(c):
    out = bytearray(c['_head']) + pack_string(c['m_Name']) + struct.pack('<i', c['uid'])
    for k in STRINGS:
        out += pack_string(c[k])
    out += struct.pack(f'<{len(INTS)}i', *(c[k] for k in INTS))
    for k in BOOLS:
        out += struct.pack('<I', c[k])
    out += c['_levelTable'] + struct.pack('<i', c['biblioteca'])
    for k in STRINGS2:
        out += pack_string(c[k])
    out += struct.pack('<i', len(c['tags']))
    for t in c['tags']:
        out += pack_string(t)
    out += struct.pack('<iii', c['barra_tamanho'], c['barra_velocidade'], len(c['habilidades']))
    for pos, aid in c['habilidades']:
        out += struct.pack('<ii', pos, aid)
    out += pack_string(c['retrato']) + struct.pack('<i', c['retrato_id'])
    out += pack_string(c['icone_iap']) + struct.pack('<i', c['icone_iap_id'])
    out += c['_cameras']
    for k in MODELOS:
        out += pack_string(c[k])
    return bytes(out + c['_tail'])


def find_all():
    for f in sorted(DATA.iterdir()):
        if not f.is_file() or f.suffix or f.stat().st_size > 5_000_000:
            continue
        if b'Prefabs/Characters/Battle/' not in f.read_bytes():
            continue
        sf = SerializedFile(f)
        for obj in sf.objects:
            c = parse(sf.data(obj[0]))
            if c:
                c['arquivo'], c['pathID'] = f, obj[0]
                yield c


def get(nome):
    achados = [c for c in find_all() if c['nome'].lower() == nome.lower()]
    if not achados:
        sys.exit(f'personagem "{nome}" nao encontrado')
    if len(achados) > 1:
        sys.exit(f'mais de um "{nome}"')
    return achados[0]


def mostrar(c):
    print(f"{c['nome']} (uid {c['uid']}, biblioteca #{c['biblioteca']}) em {c['arquivo'].name}, pathID {c['pathID']}")
    print(f"  chave do nome: {c['chave_nome']!r}  chave do wiki: {c['chave_wiki']!r}")
    print('  ' + '  '.join(f'{k}={c[k]}' for k in BOOLS))
    print('  ' + '  '.join(f'{k}={c[k]}' for k in INTS))
    print(f"  retrato: {c['retrato']} (id {c['retrato_id']})  habilidades (posicao, id): {c['habilidades']}")
    for k in MODELOS:
        print(f'  {k}: {c[k]!r}')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('listar')
    v = sub.add_parser('ver'); v.add_argument('alvo', metavar='nome')
    e = sub.add_parser('editar'); e.add_argument('alvo', metavar='nome')
    for b in BOOLS:
        e.add_argument(f'--{b}', type=int, choices=(0, 1))
    for opt in OPCOES_INT:
        e.add_argument('--' + opt.replace('_', '-'), dest=opt, type=int)
    for s in STRINGS + STRINGS2 + MODELOS + ('retrato',):
        e.add_argument('--' + s.replace('_', '-'), dest=s)
    e.add_argument('--retrato-id', dest='retrato_id', type=int)
    e.add_argument('--habilidades', help='posicao:id separados por virgula, ex.: 22:172,49:170,93:171')
    a = ap.parse_args()

    if a.cmd == 'listar':
        for c in sorted(find_all(), key=lambda c: c['uid']):
            flags = ''.join(k[0].upper() if c[k] else '-' for k in BOOLS)
            print(f"{c['uid']:4} {flags} {c['nome']}")
        print('\nflags: A=ativo B=pode batalhar S=secreto')
        return

    c = get(a.alvo)
    if a.cmd == 'ver':
        mostrar(c)
        return

    mudancas = {}
    for k in BOOLS:
        if getattr(a, k) is not None:
            mudancas[k] = getattr(a, k)
    for opt, campo in OPCOES_INT.items():
        if getattr(a, opt) is not None:
            mudancas[campo] = getattr(a, opt)
    for s in STRINGS + STRINGS2 + MODELOS + ('retrato', 'retrato_id'):
        if getattr(a, s) is not None:
            mudancas[s] = getattr(a, s)
    if a.habilidades:
        mudancas['habilidades'] = [tuple(int(x) for x in p.split(':')) for p in a.habilidades.split(',')]
    mudancas = {k: v for k, v in mudancas.items() if c[k] != v}
    if not mudancas:
        print('nada a mudar')
        return
    for k, v in mudancas.items():
        print(f'{k}: {c[k]!r} -> {v!r}')
        c[k] = v

    sf = SerializedFile(c['arquivo'])
    antigo = sf.data(c['pathID'])
    novo = build(c)
    if parse(novo)['_tail'] != parse(antigo)['_tail']:
        sys.exit('erro interno: o resto do objeto mudou. Nada foi gravado.')
    backup = c['arquivo'].with_name(c['arquivo'].name + '.orig')
    if not backup.exists():
        shutil.copy2(c['arquivo'], backup)
        print(f'backup: {backup.name}')
    sf.set_data(c['pathID'], novo)
    sf.save()
    print(f"ok: {c['arquivo'].name} (objeto {len(antigo)} -> {len(novo)} bytes)")


if __name__ == '__main__':
    main()
