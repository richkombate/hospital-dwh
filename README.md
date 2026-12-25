# CHU Baobab Atlantique : l'année 2026 d'un hôpital, du fichier brut au tableau de bord

**Tableau de bord en ligne : https://richkombate.github.io/hospital-dwh/**

![Tableau de bord](captures/tableau-de-bord.png)

Projet de data engineering complet : des fichiers de cinq formats et un flux temps réel sont nettoyés, réunis dans un data warehouse PostgreSQL, puis exploités dans un site web, Metabase et MongoDB.

> **Hôpital fictif, données simulées.** Le CHU Baobab Atlantique n'existe pas. Patients, médecins et montants viennent d'un générateur reproductible (`generator/generate_data.py`). Ils ne décrivent aucun établissement réel.

## Ce que montre le tableau de bord

Huit pages, filtrables par mois, par trimestre et par département :

| Page | Questions auxquelles elle répond |
|---|---|
| Vue d'ensemble | Combien de consultations, de patients, de recettes ? Quels motifs, quels âges ? |
| Palmarès 2026 | Mois le plus affluent et le plus rentable, département et médecin de l'année, médecin de chaque mois |
| Urgences | À quelle heure arrivent les patients ? Combien attendent-ils selon la gravité ? |
| Départements | Qui est le plus sollicité, le plus rentable, le mieux noté ? À quelle saison ? |
| Médecins | Classement avec recherche, tri et fiche individuelle |
| Médicaments | Les plus prescrits, les ventes, l'effet des saisons |
| Finances | Chiffre d'affaires mensuel et cumulé, coût moyen, modes de paiement |
| Le projet | Architecture, qualité des données, définitions |

Résultats de l'année : 47 900 consultations, 12 474 patients, 2,80 milliards de FCFA. **Novembre** est le mois le plus affluent et le plus rentable. Les **Urgences** sont le département de l'année, la **Chirurgie** génère le plus de chiffre d'affaires.

## Architecture

```mermaid
flowchart LR
  A["XML, XLSX, CSV, TXT, JSON"] --> B["ETL Python<br/>nettoyage + journal qualité"]
  K["Kafka<br/>flux des urgences"] --> P
  B --> P[("PostgreSQL<br/>staging → dwh → mart")]
  P --> W["Site statique<br/>GitHub Pages"]
  P --> M["Metabase<br/>6 dashboards"]
  P --> N[("MongoDB<br/>dossiers patients")]
```

### Modèle en étoile

```mermaid
erDiagram
  fact_consultations }o--|| dim_dates : date_key
  fact_consultations }o--|| dim_patients : patient_key
  fact_consultations }o--|| dim_medecins : medecin_key
  fact_consultations }o--|| dim_services : service_key
  fact_consultations }o--|| dim_medicaments : medicament_key
  fact_consultations ||--|| dim_consultations : consultation_key
```

`fact_urgences` et `fact_analyses` complètent le modèle en partageant ses dimensions.

## Lancer le projet

Il faut Docker, Python 3.12 et `make`.

```bash
cp .env.example .env    # puis changer les mots de passe
make installer          # environnement Python
make demarrer           # PostgreSQL, MongoDB, Kafka, Zookeeper, Metabase
make etl                # nettoyage, data warehouse, KPI, données du site
make mongo              # dossiers patients et agrégations
make kafka              # flux temps réel des urgences
make metabase           # six dashboards sur http://localhost:3000
make tests
make site               # tableau de bord sur http://localhost:8000
```

Le site en ligne n'a besoin d'aucun serveur : il lit `docs/data/dashboard.json`, écrit par `make etl`. Ce fichier ne contient que des totaux, jamais de fiche de patient.

## Qualité des données

Le générateur injecte des anomalies, que l'ETL traite et compte dans `staging.journal_qualite` :

| Anomalie | Traitement | Lignes |
|---|---|---:|
| Consultation en double | Supprimée | 240 |
| Date au format JJ/MM/AAAA | Convertie | 480 |
| Médecin absent du référentiel | Rejetée | 60 |
| Consultation avant la naissance du patient | Rejetée | 40 |
| Durée négative | Valeur absolue | 90 |
| Coût manquant | Médiane du service | 190 |
| Analyse d'une consultation rejetée | Rejetée | 40 |
| Analyse datée avant la consultation | Rejetée | 120 |
| Analyse au nom d'un autre patient | Corrigée d'après la consultation | 139 |
| Nom en majuscules ou avec espaces | Corrigé | 300 |

## Comment sont élus les meilleurs

Chaque critère est rapporté au meilleur candidat, puis pondéré : 40 % chiffre d'affaires, 40 % nombre de consultations, 20 % satisfaction des patients. La page Palmarès permet de changer ces poids. Le chiffre d'affaires additionne le coût de la consultation et le prix du médicament prescrit.

Limite à connaître : les tarifs varient beaucoup d'une spécialité à l'autre. Un chirurgien part donc avec un avantage sur le chiffre d'affaires, et un urgentiste sur le volume.

## Où se trouve chaque exercice

Projet inspiré du projet de fin d'UE INF2223 (Master IA & Big Data, UL-EPL).

| Exercice | Fichiers |
|---|---|
| 1. Environnement Docker | `docker-compose.yml`, `captures/services-docker.txt` |
| 2. Ingestion et nettoyage | `etl/extract.py`, `etl/clean.py`, `etl/load.py` |
| 3. Dimensions | `sql/01_schemas.sql`, `sql/02_dimensions.sql` |
| 4. Table des faits | `sql/03_faits.sql` |
| 5. KPI | `sql/04_kpi.sql` |
| 6. Dashboards Metabase | `metabase/creer_dashboards.py`, `captures/metabase-*.png` |
| 7. Export MongoDB | `etl/export_mongo.py` |
| 9. Agrégations MongoDB | `mongo/aggregations.js` |
| Temps réel | `etl/kafka_producteur.py`, `etl/kafka_consommateur.py` |

L'énoncé ne contient pas d'exercice 8. L'ingestion est en Python plutôt qu'en Talend, comme l'énoncé l'autorise.

## Outils

Python, pandas, PostgreSQL 16, MongoDB 7, Kafka, Metabase, Docker, JavaScript et SVG sans bibliothèque. Polices Outfit et Inter, licence OFL (`docs/fonts`).
