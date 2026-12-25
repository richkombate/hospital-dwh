"""Contrôles du data warehouse et du fichier du site. Ignorés si PostgreSQL n'est pas démarré."""
import json

import psycopg
import pytest

from etl.config import SITE
from etl.load import connexion


@pytest.fixture(scope="module")
def cur():
    try:
        cx = connexion()
    except psycopg.OperationalError:
        pytest.skip("PostgreSQL n'est pas démarré")
    with cx, cx.cursor() as c:
        yield c


def un(cur, sql):
    return cur.execute(sql).fetchone()[0]


@pytest.mark.parametrize("fait,source", [("fact_consultations", "consultations"), ("fact_urgences", "urgences"), ("fact_analyses", "analyses")])
def test_les_jointures_ne_perdent_rien(cur, fait, source):
    assert un(cur, f"SELECT count(*) FROM dwh.{fait}") == un(cur, f"SELECT count(*) FROM staging.{source}") > 0


def test_chiffre_affaires_identique_partout(cur):
    total = un(cur, "SELECT sum(cout_consultation + cout_medicament) FROM dwh.fact_consultations")
    for vue in ("kpi_services", "kpi_medecins", "kpi_mois"):
        assert un(cur, f"SELECT sum(chiffre_affaires) FROM mart.{vue}") == total


def test_un_seul_vainqueur(cur):
    for vue in ("palmares_services", "palmares_medecins"):
        assert un(cur, f"SELECT count(*) FROM mart.{vue} WHERE rang = 1") == 1


def test_le_site_publie_les_chiffres_du_dwh(cur):
    d = json.loads((SITE / "dashboard.json").read_text(encoding="utf-8"))
    n, ca, patients = cur.execute("SELECT consultations, chiffre_affaires, patients FROM mart.kpi_global").fetchone()
    assert sum(r[2] for r in d["activite"]) == sum(r[2] for r in d["jours"]) == sum(r[2] for r in d["medecins_mois"]) == sum(r[3] for r in d["prescriptions"]) == n
    assert sum(r[4] + r[5] for r in d["activite"]) == sum(r[3] for r in d["medecins_mois"]) == ca
    assert next(r[2] for r in d["patients"] if r[:2] == [-1, 16]) == patients


def test_le_site_ne_contient_aucune_donnee_individuelle():
    assert "PAT0" not in (SITE / "dashboard.json").read_text(encoding="utf-8")
