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
- [ ] Mapear `CharacterDatabase` e os status das figuras para mods de balanceamento
