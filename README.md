# Resident Evil Franchise Open Dataset (1996–2026)

Открытый табличный датасет по всей игровой франшизе **Resident Evil** (Capcom): номерные части, ремейки, ремастеры, спин-оффы, сюжетные DLC, VR-версии, крупные порты и сборники с 1996 по 2026 год.

Репозиторий содержит готовый очищенный датасет, справочник метаданных, скрипты сбора и обновления метрик через публичные игровые API (**Steam Store / Reviews API**, **Wikidata SPARQL**, **RAWG API**, **IGDB API**), валидацию схемы и автотесты `pytest`.

## Структура проекта

```text
resident-evil-dataset/
├── data/
│   ├── raw/
│   │   └── api_snapshot.json        # Сырой снимок метрик из игровых API
│   ├── reference/
│   │   └── manual_metadata.csv      # Справочник релизов, движков, камер и героев
│   └── processed/
│       └── resident_evil_games.csv  # Итоговый очищенный датасет (UTF-8)
├── src/
│   ├── fetch_api.py                 # Сбор данных из Steam, Wikidata, RAWG и IGDB
│   ├── build_dataset.py             # Объединение, приведение типов и очистка (pandas)
│   └── validate.py                  # Проверка целостности, диапазонов и дубликатов
├── tests/
│   └── test_dataset.py              # Автотесты на pytest
├── run_pipeline.py                  # Точка запуска пайплайна
├── requirements.txt
├── LICENSE
└── README.md
```

## Описание столбцов (Schema)

| Колонка | Тип | Описание |
| --- | --- | --- |
| `game_id` | `string` | Уникальный идентификатор релиза (slug) |
| `title` | `string` | Официальное название игры / DLC / порта |
| `category` | `string` | Тип релиза: `mainline`, `remake`, `remaster`, `spin-off`, `dlc`, `vr`, `port`, `collection` |
| `release_date` | `date (YYYY-MM-DD)` | Дата первого выхода релиза |
| `release_year` | `int` | Год выхода |
| `platforms` | `string` | Платформы через разделитель `;` |
| `camera_perspective` | `string` | Тип камеры: `fixed_camera`, `over_the_shoulder`, `first_person`, `first_or_third_person`, `light_gun`, `top_down`, `strategy` |
| `engine` | `string` | Игровой движок (`RE Engine`, `MT Framework`, `Unreal Engine 4`, `Unity` и др.) |
| `protagonists` | `string` | Главные герои через разделитель `;` |
| `metacritic_score` | `int (nullable)` | Оценка критиков (0–100); `NaN` для релизов без агрегированной оценки |
| `user_rating` | `float (nullable)` | Пользовательская оценка по шкале 0–10 |
| `ratings_count` | `int (nullable)` | Количество пользовательских отзывов/оценок |
| `playtime_hours` | `float (nullable)` | Средняя длительность основного прохождения в часах |
| `is_remake` | `bool` | Является ли релиз полным ремейком (`True` / `False`) |
| `steam_app_id` | `int (nullable)` | Идентификатор приложения в Steam (для обновления через Steam API) |
| `wikidata_qid` | `string (nullable)` | Идентификатор сущности в Wikidata (для SPARQL-запросов) |

## Источники данных

1. **Steam Store & Reviews API** — актуальное число отзывов, доля положительных оценок и оценки Metacritic для ПК-релизов (не требует API-ключа).
2. **Wikidata SPARQL Endpoint** — верификация дат релизов серии (`wd:Q220260`, не требует API-ключа).
3. **RAWG Video Games Database API** — опциональное дообогащение рейтингов и среднего времени прохождения (переменная окружения `RAWG_API_KEY`).
4. **IGDB API** — опциональное дообогащение оценок критиков и игроков (переменные `IGDB_CLIENT_ID` и `IGDB_ACCESS_TOKEN`).
5. **Справочник `manual_metadata.csv`** — доменные признаки франшизы (тип камеры, игровой движок, категория релиза, главные герои).

## Установка и запуск

```bash
pip install -r requirements.txt
```

### Пересобрать датасет из локального снимка и провалидировать:

```bash
python run_pipeline.py
```

### Обновить метрики из живых API (Steam + Wikidata, плюс RAWG/IGDB при наличии ключей) и пересобрать датасет:

```bash
python run_pipeline.py --fetch
```

### Запустить тесты:

```bash
pytest -v
```

## Пример загрузки в Python

```python
import pandas as pd

df = pd.read_csv("data/processed/resident_evil_games.csv")
print(df.head())
print(df.groupby("category")["metacritic_score"].mean().round(1))
```

## Ограничения и лицензия

- Для части ранних мобильных релизов и отдельных DLC отсутствуют официальные оценки Metacritic — такие значения оставлены как `NaN` без искусственного заполнения.
- Код распространяется под лицензией **MIT**, табличный датасет доступен для открытого использования и учебных/исследовательских задач (**CC BY 4.0**).

---

## Подробное описание датасета (Dataset Card)

Полная спецификация структуры, статистики, источников и ограничений датасета вынесена в отдельный файл **[DATASET_CARD.md](DATASET_CARD.md)**.

### Краткая сводка для проверки
- **Объём:** `89` записей (`1996–2026`), `16` признаков, `8` категорий релизов.
- **Полнота данных:** в итоговой таблице нет дубликатов по `game_id`, все обязательные поля (`game_id`, `title`, `category`, `release_date`, `release_year`, `platforms`, `camera_perspective`, `engine`, `protagonists`, `user_rating`, `ratings_count`, `playtime_hours`, `is_remake`) заполнены на `100%`; `metacritic_score` заполнен для `83` из `89` записей (`6` пропусков `NaN` оставлены намеренно).
- **Воспроизводимость и контроль качества:** сборка выполняется через `python run_pipeline.py`, правила целостности описаны в `src/validate.py` и проверяются автотестами `tests/test_dataset.py` (`pytest -v`).
