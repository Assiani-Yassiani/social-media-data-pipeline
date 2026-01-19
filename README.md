# Social Media Data Pipeline avec Airflow

Pipeline automatisé de collecte et d'orchestration de données des réseaux sociaux avec Airflow et MongoDB.

## Architecture

```
facebook_scraper_airflow/
├── dags/                    # DAGs Airflow
│   └── facebook_dag.py      # DAG principal
├── src/                     # Code source
│   ├── scraper.py           # Scraper Selenium
│   ├── repository.py        # Repository MongoDB
│   ├── service.py           # Service de collecte
│   ├── models.py            # Modèles Pydantic
│   ├── logger.py            # Système de logs
│   └── exceptions.py        # Exceptions custom
├── config/                  # Configuration
│   ├── __init__.py
│   └── settings.py
├── docker/                  # Docker
│   └── docker-compose.yml   # MongoDB + Airflow
├── images/                  # Images téléchargées
├── exports/                 # Exports JSON
├── logs/                    # Logs
├── .env                     # Variables d'environnement
├── main.py                  # CLI principal
├── requirements.txt         # Dépendances Python
└── README.md
```

##  Installation

### 1. Cloner/Copier le projet

```powershell
cd C:\Users\Yassine\Downloads
```

### 2. Créer l'environnement virtuel

```powershell
cd facebook_scraper_airflow
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Lancer MongoDB et Airflow (Docker)

```powershell
cd docker
docker-compose up -d
```

Vérifier que tout tourne :
```powershell
docker-compose ps
```

### 4. Configurer `.env`

```env
FACEBOOK_EMAIL=votre_email
FACEBOOK_PASSWORD=votre_password
MONGO_HOST=localhost
MONGO_PORT=27017
HEADLESS=false
```

## Utilisation

### Scraping Local 

```powershell
# Activer venv
.\venv\Scripts\activate

# Scraper des posts
python main.py scrape "Jacques Chirac" -n 5

# Voir les stats
python main.py stats

# Exporter en JSON
python main.py export resultats.json -q "Jacques Chirac"
```

### Via Airflow 

1. Ouvrir Airflow : http://localhost:8080
2. Login : admin / admin
3. Activer le DAG `facebook_scraper_dag`
4. Déclencher manuellement

Ou via CLI :
```powershell
python main.py trigger-dag "Jacques Chirac" -n 5
```

## Commandes Docker

```powershell

cd docker
docker-compose up -d

# Arrêter
docker-compose down

# Voir les logs
docker-compose logs -f

# Redémarrer
docker-compose restart
```

## 📊 Accès aux services

| Service | URL | Credentials |
|---------|-----|-------------|
| Airflow | http://localhost:8080 | admin / admin |
| MongoDB | localhost:27017 | - |

## 🔄 Workflow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   AIRFLOW   │────▶│   SCRAPER   │────▶│   MONGODB   │
│   (Docker)  │     │   (Local)   │     │   (Docker)  │
└─────────────┘     └─────────────┘     └─────────────┘
     │                    │                    │
     │                    │                    │
     ▼                    ▼                    ▼
  Planifier          Chrome ouvre        Données stockées
  Monitorer          Scrape Facebook     Requêtes rapides
```

## ⚠️ Notes importantes

1. **Le scraper s'exécute en LOCAL** (pas dans Docker) car Chrome a besoin d'un affichage
2. **MongoDB et Airflow tournent dans Docker** pour simplifier l'installation
3. **HEADLESS=false** pour voir Chrome pendant le scraping

## 🐛 Dépannage

### Chrome ne s'ouvre pas
```powershell
HEADLESS=false
```

### MongoDB ne répond pas
```powershell
# Vérifier que Docker tourne
docker ps
# Redémarrer MongoDB
docker restart fb_mongodb
```

### Airflow inaccessible
```powershell
# Vérifier les logs
cd docker
docker-compose logs airflow-webserver
```
