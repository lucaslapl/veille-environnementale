"""Budgets de sobriété : le test échoue si un fichier servi dépasse son budget."""

from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]

# chemin -> taille max en octets
BUDGETS = {
    "site/style.css": 5000,
    "site/www/index.html": 5000,
    "site/endpoint.php": 12000,
}


def test_budgets_de_poids():
    for chemin, budget in BUDGETS.items():
        fichier = RACINE / chemin
        assert fichier.exists(), f"{chemin} manquant"
        taille = fichier.stat().st_size
        assert taille <= budget, f"{chemin} dépasse son budget : {taille} o > {budget} o"


def test_page_dattente_sans_script():
    page = (RACINE / "site/www/index.html").read_text(encoding="utf-8")
    assert "<script" not in page.lower(), "la page d'attente ne doit pas contenir de script"
