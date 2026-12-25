"""Lit le flux des urgences et l'écrit dans PostgreSQL, avec une alerte pour chaque cas critique.

python -m etl.kafka_consommateur [secondes d'inactivité avant l'arrêt]
"""
import json
import sys
import time

from confluent_kafka import Consumer

from .config import KAFKA
from .kafka_producteur import SUJET
from .load import connexion

TABLE = """CREATE SCHEMA IF NOT EXISTS temps_reel;
CREATE TABLE IF NOT EXISTS temps_reel.urgences (
    urgence_id text PRIMARY KEY, horodatage timestamp NOT NULL, niveau_urgence text NOT NULL,
    symptomes text NOT NULL, alerte boolean NOT NULL, recu_le timestamptz NOT NULL DEFAULT now())"""


def main(inactivite: float = 15) -> None:
    c = Consumer({"bootstrap.servers": KAFKA, "group.id": "hospital-dwh", "auto.offset.reset": "earliest", "enable.auto.commit": False})
    c.subscribe([SUJET])
    recus = alertes = 0
    dernier = time.time()
    with connexion() as cx:
        cx.execute(TABLE)
        cx.commit()
        while time.time() - dernier < inactivite:
            m = c.poll(1.0)
            if m is None:
                continue
            if m.error():
                print("Kafka :", m.error())
                continue
            e = json.loads(m.value())
            alerte = e["niveau_urgence"] == "Critique"
            # La clé primaire rend la relecture d'un message sans effet.
            cx.execute("INSERT INTO temps_reel.urgences VALUES (%s, %s, %s, %s, %s) ON CONFLICT (urgence_id) DO NOTHING",
                       (e["urgence_id"], e["timestamp"], e["niveau_urgence"], e["symptomes"], alerte))
            cx.commit()
            c.commit(m)
            if alerte:
                alertes += 1
                print(f"ALERTE {e['urgence_id']} {e['timestamp']} {e['symptomes']}")
            recus += 1
            dernier = time.time()
    c.close()
    print(f"{recus} événements reçus, {alertes} alertes critiques")


if __name__ == "__main__":
    main(*map(float, sys.argv[1:]))
