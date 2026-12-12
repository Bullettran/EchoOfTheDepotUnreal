# BUILD.md — ЭТАП 7 «Строительство: build-spots» — полная спека (29.11, рев.2 — дизайн «крафт-предмет»)

> Принцип этапа: **НЕ делаем free-placement** (ghost-превью, сетка, поворот — 8–15 ч, не нужно на фиксированной арене).
> Пятна заранее расставлены в уровне. Постройка = **сначала скрафтил предмет в мастерской → принёс → интеракт по пятну списывает предмет и ставит турель**.
> Цена живёт ТОЛЬКО в крафте (DT_Items (рецепты)) — один источник, ноль дублирования.

---

## 7.1 Поток игрока (зачем так)

1. День: собрал лом → Мастерская «Рука» → WBP_Crafting: рецепт **«Турель»** (Лом ×4) → предмет «Турель» в инвентаре. *Существующий пайплайн, ноль нового кода.*
2. Подошёл к пятну → интеракт → предмет −1, турель заспавнилась на плите.
3. Ночь: волна — твои вчерашние решения стреляют сами.

Бонусы дизайна: Мастерская становится обязательной точкой дня; можно нести 2 турели и решить на месте, куда ставить (инвентарная логистика); цены тюнятся в DT_Items (рецепты) без захода в build-систему.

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

---

# ЭТАП 7.5 — Зарядка построенных (спека v2, 30.11 — под фактические структуры автора)

> Факты по пинам (проверено агентом 30.11): M3 полностью в `BPC_TurrelGun` (AmmoCurrent/AmmoMax/
> isReloading/ReloadTimer/StartReload + SetTarget/FireShot/RescanTarget). `StartReload` — только
> таймер+звук, инвентарь НЕ трогает. DT_Buildables: строка `Turret` → BP_TurrelBase_C + placeItem →
> DT_Items.Turret. DT_Items: Scrap «Металлолом» ✓, Turret ✓, PistolBullet ✓, Test удалён ✓.
> Логики зарядки пока нет — спека ниже добавляет её.

## Принцип

Построенная турель спавнится с `AmmoCurrent = 0` и **не стреляет** (гейт по патронам в M3).
Игрок приносит турельные патроны → интеракт по турели → списание → `AmmoCurrent = AmmoMax` → турель живёт.

## Переменные BP_TurrelBase

| Имя | Тип | Default | Зачем |
|---|---|---|---|
| `InventoryRef` | BPC_Inventory | — | кэш инвентаря (паттерн из BP_BuildSpot) |
| `AmmoItemClass` | BP Items Class Reference | `BP_PistolBullet_C` | чем заряжается (editable — у типа турели свой) |
| `bCharged` | Bool | false | гейт интеракта |

## Обязательная интеграция (2 вещи до графа)

1. BP_TurrelBase: implement **BPI_Interact** + Class Defaults → Tags → **`Interactable`** (кейс 29.11 — без тега игрок не зовёт Interact).
2. BP_BuildSpot → хвост после SpawnActor: найти у турели компонент `BPC_TurrelGun` → **Set AmmoCurrent = 0** (спавним ПУСТОЙ, иначе зарядка бессмысленна).

## Граф Interact на BP_TurrelBase

```
Event Interact
→ Branch (NOT bCharged)
    FALSE → ничего (уже заряжена; дозаправка — хвост)
    TRUE:
    → self → Get Component By Class BPC_TurrelGun_C → Cast To BPC_TurrelGun → Gun
    → Branch (Gun valid?)
        FALSE → конец
        TRUE:
        → NeedCount = Gun.AmmoMax − Gun.AmmoCurrent      (int − int)
        → Branch (NeedCount > 0)?
            FALSE → конец (и так полная)
            TRUE:
            → InventoryRef → FindItemCount(AmmoItemClass) → Have
            → Branch (Have >= NeedCount)?
                FALSE → PrintString "нужны патроны ×NeedCount" → конец
                TRUE:
                → InventoryRef → RemoveItemByClass(AmmoItemClass, NeedCount)
                → Gun.AmmoCurrent = Gun.AmmoMax
                → Gun → Broadcast OnTurretAmmoChanged(AmmoCurrent, AmmoMax, false)
                → (опц.) звук зарядки
                → Set bCharged = true
```

## Проверка FireShot (важно)

Убедиться по пинам: FireShot проверяет `AmmoCurrent > 0` перед выстрелом — иначе пустая турель
стреляет. У M3-петли должно быть; проверить при ревью.

## Тест-чеклист

1. Построил турель → НЕ стреляет (AmmoCurrent = 0)
2. Интеракт без патронов → ничего, лог чистый
3. С патронами → интеракт → −20, турель стреляет, OnTurretAmmoChanged обновил HUD
4. Повторный интеракт → ничего
5. Лог: 0 Accessed None

## Хвосты

- Подсказка «Загрузить: Патроны ×N» на InteractPrompt / Load-прогресс
- Частичная дозаправка: RemoveItemByClass на Min(Have, Need) вместо полного филла
- Демонтаж возвращает турель + остаток патронов
- Гряда/генератор: тот же паттерн (расходник → интеракт → активация)

## Оценка: ~2 ч. Экономика (ЭТАП 8): зарядка = постоянный сток патронов.

---

# Исправления по итогам PIE-теста (01.12)

## FIX-1: RemoveItem не берёт со второго стака

**Симптом:** зарядка турели требует 20 патронов, в инвентаре 5+15 в двух стаках → списывает только из одного стака.

**Причина:** `RemoveItem(InventoryIndex, Quantity, ItemType)` работает с ОДНИМ слотом по индексу. Индекс указывает на конкретный стак — второй стак функция не видит.

**Фикс — новая функция в BPC_Inventory `RemoveItemByClass`:**

Входы: `ItemClass` (BP Items Class Reference), `Quantity` (int). Выход: `Removed` (int).
Локальная переменная `LocIndex` (int) = −1.

```
RemoveItemByClass
→ ForEachLoop (Array = Inventory)
    LoopBody:
    → Break S_ItemInfo (Array Element) → itemClass
    → Equal (Class): itemClass слота == ItemClass?
        TRUE:
        → Set LocIndex = Array Index
        → ForEachLoop.Break
        FALSE → конец итерации
→ Completed:
→ Branch (LocIndex >= 0)
    FALSE → Return Node (Removed = 0)
    TRUE:
    → RemoveItem (InventoryIndex = LocIndex, Quantity = Quantity, ItemType = itemType слота)
    → Return Node (Removed = Quantity)
```

**Ограничение v1:** списывает только из первого найденного стака. Частичные стаки (5 в одном + 15 в другом) — НЕ обрабатывает. Этого хватает, пока патроны в одном стаке. Полная мультистак-дозаправка — хвост: второй прогон цикла с остатком Quantity.

В графе зарядки турели: заменить вызов RemoveItem на RemoveItemByClass(AmmoItemClass, NeedCount).

## FIX-2: Interact срабатывает на радиус «зрения» турели

**Симптом:** подсказка/зарядка работают, пока игрок в радиусе SphereVision (сфера таргетинга, большая), а не рядом с корпусом.

**Причина:** сферу Vision видит InteractRadius игрока → InRange срабатывает на большом расстоянии → интеракт активен далеко. SphereVision нужна для таргетинга (RescanTarget: GetOverlappingActors на ней + фильтр по тегу + HP>0).

**Фикс — таргетинг уходит с коллизии на поллинг:**

1. **SphereVision** (BP_TurrelBase): CollisionEnabled = NoCollision, Generate Overlap Events = false. Компонент остаётся чисто визуальным маркером радиуса.
2. **RescanTarget (BPC_TurrelGun)** — заменить детекцию:
```
RescanTarget
→ GetAllActorsOfClass (BP_Enemy_C)                  ← вместо GetOverlappingActors
→ ForEachLoop:
    → Break: ActorHasTag("Enemy")? + GetCurrentStat(HP) > 0?
    → Distance (Self → ActorLocation) <= VisionRadius?
        всё TRUE → SetTarget → Break
→ (не нашли → SetTarget(null) — как раньше)
```
3. **Новая переменная BPC_TurrelGun:** `VisionRadius` (Float, default = текущий радиус SphereVision в см).
4. **TurrelMesh** (BP_TurrelBase): CollisionEnabled = Query Only, Generate Overlap Events = true, Pawn = Overlap → теперь interact-радиус игрока ловит КОРПУС (близко), а не сферу зрения (далеко).

**Цена:** GetAllActorsOfClass на каждый RescanTarget при ~20 врагах — копейки. Побочный бонус: таргетинг больше не зависит от коллизий врагов.

### Контракт `RemoveItemByName` (as-built 03.12, проверено по пинам)

- Сигнатура: `(RemovedDataTableRow: DataTableRowHandle, Quantity: int)` → **void** (результат удалить нельзя — вызывающий обязан пре-чекать).
- Мультистак: Completed → `Have < Needed` → True: снять весь слот, `Needed −= Have`, **перезапуск скана**; False: снять `Needed`, конец.
- **КОНТРАКТ: вызывать только после пре-чека `FindItemCount(класс) ≥ Quantity`** (BuildSpot: `Count ≥ 1`; турель: `Add = Min(Free, Count) > 0`). Без пре-чека при отсутствии совпадений — вечный цикл (`Have = 0 < Needed` всегда True, `RemoveItem(idx, 0)` — no-op).
- Заменяет `RemoveItemByClass` (удалена 03.12; сигнатура с классом — контракты в BACKLOG «Найдено 03.12»).

## FIX-1.5 (в той же функции, опционально)

Если хочешь частичную дозаправку в одном стаке: перед RemoveItem — `take = Min(Quantity, stackCount слота)`, после — остаток = Quantity − take и продолжить цикл до полного списания. v1 достаточно первого стака.

---

## ЭТАП 7 — Расстановка в уровне (автор, руками)

4–6 пятен: 2 на эстакадах (фланги), 2 в концах ходов (по маршруту врагов, перед проломами), 1–2 у ядра (последняя линия). У всех `BuildableRow = Turret_M1`.

---

## ЭТАП 7 — Тест-чеклист PIE

1. В WBP_Crafting скрафтил «Турель» → лом −4, предмет +1 (существующий крафт, должен просто работать).
2. Пятна не тронуты: интеракт БЕЗ предмета в инвентаре → ничего, лог чистый.
3. С предметом: интеракт → предмет −1 (тост), турель стоит на плите.
4. Повторный интеракт → ничего (гейт bOccupied).
5. Спавн у стены — турель не в геометрии.
6. Ночью построенная турель стреляет как обычная.
7. Лог: 0 Accessed None, 0 Blueprint Runtime Error.

---

## ЭТАП 7 — Хвосты (не в v1)

- **Row `Scrap` вместо `Test`**: нормальный «Лом» (иконка/имя), рецепт турели + дроп с врагов перевести, `Test` удалить (rename_rows).
- **Иконка в TurretM1**: placeholder 127grey → иконка турели.

- **Демонтаж**: Interact по занятому → вернуть предмет/50% цены → DestroyActor(BuiltActor) → bOccupied=false.
- **Подсказка на пятне** без предмета: «Скрафти турель в мастерской» (тост или текст промпта).
- **Подсказка с ценой** в InteractPrompt (берётся из DT_Items (рецепты)) — когда будем причёсывать UI.
- **Ограничение типа пятна** (E_SpotType) — только если понадобится.
- **АРХИВ Build_First**.

## ЭТАП 7 — Связка с ЭТАПом 8 (экономика)

Цена турели живёт в DT_Items (рецепты) (Лом ×4) — тюнится там же, где остальной крафт. Таблица потоков экономики ЭТАПА 8: доход (лом с волны + кап станций) vs стоки (рецепт турели, патроны, детали станций).

---

## Деление труда

| Кто | Что |
|---|---|
| Автор | BP_BuildSpot граф по 7.4; DT_Items строки «Турель»; расстановка пятен; PIE по 7.6 |
| Агент (MCP) | ревью графа по пинам; компиляция warnings_as_errors; save; S_BuildableInfo/DT_Buildables — по факту уже у автора |

---

# As-built ЭТАП 7.5 (02.12, по пинам)

- `BP_TurrelBase`: переменные `isCharged`, `NeedCount`, `InventoryRef`, `InteractPromtRef`; реализованы Interact + InRange/OutOfRange; тег `Interactable` на акторе.
- `BPC_TurrelGun.HandleFire`: гейт `AmmoCurrent > 0` есть, декремент после выстрела, при `<= 0` → `StartReload`.
- Отличия от спеки: `bCharged` → `isCharged`; `AmmoItemClass` (editable) → захардкожен путь `/Game/Components/Items/Ammo/BP_PistolBullet_C`; `CallOnTurretAmmoChanged(…, true)` вместо `false`.
- `BPC_Inventory.RemoveItemByClass`: `LocalIndex` — ЛОКАЛЬНАЯ переменная; сброс в −1 у входа поставлен автором 02.12; мультистак (FIX-1.5) — в работе, проверка по пинам после переподключения MCP.

---

# FIX-3 — AmmoReserve: платная перезарядка (спека 03.12)

**Баг:** `FinishReload` ставит `AmmoCurrent = AmmoMax` из ничего, а `isCharged` закрывает зарядку навсегда после первого раза. Итог — турель стреляет вечно после разовых 20 патронов; BUILD:191 задуман «постоянный сток». **Цена: ~1.5–2 ч.**

## Новые переменные BPC_TurrelGun
| Имя | Тип | Default | Зачем |
|---|---|---|---|
| `AmmoReserve` | Integer | 0 | запас, который принёс игрок |
| `AmmoReserveMax` | Integer (editable) | 60 | ёмкость запаса (3 магазина) |

## EXEC (белые) — BPC_TurrelGun
```
[+ CustomEvent TryReload]
→ Branch: AmmoReserve > 0  AND  NOT isReloading
     True  → [= StartReload]
     False → (ничего)          ← пустая без запаса молчит, а не щёлкает перезарядкой

[= CustomEvent FinishReload] — ПЕРЕДЕЛАТЬ
→ Branch: AmmoReserve > 0 ?
     True:  Take = [+ Min(int)](AmmoMax, AmmoReserve)
            [= SET AmmoCurrent] ← Take                  (было: AmmoMax)
            [= SET AmmoReserve]  ← AmmoReserve − Take   [+ Subtract(int)]
            [= SET isReloading = false]
            → CallOnTurretAmmoChanged(AmmoCurrent, AmmoMax, false)
     False: [= SET isReloading = false]
            → CallOnTurretAmmoChanged(0, AmmoMax, false)

[= HandleFire] — обе точки, где звался StartReload
   (после «AmmoCurrent <= 0» и в else ветки «AmmoCurrent > 0»), теперь зовут → TryReload
```

## EXEC — BP_TurrelBase.Interact (гейт isCharged убирается)
```
EventInteract
→ [= Gun] = GetComponentByClass(BPC_TurrelGun)
→ Free = Gun.AmmoReserveMax − Gun.AmmoReserve                 [+ Subtract]
→ Branch: Free > 0 ?
     False → [= Промпт «Полон»  (SetInteractType 17)]
     True:
     → Have = [= InventoryRef.FindItemCount(AmmoItemClass)]   (класс — из editable переменной)
     → Add  = [+ Min(int)](Free, Have)
     → Branch: Add > 0 ?
          False → [= Промпт «Нужны патроны» (16)]
          True:
          → Removed = [= InventoryRef.RemoveItemByClass(AmmoItemClass, Add)]
          → Branch: Removed ?
               False → [= Промпт «Нужны патроны» (16)]
               True:
               → Gun.AmmoReserve = Gun.AmmoReserve + Add     [+ Add(int)]
               → Branch: Gun.AmmoCurrent == 0 ?  → True: Gun.TryReload   ; пустая турель ожила сразу
               → Branch: (Free − Add) > 0 ?  True → промпт 16 ; False → промпт 17

Удалить: переменную isCharged и её Branch; переменную AmmoItemClass сделать editable
(вместо литерала /Game/Components/Items/Ammo/BP_PistolBullet_C).
```

## PIE-чеклист
1. Построил турель → пустая, не стреляет, промпт «Нужны патроны».
2. Принёс 20 (два стака 12+8) → интеракт → магазин 20, Reserve 0, турель стреляет.
3. Отстреляла 20 → перезарядки НЕТ (Reserve 0), промпт «Нужны патроны», звук перезарядки не зацикливается.
4. Принёс ещё 40 → Reserve 40 (cap 60) → после магазина перезарядка берёт из Reserve.
5. Интеракт при полном Reserve → «Полон», предметы не списываются.
6. Лог: 0 Accessed None, 0 Blueprint Runtime Error.

---

# ЭТАП 8 — Два новых оружия: спека по Blueprint (03.12, по фактическим пинам BPC_Combat.Shoot)

**As built (пины 03.12):** `Shoot` — гейты (isAiming AND NOT isReloading AND NOT IsOnCooldown AND isWeaponEquiped) → `CurrentAmmo > 0` → `SET IsOnCooldown` → `SetTimerbyFunctionName "EndFireCooldown"` (Time ← переменная `FireCooldown`) → один `LineTraceByChannel` (End = Camera + Forward×**5000**, Visibility) → `OnPlayFireMontage` → звук (Map Find `sounds`) → `GetDataTableRow DT_Items ← WeaponInfo.ammoItem` → `RemoveAmmo` → `DecrementInt` → `OnAmmoChanged` → `Branch ActorHasTag "EnemyMain"` → `ApplyDamage`.
**Пробелы данных:** в `S_WeaponInfo` нет темпа, дроби, разброса, дальности → все оружия стреляют одинаково.

## 8.0 Данные (30–40 мин, автор)
1. `BP_Enemy.Death`: `MakeDataTableRowHandle` RowName `Axe` → `Scrap`; `MaxTokenAmount` 0 → 3.
2. `DT_Stations`: WaterPump.resourceRow `Test` → реальная строка; Reactor.craft.Material[0] `Test` → реальная.

## 8.1 Структура и енум (20–30 мин, автор — API не умеет)
- `S_WeaponInfo` — новые поля: `fireRate` (Float, сек между выстрелами, default 0.3), `pellets` (Integer, default 1), `spreadAngle` (Float, градусы, полуугол конуса, default 0), `range` (Float, default 5000).
- `E_WeaponType`: добавить `Rifle`, `Shotgun`.

## 8.2 Таблицы (30–40 мин, автор)
| DT_Weapons | damage | fireRate | magazineSize | pellets | spreadAngle | range | ammoItem | weaponType |
|---|---|---|---|---|---|---|---|---|
| Pistol (заполнить новые поля) | 20 | = старый дефолт `FireCooldown` | 8 | 1 | 0 | 5000 | PistolBullet | Pistol |
| **Rifle** | 35 | 0.45 | 12 | 1 | 1.0 | 8000 | RifleBullet | Rifle |
| **Shotgun** | 12 (за дробину) | 0.9 | 6 | 8 | 5.0 | 2500 | ShotShell | Shotgun |

Остальные поля Rifle/Shotgun — скопировать из Pistol (sounds, socketName `PistolSocket`, weaponMesh — плейсхолдер), `class` → `BP_Rifle_C` / `BP_Shotgun_C`.

| DT_Items | craft | maxStack | прочее |
|---|---|---|---|
| Rifle | 8 Scrap → 1, 180 с | 1 | weaponSpec → DT_Weapons.Rifle, itemClass BP_Rifle_C |
| Shotgun | 10 Scrap → 1, 180 с | 1 | weaponSpec → DT_Weapons.Shotgun, itemClass BP_Shotgun_C |
| RifleBullet | 2 Scrap → 1, 5 с | 30 | копия PistolBullet (stats урона те же) |
| ShotShell | 3 Scrap → 2, 5 с | 16 | копия PistolBullet |

`BP_Rifle`, `BP_Shotgun` — children of `BP_Pistol` (Components/Items/Weapons/), меш-плейсхолдер.

## 8.3 BPC_Combat.Shoot — правки (1–1.5 ч, автор)
```
[= гейты и Branch CurrentAmmo > 0]              — не трогаем
   True → [= SET IsOnCooldown = true]
        → [= SetTimerbyFunctionName "EndFireCooldown"]
                 Time ← [+] WeaponInfo.fireRate       (сорвать провод с Get FireCooldown)
        → [= CallOnPlayFireMontage] → [= PlaySoundAtLocation]
        → [= GetDataTableRow DT_Items ← ammoItem] → [= RemoveAmmo] → [= DecrementInt] → [= OnAmmoChanged]
             (списание патронов — ОДИН раз на выстрел, до цикла)
        → [+ ForLoop]  First 0, Last = WeaponInfo.pellets − 1
             LoopBody:
               Dir = [+ Random Unit Vector in Cone (degrees)]
                       ConeDir ← [= Camera.GetComponentByClass → GetForwardVector]
                       ConeHalfAngle ← [+ float×float] WeaponInfo.spreadAngle × [+ Select (isAiming ? 0 : 1)]
               [+ LineTraceByChannel]  Start ← [= Camera.GetWorldLocation]
                                      End   ← Start + Dir × WeaponInfo.range      (было × 5000)
               [+ Branch] IsValid(BreakHitResult.HitActor)?
                   True  → [= Branch ActorHasTag "EnemyMain"] → [= ApplyDamage] (как сейчас)
                   False → (пусто)        ← закрывает 4× Accessed None из PIE 02.12
```
Существующий одиночный трейс + Branch HasTag + ApplyDamage переезжают внутрь тела цикла.

## 8.4 BP_Player (плейсхолдер)
`OnPlayFireMontage` / `OnWeaponReload` / `OnWeaponEquiping` берут монтажи из карты `PistolMontages` — для Rifle/Shotgun в v1 использовать те же монтажи (без правок). Хвост: карты `RifleMontages`/`ShotgunMontages` или Select по `weaponType` — когда появятся анимации.

## PIE-чеклист
1. Враг умирает → на земле **лом ×3** (не топор); кап водокачки появляется.
2. Пистолет стреляет как раньше (темп = прежний), 0 Accessed None при промахе.
3. Винтовка: медленнее, дальше (8000), урон 35; ADS — без разброса, от бедра — конус 1°.
4. Дробовик: 8 трасс в конусе 5°, патрон −1 за выстрел, в упор ≈ 96, на 2500 — 0.
5. Смена оружия Equip/UnEquip, HUD патронов (OnAmmoChanged) для всех трёх.
6. Лог: 0 Blueprint Runtime Error.

**Цена: ~4.5–5.5 ч.**

---

# BT-Вариант врага — BP_EnemyBT + поведение-дерево (11.12, спека агента по фактическим пинам BP_Enemy)

**Задача автора:** параллельный вариант врага на Behavior Tree: «бежать до ближайшей цели (tower/wall), если никого нет — игрок», полный цикл спавн→бой. **Текущий BP_Enemy не трогается** — вариант живёт рядом, сравнение потом.

**Цена: ~3–5 ч** (4 графовых ассета + дерево + дочерний BP + тест в PIE). **Предупреждение (цена осознанно):** пивот 05.11 снял navmesh-ИИ сознательно; движение здесь сделано прямым стиром (AddMovementInput), без MoveTo/навмеша — иначе не заведётся в уровнях проекта.

## Диагноз родителя (пины 11.12, BP_Enemy.EventGraph)
- `ReceiveTick`: `if IsActive` → движение по WayPoints (`AddMovementInput` по нормали XY, шаг точки на 150uu) → `elif not IsAttacking` → `IsAttacking=true` + `SetTimer(DoAttack, AttackInterval, loop)`.
- `DoAttack`: `if distance(Core) < AttackRange` → `PlayMontage(AM_EnemyAttack)` → по завершению `BPC_Combat.TakeDamage(Core-компонент, AttackDamage, self)`. Урон ходит ТОЛЬКО в Core (хардкод переменной `Core`).
- `Death`: очистка таймера, `IsActive=false`, рэгдолл, лут (Scrap), Destroy через 3 с — наследуется целиком.
- `BeginPlay`: Core по тагу "Core", бинды OnDeath→Death / Core.OnDeath→StopAll — наследуется.
- **Ключ к изоляции:** `IsActive=false` полностью гасит родительский тик. Ребёнку достаточно выставить его в BeginPlay — родитель спит, лут/статы/Death работают.

## Контракты и подводные камни
1. **Не спавнить вариант текущим WaveSpawner** — он ставит `IsActive=true` + WayPoints после спавна → родитель проснётся и начнёт бить Core по своему таймеру. BT-вариант: ручное размещение или отдельный спавнер (IsActive остаётся false).
2. **Урон по типам целей:** у турелей сейчас нет компонента урона (BPC_Stats/BPC_Combat) — атака по ним даёт монтаж без урона до появления HP-компонента (10.6 планирует BPC_Stats). Спека ниже шлёт урон через BPC_Combat если есть, иначе generic ApplyDamage.
3. **Core вне списка целей** (по ТЗ: tower/wall → игрок). Если надо вернуть Core в ротацию — добавить таг "Core" в поиск, одна строка.
4. Auto Possess AI = Place in World and Spawn, AIControllerClass = дефолтный AIController (свой контроллер не нужен).

## Ассеты (6 шт, папка /Game/AI + /Game/Enemies)

### 1. BB_EnemyBT (BlackboardData)
| Ключ | Тип |
|---|---|
| TargetActor | Object (Actor) |
| bInRange | Bool |

### 2. BTTask_FindNearestTarget (child BTTask_BlueprintBase) — граф ReceiveExecute
```
ReceiveExecute(OwnerActor, OwnerController)
→ Towers  = GetAllActorsWithTag "Tower"
→ Walls   = GetAllActorsWithTag "Wall"
→ All     = Towers + Walls (Array Concat)
→ Best = null; BestDist = 10 000 000
→ ForEach A in All:
     D = Distance(A.Location, OwnerActor.Location)
     If IsValid(Best) == false OR D < BestDist → Best = A, BestDist = D
→ Branch IsValid(Best)?
     True  → BB(TargetActor) = Best; BB(bInRange) = false; FinishExecute(true)
     False → P = GetPlayerPawn(0)
             Branch IsValid(P)?
                True  → BB(TargetActor) = P; BB(bInRange) = false; FinishExecute(true)
                False → FinishExecute(false)
```
BB доступ: `OwnerController.GetBlackboardComponent()` → `SetValueAsObject/SetValueAsBool`.

### 3. BTTask_MoveToTargetDirect — граф ReceiveExecute + ReceiveTick
```
ReceiveExecute: LastDist = 999 999 999
ReceiveTick(OwnerActor, OwnerController, DeltaSeconds):
  T = BB(TargetActor); Branch IsValid(T)?
     False → BB(bInRange) = false; FinishExecute(false)
     True:
       D = T.Location − OwnerActor.Location; Dxy = (D.x, D.y, 0)
       OwnerActor.AddMovementInput(Normal(Dxy))
       OwnerActor — разворот: bOrientRotationToMovement у предка и так включён
       Dist = Length(D)
       Branch Dist <= OwnerActor.AttackRange?      ← чтение переменной родителя кастом-кастомом
          True  → BB(bInRange) = true; FinishExecute(true)
          False → BB(bInRange) = false; Running (ничего)
```
Кастом-каст OwnerActor→BP_EnemyBT_C допустим (task из той же системы); иначе — перенести AttackRange в BB Float-ключом из ребёнка на BeginPlay.

### 4. BTTask_AttackTarget — ReceiveTick
```
ReceiveExecute: Cooldown = 0
ReceiveTick:
  T = BB(TargetActor); Branch IsValid(T)?
     False → BB(bInRange) = false; BB(TargetActor) = null; FinishExecute(false)   ← цель умерла: дерево переищет
     True:
       Branch Distance(T) <= AttackRange?
          False → FinishExecute(false)     ← цель ушла: вернуться в MoveTo
          True:
            Cooldown += DeltaSeconds
            Branch Cooldown >= AttackInterval (родителя) AND NOT IsAttacking?
               True:
                 Cooldown = 0
                 IsAttacking = true (флаг занятости монтажом)
                 PlayAnimMontage(Mesh, AM_EnemyAttack)
                    OnCompleted:
                       IsAttacking = false
                       Comp = T.GetComponentByClass(BPC_Combat_C)
                       Branch IsValid(Comp)?
                          True  → BPC_Combat.TakeDamage(Comp, TotalDamage ← AttackDamage, DamageCauser ← OwnerActor)
                          False → ApplyDamage(T, AttackDamage, generic, OwnerActor)   ← запасной маршрут (двери 10.6 на BPC_Stats)
```

### 5. BT_EnemyBT (BehaviorTree, BB_EnemyBT)
```
Root: Selector
├─ Sequence "Fight"   [Decorator Blackboard: TargetActor IsSet]
│   ├─ Selector "Engage"
│   │   ├─ Sequence "Attack"  [Decorator Blackboard: bInRange IsSet]
│   │   │   └─ Task_AttackTarget
│   │   └─ Task_MoveToTargetDirect
└─ Sequence "Acquire"
    ├─ BTTask_FindNearestTarget
    └─ Wait 0.3
```
Порядок важен: Attack проверяется первым (декоратор bInRange), иначе MoveTo — когда цель в радиусе, MoveTo завершится успехом и на следующем тике селектора ветка Attack активируется. Цель умерла в атаке → FinishExecute(false) + чистка ключей → декоратор Fight падает → Acquire ищет новую ближайшую.

### 6. BP_EnemyBT (child BP_Enemy) — EventGraph ребёнка
```
ReceiveBeginPlay (ребёнок):
  → IsActive = false                       ← родительский тик спит (родительский BeginPlay уже отработал: Core найден, Death забинден)
  → GetController → RunBehaviorTree(BT_EnemyBT)
  → Delay 0.2
     → GetBlackboardComponent(Controller)
     → SetValueAsFloat "AttackRange"   ← self.AttackRange   (чтение переменных родителя на ребёнке легально)
     → SetValueAsFloat "AttackInterval" ← self.AttackInterval
     → SetValueAsFloat "AttackDamage"  ← self.AttackDamage
```
CDO ребёнка: AIControllerClass = AIController, Auto Possess AI = Place in World and Spawn. ЗАПРЕЩЕНО спавнить текущим WaveSpawner (см. контракты).

## Порядок работ
1. BB + дерево (каркас, 30 мин): узлы, декораторы Blackboard (TargetActor IsSet / bInRange IsSet), Wait.
2. Три task-BP с графами (2–3 ч): FindNearest → MoveTo → Attack.
3. Ребёнок + CDO + граф BeginPlay (30 мин).
4. PIE: на тестовом уровне таг "Tower" на любой меш + игрок в стороне → враг бежит к мешу, атакует; убрать таг → бежит к игроку.
5. Ревью по пинам агентом (правило сессии): вердикт по цепочкам exec, не по readback.

## Открытые вопросы (решить до сборки)
- Нужен ли Core в списке целей? (сейчас исключён по ТЗ)
- Таги "Tower"/"Wall" — кто проставляет и где живёт список (data-driven против тагов в графе)
- Двери 10.6: урон сейчас уйдёт в generic ApplyDamage — при сборке дверей перевести на их BPC_Stats
