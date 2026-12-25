"""Exercice 7 : un document par patient dans MongoDB (hospital_dwh.dossiers_patients)."""
from pymongo import MongoClient

from .config import MONGO
from .load import connexion

REQUETE = """
WITH c AS (
  SELECT f.patient_key, jsonb_agg(jsonb_build_object(
      'consultation_id', dc.consultation_id, 'date', d.date_complete, 'service', s.nom_service,
      'medecin', jsonb_build_object('id', m.medecin_id, 'nom', m.prenom || ' ' || m.nom), 'diagnostic', dc.diagnostic,
      'duree_minutes', f.duree_minutes, 'urgence', f.est_urgence, 'cout_consultation', f.cout_consultation, 'cout_total', f.cout_total,
      'traitement', jsonb_build_object('medicament', mdc.nom_medicament, 'categorie', mdc.categorie, 'prix', mdc.prix_unitaire),
      'analyses', coalesce(a.liste, '[]'::jsonb)) ORDER BY d.date_complete, dc.consultation_id) AS liste, sum(f.cout_total) AS total
  FROM dwh.fact_consultations f JOIN dwh.dim_consultations dc USING (consultation_key) JOIN dwh.dim_dates d USING (date_key)
  JOIN dwh.dim_services s USING (service_key) JOIN dwh.dim_medecins m USING (medecin_key) JOIN dwh.dim_medicaments mdc USING (medicament_key)
  LEFT JOIN (SELECT consultation_key, jsonb_agg(jsonb_build_object('type', type_analyse, 'resultat', resultat, 'valeur', valeur, 'unite', unite)) AS liste
             FROM dwh.fact_analyses GROUP BY 1) a USING (consultation_key)
  GROUP BY 1),
u AS (
  SELECT u.patient_key, jsonb_agg(jsonb_build_object('urgence_id', u.urgence_id, 'date', d.date_complete, 'heure', u.heure, 'service', s.nom_service,
      'niveau', u.niveau_urgence, 'symptomes', u.symptomes, 'temperature', u.temperature, 'attente_minutes', u.attente_minutes, 'statut', u.statut)
      ORDER BY d.date_complete, u.heure) AS liste
  FROM dwh.fact_urgences u JOIN dwh.dim_dates d USING (date_key) JOIN dwh.dim_services s USING (service_key) GROUP BY 1)
SELECT jsonb_build_object('_id', p.patient_id, 'identite', jsonb_build_object('nom', p.nom, 'prenom', p.prenom, 'sexe', p.sexe, 'age', p.age_2026,
         'ville', p.ville, 'groupe_sanguin', p.groupe_sanguin),
       'consultations', coalesce(c.liste, '[]'::jsonb), 'urgences', coalesce(u.liste, '[]'::jsonb), 'cout_total', coalesce(c.total, 0))
FROM dwh.dim_patients p LEFT JOIN c USING (patient_key) LEFT JOIN u USING (patient_key)
WHERE c.liste IS NOT NULL OR u.liste IS NOT NULL
"""


def main() -> None:
    with connexion() as cx:
        documents = [r[0] for r in cx.execute(REQUETE)]
    with MongoClient(**MONGO) as client:
        base = client["hospital_dwh"]
        base["dossiers_patients_tmp"].drop()
        base["dossiers_patients_tmp"].insert_many(documents)
        base["dossiers_patients_tmp"].create_index("consultations.service")
        base["dossiers_patients_tmp"].create_index("urgences.niveau")
        # Remplacement en une étape : la collection n'est jamais vide pour ses lecteurs.
        base["dossiers_patients_tmp"].rename("dossiers_patients", dropTarget=True)
        print(f"{base['dossiers_patients'].count_documents({})} dossiers patients dans MongoDB")


if __name__ == "__main__":
    main()
