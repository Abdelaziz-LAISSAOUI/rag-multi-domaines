# RFC : collecte respectueuse, mode Groq et réponses complètes

Statut : **brouillon, à discuter**. Étiquettes : `rfc`, `coeur`.

Le code existe déjà sur la branche `btp/chantier-b-scraping`. Cette RFC arrive
donc après coup : elle sert à le faire relire, et il peut encore être modifié ou
refusé.

## Problème

- Le projet ne s'installait pas sur Linux et contenait des secrets dans des
  fichiers à versionner.
- Le scraper ne lisait pas `robots.txt` et enregistrait des pages d'erreur, des
  menus et des doublons.
- Sans abonnement Mistral, la collecte par agent et les légendes d'images ne
  fonctionnaient pas.
- Des réponses étaient incomplètes (6 principes de prévention sur 9), et des
  normes correctes étaient signalées comme introuvables.
- Interrompre le découpage laissait des documents à moitié enregistrés.

## Proposition et fichiers touchés

| Fichier | Changement |
| --- | --- |
| `config.ini`, `docker-compose.yaml`, `requirements.txt`, `.env.example` | Secrets dans `.env`, versions fixées, ports limités à la machine locale |
| `src/core/config_loader.py` | Lit `.env` |
| `src/core/domain_profile.py` | Nouveau champ facultatif `scraper_direct_patterns` |
| `src/core/llm_client.py` | Groq pour les images et l'agent quand Mistral est désactivé |
| `src/core/grounding.py`, `src/platinum/rag_qa.py` | Normalise les espaces et tirets avant de vérifier les normes |
| `src/bronze/robots.py` (nouveau), `src/bronze/ai_scraper.py` | `robots.txt`, robot identifié, rejet des erreurs, menus, listes et doublons |
| `src/silver/multilingual_processor.py` | Taille des passages réglable, écriture document par document |
| `src/silver/image_processor.py`, `src/gold/graph_indexer.py` | Plafonds réglables pour les petits quotas |
| `src/gold/hybrid_retriever.py` | Lit aussi le passage qui suit le meilleur résultat |
| `run_pipeline.py` | Options `--limit`, `--per-source`, `--source` |
| `tests/` (nouveau) | 28 tests |

## Effet sur les trois domaines

| Domaine | Effet |
| --- | --- |
| Bâtiment | Testé : 19 documents, 329 passages |
| Médicaments | Même code, **pas encore testé**. `domains/medical.yaml` n'a pas à changer |
| SVT | Même code, **pas testé** : le profil n'existe pas encore |

À savoir pour tous :

- changer la taille des passages oblige à refaire le découpage et l'indexation ;
- un site dont le `robots.txt` refuse notre robot ne sera plus collecté ;
- l'offre gratuite de Groq relevée sur notre compte limite chaque modèle à
  100 requêtes par jour.

## Alternatives écartées

- **Garder Mistral seul** : demande un abonnement.
- **Ignorer `robots.txt`** : contraire aux consignes.
- **Envoyer plus de passages au modèle** au lieu du passage suivant : dépasse
  vite la limite gratuite de 8 000 jetons par minute.

## Questions à trancher

1. Garde-t-on Groq comme fournisseur commun ?
2. Quelle taille de passage pour tous les domaines ?
3. Découpe-t-on ce travail en plusieurs pull requests ? Proposition :
   installation et secrets, puis scraper, puis Groq, puis réponses.
