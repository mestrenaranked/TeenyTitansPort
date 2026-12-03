# TeenyTitansPort

Anotações, patches e scripts para modar **Teen Titans GO Figure** (Android, v1.1.10, `com.turner.ttgfigures2`, versionCode 198), um jogo que não é mais distribuído.

> Este repositório **não contém nenhum arquivo do jogo**: APK, OBB, assets ou código descompilado são da Cartoon Network/Turner. Cada pessoa precisa ter o próprio APK + OBB. O `.gitignore` bloqueia esses arquivos.

## O jogo por dentro
- **Engine:** Unity 2018.4.27f1, compilado em **IL2CPP** (arm64-v8a e armeabi-v7a). O `global-metadata.dat` não é criptografado (versão 24.1).
- **O APK sozinho não basta:** ele tem só a cena `CNPopupAgreement`. As outras 21 cenas (cidades, batalha, lojas, Titan Tower etc.) estão no OBB `main.198.com.turner.ttgfigures2.obb`, de ~389 MB.
- **O que é online e o que é local:** o save fica no aparelho (`GameSave`). O multiplayer usava o Photon e não funciona mais. Tem também batalha local por Bluetooth.

## Montar o ambiente em outro PC
Requisitos: Windows 10+, Python 3 e, para remontar o APK, um JDK (por exemplo o Temurin 17).

```powershell
git clone https://github.com/mestrenaranked/TeenyTitansPort.git
cd TeenyTitansPort
.\setup.ps1 -Apk C:\caminho\Teen-Titans-GO-Figure-v1-1-10.apk -Obb C:\caminho\main.198.com.turner.ttgfigures2.obb
python -m pip install --user capstone
```

Use `-ExportarAssets` para gerar também o projeto Unity com modelos, texturas, animações e cenas (~2 GB). O script baixa o Il2CppDumper v6.7.46 e o AssetRipper 2.0.0 para `ferramentas\` e gera tudo em `work\`.

Hashes SHA-256 dos arquivos que foram analisados:
- APK: `b01a82a22d27d88e98f774813d9226a5c6517499090624639ebefacba5a5b8ca`
- OBB: `accc7a8251ae28d0b649f83953fdf2b1d5c5ac11e60be13e786ac53989c02592`

## Menu de debug escondido
A classe `PauseScreen` tem um menu de debug completo, e os botões já estão no prefab `PauseScreen.prefab`: mais dinheiro, rainbow coins, liberar todas as figuras, túneis, mod chips, acessórios e repaints, completar tutoriais, loja marciana, Legion of Doom etc.

**Gesto para abrir, sem precisar de patch** (lido de `PauseScreen.Update`, RVA `0xC9ADF0`):
1. Abra a tela de pausa.
2. Toque **10 vezes** no **canto inferior direito**: `x ≥ 85%` da largura e `y ≤ 10%` da altura.
3. Cada toque tem que vir menos de **0,65 s** depois do anterior. Se demorar mais ou tocar fora do canto, a contagem zera.
4. O jogo inverte `PauseScreen.isDebugVisible` (estática) e mostra o `DebugToggleBtn`.

> Isso foi deduzido do código, ainda não testamos no aparelho.

> **Achado principal (02/12/2026):** só o gesto não basta. Os 4 grupos `Debug` da pausa têm o componente `DebugEditorOnly`, cujo `Awake` no build final só faz `Destroy(gameObject)`, sem condição (o `#if UNITY_EDITOR` foi compilado fora). O patch `--sem-editor-only` é **obrigatório** para o menu aparecer.
>
> **Receita testada no BlueStacks (v7a), menu aberto com 1 toque:** `--gesto1 --sempre-visivel --sem-editor-only`. O botão `DEBUG` aparece no canto inferior esquerdo e o toque no canto inferior direito mostra todos os botões de debug.

### Patches (arm64-v8a, `libil2cpp.so`)
| Patch | RVA | Original | Novo | Efeito |
|---|---|---|---|---|
| `--sem-editor-only` | `0xE8B320` | `f44fbea9` `stp x20,x19,...` | `c0035fd6` `ret` | `DebugEditorOnly.Awake` não destrói mais os objetos de debug (não testado em arm64) |
| `--gesto1` | `0xC9AF80` | `1f290071` `cmp w8,#10` | `1f050071` `cmp w8,#1` | O gesto abre com 1 toque |
| `--sempre-visivel` | `0xC9B148`, `0xC9B204` | `61020012` `and w1,w19,#1` | `21008052` `mov w1,#1` | `ShowPauseDebugButtons` sempre mostra os grupos `Debug` |

```powershell
python tools\patch_debug.py work\jogo_completo\lib\arm64-v8a\libil2cpp.so --gesto1
```

O script confere os bytes originais antes de gravar e cria um backup `.orig`. Use `--reverter` para desfazer. Ele detecta sozinho se a lib é arm64 ou v7a.

**armeabi-v7a** (modo ARM; `PauseScreen.Update` em `0x61B22C`, `ShowPauseDebugButtons` em `0x61B60C`):
| Patch | Offset | Original | Novo |
|---|---|---|---|
| `--gesto1` | `0x61B3E4` | `0a0050e3` `cmp r0,#10` | `010050e3` `cmp r0,#1` |
| `--sempre-visivel` | `0x61B6A8`, `0x61B778` | `0810a0e1` `mov r1,r8` | `0110a0e3` `mov r1,#1` |
| `--sem-editor-only` | `0x861434` | `104c2de9` `push {r4,sl,fp,lr}` | `1eff2fe1` `bx lr` |
| `--awake-debug` (diagnóstico) | `0x6188F4`, `0x6188FC` | `0060d0e5` / `0060a0e3` | `0160a0e3` `mov r6,#1` |

O `--awake-debug` liga os grupos já no `Awake`. Ele serviu para descobrir o problema e não é necessário na receita final.

### Remontar o APK
```powershell
python tools\montar_apk.py Teen-Titans-GO-Figure-v1-1-10.apk work\jogo_completo\lib\arm64-v8a\libil2cpp.so
```
Gera `work\ttgf_mod.apk`: tira a assinatura antiga e as outras ABIs, troca a `libil2cpp.so`, faz zipalign e assina com uma chave de teste (`work\debug.keystore`). Usa o build-tools do Android SDK e o JBR do Android Studio. Como a assinatura muda, é preciso desinstalar o jogo original antes de instalar.

### Emulador do Android Studio (x86_64) não roda o jogo
Testado em 01/12/2026 (emulador 37.3):
- **API 30, arm64 traduzido:** abre o splash e o Unity morre com `Using memoryadresses from more that 16GB of memory` e crash no `libunity.so`.
- **API 30, armeabi-v7a (`--abi armeabi-v7a`):** SIGABRT `FORTIFY: read: count ... > SSIZE_MAX` dentro do `libndk_translation`.
- **API 37:** o emulador nem terminou de ligar nesse PC.

O APK modado instala e abre normalmente. O problema é a tradução de ARM do emulador.

### BlueStacks 5 roda o jogo (testado em 02/12/2026)
A instância padrão `Nougat32` (Android 7.1, 32 bits, Houdini `libnb.so`) roda o jogo completo com o build `--abi armeabi-v7a`.
1. Em `C:\ProgramData\BlueStacks_nxt\bluestacks.conf`, troque `bst.enable_adb_access="0"` por `"1"` com o BlueStacks fechado.
2. `adb connect 127.0.0.1:5555`, `adb install work\ttgf_mod_v7a.apk` e `adb push` do OBB para `/sdcard/Android/obb/com.turner.ttgfigures2/`.
3. O `adb shell screencap` funciona (fica preto só durante os vídeos). `adb shell input tap` conta como toque para o `Input.GetMouseButtonDown`.

**Resultado do teste do gesto** (pausa da batalha do tutorial, toque em `705,1265` numa tela de 720x1280):
- O código do gesto roda: o log mostra `Tapped in Corner. Incrementing debug press count to 1` vindo de `PauseScreen:Update()`.
- Com `--gesto1`, a contagem volta a 1 a cada toque e não aparece o log de reset por tempo. Ou seja, o toggle de `isDebugVisible` é executado já no primeiro toque.
- **Mesmo com `--sempre-visivel`, nenhum botão de debug aparece**, nem na pausa da batalha nem na **pausa da cidade** (aberta com BACK, a que tem o botão de casa). Nas duas, o log mostra o gesto sendo registrado.
- Cliques nos lugares onde o `DebugToggleBtn` (~100,1207) e o `MoreMoneyButton` (~600,170) deveriam estar também não fazem nada.

**O que o export do AssetRipper mostrou** (`work\projeto_unity`):
- Há duas variantes: `Resources/prefabs/gui/PauseScreen.prefab` (cidade) e `PauseScreenBattle.prefab` (batalha). Cada cena de cidade (`City_*.unity`) e a `Battle.unity` têm a própria instância.
- **Cidade:** as referências estão todas ligadas no build final. `debugToggleBtn` aponta para `DebugToggleBtn` (canto inferior esquerdo, +40,+29) e `debugButtonGroups` tem 4 objetos `Debug`, um em cada âncora de canto, com `MoreMoneyButton`, `UnlockAllFigures` etc. `debugToggleButton` e `debugButtonsGroup` estão vazios, mas o código já trata esse caso.
- **Batalha:** só o `debugToggleButton` está ligado. Os grupos e os botões de debug estão vazios, então nessa tela nunca vai aparecer o menu completo.
- Tudo está ativo no prefab, na layer 5 (igual ao botão Play) e usa o sprite 338 (`menu_battlepause_button_pink`) do `GUISpriteCollection`, que existe no atlas @1x/@2x/@4x.
- `Awake`, `OnEnable`, `RefreshButtons` e `HandleActiveTutorialChanged` não escondem esses objetos (só o `Awake` aplica o estado inicial).
- **Causa encontrada:** cada grupo `Debug` tem o componente `DebugEditorOnly` (32 usos na cena de Jump City), e o `Awake` dele destrói o objeto. Com `--sem-editor-only`, o menu aparece (veja a receita no topo da seção).
- Como o patch desliga o `DebugEditorOnly` no jogo inteiro, outros objetos de debug de outras telas também podem passar a aparecer.
- Testei o "+200 Coins", mas não confirmei o efeito porque a tela da cidade não mostra as moedas. Os botões do menu ainda precisam ser testados um por um.

## Personagens (dados editáveis)
Cada personagem é um `CharacterDefinition` (ScriptableObject) com nome, `uid`, classe, raridade, facção, status, habilidades (`_abilitySlots`), retrato, prefab de batalha (`_battleCharacterPath`), figura da loja etc. Todos ficam listados em `Resources/data/characters/AllCharacters.asset` (`CharacterDatabase`). São 103: 100 normais, 2 secretos (Mr. Chibi, The Hooded Hood) e **Shadow Fig** (uid 82), que vem desativado.

No build, cada objeto fica num arquivo serializado do OBB (`assets/bin/Data/<hash>`). O Shadow Fig, por exemplo, está em `468eed953267c4757b80d29d9cb9af53`.

```powershell
python tools\personagem.py listar                       # uid, flags (Ativo/Batalha/Secreto) e nome
python tools\personagem.py ver "Shadow Fig"
python tools\personagem.py editar "Shadow Fig" --ativo 1 --batalha 1
python tools\idioma.py definir PT MINHA_CHAVE "NOME NA TELA"     # PT e EN, sheet NPCS_FIGS
python tools\personagem.py editar "Shadow Fig" --nome "Novo Nome" --chave-nome MINHA_CHAVE `
    --chave-wiki WIKI_MINHA_CHAVE --classe 4 --vida 28 --ataque 13 --sorte 2 --esquiva 6
python tools\montar_obb.py 33709-...-cache\com.turner.ttgfigures2\main.198.com.turner.ttgfigures2.obb
adb push work\main.198.com.turner.ttgfigures2.obb /sdcard/Android/obb/com.turner.ttgfigures2/
```
- O `unityfile.py` lê e regrava um SerializedFile (formato 17, sem type tree): recalcula `byteStart`/`byteSize` dos objetos e o tamanho do arquivo. Com isso dá para trocar objetos por versões de **tamanho diferente**. Ler e regravar sem mudança devolve o arquivo idêntico byte a byte (testado).
- O `personagem.py` acha os `CharacterDefinition` pelo `m_Script` (pathID `0x500`) e lê os campos na ordem do dump, até `_shopDescriptionKey`. O resto do objeto é copiado sem mudança. Os bools ocupam 4 bytes cada. Ele cria um `.orig` na primeira edição. Os 103 personagens ficam idênticos quando reescritos sem mudança.
- **O nome que aparece na tela vem da chave** (`_characterNameKey`, por exemplo `ROBIN`), procurada nos arquivos de idioma `<entries><entry name="CHAVE">TEXTO</entry>`. O arquivo PT é `a2172435…` e o EN é `0c5683ab…`. Chave vazia ou inexistente aparece como `#!##!#`. O `_characterName` é só o nome interno. O texto do Wiki vem de `_libraryDescriptionKey` (`--chave-wiki`).
- Status no jogo: vida = `_baseHitPoints` (13–28), **dano = `_baseAttackOffset`** (8–14; o `_baseAttack` é 0 em quase todos), sorte = `_baseLuck` (0–16), esquiva = `_baseDodge` (0–18). Os tetos (`max*`) são iguais para todos: 120/25/50/30/30. Classes: 0 Cute, 1 DarkArts, 2 Super, 3 Tech, 4 MartialArts, 5 Beast, 6 None.
- O `montar_obb.py` troca no OBB os arquivos que têm `.orig`, mantém a compressão de cada entrada e roda o **`zipalign -f 4`**. Sem o alinhamento, o Unity trava no splash sem nenhum log.

**Teste do Shadow Fig (02/12/2026, BlueStacks):** o jogo carrega com o OBB editado. Depois do "Unlock All Figures" do menu de debug, o Wiki de Bonecos mostra **103/103** (antes eram 102 ativos), e o Shadow Fig aparece como **#103**, com retrato "?". Como é um personagem inacabado, o nome e a descrição saem como `#!##!#` (sem chave de tradução) e não há figura da loja. A batalha com ele ainda não foi testada.

**Primeiro personagem "nosso": Capitão América (02/12/2026, BlueStacks).** É o slot do Shadow Fig (uid 82, #103) com nome, chave `CAPITAO_AMERICA`, descrição `WIKI_CAPITAO_AMERICA` (PT e EN), classe MartialArts, vida 28, dano 13, esquiva 6, sorte 2 e tetos normais (120/25). No jogo, o Wiki mostra "CAPITÃO AMÉRICA #103 · Artes Marciais" com a descrição nova, e a ficha no nível 10 mostra **vida 48, ataque 19, 9, 8**, contra 30/12/15/12 do Robin no mesmo nível.
- Ele ainda usa o `_levelTable` do Shadow Fig, que é diferente do Robin. Por isso a vida cresce bem mais por nível. Se ficar forte demais, dá para apontar para a tabela de outro personagem.
- O retrato continua sendo o "?" (`icon_shadowcharacter`). Com `--figura-loja Prefabs/Characters/Shop/Robin`, a ficha mostra a figura 3D do Robin.
- **Batalha testada (02/12/2026):** taxista → Batalhar, com o Capitão sozinho contra Hera Venenosa e outro inimigo, ambos nível 4. Ele entra como a silhueta preta do `Robin_Shadow` (prefab usado **só** por esse slot), usa os 3 golpes do Robin (Heroic Pose, Birdarang, Staff Slam), causa e recebe dano normalmente, e a batalha termina com recompensa (moedas 220 → 280). Na primeira tentativa o jogo fechou por falta de memória de vídeo (`Could not allocate memory ... MemoryLabel: Texture`, BlueStacks com 4 GB). Depois de reabrir o jogo, funcionou.
- O `personagem.py` agora também lê e edita habilidades, retrato e caminhos de modelo (`--modelo-batalha`, `--figura-loja`, `--retrato`, `--retrato-id`).

**Retrato e modelo próprios (03/12/2026, BlueStacks)**, tudo em `mods/capitao_america/`:
- **Retrato:** o `desenhar_retrato.py` gera um card (fundo azul, borda vermelha, escudo e o selo de Artes Marciais tirado do atlas). O `tools/retrato.py` cola essa imagem por cima do sprite `icon_shadowcharacter` nos atlas da interface @1x (`dce0d66a…`) e @2x (`a0df761d…`). As texturas são **ETC2 RGBA8** (formato 47), e o script recodifica só os blocos 4×4 alterados com o `etcpak`. O retrato aparece na coleção, na equipe e no HUD da batalha. O atlas @4x não foi encontrado com esse nome no build e não é usado em 720p.
- **Modelo:** o `recolorir.py` troca a paleta da textura do Robin (camisa azul com estrela, verde → vermelho, amarelo → branco, capa → azul-marinho). O `aplicar_modelo.py` cria dois **arquivos novos** no `Data` (`ca9a0a3e…01`, a textura, e `ca9a0a3e…02`, o material copiado do Robin apontando para ela) e troca no prefab `Robin_Shadow` a referência externa `ShadowEnemy_Mat` pelo material novo. Funciona porque **os arquivos do build se referenciam pelo nome**. O `montar_obb.py` adiciona os arquivos listados em `work/jogo_completo/novos.txt`, e o `montar_apk.py` agora também troca arquivos de `assets/` editados que ficam no APK.
- **Limitação:** o `Robin_Shadow` não tem as peças de olhos e boca, então o modelo fica **sem rosto**. Tentei substituir o prefab inteiro por uma cópia do `Robin` (com rosto) e ajustar o pathID no `ResourceManager` do `globalgamemanagers` (38 → 63). O prefab carrega, mas o `BattleController.Start` dá `NullReferenceException` e a batalha trava. Fica para investigar.
- Dependências: `pip install pillow texture2ddecoder etcpak`.

## Golpes (dados editáveis)
Os 339 golpes (`AbilityData`) ficam todos no arquivo `a5590936…` (m_Script pathID 1000). O `tools/golpe.py` lê e reescreve 334 deles (os 5 canalizados não são suportados), com round-trip idêntico. Comandos: `listar`, `ver`, `copiar <origem> <destino>` (copia tudo e mantém o uid do destino) e `editar` com qualquer campo. Os nomes e descrições ficam na planilha de idioma `ABILS_CHIPS_ACHVS_LDBS` (`idioma.py` com `PT_GOLPES`/`EN_GOLPES`). 37 golpes não são usados por nenhum personagem, como os do "Robin Multiverse" (170–172), e podem ser reaproveitados.

**Como os campos viram efeito** (lido do `AbilityScript.ProcessStatusEffect`):
- `TeamStatBuff(meter, statType = intValue2, bônus = intValue1 (calculado), multiplicador = floatValue1, removeOnlyOnDurationElapsed = boolValue1, duração)`. Com `bool1 = 1`, ele ignora o "some no próximo golpe" e fica até a duração zerar.
- `AmplifyDamage(meter, duração, multiplicador de dano recebido = floatValue2, partícula = str1/str2)`.
- A duração vem do `rangedFloatValue1` (a tartaruga da Vixen usa 10–20). **Testado:** com `rf1 = 12`, o buff do Avante! ficou ativo por ~11 s.
- Efeito secundário (`status2` + `s2_*`): o `StatusEffectData` tem `duration = floatValue1` e `statType = intValue2`.

**Golpes do Capitão** (`mods/capitao_america/aplicar_golpes.py`):
| Slot | Golpe | Base | Mudanças | Teste (03/12/2026) |
|---|---|---|---|---|
| 1 (22) | Escudo Erguido (172) | Spirit of Turtle (Vixen) | alvo Self, anim "heroic pose" | `AmplifyDamage` aplicado. Contra a Hera Venenosa ele cai em ~1 s (o `HealBuffBlocker` dela remove buffs). Contra Supergirl/Jessica ele ficou ativo **7,3 s, até a batalha acabar**, sem expirar antes. O fim natural (10–20 s) e a redução de dano não foram medidos: o raio da Jessica dá 1 de dano por tique, o mínimo, antes e depois |
| 2 (49) | Arremesso de Escudo (170) | Birdarang | alvo **todos os inimigos** (`target_count 2`, dano direto) | **Funciona**: um arremesso causou 9 em Jessica Cruz (em campo) e 8 em Supergirl (reserva). O jogo divide o dano e mostra "8+9" no botão. Com dano Splash só o alvo era atingido |
| 3 (93) | Avante! (171) | Heroic Pose | +ataque com duração de 12 s (`bool1 = 1`, `rf1 = 12`) e `ActionMeterSpeedModifier` secundário (valores do Dance!) | **Funciona**: buff de dano e barra acelerada juntos, buff ativo por ~11 s |

Os ícones ainda são os das bases (tartaruga, birdarang, pose). A ficha da coleção mostra a figura como silhueta preta depois da troca de material. A figura de loja provavelmente reaproveita o material do `Robin_Shadow`.

De quebra, confirmei dois botões do menu de debug: "Unlock All Figures" (`CityController.AcquireAllCharacters`) e "+200 Coins" (o HUD foi para 220).

### Outras funções interessantes
| Função | RVA |
|---|---|
| `PauseScreen.ShowPauseDebugButtons(bool)` | `0xC9B0C0` |
| `PauseScreen.RegisterDebugButtonCallbacks` | `0xC98E50` |
| `PauseScreen.Add10RainbowCoins` | `0xC9C1D8` |
| `CityController.AcquireAllCharacters` | `0xD111DC` |
| `WalletGUI.Add200Coins` | `0x1081004` |

> Os comentários `// RVA` do `dump.cs` ficam deslocados em relação aos métodos. Use o `script.json` (`ScriptMethod`) como fonte da verdade.

### Disassembler
```powershell
python -E -P tools\disasm.py work\jogo_completo\lib\arm64-v8a\libil2cpp.so work\codigo_dump\script.json C9ADF0
```
Mostra o ARM64 da função a partir do RVA, com os nomes dos métodos chamados (`bl`).

## Análise de segurança (APK + OBB)
- A assinatura v1 é válida, com certificado "Turner Broadcasting System Inc / Cartoon Network Games" (2017). Os 124 arquivos batem com o `MANIFEST.MF`, sem nada alterado ou adicionado.
- Permissões: internet, Wi-Fi, armazenamento, Bluetooth, billing e wake lock. Não pede SMS, contatos, localização, acessibilidade nem overlay.
- O `classes.dex` só tem SDKs conhecidos (Google Ads/Play Services, Unity, Adobe Analytics, Jackson, RxJava, Dagger, FMOD).
- O OBB só tem assets do Unity e 4 MP4, sem executáveis.

## Próximos passos
- [x] Testar o gesto (BlueStacks): o contador e o toggle funcionam
- [x] Descobrir por que os botões de debug não aparecem: o `DebugEditorOnly` destruía os objetos (`--sem-editor-only`)
- [ ] Testar cada botão do menu de debug e confirmar o efeito
- [ ] Testar a receita em arm64 num aparelho real
- [x] Remontar o APK: zipalign + apksigner (`tools\montar_apk.py`)
- [x] Patch equivalente para armeabi-v7a
- [x] Mapear `CharacterDatabase` e editar personagens no OBB (`tools\personagem.py`, `tools\montar_obb.py`)
- [x] Editar nome, descrição, classe e status (`tools\unityfile.py`, `tools\idioma.py`, `tools\personagem.py`)
- [ ] Testar o Capitão América (slot 82) em batalha
- [ ] Retrato próprio (sprite no atlas da UI) e figura 3D
- [ ] Editar habilidades (`_abilitySlots`) e `_levelTable`
- [ ] Clonar um personagem com `uid` novo e incluir no `AllCharacters`
