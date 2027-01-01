# Plateforme RAG multi-domaines

Collecte des sources web, les transforme en base de connaissance, puis répond à
des questions, rédige des cours et génère des QCM en citant ses sources.
Le savoir métier vit dans `domains/` et `ontologies/` ; le code reste générique.

```
Sources → Bronze → Silver → Gold → Platinum → LibreChat
          collecte  découpe  indexe  répond
```

## Installation (Linux)

Prérequis : Docker, [uv](https://docs.astral.sh/uv/) et environ 10 Go de disque.

```bash
uv venv --python 3.10 .venv
uv pip install --index-strategy unsafe-best-match -r requirements.txt
.venv/bin/playwright install chromium

cp .env.example .env      # puis remplir les valeurs
docker compose up -d      # MongoDB, Qdrant, Neo4j, Elasticsearch
.venv/bin/python run_pipeline.py --stats
```

Tant que rien n'est indexé, `--stats` affiche 0 document et signale que
`btp_chunks` n'existe pas dans Qdrant et Elasticsearch : c'est normal.

Le mot de passe Neo4j n'est pris en compte qu'à la création du volume. Pour le
changer ensuite, il faut le modifier dans Neo4j, pas seulement dans `.env`.

## Utilisation

| Commande | Effet |
| --- | --- |
| `run_pipeline.py --bronze` | Collecte les sources du profil actif |
| `run_pipeline.py --bronze --limit 10 --per-source 1` | Petite collecte d'essai |
| `run_pipeline.py --bronze --source ecologie.gouv.fr` | Une seule source |
| `run_pipeline.py --silver` | Découpe, résume et légende les images |
| `run_pipeline.py --gold` | Indexe (mots-clés, vecteurs, graphe) |
| `run_pipeline.py --full` | Enchaîne les trois |
| `main.py` | Lance l'API sur le port 8080 |

Le domaine actif se choisit dans `config.ini` (`[domain] active`) ou avec
`BTP_DOMAIN_ACTIVE`.

Le scraper respecte `robots.txt` et le délai demandé par chaque site, et
s'identifie avec `[scraper] user_agent` de `config.ini`.

Tests : `.venv/bin/python -m pytest tests` (MongoDB doit tourner).

## Interface LibreChat

```bash
cd LibreChat_BTP
cp .env.example .env      # remplir les secrets ; BTP_API_KEY = le jeton de BTP_AUTH_TOKENS
docker compose up -d      # http://localhost:3080
```

## Secrets

Aucune clé, aucun jeton ni mot de passe dans un fichier versionné : tout va dans
`.env`, ignoré par Git. `BTP_<SECTION>_<CLE>` remplace la valeur de `config.ini`.
