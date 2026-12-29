#!/usr/bin/env python3
"""
Baut die Zusatzdateien für linyer.info.

Quelle sind index.html und contact.html (Deutsch, mit beiden Sprachen drin)
und _tools/projekttexte.html (Texte der Projektseiten).
Das Skript erzeugt daraus:
  - img/web/*.webp      verkleinerte Bilder (Originale in img/ bleiben unverändert)
  - SEO-Block im <head> von index.html und contact.html
  - sv/index.html, sv/contact.html              schwedische Version
  - projekte/*.html, sv/projekt/*.html          eine Seite pro Projekt
  - sitemap.xml, robots.txt

Aufruf im Ordner der Website:   python3 _tools/bygg.py
Benötigt: Python 3 und Pillow  (pip install pillow)
"""
import html
import json
import os
import re
import sys
from datetime import date

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SITE = 'https://linyer.info/'
HEUTE = date.today().isoformat()
MAX_SEITE = 2000          # längste Bildseite in Pixel
OG_BILD = 'img/INDEX_2101_01.gif'

# ---------------------------------------------------------------- Texte
TEXTE = {
    'de': {
        'index_title': 'LINYER Architektur – Architekturbüro in Stockholm und Zürich',
        'index_desc': 'LINYER ist ein Architekturbüro in Stockholm und Zürich. Wir bauen weiter, verwenden wieder und bauen neu mit Holz: Häuser, Sanierungen und Wettbewerbe. Emma Lindén und Lowis Guyer.',
        'contact_title': 'Info und Kontakt – LINYER Architektur, Stockholm und Zürich',
        'contact_desc': 'Über LINYER Architektur: Emma Lindén (Architektin SAR/MSA) und Lowis Guyer (Architekt MSc Arch. ETH). Projekte, Lehre, Publikationen und Kontakt.',
        'mehr': 'Mehr zum Projekt',
        'zurueck': 'Alle Projekte',
        'projekte_ordner': 'projekte',
        'projekte': 'PROJEKTE',
        'von': 'Ein Projekt von LINYER Architektur.',
        'ort': 'Ort:', 'status': 'Status:',
    },
    'sv': {
        'index_title': 'LINYER Arkitektur – Arkitektkontor i Stockholm och Zürich',
        'index_desc': 'LINYER är ett arkitektkontor i Stockholm och Zürich. Vi bygger vidare, återbrukar och bygger nytt i trä: hus, renoveringar och tävlingar. Emma Lindén och Lowis Guyer.',
        'contact_title': 'Info och kontakt – LINYER Arkitektur, Stockholm och Zürich',
        'contact_desc': 'Om LINYER Arkitektur: Emma Lindén (arkitekt SAR/MSA) och Lowis Guyer (arkitekt MSc Arch. ETH). Projekt, undervisning, publikationer och kontakt.',
        'mehr': 'Läs mer om projektet',
        'zurueck': 'Alla projekt',
        'projekte_ordner': 'projekt',
        'projekte': 'PROJEKT',
        'von': 'Ett projekt av LINYER Arkitektur.',
        'ort': 'Plats:', 'status': 'Status:',
    },
}
# Projektnamen in richtiger Schreibweise
NAMEN = {
    'de': {'2101': 'Haus für zwei Brüder', '2403': 'Der Holländer', '2405': 'Die Säulenhalle',
           '2406': 'Ferienhaus Samun', '2502': 'Gottsunda skog', '2506': 'Zwischen Haus und Dorf',
           '2602': 'Lepus'},
    'sv': {'2101': 'Hus för två bröder', '2403': 'Der Holländer', '2405': 'Die Säulenhalle',
           '2406': 'Fritidshus Samun', '2502': 'Gottsunda skog', '2506': 'Mellan hus och by',
           '2602': 'Lepus'},
}


def slug(text, lang):
    t = text.lower()
    t = t.replace('ß', 'ss')
    if lang == 'de':
        t = t.replace('ä', 'ae').replace('ö', 'oe').replace('ü', 'ue')
    t = t.replace('å', 'a').replace('ä', 'a').replace('ö', 'o').replace('ü', 'u').replace('é', 'e')
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def projekt_pfad(nr, lang):
    """Pfad der Projektseite, von der Wurzel aus."""
    datei = f"{nr}-{slug(NAMEN[lang][nr], lang)}.html"
    return f"projekte/{datei}" if lang == 'de' else f"sv/projekt/{datei}"


# ---------------------------------------------------------------- Bilder
def webp_fuer(original):
    """Erzeugt img/web/<name>.webp aus einem Original in img/ und gibt (pfad, breite, höhe) zurück."""
    name = os.path.splitext(os.path.basename(original))[0]
    ziel = f'img/web/{name}.webp'
    os.makedirs('img/web', exist_ok=True)
    if os.path.exists(ziel) and os.path.getmtime(ziel) >= os.path.getmtime(original):
        with Image.open(ziel) as im:
            return ziel, im.size[0], im.size[1]
    with Image.open(original) as im:
        frames = getattr(im, 'n_frames', 1)
        w, h = im.size
        f = min(1.0, MAX_SEITE / max(w, h))
        neu = (round(w * f), round(h * f))
        if frames > 1:
            bilder, dauer = [], []
            for i in range(frames):
                im.seek(i)
                bilder.append(im.convert('RGBA').resize(neu, Image.LANCZOS))
                dauer.append(im.info.get('duration', 100))
            bilder[0].save(ziel, 'WEBP', save_all=True, append_images=bilder[1:], duration=dauer,
                           loop=0, quality=80, method=4)
        else:
            modus = 'RGBA' if (im.mode in ('RGBA', 'LA') or 'transparency' in im.info) else 'RGB'
            bild = im.convert(modus).resize(neu, Image.LANCZOS)
            bild.save(ziel, 'WEBP', quality=82, method=6)
            verlustbehaftet = os.path.getsize(ziel)
            # Strichzeichnungen bleiben verlustfrei schärfer, wenn das nicht viel grösser ist
            tmp = ziel + '.tmp'
            bild.save(tmp, 'WEBP', lossless=True, method=6)
            if os.path.getsize(tmp) <= verlustbehaftet * 1.5:
                os.replace(tmp, ziel)
            else:
                os.remove(tmp)
    with Image.open(ziel) as im:
        return ziel, im.size[0], im.size[1]


def original_zu(stamm):
    for e in ('.gif', '.png', '.jpg', '.jpeg', '.GIF', '.PNG', '.JPG', '.JPEG'):
        if os.path.exists(f'img/{stamm}{e}'):
            return f'img/{stamm}{e}'
    return None


def bilder_umstellen(s):
    """Stellt <img src="img/..."> auf img/web/*.webp mit Grösse und lazy loading um."""
    def ersetze(m):
        tag = m.group(0)
        src = re.search(r'src="([^"]+)"', tag).group(1)
        if src.startswith('img/web/'):
            stamm = os.path.splitext(os.path.basename(src))[0]
        elif src.startswith('img/'):
            stamm = os.path.splitext(os.path.basename(src))[0]
        else:
            return tag
        original = original_zu(stamm)
        if not original:
            return tag
        pfad, w, h = webp_fuer(original)
        tag = re.sub(r'src="[^"]+"', f'src="{pfad}"', tag)
        tag = re.sub(r'\s(width|height|loading|decoding)="[^"]*"', '', tag)
        tag = tag.replace('<img ', f'<img width="{w}" height="{h}" loading="lazy" decoding="async" ', 1)
        return tag
    return re.sub(r'<img\s[^>]*>', ersetze, s)


def og_bild():
    ziel = 'img/web/og-linyer.jpg'
    if not os.path.exists(ziel):
        with Image.open(OG_BILD) as im:
            im = im.convert('RGB')
            w, h = im.size
            zh = round(w * 630 / 1200)
            oben = max(0, (h - zh) // 2)
            im.crop((0, oben, w, oben + zh)).resize((1200, 630), Image.LANCZOS).save(ziel, quality=85)
    return SITE + ziel


# ---------------------------------------------------------------- Projekte aus index.html lesen
def projekte_lesen(index):
    projekte = {}
    texte = open('_tools/projekttexte.html', encoding='utf-8').read()
    for m in re.finditer(r'<section data-nr="(\d+)">(.*?)</section>', texte, re.S):
        nr, block = m.group(1), m.group(2)
        de = re.search(r'<div class="lang-de-block">(.*?)</div>', block, re.S).group(1)
        sv = re.search(r'<div class="lang-sv-block"[^>]*>(.*?)</div>', block, re.S).group(1)
        projekte[nr] = {'de': de.strip(), 'sv': sv.strip()}
    bilder = {}
    for m in re.finditer(r'<img\s[^>]*src="([^"]+)"[^>]*alt="([^"]*)"', index):
        src, alt = m.group(1), m.group(2)
        g = re.search(r'INDEX_(\d+)_', src)
        if g:
            bilder.setdefault(g.group(1), []).append((src, alt))
    for nr in bilder:
        bilder[nr].sort(key=lambda x: x[0])
    return projekte, bilder


def zeilen(block):
    return [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', z))).strip()
            for z in re.split(r'<br\s*/?>', block)]


def feld(block, prefix):
    for z in zeilen(block):
        if z.startswith(prefix):
            return z[len(prefix):].strip()
    return ''


# ---------------------------------------------------------------- SEO-Block
def hreflang(de_url, sv_url):
    return (f'    <link rel="alternate" hreflang="de" href="{de_url}">\n'
            f'    <link rel="alternate" hreflang="sv" href="{sv_url}">\n'
            f'    <link rel="alternate" hreflang="x-default" href="{de_url}">\n')


def organisation(lang):
    t = TEXTE[lang]
    return {
        '@context': 'https://schema.org',
        '@type': 'ProfessionalService',
        '@id': SITE + '#organisation',
        'name': 'LINYER',
        'alternateName': ['LINYER Architektur', 'LINYER Arkitektur'],
        'description': t['index_desc'],
        'url': SITE,
        'image': SITE + 'img/web/og-linyer.jpg',
        'email': 'contact@linyer.info',
        'telephone': '+41 76 220 62 84',
        'contactPoint': [
            {'@type': 'ContactPoint', 'telephone': '+41 76 220 62 84', 'email': 'contact@linyer.info',
             'areaServed': 'CH', 'availableLanguage': ['de', 'sv', 'en']},
            {'@type': 'ContactPoint', 'telephone': '+46 76 341 09 01', 'email': 'contact@linyer.info',
             'areaServed': 'SE', 'availableLanguage': ['sv', 'de', 'en']},
        ],
        'address': {'@type': 'PostalAddress', 'streetAddress': 'Hofwiesenstrasse 191',
                    'postalCode': '8057', 'addressLocality': 'Zürich', 'addressCountry': 'CH'},
        'areaServed': [{'@type': 'Country', 'name': 'Schweden' if lang == 'de' else 'Sverige'},
                       {'@type': 'Country', 'name': 'Schweiz'}],
        'foundingDate': '2024',
        'founder': [
            {'@type': 'Person', 'name': 'Emma Lindén',
             'jobTitle': 'Architektin SAR/MSA' if lang == 'de' else 'Arkitekt SAR/MSA',
             'alumniOf': 'KTH Kungliga Tekniska högskolan'},
            {'@type': 'Person', 'name': 'Lowis Guyer',
             'jobTitle': 'Architekt MSc Arch. ETH' if lang == 'de' else 'Arkitekt MSc Arch. ETH',
             'alumniOf': 'ETH Zürich'},
        ],
        'knowsAbout': (['Architektur', 'Holzbau', 'Sanierung', 'Umbau', 'Wiederverwendung', 'Architekturwettbewerbe']
                       if lang == 'de' else
                       ['Arkitektur', 'Träbyggnad', 'Renovering', 'Ombyggnad', 'Återbruk', 'Arkitekttävlingar']),
    }


def seo_block(lang, titel, beschreibung, eigen_url, de_url, sv_url, ld, extra=''):
    og = og_bild()
    zeilen_ = [
        f'    <title>{html.escape(titel)}</title>',
        f'    <meta name="description" content="{html.escape(beschreibung)}">',
        f'    <link rel="canonical" href="{eigen_url}">',
        hreflang(de_url, sv_url).rstrip('\n'),
        f'    <meta property="og:type" content="website">',
        f'    <meta property="og:title" content="{html.escape(titel)}">',
        f'    <meta property="og:description" content="{html.escape(beschreibung)}">',
        f'    <meta property="og:image" content="{og}">',
        f'    <meta property="og:url" content="{eigen_url}">',
        f'    <meta property="og:locale" content="{"de_CH" if lang == "de" else "sv_SE"}">',
        '    <script type="application/ld+json">\n' + json.dumps(ld, ensure_ascii=False, indent=2) + '\n    </script>',
    ]
    if extra:
        zeilen_.append(extra)
    return '\n'.join(zeilen_) + '\n'


def setze_seo(s, block):
    return re.sub(r'(<!-- SEO:START[^>]*-->\n).*?(    <!-- SEO:END -->)',
                  lambda m: m.group(1) + block + m.group(2), s, count=1, flags=re.S)


def projekt_map(lang, von_sv_ordner):
    d = {}
    for nr in NAMEN[lang]:
        p = projekt_pfad(nr, lang)
        if von_sv_ordner:
            p = p[3:]          # "sv/projekt/..." -> "projekt/..."
        d[nr] = p
    return '    <script>window.LINYER_PROJEKTE = ' + json.dumps(d) + ';</script>'


# ---------------------------------------------------------------- schwedische Kopie
def nach_sv(s, seite):
    s = s.replace('<html lang="de" id="html-root">', '<html lang="sv" id="html-root">')
    # Sprachknöpfe
    s = re.sub(r'<a href="[^"]*" hreflang="de" class="linyer-tab-link lang-btn-de active-lang">',
               f'<a href="../{seite}" hreflang="de" class="linyer-tab-link lang-btn-de">', s)
    s = re.sub(r'<a href="[^"]*" hreflang="sv" class="linyer-tab-link lang-btn-sv">',
               f'<a href="{seite}" hreflang="sv" class="linyer-tab-link lang-btn-sv active-lang">', s)

    def pfad(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r'(https?:|mailto:|tel:|#|\.\./|data:)', url):
            return m.group(0)
        if url.startswith('sv/'):
            return f'{attr}="{url[3:]}"'
        if url in ('index.html', 'contact.html'):
            return m.group(0)
        return f'{attr}="../{url}"'
    s = re.sub(r'\b(src|href)="([^"]*)"', pfad, s)
    return s


# ---------------------------------------------------------------- Projektseiten
KOPF = '''    <div class="linyer-tab">
        <div class="linyer-tab-section linyer-tab-left">
            <a href="{start}contact.html" class="linyer-tab-link">INFO</a>
            <div>contact@linyer.info</div>
        </div>
        <div class="linyer-tab-section linyer-tab-center">
            <a href="{start}index.html" class="linyer-tab-link">LINYER</a>
        </div>
        <div class="linyer-tab-section linyer-tab-right">
            <a href="{start}index.html" class="linyer-tab-link active-lang">{projekte}</a>
            <div>
                <a href="{de_link}" hreflang="de" class="linyer-tab-link{de_aktiv}">de.</a>
                <a href="{sv_link}" hreflang="sv" class="linyer-tab-link{sv_aktiv}">sv.</a>
            </div>
        </div>
    </div>
'''


def projektseite(nr, lang, text, bilder):
    t = TEXTE[lang]
    name = NAMEN[lang][nr]
    pfad = projekt_pfad(nr, lang)
    tiefe = pfad.count('/')
    hoch = '../' * tiefe
    de_url, sv_url = SITE + projekt_pfad(nr, 'de'), SITE + projekt_pfad(nr, 'sv')
    eigen = de_url if lang == 'de' else sv_url

    z = zeilen(text)
    untertitel = z[1] if len(z) > 1 else ''
    ort = feld(text, t['ort'])
    status = feld(text, t['status'])
    beschr = ' '.join(x for x in [untertitel + '.' if untertitel else '',
                                  ort + '.' if ort else '', status + '.' if status else '',
                                  t['von']] if x)
    titel = f'{nr} {name}' + (f', {ort.split(",")[0]}' if ort else '') + \
            (' – LINYER Architektur' if lang == 'de' else ' – LINYER Arkitektur')

    bild_urls, bild_html = [], []
    for src, alt in bilder:
        stamm = os.path.splitext(os.path.basename(src))[0]
        original = original_zu(stamm)
        if not original:
            continue
        p, w, h = webp_fuer(original)
        bild_urls.append(SITE + p)
        bild_html.append(f'            <img src="{hoch}{p}" width="{w}" height="{h}" alt="{html.escape(alt)}" '
                         f'loading="lazy" decoding="async">')
    if bild_html:
        bild_html[0] = bild_html[0].replace(' loading="lazy"', '')

    ld = {
        '@context': 'https://schema.org', '@type': 'CreativeWork',
        'name': f'{nr} {name}', 'description': beschr, 'url': eigen, 'inLanguage': lang,
        'image': bild_urls[:5],
        'creator': {'@type': 'Organization', '@id': SITE + '#organisation', 'name': 'LINYER', 'url': SITE},
    }
    if ort:
        ld['locationCreated'] = {'@type': 'Place', 'name': ort}

    # Text: erste Zeile als Überschrift
    teile = re.split(r'<br\s*/?>', text, maxsplit=1)
    rest = teile[1].strip() if len(teile) > 1 else ''
    andere = projekt_pfad(nr, 'sv' if lang == 'de' else 'de')
    kopf = KOPF.format(
        start=hoch if lang == 'de' else '../',
        projekte=t['projekte'],
        de_link=('' if lang == 'de' else '../../') + (os.path.basename(pfad) if lang == 'de' else andere),
        sv_link=('../' + andere if lang == 'de' else os.path.basename(pfad)),
        de_aktiv=' active-lang' if lang == 'de' else '',
        sv_aktiv=' active-lang' if lang == 'sv' else '')
    seo = seo_block(lang, titel, beschr, eigen, de_url, sv_url, ld)
    return pfad, f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
    <meta charset="utf-8"/>
    <meta content="width=device-width, initial-scale=1" name="viewport"/>
{seo}    <link rel="stylesheet" href="{hoch}index.css">
</head>
<body class="projekt-page">
<!-- Diese Seite wird von _tools/bygg.py aus index.html erzeugt. Änderungen am Text bitte dort machen. -->
{kopf}
    <main class="projekt-container">
        <article class="projekt-text">
            <h1>{html.escape(zeilen(text)[0])}</h1>
            {rest}
            <p><a href="{('../' if lang == 'de' else '../')}index.html">{t['zurueck']}</a></p>
        </article>
        <div class="projekt-bilder">
{chr(10).join(bild_html)}
        </div>
    </main>
</body>
</html>
'''


# ---------------------------------------------------------------- Hauptablauf
def main():
    seiten = {}
    for seite in ('index.html', 'contact.html'):
        s = open(seite, encoding='utf-8').read()
        if 'SEO:START' not in s:
            sys.exit(f'{seite}: SEO-Markierung fehlt')
        s = bilder_umstellen(s)
        for lang in ('de', 'sv'):
            for nr in NAMEN[lang]:
                s = s.replace('{{PROJ_%s_%s}}' % (lang.upper(), nr), projekt_pfad(nr, lang))
        seiten[seite] = s

    projekte, bilder = projekte_lesen(seiten['index.html'])
    urls = []
    for seite, s in seiten.items():
        art = 'index' if seite == 'index.html' else 'contact'
        pfad_de = '' if seite == 'index.html' else seite
        de_url, sv_url = SITE + pfad_de, SITE + 'sv/' + pfad_de
        for lang in ('de', 'sv'):
            t = TEXTE[lang]
            extra = projekt_map(lang, lang == 'sv') if seite == 'index.html' else ''
            block = seo_block(lang, t[art + '_title'], t[art + '_desc'],
                              de_url if lang == 'de' else sv_url, de_url, sv_url, organisation(lang), extra)
            if lang == 'de':
                neu = setze_seo(s, block)
                open(seite, 'w', encoding='utf-8').write(neu)
            else:
                os.makedirs('sv', exist_ok=True)
                neu = nach_sv(setze_seo(s, block), seite)
                open('sv/' + seite, 'w', encoding='utf-8').write(neu)
        urls += [de_url, sv_url]

    for nr in NAMEN['de']:
        if nr not in projekte:
            print('Kein Projekttext für', nr)
            continue
        for lang in ('de', 'sv'):
            pfad, inhalt = projektseite(nr, lang, projekte[nr][lang], bilder.get(nr, []))
            os.makedirs(os.path.dirname(pfad), exist_ok=True)
            open(pfad, 'w', encoding='utf-8').write(inhalt)
            urls.append(SITE + pfad)

    with open('sitemap.xml', 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in urls:
            f.write(f'  <url>\n    <loc>{u}</loc>\n    <lastmod>{HEUTE}</lastmod>\n  </url>\n')
        f.write('</urlset>\n')
    with open('robots.txt', 'w', encoding='utf-8') as f:
        f.write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n')
    print(f'Fertig: {len(urls)} Seiten in der Sitemap.')


if __name__ == '__main__':
    main()
