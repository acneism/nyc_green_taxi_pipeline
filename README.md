# NYC Green Taxi Trips 2023–2024

Пайплайн для датасета NYC TLC Green Taxi Trip Records: **PySpark → Parquet (silver) → dbt + DuckDB → 12 аналитических витрин**.

## История проекта

Изначально этот датасет должен был стать отчётом в Power BI. План был простой: загрузить два года поездок зелёного такси Нью-Йорка, собрать несколько графиков — поездки по месяцам, выручку по зонам, средний чек — и на этом закончить.

Но для спортивного интереса захотелось посмотреть, что будет, если обработать те же данные не «в BI», а как нормальный data engineering проект: сырые parquet → очистка и обогащение в PySpark → слой silver → dbt-модели в DuckDB → витрины с тестами и документацией. Power BI остался первоначальной точкой входа, а пайплайн превратился в спортивный эксперимент: насколько далеко можно уйти от одного дашборда, если очень хочется.

В итоге получился воспроизводимый проект, который запускается одной командой `just pipeline`, сам проверяет консистентность данных и отдаёт готовые витрины — их при желании можно подключить к Power BI, Streamlit или обычному SQL-клиенту.

## Что получилось

| Метрика | Значение |
|---|---:|
| Период | 2023-01-01 — 2024-12-31 |
| Сырых строк в 24 parquet-файлах | 1 447 278 |
| Поездок в витринах | 1 280 913 |
| Выручка | $30 167 565.59 |
| Средний чек | $23.55 |
| Среднее число поездок в день | ~1 752 |
| Дней в периоде | 731 |
| Зон в справочнике | 265 |
| Витрин dbt | 12 |
| dbt-тестов | 116 |

> Цифры приведены по текущей сборке `data/dev.duckdb`.

## Датасет

**Источник:** [NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) — Green Taxi Trip Records за 2023–2024 годы.

В `data/raw/` лежат 24 месячных parquet-файла (`green_tripdata_2023-01.parquet` … `green_tripdata_2024-12.parquet`) и справочник зон `taxi_zone_lookup.csv`.

### Поля поездки

| Поле | Описание |
|---|---|
| `VendorID` | Поставщик данных |
| `lpep_pickup_datetime` / `lpep_dropoff_datetime` | Время посадки и высадки |
| `store_and_fwd_flag` | Признак записи без связи с сервером |
| `RatecodeID` | Тариф |
| `PULocationID` / `DOLocationID` | ID зоны посадки и высадки |
| `passenger_count` | Число пассажиров |
| `trip_distance` | Длина поездки, мили |
| `fare_amount`, `extra`, `mta_tax`, `tip_amount`, `tolls_amount`, `improvement_surcharge`, `congestion_surcharge`, `total_amount` | Денежные компоненты поездки |
| `ehail_fee` | Сбор за e-hail (в данных почти всегда пустой) |
| `payment_type` | Тип оплаты |
| `trip_type` | Street-hail / dispatch |

### Справочник зон

`taxi_zone_lookup.csv`: `LocationID`, `Borough`, `Zone`, `service_zone`. 265 записей; в поездках встречаются 259 зон.

## Архитектура

```mermaid
flowchart LR
    A["data/raw<br/>24 parquet + taxi_zone_lookup.csv"] -->|PySpark ETL| B["data/silver<br/>partitioned by pickup_year / pickup_month"]
    B -->|dbt-duckdb source| C["staging<br/>stg_green_taxi"]
    C --> D["intermediate<br/>int_green_taxi_trips_enriched"]
    S["seeds<br/>vendors, ratecodes, payment_types, trip_types"] --> D
    D --> E["12 marts<br/>trips, zones, OD, revenue, quality, KPI"]
    E --> F["data/dev.duckdb"]
    E --> G["Power BI / SQL / notebooks"]
```

### Слои

1. **Raw** — исходные parquet-файлы TLC и справочник зон. Не коммитятся в git.
2. **Silver** — очищенные и обогащённые поездки в parquet, партиционированные по `pickup_year` / `pickup_month`.
3. **Staging** — `stg_green_taxi`: приведение имён и типов, повторная фильтрация периода.
4. **Intermediate** — `int_green_taxi_trips_enriched`: расшифровка кодов через seeds, расчёт длительности поездки и флага некорректной длительности.
5. **Marts** — 12 таблиц под разные вопросы: время, зоны, маршруты, выручка, сегменты, качество данных, KPI.

## Структура проекта

```text
.
├── .gitignore                # data/ и служебные артефакты
├── README.md
├── data/
│   ├── raw/                  # исходные parquet + taxi_zone_lookup.csv
│   ├── silver/               # очищенные партиционированные parquet
│   ├── dev.duckdb            # DuckDB с витринами
│   └── .gitkeep
├── src/nyc_green_taxi_pipeline/
│   ├── config/settings.py    # пути и режим записи
│   ├── io/readers.py         # чтение parquet и zone lookup
│   ├── io/writers.py         # запись silver с партиционированием
│   ├── normalization/        # snake_case для колонок
│   ├── quality/validation.py # касты, фильтры, дедупликация
│   ├── schemas/raw.py        # схема исходных данных
│   ├── session/spark.py      # настройка SparkSession
│   ├── transformations/      # join со справочником, даты
│   └── main.py               # точка входа ETL
├── tests/unit/               # pytest + PySpark
├── nyc_green_taxi_dbt/
│   ├── models/staging/
│   ├── models/intermediate/
│   ├── models/marts/
│   ├── macros/               # is_valid_trip
│   ├── seeds/                # справочники
│   └── tests/                # singular и generic тесты
├── utils/data.py             # быстрый просмотр KPI в DuckDB
├── justfile                  # все команды разработчика
├── pyproject.toml
└── uv.lock
```

## Быстрый старт

### 1. Инструменты

Нужны [uv](https://docs.astral.sh/uv/) и [just](https://just.systems/):

```powershell
uv sync
uv tool install rust-just   # если just ещё не установлен
```

Python 3.14 и зависимости подтянутся через `uv`.

### 2. Данные

Положите в `data/raw/`:

- `green_tripdata_2023-01.parquet` … `green_tripdata_2024-12.parquet`;
- `taxi_zone_lookup.csv`.

Скачать можно с [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) (раздел Green Taxi) и [taxi_zone_lookup.csv](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv).

### 3. Запуск

```powershell
just pipeline
```

Или по шагам:

```powershell
just etl        # PySpark: data/raw -> data/silver
just dbt-build  # dbt: seeds + models + tests -> data/dev.duckdb
```

### 4. Просмотр результатов

```powershell
just tables                     # список таблиц в DuckDB
just preview mart_kpi_daily     # первые 20 строк витрины
just kpi                        # KPI через utils/data.py
```

## Команды just

| Команда | Что делает |
|---|---|
| `just install` | `uv sync` |
| `just etl` | PySpark ETL: raw → silver |
| `just dbt-build` | seeds + models + tests |
| `just dbt-run --select marts` | только модели marts |
| `just dbt-test` | dbt-тесты |
| `just dbt-docs` / `just dbt-docs-serve` | документация dbt |
| `just test` | pytest |
| `just lint` / `just lint-fix` | ruff |
| `just format` / `just format-check` | форматирование ruff |
| `just pipeline` | ETL + dbt build |
| `just tables` / `just preview <table>` | инспекция DuckDB |
| `just clean` | кэши и артефакты dbt |

## Витрины

| Витрина | Гранулярность | О чём |
|---|---|---|
| `mart_trips_by_time` | час | Поездки, выручка, средний чек, скорость, выручка на милю/минуту |
| `mart_trips_daily` | день | Поездки, выручка, скользящее среднее за 7 дней, WoW |
| `mart_trips_monthly` | месяц | Поездки, выручка, MoM |
| `mart_zone_stats` | зона | Pickups/dropoffs, net flow, donor/receiver, рейтинги |
| `mart_od_matrix` | зона → зона | Матрица корреспонденций, доля маршрута, intra-borough |
| `mart_borough_od` | borough → borough | Агрегированная матрица по районам |
| `mart_revenue` | день × оплата × тариф × вендор | Структура выручки, tip rate |
| `mart_revenue_by_dimension` | зона / час / дистанция | Выручка и tip rate по разрезам |
| `mart_segments` | месяц × сегмент | Сегменты по типу поездки, оплате, пассажирам, дистанции, длительности |
| `mart_data_quality` | день × вендор | Аномалии: нулевая дистанция, плохая длительность, speeding, mismatch |
| `mart_data_quality_period` | месяц × in-period | Сверка строк по периодам |
| `mart_kpi_daily` | день | Основные KPI: поездки, выручка, tip rate, card/cash share, топ-зона |

## Качество данных

ETL делает следующее:

- приводит имена колонок к `snake_case` и проверяет коллизии;
- кастует ID и денежные поля;
- убирает поездки с `trip_distance <= 0`, `passenger_count <= 0`, `total_amount < 0`;
- оставляет только pickup в 2023–2024;
- удаляет дубликаты и служебный `source_file`;
- удаляет `ehail_fee`, если он полностью пустой.

dbt добавляет 116 тестов: `unique`, `not_null`, `accepted_values`, кастомные `unique_combination`, `is_share`, `value_between`, `not_negative`, а также singular-тесты на:

- сверку количества строк staging ↔ intermediate;
- совпадение сумм поездок и выручки между intermediate и витринами;
- доли, которые должны суммироваться в 1;
- отсутствие пропусков дней в дневной витрине;
- `dropoff_datetime >= pickup_datetime`;
- внутреннюю согласованность аномалий и net flow.

## Что видно в данных

- **1.28 млн поездок** за два года; **$30.17 млн** выручки; средний чек **$23.55**.
- **56.8%** поездок — внутри Манхэттена, **22.7%** — внутри Куинса, **9.4%** — внутри Бруклина.
- Главная зона посадки — **East Harlem North**: 298 426 посадок против 66 975 высадок. Это классический «donor» — оттуда уезжают, туда не приезжают.
- **68.3%** поездок оплачены картой, **31.2%** — наличными (остальное — no charge, dispute и unknown); tip rate по карточным поездкам — **20.45%**.
- Самый загруженный день — **24 февраля 2023 года**: 2 480 поездок.

## Нюансы и ограничения

- `data/` полностью в `.gitignore`; в репозитории остаётся только `data/.gitkeep`. Сырые и производные данные нужно положить/сгенерировать локально.
- dbt-источник использует относительный путь `../data/silver/**/*.parquet`, поэтому dbt нужно запускать из `nyc_green_taxi_dbt/`. В `justfile` это уже учтено через `uv run --directory`.
- В исходных файлах есть «мусорные» timestamps за пределами 2023–2024. ETL их отсекает, а dbt повторно фильтрует по `pickup_datetime` на границе периода.
- На границе 2023-01-01 в silver остаются 256 строк с timestamp `2022-12-31 19:xx` — похоже на разницу интерпретации timestamp между Spark и DuckDB. `stg_green_taxi` отсекает их, а `mart_data_quality_period` показывает отдельно для сверки.
- Полный pytest на Windows с PySpark может идти долго: Spark-тесты заметно медленнее обычных.

## Что дальше

- Incremental-модели в dbt вместо полного пересчёта.
- Оркестрация (Airflow / Dagster) и CI с `just ci`.
- Дашборд в Power BI или Streamlit поверх готовых витрин.
- Больше тестов на бизнес-правила и мониторинг качества.

---

Датасет общедоступный; проект можно использовать как учебный пример end-to-end пайплайна.
