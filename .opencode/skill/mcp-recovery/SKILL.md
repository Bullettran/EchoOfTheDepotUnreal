---
name: mcp-recovery
description: Использовать когда MCP-инструменты Unreal не отвечают (fetch failed), редактор запущен но порт 8000 не слушается, или после перезапуска редактора нужно проверить соединение
---

# Восстановление связи с Unreal Editor (MCP)

Сервер: локальный HTTP `http://localhost:8000/mcp` внутри процесса UnrealEditor (плагины ModelContextProtocol + EditorToolset + AIAssistant + MCPClientToolset, все в .uproject проекта).

## Диагностика по порядку
1. `netstat -ano | Select-String ":8000" | Select-String LISTENING` — слушается ли порт.
2. `Get-Process -Name UnrealEditor` — запущен ли редактор и когда (StartTime).
3. Лог проекта: `<Project>/Saved/Logs/<Project>.log` → искать `Starting MCP server on port 8000` и `Created new HttpListener`.

## Типовые проблемы
- **Порт молчит, модуль загрузился** → в `Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini` нет секции:
  `[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]` с `bAutoStartServer=True`.
  ВАЖНО: править этот файл ТОЛЬКО при закрытом редакторе (иначе перезапишется при выходе). Либо включать галку через Edit → Editor Preferences → поиск "Model Context" → Auto Start Server.
- **Плагины не включены в проекте** → в .uproject добавить: AIAssistant, MCPClientToolset, ModelContextProtocol, EditorToolset.
- **Редактор грузится** → после старта процесса ждать 1.5–2 мин до появления порта.
- **fetch failed у всех вызовов** → старый/новый редактор не тот: уточнить у пользователя, какой проект открыт.

## Правила работы с сервером
- НЕ вызывать MCP-инструменты параллельно (теряется Mcp-Session-Id, ошибка -32600).
- Ошибки инструментов НЕ ловятся try/except внутри ProgrammaticToolset — писать скрипты безошибочными.
- Проверка связи: GetProjectContext (AIAssistant.AIAssistantToolset).
