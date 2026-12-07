"""Budgets de sobriété : le test échoue si un fichier servi dépasse son budget.

Les pages générées (site/www/) ne sont pas suivies par git : elles ne sont
donc pas testées ici. Le poids de la page rendue sera garanti plus tard par
un test du workflow de génération (fixture hors-ligne).
"""

from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]

# chemin -> taille max en octets
BUDGETS = {
    "site/style.css": 5000,
    "site/endpoint.php": 12000,
    "site/robots.txt": 1000,
}


def test_budgets_de_poids():
    for chemin, budget in BUDGETS.items():
        fichier = RACINE / chemin
        assert fichier.exists(), f"{chemin} manquant"
        taille = fichier.stat().st_size
        assert taille <= budget, f"{chemin} dépasse son budget : {taille} o > {budget} o"


def test_endpoint_sans_jeton_en_dur():
    contenu = (RACINE / "site/endpoint.php").read_text(encoding="utf-8")
    assert "const PUBLISH_TOKEN" not in contenu, "le jeton doit venir de l'environnement (getenv), jamais d'une constante"
    assert "hash_equals" in contenu, "la comparaison du jeton doit se faire en temps constant (hash_equals)"
