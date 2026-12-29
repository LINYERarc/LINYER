# Bauskript für linyer.info

Dieser Ordner wird nicht veröffentlicht (Ordner mit `_` am Anfang ignoriert GitHub Pages).

## Was bearbeite ich wo?

- **Texte, Projekte, Bilder:** wie bisher in `index.html` und `contact.html`. Beide Sprachen stehen dort drin.
- **Seitentitel, Beschreibungen, Projektnamen:** oben in `_tools/bygg.py` (Abschnitt `TEXTE` und `NAMEN`).
- **Nicht von Hand bearbeiten:** `sv/`, `projekte/`, `img/web/`, `sitemap.xml`, `robots.txt`
  und den Block zwischen `SEO:START` und `SEO:END`. Diese Dateien erzeugt das Skript.

## Nach jeder Änderung

Im Terminal im Website-Ordner:

    python3 _tools/bygg.py

Einmalig vorher Pillow installieren: `pip3 install pillow`

Das Skript
- verkleinert neue oder geänderte Bilder aus `img/` nach `img/web/` (Originale bleiben),
- stellt die Bildpfade in `index.html` und `contact.html` auf die kleinen Bilder um,
- schreibt Titel, Beschreibung und strukturierte Daten in den Kopf der Seiten,
- erzeugt die schwedische Version unter `sv/`,
- erzeugt eine Seite pro Projekt aus den Projekttexten in `index.html`,
- aktualisiert `sitemap.xml` und `robots.txt`.

Neues Bild: Original in `img/` legen und wie gewohnt mit `<img src="img/NAME.png" ...>` einbinden,
dann das Skript laufen lassen.
