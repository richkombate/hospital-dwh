"""Exercice 2 : lecture des cinq formats sources (XML, CSV, TXT, XLSX, JSON)."""
import pandas as pd

from .config import RAW


def extraire(dossier=RAW) -> dict[str, pd.DataFrame]:
    texte = {"dtype": str, "keep_default_na": False}
    return {
        "patients": pd.read_xml(dossier / "patients.xml", dtype=str),
        "medecins": pd.read_excel(dossier / "medecins.xlsx", dtype=str),
        "services": pd.read_csv(dossier / "services.csv", **texte),
        "medicaments": pd.read_csv(dossier / "medicaments.csv", **texte),
        "consultations": pd.read_csv(dossier / "consultations.txt", sep="|", **texte),
        "analyses": pd.read_csv(dossier / "analyses.csv", **texte),
        "urgences": pd.read_json(dossier / "urgences.json", dtype=False, convert_dates=False),
    }
