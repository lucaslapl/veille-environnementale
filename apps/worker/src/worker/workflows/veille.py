"""
Veille Environnement — workflow Mistral Studio (SDK v4).

Collecte RSS + découverte web, synthèse citée via mistral-small,
génération d'une page statique sobre, publication vers l'hébergement.

Variables d'environnement requises (config du worker) :
  MISTRAL_API_KEY    clé API Mistral
  VEILLE_SOURCES     JSON : [{"name": "...", "feed": "https://..."}]
  PUBLISH_URL        https://ton-site.fr/endpoint.php
  PUBLISH_TOKEN      jeton secret partagé avec endpoint.php
  MATOMO_URL         https://matomo.tondomaine.fr/
  MATOMO_ID          identifiant du site dans ton instance Matomo
  SITE_URL           https://ton-site.fr
  SITE_NAME          Veille Environnement

Dépendances (pyproject du worker) : mistralai, feedparser, httpx
"""

import os
import re
import html
import json
from datetime import datetime, timezone

from pydantic import BaseModel

import mistralai.workflows as workflows

from worker.workflows.themes import THEMES, group_by_theme, slugify

# Le client Mistral est créé à l'intérieur des activités (voir _mistral_client) :
# au niveau module, son import tirerait urllib.request dans le bac à sable de
# déterminisme Temporal et le workflow ne validerait pas au démarrage du worker.

MODEL = "mistral-small-latest"


class VeilleInput(BaseModel):
    """Entrée du workflow. Le cron horaire passe {} ; le cron quotidien
    passe {"run_discovery": true}."""
    run_discovery: bool = False
    max_items: int = 24


# ---------------------------------------------------------------- activities

def _mistral_client():
    """Client Mistral créé à la demande, uniquement depuis les activités
    (qui s'exécutent hors du bac à sable de déterminisme du workflow)."""
    from mistralai.client import Mistral
    return Mistral()  # lit MISTRAL_API_KEY


@workflows.activity()
async def fetch_rss() -> list[dict]:
    """Collecte les items des flux RSS sources. Gratuit, aucune recherche web."""
    import feedparser

    sources = json.loads(os.environ["VEILLE_SOURCES"])
    items: list[dict] = []
    for src in sources:
        try:
            parsed = feedparser.parse(src["feed"])
            # 5 items par flux : avec 10 sources, le lot envoyé au modèle (plafonné
            # à 60 après déduplication) couvre toutes les sources au lieu d'être
            # rempli par les premières de la liste.
            for e in parsed.entries[:5]:
                summary = getattr(e, "summary", "")[:1200]
                items.append({
                    "source_name": src["name"],
                    "source_url": getattr(e, "link", src["feed"]),
                    "title": getattr(e, "title", "").strip(),
                    "excerpt": re.sub(r"<[^>]+>", " ", summary).strip(),
                    "published": getattr(e, "published", ""),
                })
        except Exception:
            continue  # un flux indisponible ne bloque jamais la veille
    return items


@workflows.activity()
async def discover_news() -> list[dict]:
    """Découverte quotidienne : web_search via la Conversations API.
    Les références (URLs) retournées par la recherche sont conservées
    comme sources citées."""
    prompt = (
        "Cherche les actualités environnementnelles françaises et européennes "
        "les plus importantes des dernières 24 heures (climat, biodiversité, "
        "énergie, pollution). Réponds UNIQUEMENT avec un tableau JSON : "
        '[{"title": "...", "facts": "...", "source_name": "média", '
        '"source_url": "https://..."}]. '
        "Chaque fait DOIT venir d'une source que tu cites par URL exacte. "
        "Maximum 8 éléments, sans doublon d'URL."
    )
    client = _mistral_client()
    try:
        response = await client.beta.conversations.start_async(
            model=MODEL,
            inputs=[{"role": "user", "content": prompt}],
            tools=[{"type": "web_search"}],
        )
        text = ""
        for output in response.outputs or []:
            if getattr(output, "type", "") == "message.output":
                text += str(output.content or "")
        # Le modèle répond en JSON ; extraction défensive.
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if match:
            data = json.loads(match.group(0))
            return [d for d in data if d.get("source_url", "").startswith("http")]
    except Exception:
        pass
    return []  # la découverte échouée ne bloque jamais la veille RSS


@workflows.activity()
async def select_and_summarize(items: list[dict], max_items: int) -> list[dict]:
    """Déduplication par URL/titre proche, puis synthèse citée.
    Le prompt impose : résumé original (pas une copie), média + URL source."""
    seen_urls, seen_titles, dedup = set(), set(), []
    for it in items:
        u = it.get("source_url", "")
        t = it.get("title", "").lower()[:60]
        if u and u in seen_urls:
            continue
        if t and t in seen_titles:
            continue
        seen_urls.add(u)
        seen_titles.add(t)
        dedup.append(it)
    dedup = dedup[:60]

    batch = json.dumps(dedup, ensure_ascii=False)
    sys_prompt = (
        "Tu es rédacteur d'une veille environnementale. Pour chaque article "
        "ci-dessous, produis un résumé original de 2 à 3 phrases en français : "
        "les faits essentiels, sans reformulation des tournures de l'article. "
        "Réponds UNIQUEMENT avec un tableau JSON : "
        '[{"title": "...", "theme": "climat|biodiversité|énergie|pollution|'
        'agriculture|eau", "summary": "...", "source_name": "...", '
        '"source_url": "..."}]. '
        "Conserve EXACTEMENT le source_name et source_url fournis. "
        "Ne garde que les articles réellement liés à l'environnement."
    )
    client = _mistral_client()
    resp = client.chat.complete(
        model=MODEL,
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": batch},
        ],
        response_format={"type": "json_object"},
    )
    content = resp.choices[0].message.content
    data = json.loads(content)
    articles = data if isinstance(data, list) else data.get("articles", [])
    out = []
    for a in articles:
        if not a.get("source_url", "").startswith("http"):
            continue
        if a.get("theme") not in THEMES:
            a["theme"] = "climat"
        out.append(a)
    return out[:max_items]


@workflows.activity()
async def render_page(articles: list[dict]) -> dict:
    """Génère la page du jour : HTML statique sobre, balises SEO,
    JSON-LD NewsArticle, snippet Matomo sans cookie."""
    now = datetime.now(timezone.utc)
    date_iso = now.strftime("%Y-%m-%d")
    site_url = os.environ["SITE_URL"].rstrip("/")
    site_name = os.environ["SITE_NAME"]
    matomo_url = os.environ["MATOMO_URL"].rstrip("/")
    matomo_id = os.environ["MATOMO_ID"]

    jsonld_items = []
    for i, a in enumerate(articles, start=1):
        t = html.escape(a.get("title", ""))
        u = html.escape(a.get("source_url", ""))
        jsonld_items.append(
            '{"@type":"NewsArticle","position":%d,"headline":"%s","isBasedOn":"%s",'
            '"datePublished":"%s"}' % (i, t.replace('"', "'"), u, date_iso)
        )

    groupes = group_by_theme(articles)
    sommaire = " ".join(
        f'<a href="#{slugify(theme)}">{html.escape(theme)}</a>'
        for theme, _ in groupes
    )
    sections = []
    for theme, arts in groupes:
        cards = []
        for a in arts:
            t, s, u = (html.escape(a.get(k, "")) for k in ("title", "summary", "source_url"))
            media = html.escape(a.get("source_name", "source"))
            cards.append(
                f'<article class="card">\n'
                f'  <p class="meta"><span class="tag tag-{theme}">{theme}</span>'
                f' <time datetime="{date_iso}">{date_iso}</time></p>\n'
                f"  <h2>{t}</h2>\n"
                f"  <p>{s}</p>\n"
                f'  <p class="source">Source : <a href="{u}" rel="noopener">{media}</a></p>\n'
                f"</article>"
            )
        sections.append(
            f'<section class="theme" id="{slugify(theme)}">\n'
            f'  <h2 class="theme-title">{html.escape(theme)}</h2>\n'
            + "\n".join(cards) +
            "\n</section>"
        )

    description = f"{len(articles)} résumés de l'actualité environnementale du {date_iso} : climat, biodiversité, énergie, pollution. Sources citées."
    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{site_name} — veille du {date_iso}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{site_url}/">
<link rel="alternate" type="application/rss+xml" title="{site_name}" href="{site_url}/veille.xml">
<link rel="stylesheet" href="/style.css">
<script type="application/ld+json">
{{"@context":"https://schema.org","@type":"CollectionPage","name":"{site_name} — {date_iso}",
"url":"{site_url}/","datePublished":"{date_iso}",
"mainEntity":{{"@type":"ItemList","itemListElement":[{",".join(jsonld_items)}]}}}}
</script>
</head>
<body>
<header>
  <h1>{site_name}</h1>
  <p class="baseline">L'actualité environnementale, résumée chaque jour. Sources citées.</p>
</header>
<main>
<nav class="sommaire">{sommaire}</nav>
{''.join(sections)}
</main>
<footer>
  <p>Ce site est généré automatiquement chaque jour à l'aide de modèles de
  Mistral AI, hébergés en Europe. Il ne contient ni publicité, ni tracker
  tiers. La mesure d'audience est auto-hébergée, sans cookie ni
  identification des visiteurs. Chaque page pèse moins de 50 Ko.</p>
  <p><a href="/a-propos.html">Méthodologie et transparence</a> ·
  <a href="/veille.xml">Flux RSS</a></p>
</footer>
<script>
var _paq = window._paq = window._paq || [];
_paq.push(["disableCookies"]);
_paq.push(["trackPageView"]);
</script>
<script src="{matomo_url}/matomo.js" async defer></script>
</body>
</html>"""
    return {"date": date_iso, "html": page}


@workflows.activity()
async def publish(payload: dict) -> dict:
    """POST authentifié vers endpoint.php (hébergement mutualisé)."""
    import httpx

    body = {
        "token": os.environ["PUBLISH_TOKEN"],
        "date": payload["date"],
        "html": payload["html"],
    }
    r = await httpx.AsyncClient(timeout=60).post(
        os.environ["PUBLISH_URL"], json=body
    )
    r.raise_for_status()
    return r.json()


# ----------------------------------------------------------------- workflow

@workflows.workflow.define(name="veille-environnement")
class VeilleEnvironnement:
    @workflows.workflow.entrypoint
    async def run(self, input: VeilleInput) -> dict:
        rss_items = await fetch_rss()
        if input.run_discovery:
            rss_items += await discover_news()
        articles = await select_and_summarize(rss_items, input.max_items)
        if not articles:
            return {"published": False, "reason": "aucun article pertinent"}
        page = await render_page(articles)
        result = await publish(page)
        return {"published": True, "date": page["date"], "endpoint": result}
