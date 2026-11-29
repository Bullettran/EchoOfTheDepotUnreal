---
name: epic-toolsets
description: Использовать при подборе/включении AI-тулсетов движка UE 5.8 (E:\UnrealEngine5.8\UE_5.8\Engine\Plugins\Experimental\Toolsets\*), при задачах Niagara/PCG/UMG через MCP, и когда кажется что «MCP этого не умеет» — сначала проверить этот инвентарь, тулсет может просто не включён в проекте
---

# Инвентарь движковых тулсетов UE 5.8 (Epic, Experimental)

## Правило включения
- Тулсеты лежат в `E:\UnrealEngine5.8\UE_5.8\Engine\Plugins\Experimental\Toolsets\<Имя>`. Большинство `EnabledByDefault: false`.
- `list_toolsets` в MCP показывает ТОЛЬКО включённые в проект — отсутствие тулсета в списке ≠ отсутствие в движке.
- Включение: добавить в `EchoOfTheDepot.uproject` блок Plugins `{"Name": "<Имя>", "Enabled": true}` при ЗАКРЫТОМ редакторе → перезапуск → проверить `list_toolsets`.
- Наличие скомпилированности: `<плагин>\Binaries\Win64\UnrealEditor-<Имя>.dll`. Python-тулсеты (SequencerAnimMixer) dll не требуют.

## Приоритет для EchoOfTheDepot

### Включить сейчас (Ф2 локация + оружие)
- **NiagaraToolsets** (bin ✓) — 35+ tool calls: системы/эмиттеры/модули через ExternalEditContext, врезка NiagaraComponent в BP-графы, user-параметры. Скиллы: fundamentals, renderers, custom_hlsl, optimization, blueprint_interop, level_placement, cleanup. Гильза/искры/дым станции.
- **PCGToolset** (bin ✓) — полный авторинг PCG: CreateGraph, AddNode, ConnectNodePins, SpawnGraphInstance, ExecuteGraphInstance, DrawSpline, нативные узлы/сабграфы. Ф2.5 расстановка ресурсов, вегетация. Пара к скиллу ue5-level-design-cn.
- **UMGToolSet** (bin ✓) — CreateWidgetBlueprint, AddWidget, WrapWidgets, BindToEventProperty, CompileWidgetBlueprint. UI: WBP_Crosshair, счётчик патронов, HUD.

### По фазам (включать когда дойдём)
- **SequencerAnimMixerToolset** (Python, зависит от MovieSceneAnimMixer) — Ф2-финал (фейд+титр), ролик переезда по LORE.
- **AIModuleToolset** (bin ✓) — Ф3 враги/ИИ.
- **AutomationTestToolset** (bin ✓) — регресс-тесты компонентов.
- **SemanticSearchToolset** (bin ✓, требует SemanticSearch) — поиск ассетов по смыслу (Content 1+ ГБ).
- **PhysicsToolsets** (bin ✓) — рагдоллы/физика гильз.

### Не нужно проекту (BP-first, без GAS/StateTree/MVVM)
GASToolsets, StateTreeToolset, MetaHumanGenerator, ChaosClothAssetToolset, DataflowAgent, DataRegistryToolset, MVVMToolset, WorldConditionsToolset, GameplayTagsToolset, GameFeaturesToolset, ConfigSettingsToolset, LiveCodingToolset (нет C++), ConversationToolset, SlateInspectorToolset, PluginToolset, AnimationAssistantToolset (анимации руками), AllToolsets (аггрегатор — НЕ включать, потянет всё).

## Ловушки
- Имена тулсетов в MCP: `editor_toolset.toolsets.*` (EditorToolset); после включения нового смотреть фактическое имя через `list_toolsets`.
- SequencerAnimMixerToolset: `bin: False` — это норма (чистый Python), но зависит от MovieSceneAnimMixer (Experimental).
- Включение engine-плагина требует перезапуска редактора; править .uproject при закрытом редакторе.
