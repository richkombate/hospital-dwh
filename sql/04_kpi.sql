-- Exercice 5 : KPI décisionnels. Chiffre d'affaires = coût de consultation + prix du médicament prescrit.

-- Table analytique enrichie (une ligne par consultation, avec fonctions analytiques).
CREATE TABLE mart.consultations_enrichies AS
SELECT dc.consultation_id, d.date_complete, d.mois, d.nom_mois, d.trimestre, d.est_weekend,
       p.patient_id, p.sexe, p.age_2026, p.tranche_age, p.ville,
       m.medecin_id, m.prenom || ' ' || m.nom AS medecin, s.nom_service, s.pole,
       mdc.nom_medicament, mdc.categorie, dc.diagnostic, dc.mode_paiement,
       f.duree_minutes, f.cout_consultation, f.cout_medicament, f.cout_total, f.est_urgence, f.satisfaction,
       ROW_NUMBER() OVER (PARTITION BY f.patient_key ORDER BY f.date_key, f.consultation_key) AS rang_visite_patient,
       RANK()       OVER (PARTITION BY f.service_key ORDER BY f.cout_total DESC)              AS rang_cout_service,
       round(AVG(f.cout_total) OVER (PARTITION BY f.service_key))                             AS cout_moyen_service,
       MIN(f.cout_total) OVER (PARTITION BY f.service_key)                                    AS cout_min_service,
       MAX(f.cout_total) OVER (PARTITION BY f.service_key)                                    AS cout_max_service
FROM dwh.fact_consultations f
JOIN dwh.dim_consultations dc USING (consultation_key)
JOIN dwh.dim_dates d USING (date_key)
JOIN dwh.dim_patients p USING (patient_key)
JOIN dwh.dim_medecins m USING (medecin_key)
JOIN dwh.dim_services s ON s.service_key = f.service_key
JOIN dwh.dim_medicaments mdc USING (medicament_key);

CREATE VIEW mart.kpi_global AS
SELECT count(*) AS consultations, count(DISTINCT patient_id) AS patients, sum(cout_total) AS chiffre_affaires,
       round(avg(duree_minutes), 1) AS duree_moyenne, round(100.0 * avg(est_urgence::int), 1) AS taux_urgence,
       round(avg(cout_total)) AS cout_moyen_traitement, round(avg(satisfaction), 2) AS satisfaction
FROM mart.consultations_enrichies;

-- Services : consultations, services les plus sollicités, chiffre d'affaires.
CREATE VIEW mart.kpi_services AS
SELECT nom_service, pole, count(*) AS consultations, count(DISTINCT patient_id) AS patients,
       sum(cout_total) AS chiffre_affaires, round(avg(duree_minutes), 1) AS duree_moyenne,
       round(100.0 * avg(est_urgence::int), 1) AS taux_urgence, round(avg(cout_total)) AS cout_moyen,
       round(avg(satisfaction), 2) AS satisfaction,
       RANK() OVER (ORDER BY count(*) DESC) AS rang_sollicitation,
       RANK() OVER (ORDER BY sum(cout_total) DESC) AS rang_chiffre_affaires
FROM mart.consultations_enrichies GROUP BY nom_service, pole;

CREATE VIEW mart.kpi_medecins AS
SELECT medecin_id, medecin, nom_service, count(*) AS consultations, count(DISTINCT patient_id) AS patients,
       sum(cout_total) AS chiffre_affaires, round(avg(duree_minutes), 1) AS duree_moyenne,
       round(avg(satisfaction), 2) AS satisfaction,
       RANK() OVER (ORDER BY count(*) DESC) AS rang_hopital,
       RANK() OVER (PARTITION BY nom_service ORDER BY count(*) DESC) AS rang_service
FROM mart.consultations_enrichies GROUP BY medecin_id, medecin, nom_service;

CREATE VIEW mart.kpi_medicaments AS
SELECT nom_medicament, categorie, count(*) AS prescriptions, sum(cout_medicament) AS chiffre_affaires,
       RANK() OVER (ORDER BY count(*) DESC) AS rang
FROM mart.consultations_enrichies GROUP BY nom_medicament, categorie;

-- Activité par mois : mois le plus affluent, mois le plus rentable, évolution.
CREATE VIEW mart.kpi_mois AS
SELECT mois, nom_mois, count(*) AS consultations, count(DISTINCT patient_id) AS patients, sum(cout_total) AS chiffre_affaires,
       round(avg(satisfaction), 2) AS satisfaction,
       round(100.0 * (count(*) - LAG(count(*)) OVER (ORDER BY mois)) / LAG(count(*)) OVER (ORDER BY mois), 1) AS evolution_pct,
       RANK() OVER (ORDER BY count(*) DESC) AS rang_affluence,
       RANK() OVER (ORDER BY sum(cout_total) DESC) AS rang_chiffre_affaires
FROM mart.consultations_enrichies GROUP BY mois, nom_mois;

CREATE VIEW mart.kpi_urgences AS
SELECT d.mois, d.nom_mois, d.jour_semaine, u.heure, s.nom_service, u.niveau_urgence, u.symptomes, u.statut,
       count(*) AS admissions, sum(u.attente_minutes) AS attente_totale
FROM dwh.fact_urgences u JOIN dwh.dim_dates d USING (date_key) JOIN dwh.dim_services s USING (service_key)
GROUP BY d.mois, d.nom_mois, d.jour_semaine, u.heure, s.nom_service, u.niveau_urgence, u.symptomes, u.statut;

-- Patients critiques : admissions critiques (3 points), élevées (1 point), analyses critiques (2 points).
CREATE VIEW mart.kpi_patients_critiques AS
WITH u AS (SELECT patient_key, count(*) FILTER (WHERE niveau_urgence = 'Critique') AS urgences_critiques,
                  count(*) FILTER (WHERE niveau_urgence = 'Élevé') AS urgences_elevees FROM dwh.fact_urgences GROUP BY 1),
     a AS (SELECT patient_key, count(*) AS analyses_critiques FROM dwh.fact_analyses WHERE resultat = 'Critique' GROUP BY 1)
SELECT p.patient_id, p.age_2026, p.sexe, p.ville, coalesce(urgences_critiques, 0) AS urgences_critiques,
       coalesce(urgences_elevees, 0) AS urgences_elevees, coalesce(analyses_critiques, 0) AS analyses_critiques,
       3 * coalesce(urgences_critiques, 0) + coalesce(urgences_elevees, 0) + 2 * coalesce(analyses_critiques, 0) AS score_gravite,
       ROW_NUMBER() OVER (ORDER BY 3 * coalesce(urgences_critiques, 0) + coalesce(urgences_elevees, 0) + 2 * coalesce(analyses_critiques, 0) DESC, p.patient_id) AS rang
FROM dwh.dim_patients p LEFT JOIN u USING (patient_key) LEFT JOIN a USING (patient_key)
WHERE coalesce(urgences_critiques, 0) + coalesce(analyses_critiques, 0) > 0;

-- Palmarès. Chaque critère est ramené sur 100 par rapport au meilleur candidat, puis pondéré :
-- 40 % chiffre d'affaires, 40 % consultations, 20 % satisfaction (note sur 5).
CREATE VIEW mart.palmares_services AS
SELECT *, RANK() OVER (ORDER BY score DESC) AS rang FROM (
  SELECT nom_service, pole, count(*) AS consultations, sum(cout_total) AS chiffre_affaires, round(avg(satisfaction), 2) AS satisfaction,
         round(40.0 * sum(cout_total) / max(sum(cout_total)) OVER () + 40.0 * count(*) / max(count(*)) OVER () + 20 * avg(satisfaction) / 5, 1) AS score
  FROM mart.consultations_enrichies GROUP BY nom_service, pole) s;

CREATE VIEW mart.palmares_medecins AS
SELECT *, RANK() OVER (ORDER BY score DESC) AS rang FROM (
  SELECT medecin_id, medecin, nom_service, count(*) AS consultations, sum(cout_total) AS chiffre_affaires, round(avg(satisfaction), 2) AS satisfaction,
         round(40.0 * sum(cout_total) / max(sum(cout_total)) OVER () + 40.0 * count(*) / max(count(*)) OVER () + 20 * avg(satisfaction) / 5, 1) AS score
  FROM mart.consultations_enrichies GROUP BY medecin_id, medecin, nom_service) m;

CREATE VIEW mart.palmares_medecins_mois AS
SELECT *, RANK() OVER (PARTITION BY mois ORDER BY score DESC) AS rang FROM (
  SELECT mois, medecin_id, medecin, nom_service, consultations, chiffre_affaires, satisfaction,
         round(40.0 * chiffre_affaires / max(chiffre_affaires) OVER (PARTITION BY mois)
             + 40.0 * consultations / max(consultations) OVER (PARTITION BY mois) + 20 * coalesce(satisfaction, 0) / 5, 1) AS score
  FROM (SELECT mois, medecin_id, medecin, nom_service, count(*) AS consultations, sum(cout_total) AS chiffre_affaires, avg(satisfaction) AS satisfaction
        FROM mart.consultations_enrichies GROUP BY 1, 2, 3, 4) x) m;
