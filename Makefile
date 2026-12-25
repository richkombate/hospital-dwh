.PHONY: installer demarrer donnees etl mongo kafka metabase tests site tout
PY = .venv/bin/python

installer:            ## Environnement Python
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
demarrer:             ## PostgreSQL, MongoDB, Kafka, Zookeeper, Metabase
	docker compose up -d --wait
donnees:              ## Régénère data/raw (mêmes fichiers à chaque fois)
	$(PY) generator/generate_data.py
etl:                  ## Nettoyage, data warehouse, KPI et données du site
	$(PY) -m etl.run
mongo:                ## Dossiers patients et agrégations
	$(PY) -m etl.export_mongo
	docker compose exec -T mongodb sh -c 'mongosh --quiet -u "$$MONGO_INITDB_ROOT_USERNAME" -p "$$MONGO_INITDB_ROOT_PASSWORD" --file /dev/stdin' < mongo/aggregations.js
kafka:                ## Flux temps réel des urgences
	$(PY) -m etl.kafka_producteur
	$(PY) -m etl.kafka_consommateur
metabase:             ## Six dashboards sur http://localhost:3000
	$(PY) metabase/creer_dashboards.py
tests:
	$(PY) -m pytest -q
site:                 ## Tableau de bord sur http://localhost:8000
	$(PY) -m http.server 8000 --directory docs
tout: demarrer etl mongo kafka metabase tests
