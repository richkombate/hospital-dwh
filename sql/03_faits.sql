-- Exercice 4 : alimentation des tables de faits (les clés métier deviennent des clés de substitution).
INSERT INTO dwh.fact_consultations (consultation_key, date_key, patient_key, medecin_key, service_key, medicament_key,
                                    duree_minutes, cout_consultation, cout_medicament, est_urgence, satisfaction)
SELECT dc.consultation_key, d.date_key, p.patient_key, m.medecin_key, s.service_key, mdc.medicament_key,
       c.duree_minutes, c.cout_consultation, mdc.prix_unitaire, c.urgence = 'Oui', c.satisfaction
FROM staging.consultations c
JOIN dwh.dim_consultations dc USING (consultation_id)
JOIN dwh.dim_dates d ON d.date_complete = c.date_consultation
JOIN dwh.dim_patients p USING (patient_id)
JOIN dwh.dim_medecins m USING (medecin_id)
JOIN dwh.dim_services s USING (service_id)
JOIN dwh.dim_medicaments mdc USING (medicament_id);

INSERT INTO dwh.fact_urgences
SELECT u.urgence_id, d.date_key, extract(hour FROM u.horodatage), p.patient_key, s.service_key,
       u.niveau_urgence, u.symptomes, u.temperature, u.tension, u.attente_minutes, u.statut
FROM staging.urgences u
JOIN dwh.dim_dates d ON d.date_complete = u.horodatage::date
JOIN dwh.dim_patients p USING (patient_id)
JOIN dwh.dim_services s USING (service_id);

INSERT INTO dwh.fact_analyses
SELECT a.analyse_id, d.date_key, dc.consultation_key, p.patient_key, a.type_analyse, a.resultat, a.valeur, a.unite
FROM staging.analyses a
JOIN dwh.dim_dates d ON d.date_complete = a.date_analyse
JOIN dwh.dim_consultations dc USING (consultation_id)
JOIN dwh.dim_patients p USING (patient_id);

ANALYZE;
