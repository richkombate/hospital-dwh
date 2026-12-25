"""Exporte les agrégats du data warehouse vers docs/data/dashboard.json (site statique).

Aucune donnée individuelle de patient n'est exportée, seulement des agrégats.
Les cubes sont des listes compactes : index de service (s), mois (m), puis mesures.
"""
import json
from decimal import Decimal

from .config import SITE

SOURCE = "mart.consultations_enrichies"


def exporter(cur) -> None:
    def lignes(sql):
        cur.execute(sql)
        return [[float(v) if isinstance(v, Decimal) else v for v in r] for r in cur.fetchall()]

    services = lignes("SELECT nom_service, pole, capacite FROM dwh.dim_services ORDER BY service_key")
    medecins = lignes("SELECT prenom || ' ' || nom, service_key - 1 FROM dwh.dim_medecins ORDER BY medecin_key")
    medicaments = lignes("SELECT nom_medicament, categorie, prix_unitaire FROM dwh.dim_medicaments ORDER BY medicament_key")
    base = "FROM dwh.fact_consultations f JOIN dwh.dim_dates d USING (date_key)"
    s, m = "f.service_key - 1", "d.mois - 1"

    # Les patients uniques ne s'additionnent pas : ils sont comptés pour chaque période et chaque service.
    # Période : 0-11 = mois, 12-15 = trimestres, 16 = année. Service : -1 = tout l'hôpital.
    patients = []
    for periode in (m, "11 + d.trimestre", "16"):
        patients += lignes(f"""SELECT coalesce(s, -1), p, count(DISTINCT patient_key)
            FROM (SELECT {s} AS s, {periode} AS p, patient_key {base}) x GROUP BY GROUPING SETS ((s, p), (p)) ORDER BY 1, 2""")

    d = {
        "services": services, "medecins": medecins, "medicaments": medicaments, "patients": patients,
        # s, m, consultations, urgences, CA consultation, CA médicament, minutes, somme satisfaction, réponses
        "activite": lignes(f"""SELECT {s}, {m}, count(*), sum(est_urgence::int), sum(cout_consultation), sum(cout_medicament),
            sum(duree_minutes), sum(satisfaction), count(satisfaction) {base} GROUP BY 1, 2 ORDER BY 1, 2"""),
        # s, jour de l'année (0-364), consultations
        "jours": lignes(f"SELECT {s}, extract(doy FROM d.date_complete)::int - 1, count(*) {base} GROUP BY 1, 2 ORDER BY 1, 2"),
        # médecin, m, consultations, CA, minutes, somme satisfaction, réponses
        "medecins_mois": lignes(f"""SELECT f.medecin_key - 1, {m}, count(*), sum(cout_total), sum(duree_minutes),
            coalesce(sum(satisfaction), 0), count(satisfaction) {base} GROUP BY 1, 2 ORDER BY 1, 2"""),
        # s, m, médicament, prescriptions
        "prescriptions": lignes(f"SELECT {s}, {m}, f.medicament_key - 1, count(*) {base} GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"),
        "urgences": lignes("""SELECT f.service_key - 1, d.mois - 1, niveau_urgence, count(*), sum(attente_minutes)
            FROM dwh.fact_urgences f JOIN dwh.dim_dates d USING (date_key) GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"""),
        "urgences_heures": lignes("""SELECT f.service_key - 1, d.mois - 1, d.jour_semaine - 1, heure, count(*)
            FROM dwh.fact_urgences f JOIN dwh.dim_dates d USING (date_key) GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4"""),
        "qualite": lignes("SELECT source, regle, action, lignes, total_source FROM staging.journal_qualite"),
        "volumes": lignes("""SELECT (SELECT count(*) FROM dwh.dim_patients), (SELECT count(*) FROM dwh.dim_medecins),
            (SELECT count(*) FROM dwh.fact_consultations), (SELECT count(*) FROM dwh.fact_urgences), (SELECT count(*) FROM dwh.fact_analyses)""")[0],
    }
    # Dimensions en texte : s, m, libellé, nombre
    for cle, colonne in {"diagnostics": "diagnostic", "ages": "tranche_age", "sexes": "sexe", "paiements": "mode_paiement", "villes": "ville"}.items():
        d[cle] = lignes(f"""SELECT s.service_key - 1, e.mois - 1, e.{colonne}, count(*) FROM {SOURCE} e
            JOIN dwh.dim_services s USING (nom_service) GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""")
    for cle, colonne in {"symptomes": "symptomes", "statuts": "statut"}.items():
        d[cle] = lignes(f"""SELECT f.service_key - 1, d.mois - 1, f.{colonne}, count(*)
            FROM dwh.fact_urgences f JOIN dwh.dim_dates d USING (date_key) GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""")

    SITE.mkdir(parents=True, exist_ok=True)
    texte = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    (SITE / "dashboard.json").write_text(texte.replace(".0,", ",").replace(".0]", "]"), encoding="utf-8")
    print(f"  dashboard.json {len(texte) // 1024} Ko")
