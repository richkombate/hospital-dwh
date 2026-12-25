-- Exercice 3 : alimentation des dimensions depuis staging (clés de substitution générées).
INSERT INTO dwh.dim_dates
SELECT to_char(d, 'YYYYMMDD')::int, d::date, extract(day FROM d), extract(isodow FROM d),
       (ARRAY['lundi','mardi','mercredi','jeudi','vendredi','samedi','dimanche'])[extract(isodow FROM d)::int],
       extract(month FROM d),
       (ARRAY['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'])[extract(month FROM d)::int],
       extract(quarter FROM d), extract(year FROM d), extract(isodow FROM d) >= 6
FROM generate_series(date '2026-01-01', date '2027-01-31', interval '1 day') AS d;

INSERT INTO dwh.dim_patients (patient_id, nom, prenom, sexe, date_naissance, age_2026, tranche_age, ville, groupe_sanguin, date_creation)
SELECT patient_id, nom, prenom, sexe, date_naissance, age,
       CASE WHEN age < 5 THEN '0-4' WHEN age < 15 THEN '5-14' WHEN age < 30 THEN '15-29'
            WHEN age < 45 THEN '30-44' WHEN age < 60 THEN '45-59' WHEN age < 75 THEN '60-74' ELSE '75+' END,
       ville, groupe_sanguin, date_creation
FROM (SELECT *, extract(year FROM age(date '2026-12-31', date_naissance))::int AS age FROM staging.patients) p
ORDER BY patient_id;

INSERT INTO dwh.dim_services (service_id, nom_service, pole, capacite, batiment, etage)
SELECT service_id, nom_service, pole, capacite, batiment, etage FROM staging.services ORDER BY service_id;

INSERT INTO dwh.dim_medecins (medecin_id, nom, prenom, specialite, service_key)
SELECT m.medecin_id, m.nom, m.prenom, m.specialite, s.service_key
FROM staging.medecins m JOIN dwh.dim_services s USING (service_id) ORDER BY m.medecin_id;

INSERT INTO dwh.dim_medicaments (medicament_id, nom_medicament, categorie, prix_unitaire, stock, fournisseur)
SELECT medicament_id, nom_medicament, categorie, prix_unitaire, stock, fournisseur FROM staging.medicaments ORDER BY medicament_id;

INSERT INTO dwh.dim_consultations (consultation_id, diagnostic, mode_paiement, cout_impute)
SELECT consultation_id, diagnostic, mode_paiement, cout_impute FROM staging.consultations ORDER BY consultation_id;
