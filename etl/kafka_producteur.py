"""Rejoue les admissions aux urgences dans Kafka : python -m etl.kafka_producteur [nombre] [pause en secondes]"""
import json
import sys
import time

from confluent_kafka import Producer

from .config import KAFKA, RAW

SUJET = "urgences"


def main(nombre: int = 200, pause: float = 0.0) -> None:
    evenements = json.loads((RAW / "urgences.json").read_text(encoding="utf-8"))[-nombre:]
    p = Producer({"bootstrap.servers": KAFKA})
    erreurs = []
    for e in evenements:
        p.produce(SUJET, key=e["urgence_id"], value=json.dumps(e, ensure_ascii=False).encode(),
                  on_delivery=lambda err, _: err and erreurs.append(err))
        p.poll(0)
        time.sleep(pause)
    if p.flush(30) or erreurs:
        sys.exit(f"Messages non livrés : {erreurs[:3]}")
    print(f"{len(evenements)} événements envoyés dans « {SUJET} »")


if __name__ == "__main__":
    main(*(t(a) for t, a in zip((int, float), sys.argv[1:])))
