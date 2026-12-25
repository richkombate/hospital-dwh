"""Chemins et connexions, lus dans .env ou dans l'environnement."""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
RAW, SQL, SITE = RACINE / "data" / "raw", RACINE / "sql", RACINE / "docs" / "data"

_env = RACINE / ".env"
if _env.exists():
    for ligne in _env.read_text(encoding="utf-8").splitlines():
        if "=" in ligne and not ligne.lstrip().startswith("#"):
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip())

PG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"), "port": int(os.getenv("POSTGRES_PORT", "5432")),
    "user": os.getenv("POSTGRES_USER", "hospital"), "password": os.getenv("POSTGRES_PASSWORD", ""),
    "dbname": os.getenv("POSTGRES_DB", "hospital_dwh"),
}
MONGO = {
    "host": os.getenv("MONGO_HOST", "localhost"), "port": int(os.getenv("MONGO_PORT", "27017")),
    "username": os.getenv("MONGO_USER", "hospital"), "password": os.getenv("MONGO_PASSWORD", ""),
}
KAFKA = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
