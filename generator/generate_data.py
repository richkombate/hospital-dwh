"""Génère les données 2026 du CHU Baobab Atlantique (hôpital fictif).

Les sept fichiers gardent les noms, les formats et les colonnes du projet INF2223.
Quelques colonnes sont ajoutées (pôle, satisfaction, mode de paiement, attente).
Des anomalies sont injectées volontairement pour que le nettoyage de l'ETL
ait quelque chose à corriger : voir `salir_consultations` et `salir_analyses`.

Le tirage est reproductible : même graine, mêmes fichiers.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

GRAINE = 2026
SORTIE = Path(__file__).resolve().parents[1] / "data" / "raw"
N_PATIENTS, N_MEDECINS = 15_000, 240
N_CONSULTATIONS, N_URGENCES, N_ANALYSES = 48_000, 9_000, 20_000

rng = np.random.default_rng(GRAINE)

# nom, pôle, lits, bâtiment, étage, poids d'activité, coût moyen (FCFA), durée moyenne, part d'urgence
SERVICES = [
    ("Urgences", "Urgences et soins critiques", 80, "Bloc A", 0, 12.0, 32000, 42, 0.82),
    ("Cardiologie", "Médecine", 60, "Bloc B", 2, 7.0, 62000, 45, 0.16),
    ("Pédiatrie", "Mère et enfant", 90, "Bloc C", 1, 9.5, 27000, 30, 0.20),
    ("Neurologie", "Médecine", 45, "Bloc B", 3, 4.2, 66000, 50, 0.14),
    ("Chirurgie", "Chirurgie", 85, "Bloc D", 2, 5.4, 118000, 88, 0.22),
    ("Radiologie", "Médico-technique", 20, "Bloc E", 1, 4.5, 54000, 28, 0.10),
    ("Gynécologie", "Mère et enfant", 75, "Bloc C", 2, 7.6, 43000, 38, 0.15),
    ("Pharmacie", "Médico-technique", 10, "Bloc F", 0, 1.8, 11000, 15, 0.02),
    ("Laboratoire", "Médico-technique", 15, "Bloc E", 2, 2.6, 21000, 18, 0.05),
    ("Hospitalisation", "Médecine", 150, "Bloc G", 1, 4.4, 74000, 60, 0.12),
    ("Oncologie", "Médecine", 55, "Bloc H", 3, 3.6, 109000, 58, 0.06),
    ("Orthopédie", "Chirurgie", 60, "Bloc D", 1, 5.0, 82000, 55, 0.24),
    ("Pneumologie", "Médecine", 40, "Bloc B", 1, 4.4, 47000, 38, 0.17),
    ("Néphrologie", "Médecine", 35, "Bloc H", 1, 3.0, 88000, 95, 0.09),
    ("Endocrinologie", "Médecine", 30, "Bloc B", 4, 4.6, 39000, 34, 0.05),
    ("Réanimation", "Urgences et soins critiques", 28, "Bloc A", 1, 1.6, 148000, 105, 0.90),
    ("Infectiologie", "Médecine", 50, "Bloc G", 2, 6.2, 34000, 33, 0.18),
    ("Ophtalmologie", "Chirurgie", 25, "Bloc D", 3, 4.0, 41000, 26, 0.05),
    ("ORL", "Chirurgie", 25, "Bloc D", 4, 3.4, 36000, 27, 0.07),
    ("Dermatologie", "Médecine", 15, "Bloc G", 3, 3.2, 29000, 23, 0.02),
]

# diagnostic -> (catégories de médicaments, profil saisonnier)
DIAGNOSTICS = {
    "Paludisme": (["Antipaludique", "Antalgique"], "pluies"),
    "Fièvre typhoïde": (["Antibiotique", "Antalgique"], "pluies"),
    "Infection respiratoire": (["Antibiotique", "Respiratoire"], "harmattan"),
    "Asthme": (["Respiratoire"], "harmattan"),
    "Covid-19": (["Antalgique", "Respiratoire"], "harmattan"),
    "Hypertension": (["Cardiovasculaire"], None),
    "Insuffisance cardiaque": (["Cardiovasculaire"], None),
    "Diabète": (["Antidiabétique"], None),
    "Anémie": (["Vitamines et minéraux"], None),
    "Gastrite": (["Digestif"], None),
    "Douleurs abdominales": (["Digestif", "Antalgique"], None),
    "Migraine": (["Antalgique", "Neurologie"], None),
    "Épilepsie": (["Neurologie"], None),
    "AVC": (["Cardiovasculaire", "Neurologie"], None),
    "Fracture": (["Antalgique", "Anti-inflammatoire"], None),
    "Lombalgie": (["Anti-inflammatoire", "Antalgique"], None),
    "Appendicite": (["Antibiotique", "Antalgique"], None),
    "Hernie": (["Antalgique", "Antibiotique"], None),
    "Suivi de grossesse": (["Vitamines et minéraux"], None),
    "Infection gynécologique": (["Antibiotique"], None),
    "Allergie": (["Antihistaminique"], "harmattan"),
    "Dermatite": (["Dermatologie", "Antihistaminique"], None),
    "Conjonctivite": (["Ophtalmologie"], "harmattan"),
    "Glaucome": (["Ophtalmologie"], None),
    "Otite": (["Antibiotique", "Anti-inflammatoire"], "harmattan"),
    "Tumeur": (["Oncologie", "Antalgique"], None),
    "Insuffisance rénale": (["Cardiovasculaire", "Vitamines et minéraux"], None),
    "Déshydratation": (["Vitamines et minéraux", "Digestif"], "pluies"),
}
DIAG_PAR_SERVICE = {
    "Urgences": {"Paludisme": 5, "Fracture": 4, "Douleurs abdominales": 4, "Infection respiratoire": 3, "Déshydratation": 2, "AVC": 1, "Asthme": 2},
    "Cardiologie": {"Hypertension": 7, "Insuffisance cardiaque": 4, "AVC": 1},
    "Pédiatrie": {"Paludisme": 6, "Infection respiratoire": 4, "Déshydratation": 2, "Anémie": 2, "Otite": 2, "Asthme": 1},
    "Neurologie": {"Migraine": 5, "Épilepsie": 3, "AVC": 3},
    "Chirurgie": {"Appendicite": 4, "Hernie": 4, "Fracture": 2, "Tumeur": 1},
    "Radiologie": {"Fracture": 5, "Tumeur": 2, "Lombalgie": 3, "Infection respiratoire": 2},
    "Gynécologie": {"Suivi de grossesse": 8, "Infection gynécologique": 3, "Anémie": 2},
    "Pharmacie": {"Allergie": 2, "Migraine": 2, "Gastrite": 3},
    "Laboratoire": {"Paludisme": 4, "Diabète": 3, "Anémie": 3, "Fièvre typhoïde": 2},
    "Hospitalisation": {"Fièvre typhoïde": 3, "Insuffisance cardiaque": 2, "Paludisme": 3, "Infection respiratoire": 3, "Diabète": 2},
    "Oncologie": {"Tumeur": 1},
    "Orthopédie": {"Fracture": 5, "Lombalgie": 5},
    "Pneumologie": {"Asthme": 4, "Infection respiratoire": 5, "Covid-19": 2},
    "Néphrologie": {"Insuffisance rénale": 6, "Hypertension": 2},
    "Endocrinologie": {"Diabète": 1},
    "Réanimation": {"AVC": 3, "Insuffisance cardiaque": 3, "Paludisme": 2, "Infection respiratoire": 2},
    "Infectiologie": {"Paludisme": 6, "Fièvre typhoïde": 4, "Covid-19": 1},
    "Ophtalmologie": {"Conjonctivite": 4, "Glaucome": 3},
    "ORL": {"Otite": 4, "Allergie": 3},
    "Dermatologie": {"Dermatite": 5, "Allergie": 2},
}
SAISONS = {
    #            J    F    M    A    M    J    J    A    S    O    N    D
    None:       [1.00, 0.96, 1.00, 0.99, 1.01, 1.02, 0.98, 0.93, 1.00, 1.04, 1.02, 0.94],
    "pluies":   [0.70, 0.62, 0.72, 0.95, 1.40, 1.75, 1.55, 0.95, 0.95, 1.30, 1.15, 0.75],
    "harmattan": [1.60, 1.45, 1.05, 0.85, 0.80, 0.85, 0.90, 0.90, 0.85, 0.90, 1.05, 1.50],
}

MEDICAMENTS = {
    "Antipaludique": [("Artéméther-Luméfantrine", 3200), ("Artésunate injectable", 7800), ("Quinine", 4100), ("Artésunate-Amodiaquine", 2600)],
    "Antalgique": [("Paracétamol", 900), ("Tramadol", 3900), ("Paracétamol-Codéine", 3100), ("Morphine", 9200)],
    "Anti-inflammatoire": [("Ibuprofène", 1700), ("Diclofénac", 2100), ("Kétoprofène", 2900), ("Prednisolone", 3400)],
    "Antibiotique": [("Amoxicilline", 2400), ("Amoxicilline-Acide clavulanique", 6900), ("Ceftriaxone", 8600), ("Ciprofloxacine", 4200), ("Azithromycine", 5100), ("Métronidazole", 1900)],
    "Respiratoire": [("Salbutamol", 4300), ("Budésonide", 9800), ("Béclométasone", 8700), ("Ambroxol", 2500)],
    "Cardiovasculaire": [("Amlodipine", 5200), ("Énalapril", 4700), ("Furosémide", 3300), ("Bisoprolol", 6100), ("Atorvastatine", 8900), ("Aspirine cardio", 1900)],
    "Antidiabétique": [("Insuline", 14500), ("Metformine", 3700), ("Glibenclamide", 2900), ("Gliclazide", 5600)],
    "Digestif": [("Oméprazole", 3600), ("Phloroglucinol", 2700), ("Métoclopramide", 2200), ("Sels de réhydratation", 800)],
    "Neurologie": [("Carbamazépine", 6400), ("Valproate de sodium", 7700), ("Sumatriptan", 9600)],
    "Vitamines et minéraux": [("Fer-Acide folique", 1800), ("Vitamine C", 1100), ("Calcium-Vitamine D", 4400), ("Zinc", 1300)],
    "Antihistaminique": [("Cétirizine", 2300), ("Loratadine", 2600)],
    "Dermatologie": [("Bétaméthasone crème", 3900), ("Kétoconazole crème", 3500), ("Acide fusidique", 4600)],
    "Ophtalmologie": [("Tobramycine collyre", 4100), ("Timolol collyre", 7300), ("Larmes artificielles", 3800)],
    "Oncologie": [("Tamoxifène", 21500), ("Capécitabine", 48500), ("Ondansétron", 11200)],
}
FOURNISSEURS = ["Lagune Pharma", "Sahel Distribution Médicale", "Golfe Santé Import", "AfriMed Logistique"]

NOMS = ("Kouassi Koné Traoré Diallo Ouattara Yao N'Guessan Bamba Coulibaly Touré Mensah Adjovi Diop Ndiaye Sow Ba Fofana Cissé "
        "Kouamé Aka Konan Gnahoré Zadi Soro Dembélé Sanogo Kaboré Ouédraogo Sawadogo Zongo Amoussou Hounsou Agbeko Asante Boateng Owusu "
        "Sarr Faye Camara Barry Keïta Sidibé Doumbia Tano Brou Ehui Assi Djédjé").split()
PRENOMS_F = ("Aminata Fatou Awa Mariam Aïcha Akissi Adjoua Affoué Rokia Salimata Nadège Estelle Grâce Prisca Sandrine Khadija Ramata Clarisse "
             "Bintou Oumou Afi Esi Abena Sira Chantal Linda Inès Naomi Yasmine Coumba").split()
PRENOMS_M = ("Moussa Ibrahim Seydou Kouadio Yao Koffi Adama Lassina Issa Mamadou Ousmane Cheikh Serge Didier Hervé Franck Arnaud Kwame Kofi Kojo "
             "Abdoulaye Souleymane Drissa Bakary Landry Cédric Emmanuel Daniel Samuel Malick").split()
VILLES = {"Abidjan": 56, "Bingerville": 7, "Grand-Bassam": 6, "Yamoussoukro": 6, "Bouaké": 7, "San-Pédro": 4, "Dabou": 4, "Korhogo": 3, "Daloa": 4, "Aboisso": 3}
ANALYSES = {  # type -> (unité, normale basse, normale haute)
    "Glycémie": ("g/L", 0.70, 1.10), "Créatinine": ("mg/L", 6.0, 13.0), "Hémogramme": ("g/dL", 12.0, 17.0),
    "Cholestérol": ("g/L", 1.2, 2.0), "Bilan hépatique": ("UI/L", 10.0, 40.0), "Ionogramme": ("mmol/L", 135.0, 145.0),
    "Analyse urinaire": ("g/L", 0.0, 0.15), "Paludisme": ("", None, None), "Test VIH": ("", None, None), "Test Covid": ("", None, None),
}
TAUX_POSITIF = {"Paludisme": 0.34, "Test VIH": 0.03, "Test Covid": 0.08}
SYMPTOMES = {  # symptôme -> (service destinataire, probabilités Faible/Moyen/Élevé/Critique, température moyenne)
    "Fièvre élevée": ("Infectiologie", [.25, .42, .26, .07], 39.6),
    "Accident de circulation": ("Chirurgie", [.10, .30, .35, .25], 37.0),
    "Difficulté respiratoire": ("Pneumologie", [.08, .32, .38, .22], 37.6),
    "Douleurs thoraciques": ("Cardiologie", [.10, .30, .36, .24], 37.0),
    "Douleurs abdominales aiguës": ("Chirurgie", [.22, .43, .27, .08], 37.7),
    "Traumatisme crânien": ("Réanimation", [.06, .24, .36, .34], 36.9),
    "Convulsions": ("Neurologie", [.05, .28, .42, .25], 38.2),
    "Hémorragie": ("Réanimation", [.05, .20, .38, .37], 36.8),
    "Crise d'asthme": ("Pneumologie", [.15, .42, .32, .11], 36.9),
    "Brûlure grave": ("Chirurgie", [.05, .30, .40, .25], 37.2),
    "Perte de connaissance": ("Réanimation", [.08, .30, .37, .25], 37.0),
    "Palpitations cardiaques": ("Cardiologie", [.30, .42, .22, .06], 37.0),
}

JOURS = pd.date_range("2026-01-01", "2026-12-31")


def ids(prefixe: str, n: int, largeur: int) -> np.ndarray:
    return np.array([f"{prefixe}{i:0{largeur}d}" for i in range(1, n + 1)])


def poids(d: dict) -> tuple[list, np.ndarray]:
    p = np.array(list(d.values()), float)
    return list(d), p / p.sum()


def telephones(n: int) -> list[str]:
    # Indicatif +225 suivi d'un préfixe 00, non attribué : aucun numéro réel.
    return [f"+22500{x:08d}" for x in rng.choice(10**8, n, replace=False)]


def services() -> pd.DataFrame:
    df = pd.DataFrame(SERVICES, columns=["nom_service", "pole", "capacite", "batiment", "etage", "poids", "cout", "duree", "p_urg"])
    df.insert(0, "service_id", ids("SRV", len(df), 3))
    return df


def patients() -> pd.DataFrame:
    sexe = rng.choice(["F", "M"], N_PATIENTS, p=[.54, .46])
    age = np.clip(np.where(rng.random(N_PATIENTS) < .27, rng.gamma(1.6, 4, N_PATIENTS), rng.normal(41, 18, N_PATIENTS)), 0, 96)
    villes, pv = poids(VILLES)
    return pd.DataFrame({
        "patient_id": ids("PAT", N_PATIENTS, 5),
        "nom": rng.choice(NOMS, N_PATIENTS),
        "prenom": np.where(sexe == "F", rng.choice(PRENOMS_F, N_PATIENTS), rng.choice(PRENOMS_M, N_PATIENTS)),
        "sexe": sexe,
        "date_naissance": (pd.Timestamp("2025-12-31") - pd.to_timedelta((age * 365.25).astype(int), "D")).strftime("%Y-%m-%d"),
        "ville": rng.choice(villes, N_PATIENTS, p=pv),
        "telephone": telephones(N_PATIENTS),
        "groupe_sanguin": rng.choice(["O+", "A+", "B+", "AB+", "O-", "A-", "B-", "AB-"], N_PATIENTS, p=[.46, .21, .21, .04, .04, .02, .015, .005]),
        "date_creation": (pd.Timestamp("2025-12-31") - pd.to_timedelta(rng.integers(0, 1800, N_PATIENTS), "D")).strftime("%Y-%m-%d"),
    })


def medecins(srv: pd.DataFrame) -> pd.DataFrame:
    p = np.sqrt(srv.poids) / np.sqrt(srv.poids).sum()
    base = np.repeat(np.arange(len(srv)), 5)
    idx = np.sort(np.concatenate([base, rng.choice(len(srv), N_MEDECINS - len(base), p=p)]))
    sexe = rng.choice(["F", "M"], N_MEDECINS, p=[.42, .58])
    couples = set()
    noms, prenoms = [], []
    for s in sexe:
        while True:
            c = (rng.choice(NOMS), rng.choice(PRENOMS_F if s == "F" else PRENOMS_M))
            if c not in couples:
                couples.add(c)
                break
        noms.append(c[0]); prenoms.append(c[1])
    df = pd.DataFrame({
        "medecin_id": ids("MED", N_MEDECINS, 3), "nom": noms, "prenom": prenoms,
        "specialite": srv.nom_service.to_numpy()[idx], "service_id": srv.service_id.to_numpy()[idx],
        "telephone": telephones(N_MEDECINS),
        "email": [f"medecin{i}@baobab-atlantique.example" for i in range(1, N_MEDECINS + 1)],
    })
    df["charge"] = rng.lognormal(0, .33, N_MEDECINS)
    df["qualite"] = np.clip(rng.normal(4.05, .28, N_MEDECINS), 3.2, 4.75)
    df["tarif"] = rng.normal(1, .07, N_MEDECINS)
    return df


def medicaments() -> pd.DataFrame:
    lignes = [(n, c, p) for c, l in MEDICAMENTS.items() for n, p in l]
    df = pd.DataFrame(lignes, columns=["nom_medicament", "categorie", "prix_unitaire"])
    df.insert(0, "medicament_id", ids("MEDIC", len(df), 4))
    df["stock"] = rng.integers(80, 4200, len(df))
    df["fournisseur"] = rng.choice(FOURNISSEURS, len(df))
    return df


def consultations(pat, med, srv, mdc) -> pd.DataFrame:
    # 1) Tirer service, diagnostic et mois ensemble : la saison dépend du diagnostic.
    comb = [(s, d, m, srv.poids[i] * w / sum(DIAG_PAR_SERVICE[s].values()) * SAISONS[DIAGNOSTICS[d][1]][m] * (1 + .012 * m))
            for i, s in enumerate(srv.nom_service) for d, w in DIAG_PAR_SERVICE[s].items() for m in range(12)]
    p = np.array([c[3] for c in comb]); tir = rng.choice(len(comb), N_CONSULTATIONS, p=p / p.sum())
    nom_srv = np.array([c[0] for c in comb])[tir]; diag = np.array([c[1] for c in comb])[tir]; mois = np.array([c[2] for c in comb])[tir]
    # 2) Jour du mois, avec moins d'activité programmée le week-end.
    pj = np.where(JOURS.dayofweek == 6, .35, np.where(JOURS.dayofweek == 5, .6, 1.0))
    dates = np.empty(N_CONSULTATIONS, "datetime64[ns]")
    for m in range(12):
        ou = mois == m; jm = JOURS.month == m + 1
        dates[ou] = rng.choice(JOURS[jm].to_numpy(), ou.sum(), p=pj[jm] / pj[jm].sum())
    # 3) Médecin du service, patient d'âge plausible.
    s = srv.set_index("nom_service").loc[nom_srv]
    m_idx = np.empty(N_CONSULTATIONS, int); p_idx = np.empty(N_CONSULTATIONS, int)
    age = (pd.Timestamp("2026-01-01") - pd.to_datetime(pat.date_naissance)).dt.days.to_numpy() / 365.25
    freq = rng.lognormal(0, .7, N_PATIENTS); femme = (pat.sexe == "F").to_numpy()
    for nom, sid in zip(srv.nom_service, srv.service_id):
        ou = np.flatnonzero(nom_srv == nom)
        c = np.flatnonzero(med.service_id == sid); w = med.charge.to_numpy()[c]
        m_idx[ou] = rng.choice(c, len(ou), p=w / w.sum())
        ok = {"Pédiatrie": age < 16, "Gynécologie": femme & (age > 15) & (age < 60)}.get(nom, age > (4 if nom in ("Urgences", "ORL", "Ophtalmologie", "Infectiologie", "Dermatologie") else 16))
        w = freq * ok
        if nom in ("Cardiologie", "Oncologie", "Néphrologie", "Endocrinologie", "Neurologie"):
            w = w * np.clip(age / 40, .3, 2)
        p_idx[ou] = rng.choice(N_PATIENTS, len(ou), p=w / w.sum())
    # 4) Médicament cohérent avec le diagnostic.
    med_idx = np.empty(N_CONSULTATIONS, int)
    for d, (cats, _) in DIAGNOSTICS.items():
        ou = np.flatnonzero(diag == d); c = np.flatnonzero(mdc.categorie.isin(cats)); w = 1 / (np.arange(len(c)) + 1.5)
        med_idx[ou] = rng.choice(c, len(ou), p=w / w.sum())
    urg = rng.random(N_CONSULTATIONS) < s.p_urg.to_numpy()
    cout = s.cout.to_numpy() * med.tarif.to_numpy()[m_idx] * rng.lognormal(-.03, .25, N_CONSULTATIONS) * np.where(urg, 1.12, 1)
    note = np.clip(np.round(rng.normal(med.qualite.to_numpy()[m_idx], .75)), 1, 5)
    df = pd.DataFrame({
        "patient_id": pat.patient_id.to_numpy()[p_idx], "medecin_id": med.medecin_id.to_numpy()[m_idx], "service_id": s.service_id.to_numpy(),
        "date_consultation": pd.to_datetime(dates), "diagnostic": diag,
        "duree_minutes": np.clip(rng.gamma(9, s.duree.to_numpy() / 9), 8, 240).astype(int),
        "cout_consultation": (np.round(cout / 100) * 100).astype(int), "urgence": np.where(urg, "Oui", "Non"),
        "medicament_id": mdc.medicament_id.to_numpy()[med_idx],
        "mode_paiement": rng.choice(["Assurance maladie", "Mutuelle", "Mobile Money", "Espèces"], N_CONSULTATIONS, p=[.38, .17, .27, .18]),
        "satisfaction": np.where(rng.random(N_CONSULTATIONS) < .14, np.nan, note),
    }).sort_values("date_consultation", kind="stable", ignore_index=True)
    df["date_consultation"] = df.date_consultation.dt.strftime("%Y-%m-%d")
    df["satisfaction"] = df.satisfaction.astype("Int64").astype(object).where(df.satisfaction.notna(), "")
    df.insert(0, "consultation_id", ids("CONS", N_CONSULTATIONS, 5))
    return df


def salir_consultations(df: pd.DataFrame, pat: pd.DataFrame) -> pd.DataFrame:
    """Injecte des anomalies réalistes que l'ETL doit corriger ou rejeter."""
    df = df.astype(object)
    lots = iter(np.split(rng.permutation(len(df)), np.cumsum([480, 190, 90, 60, 40])))
    i = next(lots); df.loc[i, "date_consultation"] = pd.to_datetime(df.loc[i, "date_consultation"]).dt.strftime("%d/%m/%Y")
    i = next(lots); df.loc[i, "cout_consultation"] = ""
    i = next(lots); df.loc[i, "duree_minutes"] = -df.loc[i, "duree_minutes"]
    i = next(lots); df.loc[i, "medecin_id"] = "MED999"
    i = next(lots); df.loc[i, "date_consultation"] = pd.to_datetime(
        pat.set_index("patient_id").loc[df.loc[i, "patient_id"], "date_naissance"]).sub(pd.Timedelta(days=30)).dt.strftime("%Y-%m-%d").to_numpy()
    return pd.concat([df, df.iloc[np.sort(rng.choice(len(df), 240, replace=False))]], ignore_index=True)


def analyses(cons: pd.DataFrame) -> pd.DataFrame:
    c = cons.iloc[np.sort(rng.choice(len(cons), N_ANALYSES, replace=False))]
    types, p = poids(dict(zip(ANALYSES, [16, 11, 15, 9, 9, 8, 10, 14, 4, 4])))
    typ = rng.choice(types, N_ANALYSES, p=p); val, res = [], []
    for t in typ:
        _, bas, haut = ANALYSES[t]
        if bas is None:
            res.append("Positif" if rng.random() < TAUX_POSITIF[t] else "Négatif"); val.append("")
            continue
        r = rng.choice(["Normal", "Anormal", "Critique"], p=[.70, .24, .06]); res.append(r)
        v = rng.uniform(bas, haut) if r == "Normal" else haut * rng.uniform(*((1.05, 1.6) if r == "Anormal" else (1.8, 3)))
        val.append(round(float(v), 2))
    delai = pd.to_timedelta(rng.choice([0, 1, 2, 3], N_ANALYSES, p=[.5, .3, .14, .06]), "D")
    return pd.DataFrame({
        "analyse_id": ids("ANL", N_ANALYSES, 5), "consultation_id": c.consultation_id.to_numpy(), "patient_id": c.patient_id.to_numpy(),
        "type_analyse": typ, "resultat": res, "valeur": val, "unite": [ANALYSES[t][0] for t in typ],
        "date_analyse": (pd.to_datetime(c.date_consultation.to_numpy()) + delai).strftime("%Y-%m-%d"),
    })


def salir_analyses(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    i, j = np.split(rng.choice(len(df), 260, replace=False), [140])
    df.loc[i, "patient_id"] = np.roll(df.loc[i, "patient_id"].to_numpy(), 1)
    df.loc[j, "date_analyse"] = (pd.to_datetime(df.loc[j, "date_analyse"]) - pd.Timedelta(days=45)).dt.strftime("%Y-%m-%d")
    return df


def urgences(pat, srv) -> list[dict]:
    sid = dict(zip(srv.nom_service, srv.service_id)); noms = list(SYMPTOMES)
    pm = np.array([1.12, 1.02, .94, .92, 1.02, 1.10, 1.03, .95, .92, .98, .98, 1.18])[JOURS.month - 1] * np.where(JOURS.dayofweek >= 5, 1.22, 1)
    ph = np.array([3.0, 2.3, 1.9, 1.6, 1.5, 1.9, 2.7, 3.7, 4.6, 5.1, 5.2, 4.9, 4.6, 4.4, 4.4, 4.7, 5.1, 5.8, 6.5, 6.9, 6.6, 5.7, 4.6, 3.7])
    t = np.sort(rng.choice(JOURS.to_numpy(), N_URGENCES, p=pm / pm.sum()) + rng.choice(24, N_URGENCES, p=ph / ph.sum()) * np.timedelta64(3600, "s")
                + rng.integers(0, 3600, N_URGENCES) * np.timedelta64(1, "s"))
    sy = rng.choice(noms, N_URGENCES, p=np.array([16, 14, 10, 9, 11, 6, 6, 6, 8, 4, 5, 5]) / 100)
    niveaux = ["Faible", "Moyen", "Élevé", "Critique"]; attente = dict(zip(niveaux, [74, 46, 19, 5])); out = []
    p_stat = {"Critique": [.38, .12, .30, .20], "Élevé": [.62, .16, .17, .05], "Moyen": [.82, .13, .045, .005], "Faible": [.90, .095, .005, 0]}
    for i in range(N_URGENCES):
        dest, p, temp = SYMPTOMES[sy[i]]; n = rng.choice(niveaux, p=p); heure = pd.Timestamp(t[i]).hour
        out.append({
            "urgence_id": f"URG{i + 1:05d}", "patient_id": pat.patient_id[int(rng.integers(N_PATIENTS))],
            "service_id": sid["Urgences"] if rng.random() < .55 else sid[dest], "niveau_urgence": str(n),
            "timestamp": pd.Timestamp(t[i]).strftime("%Y-%m-%dT%H:%M:%S"), "symptomes": str(sy[i]),
            "temperature": round(float(np.clip(rng.normal(temp, .5), 35, 41.5)), 1), "tension": f"{int(np.clip(rng.normal(13, 2), 8, 21))}/{int(np.clip(rng.normal(8, 1), 5, 12))}",
            "attente_minutes": int(rng.gamma(5, attente[n] / 5) * (1.35 if 17 <= heure <= 22 else 1)),
            "statut": str(rng.choice(["Stabilisé", "Pris en charge", "Transféré", "Critique"], p=p_stat[n])),
        })
    return out


def main() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    srv, pat, mdc = services(), patients(), medicaments(); med = medecins(srv)
    cons = consultations(pat, med, srv, mdc); ana = analyses(cons); urg = urgences(pat, srv)
    pat_s = pat.copy(); i = rng.choice(len(pat), 300, replace=False)
    pat_s.loc[i, "nom"] = "  " + pat_s.loc[i, "nom"].str.upper() + " "

    pat_s.to_xml(SORTIE / "patients.xml", index=False, root_name="patients", row_name="patient")
    med.drop(columns=["charge", "qualite", "tarif"]).to_excel(SORTIE / "medecins.xlsx", index=False)
    srv[["service_id", "nom_service", "capacite", "batiment", "etage", "pole"]].to_csv(SORTIE / "services.csv", index=False)
    mdc.to_csv(SORTIE / "medicaments.csv", index=False)
    salir_consultations(cons, pat).to_csv(SORTIE / "consultations.txt", sep="|", index=False)
    salir_analyses(ana).to_csv(SORTIE / "analyses.csv", index=False)
    (SORTIE / "urgences.json").write_text(json.dumps(urg, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in sorted(SORTIE.iterdir()):
        print(f"{f.name:<20}{f.stat().st_size / 1024:>9.0f} Ko")


if __name__ == "__main__":
    main()
