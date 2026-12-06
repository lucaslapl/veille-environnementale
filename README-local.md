# Veille Environnement — lancement en local (Docker)

Tout reste en local : le site n'est publié que sur `http://localhost:8080`
(bind `127.0.0.1` uniquement) et le worker n'expose aucun port.

## Prérequis

- Docker avec le plugin Compose (`docker compose version`)
- Une clé API Mistral (https://console.mistral.ai) pour exécuter le workflow

## Mise en place

```bash
cd veille-environnement
cp .env.example .env
# Éditer .env :
#   - MISTRAL_API_KEY=<votre clé>
#   - PUBLISH_TOKEN=$(openssl rand -hex 32)   # jeton aléatoire local
```

## Démarrage

```bash
docker compose up --build
```

- Le conteneur **worker** tourne `mistral dev` en continu et s'enregistre
  auprès de Mistral Studio (visible dans les logs : `docker compose logs -f worker`).
- Le conteneur **web** sert le site statique sur http://localhost:8080
  (docroot = `site/www/`, volume : les pages générées apparaissent en direct).
  Une page d'attente statique (`site/www/index.html`, ~1 Ko) est servie tant
  que la première veille n'a pas été publiée : plus de 403 sur `/`. Elle est
  écrasée automatiquement par le workflow à la première exécution réussie.

## Test de bout en bout

Déclencher une exécution manuelle du workflow (avec découverte web) :

```bash
curl -X POST https://api.mistral.ai/v1/workflows/veille-environnement/execute \
  -H "Authorization: Bearer $MISTRAL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"run_discovery": true, "wait_for_result": true}'
```

Puis contrôler :

```bash
curl -s http://localhost:8080/                 # page du jour (index.html)
ls site/www/archives/                           # archive YYYY-MM-DD.html créée
curl -s http://localhost:8080/sitemap.xml       # URL du jour ajoutée
curl -s http://localhost:8080/veille.xml        # entrée du jour en tête du flux
wc -c site/www/index.html                       # < 50 Ko attendu
docker compose logs web | grep -i error         # aucune erreur PHP attendue
```

## Arrêt

```bash
docker compose down          # arrête et supprime les conteneurs
docker compose down -v       # idem + supprime les volumes (pages publiées)
```

## Dépannage

- Worker en boucle `401 Authentication failed` : la clé `MISTRAL_API_KEY`
  est acceptée par `https://api.mistral.ai` (test : `curl -H "Authorization:
  Bearer $MISTRAL_API_KEY" https://api.mistral.ai/v1/workflows/workers/whoami`)
  mais le scheduler des workflows (`wf-scheduler.mistral.ai`) peut la refuser
  (`{"detail":"Invalid API Key"}`) si la clé n'a pas la permission Workflows /
  scheduler activée. Vérifier dans console.mistral.ai → API keys que la clé
  appartient au workspace Studio concerné et que son périmètre inclut
  Workflows (ou la régénérer / utiliser un compte de service).
- `DEPLOYMENT_NAME` est requis par le SDK v4 au démarrage du worker : il est
  fixé dans `docker-compose.yml` (`veille-environnement-local`).

## Remarques

- Un flux RSS indisponible est ignoré silencieusement par le workflow :
  c'est un comportement prévu.
- `PUBLISH_TOKEN` est injecté dans les deux conteneurs via `.env` ;
  `endpoint.php` le lit avec `getenv('PUBLISH_TOKEN')`. Aucun secret n'est
  dans le repo (`.env` et `site/www/` sont gitignorés).
- `MATOMO_URL` pointe vers `https://matomo.local.invalid/` : le snippet Matomo
  est présent dans le HTML mais inopérant en local (pas de Matomo local).
