# BUILD.md — ЭТАП 7 «Строительство: build-spots» — полная спека (29.11, рев.2 — дизайн «крафт-предмет»)

> Принцип этапа: **НЕ делаем free-placement** (ghost-превью, сетка, поворот — 8–15 ч, не нужно на фиксированной арене).
> Пятна заранее расставлены в уровне. Постройка = **сначала скрафтил предмет в мастерской → принёс → интеракт по пятну списывает предмет и ставит турель**.
> Цена живёт ТОЛЬКО в крафте (DT_Recipes) — один источник, ноль дублирования.

---

## 7.1 Поток игрока (зачем так)

1. День: собрал лом → Мастерская «Рука» → WBP_Crafting: рецепт **«Турель»** (Лом ×4) → предмет «Турель» в инвентаре. *Существующий пайплайн, ноль нового кода.*
2. Подошёл к пятну → интеракт → предмет −1, турель заспавнилась на плите.
3. Ночь: волна — твои вчерашние решения стреляют сами.

Бонусы дизайна: Мастерская становится обязательной точкой дня; можно нести 2 турели и решить на месте, куда ставить (инвентарная логистика); цены тюнятся в DT_Recipes без захода в build-систему.

---

## 7.2 Данные — ФАКТ (проверено агентом по пинам 29.11)

### S_BuildableInfo (/Game/Structures/)
`displayName` (String) · `buildableClass ` (Actor Class) · `placeItem ` (**DataTableRowHandle** → DT_Items) · `icon` (Texture).

⚠ **Фикс ДО построения графа:** у полей `buildableClass ` и `placeItem ` хвостовой пробел в имени + camelCase вместо PascalCase — переименовать: `DisplayName`, `BuildableClass`, `PlaceItem`. Легко сейчас, больно потом (пины с пробелом).

### Цепочка строк (замкнута ✓)

| Где | Row | Факт |
|---|---|---|
| DT_Buildables | `TurretM1` | class → **BP_TurrelBase_C**; placeItem → DT_Items.`Turrel`; icon — placeholder 127grey (хвост) |
| DT_Items | `Turrel` | «Турель», itemType Building, maxStack 1, **craft: Test ×4, CraftTime 5**, поле `building` → BP_TurrelBase_C |
| DT_Items | `Test` | ⚠ временный «лом» из ЭТАПА 2 — рецепт турели заматерён на нём |

Хвост: завести `Scrap` («Лом») с нормальной иконкой, перевести рецепт + дроп с врагов (rename_rows или новая строка), `Test` удалить.

Заметка: поле `building` в DT_Items даёт альтернативу — спот может работать по одной DT_Items (PlaceItemRow → OutRow.building), без DT_Buildables. Оставляем DT_Buildables, пока нужны DisplayName/icon отдельно. Решение при сборке графа.

---

## 7.3 BP_BuildSpot (Actor)

Папка: `/Game/Structures/Build/` (сверить).

### Компоненты
- **StaticMesh** — плита: SM_BlankCube scale (1.2, 1.2, 0.05) или своя; материал `MI_Prop_MetalPlate01a` (пак UndergroundTunnel). **Collision Presets = OverlapAllDynamic** (Generate Overlap Events = on). НЕ NoCollision: без коллизии сфера InteractRadius игрока не сгенерит overlap → InRange не придёт (кейс 29.11).

### Class Defaults → Tags
- **Tags = `Interactable`** — ОБЯЗАТЕЛЬНО. Фильтр в BP_Player: OnComponentBeginOverlap (InteractRadius) → Branch ActorHasTag(Other, "Interactable") → AddUnique(массив Interactable) → InRange(actor). Без тега игрок не зовёт ни InRange, ни Interact (проверено по пинам BP_Player 29.11).

### Переменные
| Имя | Тип | Default | Зачем |
|---|---|---|---|
| `BuildableRow` | Name | `Turret_M1` | **Instance Editable** — строка DT_Buildables для этого пятна |
| `bOccupied` | Bool | false | private |
| `BuiltActor` | Actor | — | private (демонтаж/сохранения позже) |

### Интерфейс
**BPI_Interact** (уже есть).

---

## 7.4 Граф Interact — по пинам (рев.4 — фактические сигнатуры, проверено MCP 29.11)

> Факты по пинам: `FindItemCount(ItemClass: BP Items Class Reference) → int`;
> `RemoveItem(InventoryIndex: int, Quantity: int, ItemType: E_ItemTypes)`;
> `BPI_Interact.Interact` — БЕЗ пинов (павна никто не передаёт).
> Это EventGraph — Return Node нельзя, тупиковые ветки просто обрываются.

```
Event Interact
→ Branch (NOT IsOccupied)                         ← пятно свободно?
    FALSE → ничего. Занято (демонтаж — потом, хвост 7.7)
    TRUE:
    → Get Data Row (DT_Buildables, RowName = BuildableRow)
    → Branch (строка найдена)
        FALSE → PrintString debug → ничего
        TRUE:
        → Get Data Row (OutRow.PlaceItem.DataTable, OutRow.PlaceItem.RowName)
        → Branch (строка предмета найдена)
            FALSE → PrintString debug → ничего
            TRUE:
            → Break S_ItemInfo → itemClass
            → InventoryRef → RemoveItemByClass (ItemClass = itemClass, Quantity = 1)
                FALSE → ничего. Предмета нет — игроку в мастерскую
                TRUE:
                → Spawn Actor from Class (Class = OutRow.BuildableClass,
                                          Transform = GetActorTransform(self),
                                          Collision = AlwaysSpawn)   ← как в BP_WaveSpawner
                → Set BuildActor → Set IsOccupied = true
```

ПРЕДУСЛОВИЕ — новая функция **RemoveItemByClass** в BPC_Inventory (входы ItemClass, Quantity; выход Removed: bool).
Причина: RemoveItem/UseItem в инвентаре работают по ИНДЕКСУ слота — поиск индекса живёт внутри инвентаря, а не в споте:

```
RemoveItemByClass (BPC_Inventory; лок. переменная LocIndex = −1)
→ ForEachLoop (Array = Inventory)
    LoopBody:
    → Break S_ItemInfo (Array Element) → itemClass
    → Equal (Class): itemClass == ItemClass?
        TRUE:
        → Set LocIndex = Array Index        ← запоминаем, НЕ удаляем в цикле
        FALSE → конец итерации
→ Completed:
→ Branch (LocIndex >= 0)                     ← нашли?
    FALSE → Return Node (Removed = false)
    TRUE:
    → Get Inventory[LocIndex] → Break S_ItemInfo → itemType
    → RemoveItem (InventoryIndex = LocIndex, Quantity = Quantity, ItemType = itemType)
    → Return Node (Removed = true)
```

⚠ Ловушки: (1) RemoveItem НЕ звать внутри LoopBody — при двух слотах с турелью сработает дважды; удалять только после Completed. (2) LocIndex по умолчанию −1, не 0 — иначе «не нашли» ложно удалит слот 0. ForEachLoop без Break — поэтому «запомнить индекс → удалить после цикла».

Бонус: RemoveItemByClass переиспользуется демонтажем (7.7) и складом (ЭТАП 12.5).

Комментарии-«облачка» в графе: «1 Гейты», «2 Инвентарь», «3 Строки DT», «4 Гейт количества», «5 Индекс слота», «6 Списание», «7 Спавн+фиксация».

**InRange / OutRange / UpdateInventory** (тоже в BPI_Interact): v1 — можно не имплементить (вызовы на нереализованные интерфейсы — no-op). Если хочешь подсказку как у BP_Resource — скопируй его паттерн, текст: «Построить турель (нужен предмет)».

**Правила соблюдены:** ноль кастов к BP_Player (GetComponentByClass по компонентам), данные в DT, переиспользование крафта и инвентаря — новых систем списания нет.

**Почему логика в споте, а не BPC_Build на GameMode:** спот самодостаточен — положил в уровень, работает. BPC_Build понадобится в ЭТАПЕ 11 (сохранение построек/лимиты) — тогда вынесем общий код.

---

## 7.5 Расстановка в уровне (автор, руками)

4–6 пятен: 2 на эстакадах (фланги), 2 в концах ходов (по маршруту врагов, перед проломами), 1–2 у ядра (последняя линия). У всех `BuildableRow = Turret_M1`.

---

## 7.6 Тест-чеклист PIE

1. В WBP_Crafting скрафтил «Турель» → лом −4, предмет +1 (существующий крафт, должен просто работать).
2. Пятна не тронуты: интеракт БЕЗ предмета в инвентаре → ничего, лог чистый.
3. С предметом: интеракт → предмет −1 (тост), турель стоит на плите.
4. Повторный интеракт → ничего (гейт bOccupied).
5. Спавн у стены — турель не в геометрии.
6. Ночью построенная турель стреляет как обычная.
7. Лог: 0 Accessed None, 0 Blueprint Runtime Error.

---

## 7.7 Хвосты (не в v1)

- **Row `Scrap` вместо `Test`**: нормальный «Лом» (иконка/имя), рецепт турели + дроп с врагов перевести, `Test` удалить (rename_rows).
- **Иконка в TurretM1**: placeholder 127grey → иконка турели.

- **Демонтаж**: Interact по занятому → вернуть предмет/50% цены → DestroyActor(BuiltActor) → bOccupied=false.
- **Подсказка на пятне** без предмета: «Скрафти турель в мастерской» (тост или текст промпта).
- **Подсказка с ценой** в InteractPrompt (берётся из DT_Recipes) — когда будем причёсывать UI.
- **Ограничение типа пятна** (E_SpotType) — только если понадобится.
- **АРХИВ Build_First**.

## 7.8 Связка с ЭТАПом 8 (экономика)

Цена турели живёт в DT_Recipes (Лом ×4) — тюнится там же, где остальной крафт. Таблица потоков экономики ЭТАПА 8: доход (лом с волны + кап станций) vs стоки (рецепт турели, патроны, детали станций).

---

## Деление труда

| Кто | Что |
|---|---|
| Автор | BP_BuildSpot граф по 7.4; DT_Items/DT_Recipes строки «Турель»; расстановка пятен; PIE по 7.6 |
| Агент (MCP) | ревью графа по пинам; компиляция warnings_as_errors; save; S_BuildableInfo/DT_Buildables — по факту уже у автора |
