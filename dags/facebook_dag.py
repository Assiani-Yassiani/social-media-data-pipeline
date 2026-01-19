"""
Facebook Scraper - DAG Airflow

"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago
from airflow.models import Variable
import json
import os


# ─────────────────────────────────────────
# Configuration par défaut
# ─────────────────────────────────────────
default_args = {
    'owner': 'facebook_scraper',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}


# ─────────────────────────────────────────
# Fonctions des Tasks
# ─────────────────────────────────────────

def check_mongo_connection(**context):
    """Task 1: Vérifier la connexion MongoDB."""
    from pymongo import MongoClient
    
    mongo_host = os.getenv('MONGO_HOST', 'localhost')
    mongo_port = int(os.getenv('MONGO_PORT', 27017))
    mongo_db = os.getenv('MONGO_DATABASE', 'facebook_scraper')
    
    uri = f"mongodb://{mongo_host}:{mongo_port}"
    
    print(f"🔌 Connexion à MongoDB: {uri}")
    
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.server_info()
        db = client[mongo_db]
        
        if 'posts' not in db.list_collection_names():
            db.create_collection('posts')
            print("📦 Collection 'posts' créée")
        
        stats = {
            'status': 'connected',
            'database': mongo_db,
            'posts_count': db.posts.count_documents({})
        }
        
        print(f"✅ MongoDB connecté: {stats}")
        
        context['ti'].xcom_push(key='mongo_stats', value=stats)
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ Erreur MongoDB: {e}")
        raise


def trigger_local_scraper(**context):
    """
    Task 2: Déclencher le scraper LOCAL.
    """
    
    # Récupérer les paramètres du DAG
    dag_run_conf = context.get('dag_run').conf or {}
    
    query = dag_run_conf.get('query', 'Jacques Chirac')
    max_posts = dag_run_conf.get('max_posts', 5)
    
    command_info = {
        'query': query,
        'max_posts': max_posts,
        'command': f'python main.py scrape "{query}" -n {max_posts}',
        'triggered_at': datetime.now().isoformat(),
        'status': 'pending_local_execution'
    }
    
    print("=" * 60)
    print(" COMMANDE À EXÉCUTER SUR VOTRE MACHINE LOCALE:")
    print("=" * 60)
    print(f"\n   cd C:\\Users\\Yassine\\Downloads\\question3_facebook_scraper")
    print(f"   .\\venv\\Scripts\\activate")
    print(f"   python main.py scrape \"{query}\" -n {max_posts}")
    print("\n" + "=" * 60)
    
    # Sauvegarder pour référence
    context['ti'].xcom_push(key='scraper_command', value=command_info)
    
    return command_info


def check_scraping_results(**context):
    """Task 3: Vérifier les résultats du scraping."""
    from pymongo import MongoClient
    
    mongo_host = os.getenv('MONGO_HOST', 'localhost')
    mongo_port = int(os.getenv('MONGO_PORT', 27017))
    mongo_db = os.getenv('MONGO_DATABASE', 'facebook_scraper')
    
    uri = f"mongodb://{mongo_host}:{mongo_port}"
    
    try:
        client = MongoClient(uri)
        db = client[mongo_db]
        
        total_posts = db.posts.count_documents({})
        
        recent_posts = list(db.posts.find().sort('scraped_at', -1).limit(5))
        
        results = {
            'total_posts': total_posts,
            'recent_posts_count': len(recent_posts),
            'checked_at': datetime.now().isoformat()
        }
        
        print(f"📊 Résultats: {total_posts} posts en base")
        
        for i, post in enumerate(recent_posts, 1):
            author = post.get('author', 'Inconnu')
            text_preview = (post.get('text', '')[:50] + '...') if post.get('text') else 'N/A'
            print(f"   {i}. {author}: {text_preview}")
        
        context['ti'].xcom_push(key='results', value=results)
        
        client.close()
        return results
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        raise


def generate_report(**context):
    """Task 4: Générer un rapport."""
    
    ti = context['ti']
    
    mongo_stats = ti.xcom_pull(key='mongo_stats', task_ids='check_mongo')
    scraper_cmd = ti.xcom_pull(key='scraper_command', task_ids='trigger_scraper')
    results = ti.xcom_pull(key='results', task_ids='check_results')
    
    report = {
        'generated_at': datetime.now().isoformat(),
        'mongodb': mongo_stats,
        'scraper_command': scraper_cmd,
        'results': results
    }
    
    print("\n" + "=" * 60)
    print("📋 RAPPORT FINAL")
    print("=" * 60)
    print(json.dumps(report, indent=2, default=str))
    print("=" * 60)
    
    return report


# ─────────────────────────────────────────
# Définition du DAG
# ─────────────────────────────────────────

with DAG(
    dag_id='facebook_scraper_dag',
    default_args=default_args,
    description='Orchestration du scraping Facebook',
    schedule_interval=None,  # Déclenchement manuel uniquement
    start_date=days_ago(1),
    catchup=False,
    tags=['facebook', 'scraper', 'mongodb'],
    params={
        'query': 'Jacques Chirac',
        'max_posts': 5
    }
) as dag:
    
    # ─────────────────────────────────────────
    # Tasks
    # ─────────────────────────────────────────
    
    start = DummyOperator(
        task_id='start',
        dag=dag
    )
    
    check_mongo = PythonOperator(
        task_id='check_mongo',
        python_callable=check_mongo_connection,
        dag=dag
    )
    
    trigger_scraper = PythonOperator(
        task_id='trigger_scraper',
        python_callable=trigger_local_scraper,
        dag=dag
    )
 
    wait_for_scraping = BashOperator(
        task_id='wait_for_scraping',
        bash_command='echo "⏳ En attente du scraping local... (30s)" && sleep 30',
        dag=dag
    )
    
    check_results = PythonOperator(
        task_id='check_results',
        python_callable=check_scraping_results,
        dag=dag
    )
    
    report = PythonOperator(
        task_id='generate_report',
        python_callable=generate_report,
        dag=dag
    )
    
    end = DummyOperator(
        task_id='end',
        dag=dag
    )
    
    # ─────────────────────────────────────────
    # Dépendances 
    # ─────────────────────────────────────────
    
    start >> check_mongo >> trigger_scraper >> wait_for_scraping >> check_results >> report >> end
