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

### Patches (arm64-v8a, `libil2cpp.so`)
| Patch | RVA | Original | Novo | Efeito |
|---|---|---|---|---|
| `--gesto1` | `0xC9AF80` | `1f290071` `cmp w8,#10` | `1f050071` `cmp w8,#1` | O gesto abre com 1 toque |
| `--sempre-visivel` | `0xC9B148`, `0xC9B204` | `61020012` `and w1,w19,#1` | `21008052` `mov w1,#1` | `ShowPauseDebugButtons` sempre mostra os grupos `Debug` |

```powershell
python tools\patch_debug.py work\jogo_completo\lib\arm64-v8a\libil2cpp.so --gesto1
```

O script confere os bytes originais antes de gravar e cria um backup `.orig`. Use `--reverter` para desfazer. A versão `armeabi-v7a` ainda não tem patch: remova essa pasta do APK ou faça o patch equivalente.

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
- [ ] Testar o gesto no aparelho
- [ ] Remontar o APK: zipalign + apksigner (precisa de JDK e Android build-tools)
- [ ] Patch equivalente para armeabi-v7a
- [ ] Mapear `CharacterDatabase` e os status das figuras para mods de balanceamento
