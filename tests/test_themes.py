"""Groupement des articles par thème, testé hors-ligne (fixtures uniquement).

Le module worker.workflows.themes est volontairement sans dépendance externe :
il est importable ici sans installer le SDK Mistral.
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "apps" / "worker" / "src"))

from worker.workflows.themes import THEMES, group_by_theme, slugify  # noqa: E402


def test_group_by_theme_ordre_des_themes():
    articles = [
        {"title": "a", "theme": "énergie"},
        {"title": "b", "theme": "climat"},
        {"title": "c", "theme": "énergie"},
        {"title": "d", "theme": "eau"},
    ]
    groupes = group_by_theme(articles)
    assert [theme for theme, _ in groupes] == ["climat", "énergie", "eau"]
    assert [a["title"] for a in groupes[1][1]] == ["a", "c"]


def test_group_by_theme_ignore_les_themes_inconnus_et_vides():
    assert group_by_theme([]) == []
    assert group_by_theme([{"title": "x", "theme": "inconnu"}]) == []


def test_group_by_theme_theme_par_defaut_climat():
    groupes = group_by_theme([{"title": "x"}])
    assert groupes[0][0] == "climat"


def test_slugify_sans_accent():
    assert slugify("biodiversité") == "biodiversite"
    assert slugify("énergie") == "energie"
    assert slugify("climat") == "climat"


def test_themes_couvrent_les_categories_attendues():
    assert set(THEMES) == {
        "climat", "biodiversité", "énergie", "pollution", "agriculture", "eau",
    }
