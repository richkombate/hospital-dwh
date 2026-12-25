"""Exercice 2 : nettoyage. Chaque règle écrit une ligne dans le journal qualité."""
import pandas as pd


def nettoyer(src: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    t = {k: v.copy() for k, v in src.items()}
    journal = []

    def noter(source, regle, action, masque):
        journal.append({"source": source, "regle": regle, "action": action, "lignes": int(masque.sum())})

    # Patients : espaces et casse des noms.
    p = t["patients"]
    propre = p.nom.str.strip()
    propre = propre.where(propre != propre.str.upper(), propre.str.title())
    noter("patients.xml", "Nom en majuscules ou avec espaces", "Corrigé", propre != p.nom)
    p["nom"] = propre
    for c in ("date_naissance", "date_creation"):
        p[c] = pd.to_datetime(p[c]).dt.date

    for table, colonnes in {"services": ["capacite", "etage"], "medicaments": ["prix_unitaire", "stock"]}.items():
        t[table][colonnes] = t[table][colonnes].astype(int)

    # Consultations.
    c = t["consultations"]; f = "consultations.txt"
    double = c.duplicated("consultation_id")
    noter(f, "Consultation en double", "Supprimé", double)
    c = c[~double].copy()
    fr = c.date_consultation.str.contains("/")
    noter(f, "Date au format JJ/MM/AAAA", "Corrigé", fr)
    dates = pd.to_datetime(c.date_consultation.where(~fr), format="%Y-%m-%d")
    c["date_consultation"] = dates.fillna(pd.to_datetime(c.date_consultation.where(fr), format="%d/%m/%Y"))
    inconnu = ~c.medecin_id.isin(t["medecins"].medecin_id)
    noter(f, "Médecin absent du référentiel", "Rejeté", inconnu)
    naissance = pd.to_datetime(c.patient_id.map(p.set_index("patient_id").date_naissance))
    avant = c.date_consultation < naissance
    noter(f, "Consultation avant la naissance du patient", "Rejeté", avant)
    c = c[~inconnu & ~avant].copy()
    c["duree_minutes"] = c.duree_minutes.astype(int)
    noter(f, "Durée négative", "Corrigé (valeur absolue)", c.duree_minutes < 0)
    c["duree_minutes"] = c.duree_minutes.abs()
    c["cout_consultation"] = pd.to_numeric(c.cout_consultation.replace("", None))
    c["cout_impute"] = c.cout_consultation.isna()
    noter(f, "Coût manquant", "Imputé (médiane du service)", c.cout_impute)
    mediane = c.groupby("service_id").cout_consultation.transform("median")
    c["cout_consultation"] = c.cout_consultation.fillna(mediane).round().astype(int)
    c["satisfaction"] = pd.to_numeric(c.satisfaction.replace("", None)).astype("Int64")
    c["date_consultation"] = c.date_consultation.dt.date
    t["consultations"] = c

    # Analyses : la consultation fait foi pour identifier le patient.
    a = t["analyses"]; f = "analyses.csv"
    ref = c.set_index("consultation_id")
    orphelin = ~a.consultation_id.isin(ref.index)
    noter(f, "Consultation rejetée ou inconnue", "Rejeté", orphelin)
    a = a[~orphelin].copy()
    a["date_analyse"] = pd.to_datetime(a.date_analyse).dt.date
    avant = a.date_analyse < a.consultation_id.map(ref.date_consultation)
    noter(f, "Analyse datée avant la consultation", "Rejeté", avant)
    a = a[~avant].copy()
    patient = a.consultation_id.map(ref.patient_id)
    noter(f, "Patient différent de celui de la consultation", "Corrigé", a.patient_id != patient)
    a["patient_id"] = patient
    a["valeur"] = pd.to_numeric(a.valeur.replace("", None))
    a["unite"] = a.unite.replace("", None)
    t["analyses"] = a

    u = t["urgences"].rename(columns={"timestamp": "horodatage"})
    u["horodatage"] = pd.to_datetime(u.horodatage)
    t["urgences"] = u

    q = pd.DataFrame(journal)
    q["total_source"] = q.source.map({"patients.xml": len(src["patients"]), "consultations.txt": len(src["consultations"]), "analyses.csv": len(src["analyses"])})
    return t, q
