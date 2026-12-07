"""Thèmes de la veille et groupement des articles par thème.

Module volontairement sans dépendance externe : les tests hors-ligne
(tests/) peuvent l'importer sans installer le SDK Mistral.
"""

import unicodedata

THEMES = ["climat", "biodiversité", "énergie", "pollution", "agriculture", "eau"]


def slugify(theme: str) -> str:
    """Ancre HTML sans accent : 'biodiversité' -> 'biodiversite'."""
    return (
        unicodedata.normalize("NFKD", theme)
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )


def group_by_theme(articles: list[dict]) -> list[tuple[str, list[dict]]]:
    """Regroupe les articles par thème, dans l'ordre de THEMES.

    Retourne une liste de (thème, articles) ne contenant que les thèmes
    réellement présents. Un thème inconnu est ignoré (le workflow force
    déjà un thème valide en amont).
    """
    groupes: dict[str, list[dict]] = {}
    for article in articles:
        groupes.setdefault(article.get("theme", "climat"), []).append(article)
    return [(theme, groupes[theme]) for theme in THEMES if theme in groupes]
