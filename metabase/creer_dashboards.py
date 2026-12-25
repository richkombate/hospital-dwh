"""Exercice 6 : crée la connexion au data warehouse et les six dashboards Metabase par l'API.

python metabase/creer_dashboards.py   (relançable : la collection précédente est archivée)
"""
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from etl.config import PG  # noqa: E402

URL = os.getenv("METABASE_URL", "http://localhost:3000") + "/api"
COURRIEL, MOT_DE_PASSE = os.environ["METABASE_EMAIL"], os.environ["METABASE_PASSWORD"]  # chargés depuis .env par etl.config
COLLECTION = "CHU Baobab Atlantique 2026"
E = "mart.consultations_enrichies"
MOIS = f"SELECT date_trunc('month', date_complete)::date AS mois, {{}} FROM {E} GROUP BY 1 ORDER BY 1"

# Les barres horizontales sont limitées à 12 lignes : au-delà, Metabase additionne le reste dans « Autre ».
# titre, type de graphique, requête, colonnes en abscisse, colonnes en ordonnée
DASHBOARDS = {
    "Activité hospitalière": [
        ("Consultations", "scalar", "SELECT consultations FROM mart.kpi_global"),
        ("Patients", "scalar", "SELECT patients FROM mart.kpi_global"),
        ("Durée moyenne (min)", "scalar", "SELECT duree_moyenne FROM mart.kpi_global"),
        ("Taux d'urgence (%)", "scalar", "SELECT taux_urgence FROM mart.kpi_global"),
        ("Consultations par mois", "line", MOIS.format("count(*) AS consultations"), ["mois"], ["consultations"]),
        ("Consultations par tranche d'âge", "bar", f"SELECT tranche_age, count(*) AS consultations FROM {E} GROUP BY 1 ORDER BY min(age_2026)", ["tranche_age"], ["consultations"]),
        ("Diagnostics les plus fréquents", "row", f"SELECT diagnostic, count(*) AS consultations FROM {E} GROUP BY 1 ORDER BY 2 DESC LIMIT 12", ["diagnostic"], ["consultations"]),
        ("Évolution mensuelle", "table", "SELECT nom_mois, consultations, evolution_pct, rang_affluence, rang_chiffre_affaires FROM mart.kpi_mois ORDER BY mois"),
    ],
    "Urgences": [
        ("Admissions", "scalar", "SELECT sum(admissions) AS admissions FROM mart.kpi_urgences"),
        ("Cas critiques", "scalar", "SELECT sum(admissions) AS critiques FROM mart.kpi_urgences WHERE niveau_urgence = 'Critique'"),
        ("Attente moyenne (min)", "scalar", "SELECT round(sum(attente_totale)::numeric / sum(admissions), 1) AS attente FROM mart.kpi_urgences"),
        ("Admissions par heure", "bar", "SELECT heure, sum(admissions) AS admissions FROM mart.kpi_urgences GROUP BY 1 ORDER BY 1", ["heure"], ["admissions"]),
        ("Gravité par mois", "bar", "SELECT mois, niveau_urgence, sum(admissions) AS admissions FROM mart.kpi_urgences GROUP BY 1, 2 ORDER BY 1", ["mois", "niveau_urgence"], ["admissions"]),
        ("Symptômes", "row", "SELECT symptomes, sum(admissions) AS admissions FROM mart.kpi_urgences GROUP BY 1 ORDER BY 2 DESC LIMIT 12", ["symptomes"], ["admissions"]),
        ("Patients critiques", "table", "SELECT * FROM mart.kpi_patients_critiques WHERE rang <= 20 ORDER BY rang"),
    ],
    "Services": [
        ("Services les plus sollicités", "row", "SELECT nom_service, consultations FROM mart.kpi_services ORDER BY 2 DESC LIMIT 12", ["nom_service"], ["consultations"]),
        ("Chiffre d'affaires par service", "row", "SELECT nom_service, chiffre_affaires FROM mart.kpi_services ORDER BY 2 DESC LIMIT 12", ["nom_service"], ["chiffre_affaires"]),
        ("Palmarès des services", "table", "SELECT rang, nom_service, score, consultations, chiffre_affaires, satisfaction FROM mart.palmares_services ORDER BY rang"),
        ("Durée moyenne par service", "bar", "SELECT nom_service, duree_moyenne FROM mart.kpi_services ORDER BY 2 DESC", ["nom_service"], ["duree_moyenne"]),
    ],
    "Médecins": [
        ("Médecins les plus sollicités", "row", "SELECT medecin, consultations FROM mart.kpi_medecins ORDER BY 2 DESC LIMIT 12", ["medecin"], ["consultations"]),
        ("Chiffre d'affaires par médecin", "row", "SELECT medecin, chiffre_affaires FROM mart.kpi_medecins ORDER BY 2 DESC LIMIT 12", ["medecin"], ["chiffre_affaires"]),
        ("Médecin de l'année", "table", "SELECT rang, medecin, nom_service, score, consultations, chiffre_affaires, satisfaction FROM mart.palmares_medecins WHERE rang <= 20 ORDER BY rang"),
        ("Médecin du mois", "table", "SELECT mois, medecin, nom_service, score FROM mart.palmares_medecins_mois WHERE rang = 1 ORDER BY mois"),
    ],
    "Médicaments": [
        ("Médicaments les plus prescrits", "row", "SELECT nom_medicament, prescriptions FROM mart.kpi_medicaments ORDER BY 2 DESC LIMIT 12", ["nom_medicament"], ["prescriptions"]),
        ("Prescriptions par famille", "pie", "SELECT categorie, sum(prescriptions) AS prescriptions FROM mart.kpi_medicaments GROUP BY 1 ORDER BY 2 DESC", ["categorie"], ["prescriptions"]),
        ("Antipaludiques et saison des pluies", "line", MOIS.format("count(*) FILTER (WHERE categorie = 'Antipaludique') AS prescriptions"), ["mois"], ["prescriptions"]),
        ("Stocks et ventes", "table", "SELECT m.nom_medicament, m.stock, k.prescriptions, k.chiffre_affaires FROM dwh.dim_medicaments m JOIN mart.kpi_medicaments k USING (nom_medicament) ORDER BY 4 DESC"),
    ],
    "Coûts médicaux": [
        ("Chiffre d'affaires (FCFA)", "scalar", "SELECT chiffre_affaires FROM mart.kpi_global"),
        ("Coût moyen du traitement (FCFA)", "scalar", "SELECT cout_moyen_traitement FROM mart.kpi_global"),
        ("Chiffre d'affaires par mois", "area", MOIS.format("sum(cout_consultation) AS consultations, sum(cout_medicament) AS medicaments"), ["mois"], ["consultations", "medicaments"]),
        ("Coût moyen par service", "row", "SELECT nom_service, cout_moyen FROM mart.kpi_services ORDER BY 2 DESC LIMIT 12", ["nom_service"], ["cout_moyen"]),
        ("Mode de paiement", "pie", f"SELECT mode_paiement, count(*) AS consultations FROM {E} GROUP BY 1", ["mode_paiement"], ["consultations"]),
        ("Coûts minimum, moyen et maximum", "table", f"SELECT DISTINCT nom_service, cout_min_service, cout_moyen_service, cout_max_service FROM {E} ORDER BY 3 DESC"),
    ],
}

s = requests.Session()


def api(methode: str, chemin: str, **corps):
    r = s.request(methode, URL + chemin, json=corps or None, timeout=120)
    if not r.ok:
        sys.exit(f"Metabase {methode} {chemin} : {r.status_code} {r.text[:300]}")
    return r.json() if r.content else None


def connecter() -> None:
    if not api("GET", "/session/properties").get("has-user-setup"):
        api("POST", "/setup", token=api("GET", "/session/properties")["setup-token"], prefs={"site_name": "CHU Baobab Atlantique", "site_locale": "fr", "allow_tracking": False},
            user={"first_name": "Admin", "last_name": "BI", "email": COURRIEL, "password": MOT_DE_PASSE, "site_name": "CHU Baobab Atlantique"})
    s.headers["X-Metabase-Session"] = api("POST", "/session", username=COURRIEL, password=MOT_DE_PASSE)["id"]


def base() -> int:
    nom = "Data warehouse"
    for b in api("GET", "/database")["data"]:
        if b["name"] == nom:
            return b["id"]
    return api("POST", "/database", name=nom, engine="postgres", details={
        "host": os.getenv("METABASE_PG_HOST", "postgres"), "port": 5432, "dbname": PG["dbname"], "user": PG["user"], "password": PG["password"], "ssl": False})["id"]


def main() -> None:
    connecter()
    bd = base()
    for c in api("GET", "/collection"):
        if c["name"] == COLLECTION and not c.get("archived"):
            api("PUT", f"/collection/{c['id']}", archived=True)
    col = api("POST", "/collection", name=COLLECTION)["id"]
    for nom, cartes in DASHBOARDS.items():
        tableau = api("POST", "/dashboard", name=nom, collection_id=col)["id"]
        places, x, y, haut = [], 0, 0, 0
        for i, (titre, forme, sql, *axes) in enumerate(cartes):
            reglages = {("pie.dimension" if forme == "pie" else "graph.dimensions"): axes[0][0] if forme == "pie" else axes[0],
                        ("pie.metric" if forme == "pie" else "graph.metrics"): axes[1][0] if forme == "pie" else axes[1]} if axes else {}
            if forme == "bar" and axes and len(axes[0]) > 1:
                reglages["stackable.stack_type"] = "stacked"
            carte = api("POST", "/card", name=titre, display=forme, collection_id=col, visualization_settings=reglages,
                        dataset_query={"type": "native", "database": bd, "native": {"query": sql}})["id"]
            resultat = api("POST", f"/card/{carte}/query")
            if resultat.get("status") != "completed" or not resultat["row_count"]:
                sys.exit(f"La carte « {titre} » ne renvoie rien : {resultat.get('error')}")
            l, h = (6, 3) if forme == "scalar" else (12, 8)
            if x + l > 24 or (haut and h != haut):
                x, y = 0, y + haut
            haut = h
            places.append({"id": -i - 1, "card_id": carte, "row": y, "col": x, "size_x": l, "size_y": h})
            x += l
        api("PUT", f"/dashboard/{tableau}", dashcards=places)
        print(f"{nom:<24}{len(cartes)} cartes  /dashboard/{tableau}")


if __name__ == "__main__":
    main()
