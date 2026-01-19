#!/usr/bin/env python3
"""
Facebook Scraper - CLI
======================
Usage:
    python main.py scrape "Jacques Chirac" --max-posts 10
    python main.py stats
    python main.py export output.json --query "Jacques Chirac"
    python main.py trigger-dag "Jacques Chirac"  
"""

import sys
import argparse
import requests

sys.path.insert(0, ".")

from src.service import FacebookCollector
from src.logger import setup_logger
from config import get_config


def cmd_scrape(args) -> int:
    """Commande scrape - exécution locale."""
    print(f"\n{'='*60}")
    print(f"  🕷️  Facebook Scraper (Local)")
    print(f"{'='*60}")
    print(f"  Query:     {args.query}")
    print(f"  Max posts: {args.max_posts}")
    print(f"  Save DB:   {not args.no_save}")
    print(f"{'='*60}\n")
    
    try:
        with FacebookCollector() as collector:
            stats = collector.collect(
                query=args.query,
                max_posts=args.max_posts,
                save_to_db=not args.no_save
            )
            
            print(f"\n{'='*60}")
            print(f"  ✅ Résultats")
            print(f"{'='*60}")
            print(f"  Posts collectés:    {stats.posts_collected}")
            print(f"  Commentaires:       {stats.comments_collected}")
            print(f"  Images téléchargées: {stats.images_downloaded}")
            print(f"  Erreurs:            {len(stats.errors)}")
            print(f"  Durée:              {stats.duration:.1f}s")
            print(f"{'='*60}\n")
            
            return 0
            
    except KeyboardInterrupt:
        print("\n⚠️ Interruption utilisateur")
        return 130
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        return 1


def cmd_stats(args) -> int:
    """Commande stats."""
    try:
        with FacebookCollector() as collector:
            stats = collector.stats()
            
            print(f"\n{'='*60}")
            print(f"  📊 Statistiques MongoDB")
            print(f"{'='*60}")
            print(f"  Base de données: {stats.get('database', 'N/A')}")
            print(f"  Total posts:     {stats.get('total_posts', 0)}")
            print(f"  Requêtes:")
            for q in stats.get('queries', []):
                print(f"    - {q}")
            print(f"{'='*60}\n")
            
            return 0
            
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        return 1


def cmd_export(args) -> int:
    """Commande export."""
    try:
        with FacebookCollector() as collector:
            count = collector.export_json(args.output, args.query)
            
            print(f"\n✅ Export réussi: {count} posts → {args.output}")
            return 0
            
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        return 1


def cmd_trigger_dag(args) -> int:
    """Déclencher le DAG Airflow."""
    config = get_config()
    
    url = f"{config.airflow.url}/api/v1/dags/facebook_scraper_dag/dagRuns"
    
    payload = {
        "conf": {
            "query": args.query,
            "max_posts": args.max_posts
        }
    }
    
    print(f"\n{'='*60}")
    print(f"  🚀 Déclenchement DAG Airflow")
    print(f"{'='*60}")
    print(f"  URL:       {url}")
    print(f"  Query:     {args.query}")
    print(f"  Max posts: {args.max_posts}")
    print(f"{'='*60}\n")
    
    try:
        response = requests.post(
            url,
            json=payload,
            auth=(config.airflow.username, config.airflow.password),
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code in [200, 201]:
            data = response.json()
            print(f"✅ DAG déclenché!")
            print(f"   Run ID: {data.get('dag_run_id')}")
            print(f"   État: {data.get('state')}")
            print(f"\n   👉 Voir dans Airflow: {config.airflow.url}")
            return 0
        else:
            print(f"❌ Erreur Airflow: {response.status_code}")
            print(f"   {response.text}")
            return 1
            
    except requests.exceptions.ConnectionError:
        print(f"❌ Impossible de se connecter à Airflow")
        print(f"   Vérifiez que Airflow est lancé: docker-compose up -d")
        return 1
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return 1


def main() -> int:
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(
        prog="facebook-scraper",
        description="Scraper Facebook avec MongoDB et Airflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  %(prog)s scrape "Jacques Chirac" --max-posts 50
  %(prog)s stats
  %(prog)s export resultats.json --query "Jacques Chirac"
  %(prog)s trigger-dag "Jacques Chirac" -n 10
        """
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Mode verbeux"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commandes")
    
    # Commande scrape
    scrape_parser = subparsers.add_parser("scrape", help="Scraper des posts Facebook")
    scrape_parser.add_argument("query", help="Requête de recherche")
    scrape_parser.add_argument(
        "--max-posts", "-n",
        type=int,
        default=50,
        help="Nombre max de posts (défaut: 50)"
    )
    scrape_parser.add_argument(
        "--no-save",
        action="store_true",
        help="Ne pas sauvegarder dans MongoDB"
    )
    
    # Commande stats
    subparsers.add_parser("stats", help="Afficher les statistiques")
    
    # Commande export
    export_parser = subparsers.add_parser("export", help="Exporter en JSON")
    export_parser.add_argument("output", help="Fichier de sortie")
    export_parser.add_argument(
        "--query", "-q",
        help="Filtrer par requête"
    )
    
    # Commande trigger-dag
    dag_parser = subparsers.add_parser("trigger-dag", help="Déclencher le DAG Airflow")
    dag_parser.add_argument("query", help="Requête de recherche")
    dag_parser.add_argument(
        "--max-posts", "-n",
        type=int,
        default=5,
        help="Nombre max de posts (défaut: 5)"
    )
    
    args = parser.parse_args()
    
    # Setup logger
    level = "DEBUG" if args.verbose else "INFO"
    setup_logger(level=level)
    
    # Exécuter la commande
    if args.command == "scrape":
        return cmd_scrape(args)
    elif args.command == "stats":
        return cmd_stats(args)
    elif args.command == "export":
        return cmd_export(args)
    elif args.command == "trigger-dag":
        return cmd_trigger_dag(args)
    else:
        parser.print_help()
        print("\n💡 Utilisation rapide:")
        print('   python main.py scrape "Jacques Chirac" -n 5')
        return 0


if __name__ == "__main__":
    sys.exit(main())
