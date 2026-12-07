"""Le changelog respecte Keep a Changelog et la nomenclature SemVer."""

import re
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
SEMVER = re.compile(r"\d+\.\d+\.\d+")
AUTORISEES = {"Ajouté", "Modifié", "Corrigé", "Supprimé", "Sécurité"}


def test_changelog_existe():
    assert CHANGELOG.exists(), "CHANGELOG.md manquant"


def test_versions_semver():
    contenu = CHANGELOG.read_text(encoding="utf-8")
    titres = re.findall(r"^## \[([^\]]+)\]", contenu, re.MULTILINE)
    assert titres, "aucune version dans CHANGELOG.md"
    for titre in titres:
        assert titre == "Non publié" or SEMVER.fullmatch(titre), f"version non semver : {titre}"
    assert any(SEMVER.fullmatch(t) for t in titres), "aucune version semver figée"


def test_categories_reconnues():
    contenu = CHANGELOG.read_text(encoding="utf-8")
    categories = re.findall(r"^### (\S+)\s*$", contenu, re.MULTILINE)
    assert categories, "aucune catégorie de changement"
    for categorie in categories:
        assert categorie in AUTORISEES, f"catégorie non standard : {categorie}"
