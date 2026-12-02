# merkur-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/merkur-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[merkur.de](https://www.merkur.de)** (Münchner Merkur) — die große bayerische Regionalzeitung (Ippen-Gruppe) für München, das Umland und Bayern — über die offiziellen RSS-Feeds (kein Schlüssel, kein Login) und Artikelseiten, deren Volltext aus den serverseitig gerenderten `<article>`-Absätzen stammt. Neueste Meldungen, Nachrichten nach Rubrik, Stichwortsuche, Nachrichten nach Autor, das Rubrikenverzeichnis und Artikeltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi im Rahmen der „Germany MCP factory". Nicht mit merkur.de verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

```json
{
  "mcpServers": {
    "merkur": {
      "command": "uvx",
      "args": ["merkur-mcp==0.1.0"]
    }
  }
}
```

Oder lokal starten: `python -m merkur_mcp.server` (benötigt `mcp<2`, `httpx`).

## Tools

| Tool | Beschreibung |
|------|-------------|
| `merkur_latest` | Neueste merkur.de-Meldungen (der offizielle Haupt-RSS-Feed, 40 Einträge), neueste zuerst — `limit` 1..40. Jeder Eintrag hat einen Titel, einen Artikel-Link, einen Teaser, die Rubrik (aus dem Linkpfad), den Autor (dc:creator — bei etwa der Hälfte der Einträge leer), eine Bild-URL (media:thumbnail, 1200x675) und die Veröffentlichungszeit |
| `merkur_section` | Neueste merkur.de-Meldungen aus einer Rubrik (der offizielle Rubriken-RSS-Feed, 40 Einträge) — `section`: `politik`, `lokales`, `sport`, `bayern`, `deutschland`, `welt`, `wirtschaft`, `boulevard`, `verbraucher`, `leben` oder `wissen`; `limit` 1..40 |
| `merkur_search_news` | merkur.de-Meldungen nach Stichwort suchen (Titel + Teaser + Rubrik + Autor) im offiziellen Hauptfeed und den elf Rubriken-Feeds — `query` (z. B. „Bayern" oder „Söder"), `limit` 1..40. Neueste zuerst, nach Link dedupliziert |
| `merkur_by_author` | Neueste merkur.de-Meldungen eines Autors (das dc:creator-Feld der Feeds) im Haupt- und den Rubriken-Feeds — `author` (z. B. „Franziska Schwarz", Teilstring, Groß-/Kleinschreibung egal), `limit` 1..40. Etwa die Hälfte der Feed-Einträge hat keinen Autor und wird nie gefunden |
| `merkur_sections` | Die merkur.de-Rubriken mit ihren offiziellen RSS-Feed-URLs — politik, lokales, sport, bayern, deutschland, welt, wirtschaft, boulevard, verbraucher, leben, wissen |
| `merkur_get_article` | Volltext einer merkur.de-Artikelseite (die serverseitig gerenderten `<article>`-Absätze) — `url`: eine merkur.de-Artikel-URL (/politik/<slug>-zr-<id>.html). Gibt Titel, Veröffentlichungszeit, Autor (bei Agenturmeldungen ohne Byline „"), Rubrik, Artikeltext und Wortzahl zurück. Eine Bezahlseite gibt, falls sie vorkommt, `paywalled: true` mit nur dem Teaser zurück. Feed-URLs, die Startseite und externe Links werden abgelehnt |
| `merkur_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Beispielausgabe (`merkur_latest`, `limit` 1):

```json
{"feed_title": "Merkur.de - Startseite", "total_results": 40, "count": 1,
 "items": [
  {"title": "Erdbeben am Vesuv und in den Phlegräischen Feldern: Mehrere Erdstöße erschüttern Region um Neapel",
   "link": "https://www.merkur.de/welt/erdbeben-serie-in-italien-vesuv-und-phlegraeische-felder-zittern-zr-94618570.html",
   "description": "Innerhalb weniger Stunden bebt die Erde am Vesuv und in den Phlegräischen Feldern. Fachleute erklären, was hinter dem zeitlichen Zusammentreffen steckt.",
   "published": "2026-12-02T10:18:58+00:00",
   "section": "welt", "author": "",
   "image_url": "https://www.merkur.de/assets/images/45/93/45093273-ausblick-auf-neapel-und-den-vesuv-ref.jpg"},
  ...]}
```

Hinweise:
- Der Server liest die offiziellen **RSS-Feeds** — Hauptfeed `https://www.merkur.de/rssfeed.rdf` (40 Einträge, live verifiziert 2026-12-02) und die elf Rubriken-Feeds `https://www.merkur.de/<section>/rssfeed.rdf` (je 40 Einträge: politik, lokales, sport, bayern, deutschland, welt, wirtschaft, boulevard, verbraucher, leben, wissen — alle live verifiziert 2026-12-02; die Rubriken-Feeds enthalten eigene Meldungen, der Hauptfeed überschneidet sich mit jedem nur um 1–9 Einträge).
- **Feed-Einträge haben Autor und Bild, aber keine Kategorie** — die Rubrik wird aus dem Linkpfad abgeleitet (/politik/, /lokales/, /sport/, /bayern/, …). 20 von 40 Hauptfeed-Einträgen haben einen `dc:creator`-Autor; alle 40 haben ein `media:thumbnail`-Bild (1200x675). Alle 40 geprüften Feed-Links liegen auf merkur.de — keine externen Links gesehen, die Prüfung bleibt trotzdem bestehen.
- **Artikeltext, ehrlich:** merkur.de-Seiten haben **kein JSON-LD-articleBody** (0 Blöcke auf allen vier geprüften Seiten) — der Text wird aus den `<article>`-Absätzen gelesen. Drei führende Absätze sind Chrome, kein Text, und werden herausgefiltert: die „Stand: …"-Datumszeile (wird als Veröffentlichungszeit übernommen), die „Von: …"-Byline (wird als Autor übernommen — fehlt bei Agenturmeldungen, z. B. der geprüften Welt-Meldung) und ein „KommentareDruckenTeilen(function(a,b)…"-JavaScript-Blob des Teilen-Widgets (800–1.000 Zeichen). Der Kooperationshinweis („Dieser Artikel … entstand in Kooperation mit …") ist echter Artikeltext und bleibt erhalten. Geprüft: ein Politik-Artikel 14 Absätze / 720 Wörter, ein Lokales-Artikel 10 Absätze / 716 Wörter, ein Boulevard-Artikel 7 Absätze / 382 Wörter, eine Welt-Agenturmeldung 6 Absätze / 255 Wörter.
- **Paywall (defensiv, unverifiziert):** Auf keiner geprüften Artikelseite erschien ein „Merkur+"- oder Paywall-Marker (die 20 „Abo"-Treffer sind Hauptnavigations-Links, keine Artikel-Sperren) und die Feeds haben kein Premium-Kennzeichen — kein Bezahlartikel konnte geprüft werden. Der Paywall-Zweig (Marker + leerer Text → `paywalled: true` + Teaser) ist implementiert und mit einem synthetischen Fixture getestet; eine Seite ohne verwertbaren Text und ohne Marker wirft einen Fehler, statt eine Paywall zu behaupten.
- **Keine Videoseiten:** In keinem Feed wurden Videolinks gefunden (alle 40 Hauptfeed-Links enden auf `.html`) — es gibt keinen Video-Zweig.
- Daten: die öffentlichen RSS-Feeds und Artikelseiten von merkur.de — kein Schlüssel, kein Login, nur lesend.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst die echten aufgezeichneten Feeds (Hauptfeed 40 Einträge, Politik 40) plus vier echte Artikelseiten (Welt-Agenturmeldung, Politik, Lokales, Boulevard) und ein synthetisches Paywall-Fixture
- `tests/test_live.py` — vorsichtige Live-Anfragen an merkur.de

Tests: 35/35 grün (27 offline + 8 live, 2026-12-02).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für persönliche und nicht-kommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Gebaut von [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
