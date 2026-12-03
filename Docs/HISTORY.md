# HISTORY — закрытые этапы и сделанное

> Перенесено из BACKLOG.md 03.12. Закрытое — сюда, целиком, без сокращений. Открытое — в BACKLOG.md.
> Ведёт агент (doc-keeper). Формат записей сохранён как в BACKLOG.

## ЭТАПЫ 1–7 — Роадмап TD
- [x] **[ЭТАП 1 — Турель до конца — ЗАКРЫТ 24.11]** M1/M2 ✓, M3 перезарядка ✓ (проверено по пинам), звук-путь ✓, PrintString убран ✓, StatsDamageValue в сумме ✓ (формула: Base + AmmoDmg + Stats − Armor, clamp ≥ 1). **ApplyDamage Breakable-блок оставлен СОЗНАТЕЛЬНО** (решение автора 24.11): зарезервированный хук под разрушаемые объекты — тег «Breakable» на акторе переключает урон в ApplyPointDamage (см. USEFUL.md). muzzle_A в шаблоне чистый ✓. M4 эффекты — вынесен отдельно (🧬 M4, после ЭТАПА 3).
- [x] **[M1/M2 — ядро стрельбы + чередование]** готово, проверено агентом по пинам ✓ (SetTarget с защитой таймера, HandleFire-самозачистка, FireShot из Muzzles[0], Delay удалён, EndOverlap очищает цель).
- [x] **[ЭТАП 2 — Враг-ходунок + спавнер — ЗАКРЫТ 24.11]** ✓BP_Enemy waypoint-ход в Tick (Branch CurrentPoint<Length → TargetPoint → Normalize(X,Y, Z=0) → AddMovementInput → Distance<Vector Distance → <150 → инкремент). **Критично:** Auto Possess AI = **Place in World and Spawn** — иначе спавненные павны без контроллера и AddMovementInput игнорируется. ✓BP_WaveSpawner (/Game/Components/ActorSpawner/): BeginPlay-таймер 3с non-looping (1 волна на тест), ForLoop 0..WaveSize−1, Delay(SpawnInterval), SpawnActor **AlwaysSpawn**, WayPoints/CurrentPoint переданы через **Expose on Spawn** (легитимная альтернатива Cast→Set). ✓Лом с трупа: Death → рагдолл → BP_InteractableItem (ActorLocation +25Z, DataTableRowHandle → DT_Items) → Delay 3с → DestroyActor. Хвосты закрыты 24.11: чистка ✓ («мусор» первого ревью — призраки кэша MCP, оба графа чистые по find_nodes); залп-вопрос СНЯТ — автор проверил в PIE: Delay в теле ForLoop сериализует итерации, спавн идёт с интервалом (см. USEFUL.md). Хвост: DT_Items row 'Test' — placeholder до DT лута.
- [x] **[ЭТАП 3 — Ядро депо — МЕХАНИКА ЗАКРЫТА 24.11]** ✓BP_Core (BPC_Stats + BPC_Combat, ноль переменных, OnDeath → экран поражения → рестарт уровня); ✓враг-агрессор: поиск ядра по тегу «Core», гейт IsActive, IsAttacking + LOOPING-таймер, монтаж AM_EnemyAttack → урон на OnCompleted, StopAll по смерти ядра; ✓WBP_Defeat; ✓Death глушит AttackTimer + IsActive=false (проверено пинами 24.11). Отложено/временно: тег «EnemyMain» на ядре — для тестов (стрелять по ядру), снять при сборке L_Metro; **ЧАСТЬ 4 «переезд в L_Metro» ОТЛОЖЕНА автором** («сначала механики, потом собираем уровень») — спавн-точки в концах ходов, маршруты к ядру, турели у ядра, пятна башен на эстакадах, арки закрыть, HLOD+Bounds — всё переезжает в этап СБОРКИ УРОВНЯ; WBP_Defeat ZOrder 0→100 — в полировку UI.
- [x] **[ЭТАП 4 — Петля обороны — ЗАКРЫТ 25.11]** ✓BPC_WaveDirector (/Game/Components/ActorSpawner/): DT_Waves (строки Wave1.., S_WaveInfo: EnemyClass/EnemyCount/SpawnInterval), рекурсивный CustomEvent SpawnNext вместо ForLoop (ForLoop+Delay в UE 5.8 умирает после первой итерации — доказано логом, см. USEFUL), RowNotFound-защита, Expose on Spawn (WayPoints/CurrentPoint/AttackRange), бинд на BPC_Combat.OnDeath каждого заспавненного (переиспользование вместо нового диспетчера), диспетчеры OnWaveStarted/OnWaveUpdated/OnAllWavesComplete; ✓WBP_WaveHud (Волна X/Y, Осталось N) — живёт в хаде игрока; ✓BP_Enemy: Death глушит AttackTimer, гейт дистанции DoAttack (AttackRange, Expose on Spawn = 400); ✓ориентация: Use Controller Rotation Yaw OFF + Orient Rotation to Movement ON; ✓спавнер почищен (мёртвые переменные удалены). **BP_Tank и виды мобов — отложены автором** (ростер и сроки — ЭТАП 10.5).
- [x] **[ЭТАП 5 — Ритм осады — СОБРАН 27.11, проверено агентом по пинам]** ✓периоды в TickTime: PeriodElapsed+1 в тике (1 с), обе ветки (Day→Night по DayDuration, Night→Day по NightDuration), сброс и CallOnPeriodChanged с корректным payload; ✓склейка: WaveDirector → GetGameMode → Cast BP_PlayerGameMode → GetComponentByClass(BPC_TimeCycle) → Bind OnPeriodChanged → Night: гудок MSS_StationSound → Delay 4 → StartNextWave; ✓автоцепочка волн снесена, OnWaveEnded(WaveNum, TotalWaves) добавлен; ✓защита декремента EnemiesAlive > 0; ✓BPC_Archive: бинд на WaveDirector по tag-find → TrySay Warn_Siege(5)/Day_Cleared(3); ✓DT_ArchiveLines строки добавлены; ✓BPC_Respawn: ядро по тегу «Core» (+смещение 200,0,200, фолбэк на PlayerStart). Хвосты: **Warn_Core сделан 27.11 ✓** (BP_Core: бинд OnStatUpdated → HP ≤ порога 10 → TrySay(Warn_Core, 8) через архив игрока; порог абсолютный — в полировку перевести на % или переменную); PIE-чеклист не прогнан; инвариант DayDuration+NightDuration = DayLengthRealSeconds — проверить в деталях TimeCycle. E_DayPeriod создан ✓. **Меш Водокачки готов 29.11** (блендерист: SM_StationWater → /Game/Meshes/Stations/, 4,964 tris, convex; масштаб-конвенция: экспорт apply_unit_scale=False + FBX_SCALE_NONE без global_scale — UE сам ×100). **Материалы: пак UndergroundTunnel MI_Prop_*** (слоты: ElectricalBox01a/MetalPlate01a/MetalPost01a/MetalMisc01a + M_SW_Glass translucent) — тайловые, легли ровно, единый стиль с будущей L_Metro. **PIE полного цикла суток — прогнан автором 29.11 ✓**
- [x] **[Мини-задача контура обороны — Турель: ретаргет + замок цели — ЗАКРЫТА 25.11]** ✓RescanTarget (SetTarget(null) → GetOverlappingActors с ClassFilter BP_Enemy_C → тег EnemyMain → SetTarget; ClassFilter — бонус автора, ядро не выбирается); ✓HP-гейт в HandleFire (цель мертва → мгновенный перезахват, труп не стреляется); ✓EndOverlap → RescanTarget; ✓замок цели в BeginOverlap (живая цель → новый вошедший игнорируется; труп/нет цели → перехват), ✓единый источник цели — база читает TargetEnemy с компонента (дубликат удалён). Остаток: PIE-чеклист из ревью (переключение/замок/труп/idle).
- [x] **[ЭТАП 6 — Станции и экономика — ЗАКРЫТ 29.11]** крафт-станции, добыча по времени, кислород. Список (адаптация STATIONS.md от 05.11, детали там же): Мастерская «Рука» (крафт/разбор хлама), Водокачка «Конденсат» (вода, кап по времени), Грибная плантация «Гряда» (еда по времени, свет = реактор), Горн «Жар» (плавка руды→слитки), **Кислородная «Вдох» (НОВАЯ — воздух в депо + баллоны для вылазок; O2-генератор уже стоит в L_Metro; ОТМЕНЕНА 29.11 — отдельный меш не делается)**, Радиорубка «Эхо» (связность АРХИВА, предсказание волн), Медотсек «Пульс» (лечение/баффы), Склад «Ячейка» (хранилище), Турельная «Гнездо» (доп. пятна башен). Реактор «Сердце» = BP_Core (уже есть). Всё через готовую BPC_StationModules (0→100% деталями). Добыча по времени = пассивный кап станций с интервалом + выработки (BP_Resource + спавнер). **+ Крафт по времени** (идея 27.11): `CraftTime` в DT_Items, очередь на станции — время становится главным ресурсом дня (см. USEFUL). **Решение 29.11 — кап станций выбрасывает предметы В МИР + SetLifeSpan 45 с** (неподнятый = «испортилось», исчезает): естественный лимит и мотивация беготни без системы накопителей. Накопитель-инвентарь с «забрать всё» — ЭТАП 12.5 (см. BACKLOG), CapTick при переезде не меняется. **ЗАКРЫТ 29.11: полный цикл (модуль в уровне → выработки → кап → крафт → гудок/волна → рассвет) проверен в PIE автором ✓; SetLifeSpan(45) снят с этапа → 🟢 идеи 29.11.**
- [x] **[ЭТАП 7 — Строительство: build-spots — СОБРАН 29.11 (работает в PIE у автора; граф проверен агентом по пинам + компиляция warnings_as_errors ✓; коллизия решена автором своим способом)]** Спека — **Docs/BUILD.md** (структура S_BuildableInfo, DT_Buildables, граф Interact по пинам, расстановка, PIE-чеклист). Суть: BP_BuildSpot («пятно»-плита, заранее расставлен по арене: эстакады/ходы/у ядра, BPI_Interact) + DT_Buildables (RowName/Class/CostItems/Name — data-driven, новая постройка = строка) + BPC_Build на GameMode: HaveEnoughMaterials → RemoveItem → SpawnActor(Class, transform Spot) → Spot занят, диспетчер OnBuildPlaced. Демонтаж с возвратом 50% — опционально после PIE. **НЕ делаем:** ghost-превью/сетку/свободный поворот (8–15 ч, на фиксированной арене со сплайновыми маршрутами не нужно). Собрано за сессию 29.11. Хвосты: расстановка 4–6 пятен по арене (полная — в ЭТАПЕ 10), демонтаж 50%, MI «занято», текст промпта.

## Мета-прогресс: M1–M3 (закрыты 24.11)
- [x] **Стрельба турели — ядро M1** (готово 06.11, проверено по пинам): SetTarget с защитой таймера, HandleFire-самозачистка, FireShot из Muzzles[0] → TakeDamage. Хвосты: muzzle_A пробел в имени, тест в PIE.
- [ ] **M2 чередование дула**: CurrentMuzzle (int) → Get Muzzles по индексу → после выстрела инверсия (1 − CurrentMuzzle). Собрано — подтвердить PIE-чередованием.
- [ ] **M3 темп + перезарядка**: в работе (спека выдана) — bReloading, ReloadHandle (не путать с огневым), AmmoCurrent/AmmoMax, диспатчер OnTurretAmmoChanged(Current, Max, bReloading).

## Фаза 1 — выживание и АРХИВ (закрыто)
- [x] **[Ф1.1]** `BPC_TimeCycle` — готово (день 10 мин, счётчик дней, часы в HUD, бинды). Хвосты: E_DayPeriod + OnPeriodChanged (enum-параметр диспатчера — руками в редакторе; нужен Ф3 для ночи), расписание событий DT_TimeEvents (Ф3-4).
- [x] **[Ф1.2]** Нужды в `BPC_Stats` — готово (дельта-тик голода/жажды от OnTimeChanged, урон при нуле, порог 20 для варнов АРХИВА).
- [x] **[Ф1.3]** Еда/вода — готово (UseItem → OnItemUsing → монтаж → OnCompleted/OnInterrupted → эффекты; CurrentAction enum; эффекты data-driven через S_StatType{CurrentStat,MaxStat}).
- [x] **[Ф1.4]** АРХИВ v1 — готово (`BPC_Archive`: DT_ArchiveLines c voice-MetaSound на строку, очередь+кулдаун+приоритеты, глитчи при Coherence 0, рост связности со 2-го дня, WBP_Archive самодостаточный с автоочисткой).
- [x] **[Ф1.5]** Смерть — механика готова (BPI_Combat.Death → BPC_Respawn: input-лок, телепорт к PlayerStart, `RestartBeginStats(Half)` = статы 50%, Reset input). **Решение 21.10: потеря инвентаря отменена** (лут = мотивация). Осталось: PIE-тест всей цепочки, WBP_DeathScreen (фейд+текст АРХИВА, опционально).

## git push (закрыто 30.11)
- [x] **[git push — ЗАКРЫТ 30.11]** проект на https://github.com/Bullettran/EchoOfTheDepotUnreal (ветка master, 10 коммитов, ~10,4 ГБ). Схема: свежая история git (старая — в .git_backup + bundle E:\projects\EchoOfTheDepot_backup.bundle), **без LFS** (бюджет аккаунта исчерпан), 4 файла >100 МБ — в .gitignore (только локально: 2 блендера турели, 2 текстуры персонажа). Пуш порциями ≤2 ГБ (лимит GitHub на пуш). GitHub может прислать просьбу ужать репо (софт-лимит 5 ГБ) — тогда исключить вендор-паки (UndergroundTunnel/Megaplant/Nanite — качаются с маркетплейса).

## Фаза 2 — станция: механика (закрыто 24.10)
- [x] **[Ф2.1–2.4]** BP_Station/BPC_StationModules/крафт/финал — механика готова (24.10). В TD-плане станция = прогресс-слой ФE.

## ✅ Сделано (архив, до 05.11)
- [x] **[Фикс 20.10, проверен по пинам]** `RemoveCraftingMaterials` else-ветка: Quantity теперь `LocalQuiantityNeeded` (ровно остаток долга, then-ветка не тронута). `ChangeStats`: второй цикл берёт индекс цикла (MacroInstance_1.out2) вместо литерала 0. Оба фикса пользователем, встали точно по адресату.
- [x] **[Аудит 20.10]** Полная проверка: компиляция 19 BP (warnings_as_errors=true) — 0 ошибок; PrintString — 0; кастов к BP_Player — 0 (радио-схема соблюдена); save_assets — ок; лог двух сессий с PIE — 0 Blueprint Runtime Error / 0 Accessed None; ввод BP_Player работает (IA_Move/Look/Jump/Interact подключены — DSL-дамп врал про «пустые» обработчики).
- [x] **[закрыто 19.10]** `UseItem` — исправлено пользователем, работает (подтверждено verbally; PIE-прогон опционален при следующей сессии).

- [x] **[MCP-чек 19.10]** compile_blueprint (warnings_as_errors=true) по WBP_Interface, WBP_InventoryIcon, WBP_Inventory, BPC_Inventory, BP_Player — 0 ошибок/варнингов; save_assets; зависимости живые; PIE-прогон сценария «подбор ×3 → инвентарь → листание → закрытие» — 0 Accessed None (WBP_InventoryRef/StatsRef починены правками 18:29).

- [x] **Кнопка «Создать» → CraftItem** (18.10 вечер, подтверждено PIE 19.10 19:01, 0 ошибок в логе) — цикл крафта замкнут. Пре-чек материалов решён на уровне виджета (HaveEnoughMaterials); вернуть пре-чек в компонент, когда появится АРХИВ-автокрафт (не-UI вызовы).

- [x] BPC_Inventory: данные + PickUpItem/RemoveItem/UseItem/FindItemCount/PickupTokens/QuickSlots — работает
- [x] Dispatcher OnInventoryChanged + Broadcast в PickUpItem (правильная точка) + Bind в WBP_Inventory
- [x] BPC_Craft: 5 функций + OnCrafted/OnRecipeLearned
- [x] HasMaterials — собран агентом, скомпилирован
- [x] Инвентарный UI (сетка, иконки, ComponentRef-паттерн без cast'ов)
- [x] Крафт-UI (выбор рецепта, материалы have/need через FindItemCount)
- [x] HUD + NotifyBox
- [x] Interaction (InteractRadius → BPI_Interact)
- [x] Perforce: сервер локальный, депо //EchoOfTheDepot, 592 файла импортированы, автостарт
- [x] Git: init + LFS + initial commit (локальный архив)
- [x] Фундамент: папки, eнумы, структуры, худой BP_Player
- [x] WBP_BaseWidget: убран CastToBP_Player (сделано пользователем вручную); игрок более не хранит InterfaceRef — виджеты самодостаточны.

## Снимок плана «Фазы и планы — полная картина» (05.11) — устарел, перенесён из BACKLOG 03.12
> Имена ФA–ФE и статусы («M3 в работе», «git push/GitLab решение») относятся к 05.11. Действующий план — GAME_PLAN.md «Роадмап TD».
## 🗺 Фазы и планы — полная картина (пивот TD, 05.11)

**Игра:** одна локация — подземное депо-крепость (карьерный узел), оборона от третьего лица: башни + личная стрельба. Волны мутантов лезут к реактору по рельсам и через проломы. Финал: станция 100% + финальная осада → поезд оживает и уходит на Север (ролик). Лор:dialogsAndLore.md (3 акта + повесть 10 глав), STATIONS.md (экономика), TOWERS.md (башни), JOURNAL.md (бестиарий).

**Петля:** день = подготовка (крафт, стройка, выработки) → ночь = волна → лом с врагов → апгрейды → сильнее волна.

**Порядок работ:**
1. **ФA арена** — периметр, ландшафт, ядро с HP, пятна башен, сплайны врагов (частично: L_Metro блокают + юзер строит руками)
2. **ФB волна-минимум** — WaveDirector + DT_Waves, моб по сплайну бьёт ядро, лом → инвентарь
3. **ФC башни** — M1 ядро ✓ → M2 чередование ✓ (подтвердить PIE) → M3 темп+перезарядка (в работе) → M4 эффекты → M5 патроны DT_Ammo → очередь целей (записана) → M6 прокачка (после экономики)
4. **ФD ритм** — день/ночь через TimeCycle, гудок, АРХИВ-реплики осады, смерть в волне = штраф
5. **ФE прогресс+финал** — станция% = апгрейды, допуски ЖД, кривая волн, финальная осада, отъезд, BP_Save
6. **Полировка** — AO по Pitch, нейминг-аудит, HLOD-пересборка, звук осады, меши ресурсов на арене

**Мета-слой** (после экономики): прокачка башен (ветки), допуски ЖД персонажа, NPC-улучшайзер (Смотритель), выбор ветки «персонаж или башни».

**Параллельно-когда-нибудь:** AO по Pitch (Layered blend), HLOD-пересборка после масштабирований, нейминг-аудит 20.10, git push/GitLab решение.

**Уже не нужно (пивот снял):** биомы/главы-переезды, navmesh-ИИ врагов, melee-бой игрока как ядро.
