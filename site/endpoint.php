<?php
/**
 * Reçoit la page du jour générée par le workflow Mistral et l'écrit.
 * - index.html            : page du jour (accueil)
 * - archives/YYYY-MM-DD.html : archive quotidienne
 * - sitemap.xml           : URL du jour ajoutée si absente
 * - veille.xml            : flux RSS public, entrée ajoutée en tête
 *
 * Sécurité : jeton secret partagé, dates validées, rien d'autre n'est écrit.
 * En local (Docker) le jeton est lu depuis la variable d'environnement
 * PUBLISH_TOKEN du conteneur web.
 */

declare(strict_types=1);

header('Content-Type: application/json');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); exit; }
$raw  = file_get_contents('php://input');
$body = json_decode($raw, true);
$publishToken = getenv('PUBLISH_TOKEN');
if (!is_array($body) || $publishToken === false || !hash_equals($publishToken, (string) ($body['token'] ?? ''))) {
    http_response_code(403);
    echo json_encode(['ok' => false, 'error' => 'forbidden']);
    exit;
}

$date = $body['date'] ?? '';
if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $date)) {
    http_response_code(422);
    echo json_encode(['ok' => false, 'error' => 'bad date']);
    exit;
}
$html = (string) ($body['html'] ?? '');
if (strlen($html) < 200) {
    http_response_code(422);
    echo json_encode(['ok' => false, 'error' => 'empty page']);
    exit;
}

@mkdir(__DIR__ . '/archives', 0755, true);
file_put_contents(__DIR__ . '/index.html', $html);
file_put_contents(__DIR__ . "/archives/{$date}.html", $html);

/* --- sitemap.xml : ajout incrémental --- */
$site = 'https://' . ($_SERVER['HTTP_HOST'] ?? 'ton-site.fr');
$entry = '  <url><loc>' . $site . '/archives/' . $date . '.html</loc>'
       . '<lastmod>' . $date . '</lastmod></url>' . "\n";
$mapFile = __DIR__ . '/sitemap.xml';
if (!is_file($mapFile)) {
    $map = '<?xml version="1.0" encoding="UTF-8"?>' . "\n"
         . '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' . "\n"
         . '  <url><loc>' . $site . '/</loc></url>' . "\n"
         . '</urlset>';
} else {
    $map = (string) file_get_contents($mapFile);
}
if (strpos($map, 'archives/' . $date . '.html') === false) {
    $map = str_replace('</urlset>', $entry . '</urlset>', $map);
    file_put_contents($mapFile, $map);
}

/* --- veille.xml : flux RSS public, entrée en tête --- */
$feedFile = __DIR__ . '/veille.xml';
if (!is_file($feedFile)) {
    $feed = '<?xml version="1.0" encoding="UTF-8"?>' . "\n"
          . '<rss version="2.0"><channel>'
          . '<title>Veille Environnement</title><link>' . $site . '/</link>'
          . '<description>L\'actualité environnementale résumée chaque jour, sources citées.</description>'
          . '</channel></rss>';
    file_put_contents($feedFile, $feed);
}
$feed  = (string) file_get_contents($feedFile);
$item  = '  <item><title>Veille du ' . $date . '</title>'
        . '<link>' . $site . '/archives/' . $date . '.html</link>'
        . '<guid isPermaLink="true">' . $site . '/archives/' . $date . '.html</guid>'
        . '<pubDate>' . gmdate('D, d M Y H:i:s', strtotime($date)) . ' GMT</pubDate></item>' . "\n";
if (strpos($feed, 'archives/' . $date . '.html') === false) {
    $feed = preg_replace('/(<channel>.*?)(<\/channel>)/s', '$1' . $item . '$2', $feed, 1);
    file_put_contents($feedFile, (string) $feed);
}

echo json_encode(['ok' => true, 'date' => $date]);
