"""Règles de nettoyage, sans base de données."""
import pytest

from etl.clean import nettoyer
from etl.extract import extraire


@pytest.fixture(scope="session")
def resultat():
    src = extraire()
    return src, *nettoyer(src)


def test_consultations_coherentes(resultat):
    _, t, _ = resultat
    c = t["consultations"]
    assert c.consultation_id.is_unique
    assert (c.duree_minutes > 0).all() and c.cout_consultation.notna().all()
    assert c.medecin_id.isin(t["medecins"].medecin_id).all()
    assert {d.year for d in c.date_consultation} == {2026}


def test_medecin_consulte_dans_son_service(resultat):
    _, t, _ = resultat
    service = t["medecins"].set_index("medecin_id").service_id
    assert (t["consultations"].medecin_id.map(service) == t["consultations"].service_id).all()


def test_analyses_rattachees_a_leur_consultation(resultat):
    _, t, _ = resultat
    ref = t["consultations"].set_index("consultation_id")
    a = t["analyses"]
    assert (a.patient_id == a.consultation_id.map(ref.patient_id)).all()
    assert (a.date_analyse >= a.consultation_id.map(ref.date_consultation)).all()


def test_aucune_ligne_perdue_sans_trace(resultat):
    src, t, q = resultat
    retire = q[q.action.isin(["Supprimé", "Rejeté"])].groupby("source").lignes.sum()
    assert len(src["consultations"]) - retire["consultations.txt"] == len(t["consultations"])
    assert len(src["analyses"]) - retire["analyses.csv"] == len(t["analyses"])
