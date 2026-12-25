"""Pipeline complet : python -m etl.run"""
import time

from . import export_dashboard
from .clean import nettoyer
from .extract import extraire
from .load import charger_staging, connexion, construire_dwh


def main() -> None:
    debut = time.time()
    print("1/4 Extraction")
    sources = extraire()
    for nom, df in sources.items():
        print(f"  {nom:<14}{len(df):>7} lignes")
    print("2/4 Nettoyage")
    propres, journal = nettoyer(sources)
    print(journal.to_string(index=False))
    with connexion() as cx, cx.cursor() as cur:  # une seule transaction : tout passe ou rien
        print("3/4 Data warehouse")
        charger_staging(cur, propres | {"journal_qualite": journal})
        construire_dwh(cur)
        print("4/4 Export du tableau de bord")
        export_dashboard.exporter(cur)
    print(f"Terminé en {time.time() - debut:.1f} s")


if __name__ == "__main__":
    main()
