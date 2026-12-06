# Veille Environnementale

Site de veille quotidienne de l'actualité environnementale, généré
automatiquement par un **workflow Mistral Studio** (SDK Workflows v4) et publié
sur un petit **site statique PHP** (zéro framework JS, page < 50 Ko).

## Architecture

```
[Workflow Mistral "veille-environnement"]
   ├─ 1. collecte RSS (flux sources, gratuit)
   ├─ 2. découverte web (Conversations API + web_search) — 1×/jour
   ├─ 3. synthèse citée (mistral-small-latest, JSON avec sources)
   ├─ 4. rendu HTML (page du jour + JSON-LD + snippet Matomo cookieless)
   └─ 5. publication (POST signé vers endpoint.php)
        ▼
[endpoint.php] écrit index.html + archives/YYYY-MM-DD.html
               et met à jour sitemap.xml + veille.xml (incrémental)
```

Chaque résumé cite le média et le lien de l'article source.

## Lancer en local (Docker, 100 % localhost)

```bash
cp .env.example .env        # puis renseigner MISTRAL_API_KEY et PUBLISH_TOKEN
                              # (PUBLISH_TOKEN : openssl rand -hex 32)
docker compose up --build   # worker (mistral dev) + web (127.0.0.1:8080)
```

Déclencher une exécution manuelle :

```bash
curl -X POST https://api.mistral.ai/v1/workflows/veille-environnement/execute \
  -H "Authorization: Bearer $MISTRAL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"run_discovery": true, "wait_for_result": true}'
```

Le site répond sur http://localhost:8080 (une page d'attente statique est
servie tant que la première veille n'est pas publiée). Voir
[README-local.md](README-local.md) pour le détail des commandes.

## Contenu du dépôt

```
├── docker-compose.yml      # worker (python:3.12 + mistral dev) + web (php:8-apache, 127.0.0.1:8080)
├── mistral.json            # déclaration du module worker pour la CLI Mistral
├── .env.example            # variables attendues, aucune valeur réelle
├── apps/worker/            # worker : workflow veille.py + entrypoint + Dockerfile + pyproject.toml
└── site/                   # endpoint.php, style.css, robots.txt, page d'attente (www/)
```

**Aucun secret dans le dépôt** : `.env` et le contenu publié (`site/www/`,
sauf la page d'attente) sont gitignorés. La clé API et le jeton de
publication ne vivent que dans les variables d'environnement.

## Production

Déployer le workflow en managé sur Mistral Cloud, planifier deux exécutions
(horaire sans découverte `0 * * * *`, quotidienne à 7h avec
`{"run_discovery": true}`), et publier vers l'hébergement cible avec son
propre `PUBLISH_TOKEN`.

## Licence

[MIT](LICENSE) — le code est libre ; le contenu publié (les résumés quotidiens)
reste sous droit d'auteur classique, avec sources citées.
