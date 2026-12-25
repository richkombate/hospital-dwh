"""Chargement de staging par COPY, puis exécution des scripts SQL du data warehouse."""
import pandas as pd
import psycopg

from .config import PG, SQL


def _type(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s): return "boolean"
    if pd.api.types.is_integer_dtype(s): return "integer"
    if pd.api.types.is_float_dtype(s): return "numeric"
    if pd.api.types.is_datetime64_any_dtype(s): return "timestamp"
    return "date" if s.name.startswith("date_") else "text"


def charger_staging(cur, tables: dict[str, pd.DataFrame]) -> None:
    cur.execute("CREATE SCHEMA IF NOT EXISTS staging")
    for nom, df in tables.items():
        cur.execute(f"DROP TABLE IF EXISTS staging.{nom}")
        cur.execute(f"CREATE TABLE staging.{nom} ({', '.join(f'{c} {_type(df[c])}' for c in df)})")
        lignes = df.astype(object).where(df.notna(), None)
        with cur.copy(f"COPY staging.{nom} FROM STDIN") as copie:
            for ligne in lignes.itertuples(index=False, name=None):
                copie.write_row(ligne)


def construire_dwh(cur) -> None:
    for script in sorted(SQL.glob("0*.sql")):
        cur.execute(script.read_text(encoding="utf-8"))
        print(f"  {script.name}")


def connexion() -> psycopg.Connection:
    return psycopg.connect(**PG)
