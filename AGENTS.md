# AGENTS.md

Règles de travail pour tout agent (humain ou IA) intervenant sur ce dépôt.
Elles ne sont pas cosmétiques : elles portent le positionnement du projet.

## Mission

Veille Environnement est un site d'actualité environnementale généré chaque
jour par un workflow Mistral Studio, publié en site statique. Chaque résumé
cite son média et le lien de l'article source. La sobriété (poids, énergie,
lisibilité) est un choix éditorial assumé : le site parle d'écologie, il se
doit d'en appliquer les principes à lui-même.

## Sobriété — code, contenu, commits

### Code et contenu

- Pages servies < 50 Ko : les fichiers suivis (style.css, endpoint.php,
  robots.txt) ont un budget testé en CI (tests/test_sobriete.py) ; le poids
  de la page générée sera garanti par un futur test de rendu sur fixture.
- Pas de framework JS, pas d'image, polices système. Le seul script toléré
  est le snippet Matomo cookieless.
- Toute nouvelle dépendance se justifie en une phrase dans la description du
  commit. Par défaut : stdlib d'abord.
- Le repo ne contient jamais les pages générées (site/www/ gitignoré).

### Commits

- Le titre de chaque commit débute par la nouvelle note de version, c'est-à-dire
  le numéro de la version qui sera publiée (rubrique en cours du changelog) :
  - v0.2.0 feat: ajoute le filtre par thème
  - v0.2.0 fix: corrige la déduplication des urls
- Style conventionnel, en français, en minuscules, une seule ligne :
  - feat: ajoute le filtre par thème
  - fix: corrige la déduplication des urls
  - docs: précise le budget de poids
- Types autorisés : feat, fix, docs, chore, ci, test, build.
- Pas d'emoji, pas de footer d'attribution, pas de message multi-paragraphes.
- Branches : feat/..., fix/..., chore/....

## Tests — obligatoires avant chaque push

1. Avant tout push, lancer la batterie : make test (ou l'équivalent dans les
   commandes de référence). Un push avec des tests rouges est un push raté.
2. La CI (.github/workflows/ci.yml) rejoue les vérifications à chaque push
   et à chaque PR, au minimum sur les fichiers concernés par les changements :
   - apps/worker/** : lint Python (ruff, erreurs bloquantes) ;
   - tests/**, site/**, CHANGELOG.md : pytest + syntaxe PHP.
3. Toute nouvelle fonctionnalité s'accompagne de ses tests dans tests/.
   Les tests n'appellent jamais le réseau ni une API payante : les données
   externes sont des fixtures.
4. Branche main protégée : merge uniquement par PR avec CI verte. Seules les
   retouches docs/ci peuvent être poussées directement.

## Versionnement et changelog

- SemVer MAJEUR.MINEUR.CORRECTIF ; le projet reste en 0.x.x jusqu'à la mise
  en production, puis fige la 1.0.0.
- Chaque changement notable entre dans CHANGELOG.md (format Keep a Changelog) :
  section [Non publié], catégories Ajouté, Modifié, Corrigé.
- Une version se fige par : nouvelle rubrique ## [x.y.z] - AAAA-MM-JJ,
  tag git vx.y.z, commit chore: publie la vx.y.z.

## Sources et honnêteté

- Chaque résumé affiche média + URL source. Aucune exception.
- Aucun secret dans le repo : clés et jetons passent par l'environnement
  (.env gitignoré, .env.example documenté sans valeur réelle).
- Les affirmations de sobriété (poids, absence de tracker) doivent être
  vérifiables : c'est le rôle des tests, pas du discours.

## Commandes de référence

- make test : batterie complète avant push
- uvx ruff check apps/worker/src --select E9,F63,F7,F82 : lint minimal
- uvx pytest tests -q : tests
- php -l site/endpoint.php : syntaxe PHP
- docker compose up --build : stack locale

L'exécution de la veille et le déploiement sont décrits dans README.md et
README-local.md.
