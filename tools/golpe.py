"""Le e edita golpes (AbilityData) do jogo.

Uso:
    python tools/golpe.py listar [filtro]
    python tools/golpe.py ver 170
    python tools/golpe.py copiar <origem_uid> <destino_uid>     # copia tudo da origem, mantem o uid do destino
    python tools/golpe.py editar 170 --anim "heroic pose" --target-count 0 --float1 12 ...

Todos os golpes ficam num arquivo so (ABILITY_FILE), com m_Script pathID 1000. Os campos seguem a
ordem do dump (AbilityData, TypeDefIndex 8104) ate _secondaryStatusEffectData; o resto do objeto
(beatbox, objetos arremessados, script, sons) vai junto como "cauda".

Como o jogo usa os campos (lido do codigo): o efeito de status recebe um StatusEffectData com os
mesmos campos genericos do golpe. duration = floatValue1; statType = intValue2 (0 HP, 1 ataque,
2 velocidade, 3 sorte, 4 esquiva); TeamStatBuff usa rangedIntValue1 como bonus; AmplifyDamage usa
floatValue2 como multiplicador de dano recebido e rangedFloatValue1 como duracao.
Enums: tipo 0 Attack 1 BuffOrDebuff 2 StatusEffect 3 ActionMeter 4 Heal 5 Custom 6 Transformation;
alvo (targetCount) 0 Self 1 Single 2 All 3 SelfAndTarget; targetType 0 Friendly 1 Enemy 2 All;
dano 0 Direct 1 Splash 2 MultiHit 3 TossObject 4 LifeSteal 5 RemoteBomb;
status: 2 ActionMeterSpeedModifier, 8 TeamStatBuff, 17 AmplifyDamage, 18 CharacterStatBuff...
"""
import argparse
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from unityfile import SerializedFile, read_string, pack_string  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / 'work' / 'jogo_completo' / 'assets' / 'bin' / 'Data'
ABILITY_FILE = 'a5590936616c44a8f871ba76068fbb93'
SCRIPT_PATHID = 1000

# (nome, formato) na ordem do arquivo. 's' string, 'i' int, 'f' float, 'b' bool (4 bytes)
CAMPOS = [
    ('uid', 'i'), ('nome', 's'), ('chave_nome', 's'), ('descricao', 's'), ('chave_descricao', 's'),
    ('efeito', 's'), ('chave_efeito', 's'), ('icone', 's'), ('icone_id', 'i'), ('tipo', 'i'),
    ('cast_time', 'f'), ('cargas', 'i'), ('canal_velocidade', 'f'), ('canal_passos', 'i'),
    ('cooldown', 'f'), ('esquivavel', 'b'), ('anim', 's'), ('usos', 'i'), ('custo_vida', 'i'),
    ('custo_vida_pct', 'f'), ('target_count', 'i'), ('target_type', 'i'),
    ('int1', 'i'), ('int2', 'i'), ('float1', 'f'), ('float2', 'f'),
    ('rint1_min', 'i'), ('rint1_max', 'i'), ('rint2_min', 'i'), ('rint2_max', 'i'),
    ('rf1_min', 'f'), ('rf1_max', 'f'), ('rf2_min', 'f'), ('rf2_max', 'f'),
    ('rf3_min', 'f'), ('rf3_max', 'f'), ('rf4_min', 'f'), ('rf4_max', 'f'),
    ('bool1', 'b'), ('vec_x', 'f'), ('vec_y', 'f'), ('vec_z', 'f'), ('str1', 's'), ('str2', 's'),
    ('tipo_dano', 'i'), ('stat', 'i'), ('efeito_barra', 'i'), ('status', 'i'), ('status2', 'i'),
    # _secondaryStatusEffectData
    ('s2_prob', 'f'), ('s2_ignora_esquiva', 'b'), ('s2_int1', 'i'), ('s2_int2', 'i'),
    ('s2_float1', 'f'), ('s2_float2', 'f'), ('s2_str1', 's'), ('s2_str2', 's'),
    ('s2_rint1_min', 'i'), ('s2_rint1_max', 'i'), ('s2_rint2_min', 'i'), ('s2_rint2_max', 'i'),
    ('s2_rf1_min', 'f'), ('s2_rf1_max', 'f'), ('s2_rf2_min', 'f'), ('s2_rf2_max', 'f'),
    ('s2_rf3_min', 'f'), ('s2_rf3_max', 'f'), ('s2_rf4_min', 'f'), ('s2_rf4_max', 'f'),
    ('s2_bool1', 'b'),
]
TIPOS = dict(CAMPOS)


def parse(blob):
    if len(blob) < 48 or blob[:12] != b'\0' * 12 or struct.unpack_from('<q', blob, 20)[0] != SCRIPT_PATHID:
        return None
    m_name, o = read_string(blob, 28)
    g = {'_head': blob[:28], '_m_name': m_name}
    for nome, t in CAMPOS:
        if t == 's':
            s, o = read_string(blob, o)
            g[nome] = s.decode('utf-8')
        else:
            g[nome], = struct.unpack_from('<' + ('i' if t in 'ib' else 'f'), blob, o)
            o += 4
        if nome == 'canal_passos' and g[nome] != 0:
            return None  # golpes canalizados (com passos) nao sao suportados
    g['_tail'] = blob[o:]
    return g


def build(g):
    out = bytearray(g['_head']) + pack_string(g['_m_name'])
    for nome, t in CAMPOS:
        v = g[nome]
        out += pack_string(v) if t == 's' else struct.pack('<' + ('i' if t in 'ib' else 'f'), v)
    return bytes(out + g['_tail'])


def carregar():
    sf = SerializedFile(DATA / ABILITY_FILE)
    golpes = {}
    for obj in sf.objects:
        g = parse(sf.data(obj[0]))
        if g:
            g['_pid'] = obj[0]
            golpes[g['uid']] = g
    return sf, golpes


def salvar(sf, g):
    p = DATA / ABILITY_FILE
    b = p.with_name(p.name + '.orig')
    if not b.exists():
        shutil.copy2(p, b)
    sf.set_data(g['_pid'], build(g))
    sf.save()


def converter(nome, valor):
    t = TIPOS[nome]
    return valor if t == 's' else (float(valor) if t == 'f' else int(valor))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    l = sub.add_parser('listar'); l.add_argument('filtro', nargs='?', default='')
    v = sub.add_parser('ver'); v.add_argument('uid', type=int)
    c = sub.add_parser('copiar'); c.add_argument('origem', type=int); c.add_argument('destino', type=int)
    e = sub.add_parser('editar'); e.add_argument('uid', type=int)
    for nome, _ in CAMPOS:
        if nome != 'uid':
            e.add_argument('--' + nome.replace('_', '-'), dest=nome)
    a = ap.parse_args()
    sf, golpes = carregar()

    if a.cmd == 'listar':
        for uid in sorted(golpes):
            if a.filtro.lower() in golpes[uid]['nome'].lower():
                g = golpes[uid]
                print(f"{uid:4} tipo {g['tipo']} status {g['status']:2} anim {g['anim']!r:22} {g['nome']}")
        return
    if a.cmd == 'ver':
        g = golpes[a.uid]
        for nome, _ in CAMPOS:
            print(f'  {nome} = {g[nome]!r}')
        print(f"  (cauda: {len(g['_tail'])} bytes)")
        return
    if a.cmd == 'copiar':
        orig, dest = golpes[a.origem], golpes[a.destino]
        novo = dict(orig)
        novo['uid'], novo['_head'], novo['_m_name'], novo['_pid'] = dest['uid'], dest['_head'], dest['_m_name'], dest['_pid']
        salvar(sf, novo)
        print(f"{a.destino} agora e uma copia de {a.origem} ({orig['nome']})")
        return
    g = golpes[a.uid]
    for nome, _ in CAMPOS:
        val = getattr(a, nome, None)
        if nome != 'uid' and val is not None:
            val = converter(nome, val)
            if g[nome] != val:
                print(f'{nome}: {g[nome]!r} -> {val!r}')
                g[nome] = val
    salvar(sf, g)
    print('ok')


if __name__ == '__main__':
    main()
