-- Exercice 3 : schémas et tables du data warehouse (modèle en étoile).
DROP SCHEMA IF EXISTS mart CASCADE;
DROP SCHEMA IF EXISTS dwh CASCADE;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA dwh;
CREATE SCHEMA mart;

CREATE TABLE dwh.dim_dates (
    date_key      integer PRIMARY KEY,            -- AAAAMMJJ
    date_complete date NOT NULL UNIQUE,
    jour          smallint NOT NULL,
    jour_semaine  smallint NOT NULL,              -- 1 = lundi
    nom_jour      text NOT NULL,
    mois          smallint NOT NULL,
    nom_mois      text NOT NULL,
    trimestre     smallint NOT NULL,
    annee         smallint NOT NULL,
    est_weekend   boolean NOT NULL
);
CREATE TABLE dwh.dim_patients (
    patient_key    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    patient_id     text NOT NULL UNIQUE,
    nom            text NOT NULL,
    prenom         text NOT NULL,
    sexe           char(1) NOT NULL CHECK (sexe IN ('F', 'M')),
    date_naissance date NOT NULL,
    age_2026       smallint NOT NULL,
    tranche_age    text NOT NULL,
    ville          text NOT NULL,
    groupe_sanguin text NOT NULL,
    date_creation  date NOT NULL
);
CREATE TABLE dwh.dim_services (
    service_key integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    service_id  text NOT NULL UNIQUE,
    nom_service text NOT NULL,
    pole        text NOT NULL,
    capacite    integer NOT NULL,
    batiment    text NOT NULL,
    etage       smallint NOT NULL
);
CREATE TABLE dwh.dim_medecins (
    medecin_key integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    medecin_id  text NOT NULL UNIQUE,
    nom         text NOT NULL,
    prenom      text NOT NULL,
    specialite  text NOT NULL,
    service_key integer NOT NULL REFERENCES dwh.dim_services
);
CREATE TABLE dwh.dim_medicaments (
    medicament_key integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    medicament_id  text NOT NULL UNIQUE,
    nom_medicament text NOT NULL,
    categorie      text NOT NULL,
    prix_unitaire  integer NOT NULL,
    stock          integer NOT NULL,
    fournisseur    text NOT NULL
);
CREATE TABLE dwh.dim_consultations (
    consultation_key integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    consultation_id  text NOT NULL UNIQUE,
    diagnostic       text NOT NULL,
    mode_paiement    text NOT NULL,
    cout_impute      boolean NOT NULL             -- vrai si le coût manquait dans la source
);

-- Exercice 4 : table des faits centrale, grain = une consultation.
CREATE TABLE dwh.fact_consultations (
    consultation_key  integer PRIMARY KEY REFERENCES dwh.dim_consultations,
    date_key          integer NOT NULL REFERENCES dwh.dim_dates,
    patient_key       integer NOT NULL REFERENCES dwh.dim_patients,
    medecin_key       integer NOT NULL REFERENCES dwh.dim_medecins,
    service_key       integer NOT NULL REFERENCES dwh.dim_services,
    medicament_key    integer NOT NULL REFERENCES dwh.dim_medicaments,
    duree_minutes     integer NOT NULL CHECK (duree_minutes > 0),
    cout_consultation integer NOT NULL CHECK (cout_consultation >= 0),
    cout_medicament   integer NOT NULL,
    cout_total        integer GENERATED ALWAYS AS (cout_consultation + cout_medicament) STORED,
    est_urgence       boolean NOT NULL,
    satisfaction      smallint CHECK (satisfaction BETWEEN 1 AND 5)
);
CREATE INDEX ON dwh.fact_consultations (date_key);
CREATE INDEX ON dwh.fact_consultations (service_key);
CREATE INDEX ON dwh.fact_consultations (medecin_key);
CREATE INDEX ON dwh.fact_consultations (patient_key);

-- Faits complémentaires : admissions aux urgences et analyses de laboratoire.
CREATE TABLE dwh.fact_urgences (
    urgence_id      text PRIMARY KEY,
    date_key        integer NOT NULL REFERENCES dwh.dim_dates,
    heure           smallint NOT NULL,
    patient_key     integer NOT NULL REFERENCES dwh.dim_patients,
    service_key     integer NOT NULL REFERENCES dwh.dim_services,
    niveau_urgence  text NOT NULL CHECK (niveau_urgence IN ('Faible', 'Moyen', 'Élevé', 'Critique')),
    symptomes       text NOT NULL,
    temperature     numeric(3, 1) NOT NULL,
    tension         text NOT NULL,
    attente_minutes integer NOT NULL,
    statut          text NOT NULL
);
CREATE TABLE dwh.fact_analyses (
    analyse_id       text PRIMARY KEY,
    date_key         integer NOT NULL REFERENCES dwh.dim_dates,
    consultation_key integer NOT NULL REFERENCES dwh.dim_consultations,
    patient_key      integer NOT NULL REFERENCES dwh.dim_patients,
    type_analyse     text NOT NULL,
    resultat         text NOT NULL,
    valeur           numeric,
    unite            text
);
