"""Очистка marketing_AB.csv, контроль качества данных и загрузка в PostgreSQL."""

from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text


RAW = Path("data/raw/marketing_AB.csv")
DB_URL = "postgresql+psycopg2://ab_user:ab_pass@localhost:5434/ab_db"


def log_step(
    journal: list[dict],
    step: str,
    before: int,
    after: int,
    decision: str,
) -> None:
    """Фиксирует шаг очистки в журнале контроля качества."""
    journal.append(
        {
            "step": step,
            "rows_before": before,
            "rows_after": after,
            "rows_removed": before - after,
            "decision": decision,
        }
    )


def clean_data(df: pd.DataFrame, journal: list[dict]) -> pd.DataFrame:
    """Выполняет очистку сырых данных и записывает шаги в журнал."""
    # Шаг 1: Удаление служебного индекса
    before = len(df)
    out = df.drop(columns=["Unnamed: 0"])
    log_step(
        journal,
        "01_drop_index",
        before,
        len(out),
        "Удален служебный столбец Unnamed: 0 (индекс из CSV).",
    )

    # Шаг 2: Переименование колонок под схему PostgreSQL
    before = len(out)
    out = out.rename(columns={
        "user id": "user_id",
        "test group": "test_group",
        "converted": "converted",
        "total ads": "total_ads",
        "most ads day": "most_ads_day",
        "most ads hour": "most_ads_hour",
    })
    log_step(
        journal,
        "02_rename_columns",
        before,
        len(out),
        "Имена колонок приведены к snake_case под схему БД.",
    )

    # Шаг 3: Проверка отсутствия пропусков и дубликатов по ключу
    before = len(out)
    out = out.dropna().drop_duplicates(subset=["user_id"])
    log_step(
        journal,
        "03_deduplicate_and_dropna",
        before,
        len(out),
        "Проверены пропуски и дубликаты user_id (удалено 0 строк).",
    )

    return out


def main() -> None:
    if not RAW.exists():
        raise FileNotFoundError(f"Нет файла: {RAW}")

    raw_df = pd.read_csv(RAW)

    # Очистка данных с ведением журнала контроля качества
    journal: list[dict] = []
    df = clean_data(raw_df, journal)

    # Вывод таблицы контроля качества очистки
    journal_df = pd.DataFrame(journal)
    print("Журнал очистки данных:")
    print(journal_df.to_string(index=False))

    # Проверки качества данных (assert) перед загрузкой в БД
    assert len(df) == 588101, f"Ожидалось 588101 строк, получено {len(df)}"
    assert df.isna().sum().sum() == 0, "В данных обнаружены пропуски (NULL)"
    assert df["user_id"].is_unique, "Нарушена уникальность user_id"
    assert set(df["test_group"].unique()) == {"ad", "psa"}, "Неожиданные значения в test_group"

    engine = create_engine(DB_URL)

    # Создание таблицы по схеме и очистка перед перезаливкой
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS marketing_ab (
        user_id BIGINT PRIMARY KEY,
        test_group TEXT NOT NULL,
        converted BOOLEAN NOT NULL,
        total_ads INTEGER NOT NULL,
        most_ads_day TEXT NOT NULL,
        most_ads_hour INTEGER NOT NULL
    );
    TRUNCATE TABLE marketing_ab;
    """
    with engine.begin() as conn:
        conn.execute(text(create_table_sql))

    # Загрузка очищенных данных
    df.to_sql("marketing_ab", engine, if_exists="append", index=False)

    # Проверка консистентности после загрузки в PostgreSQL
    db_count = pd.read_sql("SELECT COUNT(*) AS cnt FROM marketing_ab", engine)["cnt"].iloc[0]
    assert db_count == len(df), f"В БД загружено {db_count} строк вместо {len(df)}"
    print(f"\nЗагружено и проверено в PostgreSQL: {db_count:,} строк")


if __name__ == "__main__":
    main()