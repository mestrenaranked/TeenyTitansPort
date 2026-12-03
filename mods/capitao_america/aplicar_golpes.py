"""Monta os 3 golpes do Capitao America reaproveitando golpes que nenhum personagem usa
(os do "Robin Multiverse": 170, 171 e 172, feitos para o modelo do Robin).

  slot 1 (pos 22) -> 172 "Escudo Erguido": copia do Spirit of Turtle (Vixen, 286), AmplifyDamage
                     x0.5 de dano recebido por 10-20 s, so nele mesmo, animacao "heroic pose".
  slot 2 (pos 49) -> 170 "Arremesso de Escudo": copia do Birdarang (3) com alvo "todos os inimigos".
  slot 3 (pos 93) -> 171 "Avante!": copia do Heroic Pose (12), TeamStatBuff de ataque que dura
                     12 s (em vez de sumir no proximo golpe) + efeito secundario
                     ActionMeterSpeedModifier com os valores do Dance! (Estelar).
Uso: python mods/capitao_america/aplicar_golpes.py   (depois montar_obb.py)
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PY = sys.executable


def run(*args):
    print('>', *args)
    subprocess.run([PY, str(RAIZ / 'tools' / args[0]), *args[1:]], check=True)


def golpe(*a):
    run('golpe.py', *a)


def texto(chave, pt, en):
    run('idioma.py', 'definir', 'PT_GOLPES', chave, pt)
    run('idioma.py', 'definir', 'EN_GOLPES', chave, en)


# 1. Escudo Erguido (defesa)
golpe('copiar', '286', '172')
golpe('editar', '172', '--nome', 'Shield Up (Captain America)', '--chave-nome', 'CAP_ESCUDO',
      '--chave-descricao', 'CAP_ESCUDO_DESC_2', '--chave-efeito', 'CAP_ESCUDO_DESC_1',
      '--anim', 'heroic pose', '--target-count', '0', '--target-type', '0')
texto('CAP_ESCUDO', 'Escudo Erguido', 'Shield Up')
texto('CAP_ESCUDO_DESC_1', 'MAIS DEFESA', 'DEFENSE UP')
texto('CAP_ESCUDO_DESC_2', 'Ergue o escudo e reduz pela metade o dano recebido por um tempo.',
      'Raises the shield and halves incoming damage for a while.')

# 2. Arremesso de Escudo (dano em area)
golpe('copiar', '3', '170')
golpe('editar', '170', '--nome', 'Shield Throw (Captain America)', '--chave-nome', 'CAP_ARREMESSO',
      '--chave-descricao', 'CAP_ARREMESSO_DESC_2', '--tipo-dano', '0', '--target-count', '2')
texto('CAP_ARREMESSO', 'Arremesso de Escudo', 'Shield Throw')
texto('CAP_ARREMESSO_DESC_2', 'O escudo ricocheteia e atinge os inimigos em volta do alvo.',
      'The shield ricochets, hitting the enemies around the target.')

# 3. Avante! (buff de dano por tempo + barra mais rapida)
golpe('copiar', '12', '171')
golpe('editar', '171', '--nome', 'Assemble (Captain America)', '--chave-nome', 'CAP_AVANTE',
      '--chave-descricao', 'CAP_AVANTE_DESC_2', '--chave-efeito', 'CAP_AVANTE_DESC_1',
      '--int2', '1', '--float1', '0', '--rf1-min', '12', '--rf1-max', '12', '--bool1', '1',
      '--status2', '2', '--efeito-barra', '3', '--s2-prob', '1', '--s2-ignora-esquiva', '1',
      '--s2-int1', '4', '--s2-float1', '10', '--s2-float2', '10', '--s2-rf1-max', '11')
texto('CAP_AVANTE', 'Avante!', 'Assemble!')
texto('CAP_AVANTE_DESC_1', '+{0} DE DANO POR 12 S', '+{0} POWER FOR 12 S')
texto('CAP_AVANTE_DESC_2', 'Levanta o escudo e chama a equipe: mais dano por um tempo e barra mais rapida.',
      'Raises the shield and rallies the team: more power for a while and a faster bar.')

# liga os golpes no Capitao (mesmas posicoes da barra)
run('personagem.py', 'editar', 'CapitÃ£o AmÃ©rica', '--habilidades', '22:172,49:170,93:171')
