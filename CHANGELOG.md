# Changelog

Changements notables du projet. Format Keep a Changelog
(https://keepachangelog.com/fr/1.1.0/), versionnement SemVer
(https://semver.org/lang/fr/) : le projet reste en 0.x.x jusqu'à la mise en
production, puis fige la 1.0.0.

## [Non publié]

### Ajouté

- Les articles de la page du jour sont regroupés par thème (climat,
  biodiversité, énergie, pollution, agriculture, eau) : une section par
  catégorie avec un sommaire à ancres en tête de page.
- Collecte élargie : 5 items par flux RSS, plafond de déduplication à 60,
  jusqu'à 24 articles publiés par jour (max_items), 8 résultats de
  découverte web.
- tests/test_themes.py : tests hors-ligne du groupement par thème.

### Corrigé

- La CI installe ses outils Python via setup-python et pip au lieu d'uvx,
  qui échouait sur le runner GitHub.

### Modifié

- site/www/index.html n'est plus suivi par git (contenu généré) : les budgets
  de poids de la CI portent désormais sur les fichiers suivis.

### Sécurité

- Le jeton de publication de l'endpoint est comparé en temps constant
  (hash_equals) et ne vit qu'en variable d'environnement ; la CI le vérifie.

## [0.1.0] - 2026-12-07

### Ajouté

- Workflow Mistral « veille-environnement » : collecte RSS, découverte web
  quotidienne via la Conversations API, synthèse citée par mistral-small,
  rendu HTML sobre, publication authentifiée vers l'endpoint PHP.
- Stack locale Docker : worker (mistral dev) + site statique PHP sur
  127.0.0.1:8080, page d'attente servie avant la première publication.
- endpoint.php (pages, sitemap et flux RSS incrémentaux), style.css,
  robots.txt.
- AGENTS.md : règles de sobriété (y compris pour les commits), batterie de
  tests obligatoire avant push, versionnement SemVer.
- CI GitHub Actions : lint Python, pytest (budget de poids, structure du
  changelog), syntaxe PHP, déclenchée au minimum sur les fichiers concernés.
- Makefile et ce changelog.
