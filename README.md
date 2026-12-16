# Fisicatecnica.org – sito Jekyll

Sito statico di www.fisicatecnica.org (Associazione della Fisica Tecnica Italiana), ricostruito in Jekyll a
partire da quello WordPress (tema Techza + Elementor). Gli articoli si scrivono dal pannello **/admin/**
(Decap CMS): gli autori scrivono, la redazione approva e pubblica.
La copia di riferimento del sito vecchio è in `_riferimento/` (esclusa da git e dalla build): risposte
dell'API REST, sitemap, HTML delle pagine principali, CSS del tema.

## Provarlo in locale

```bash
bundle install
bundle exec jekyll serve --port 4014 --livereload   # http://127.0.0.1:4014
```

Pannello degli articoli in locale (scrive nel repo sul disco, con bozze su branch come online):

```bash
PORT=8082 MODE=git npx decap-server   # poi http://localhost:4014/admin/ → Accedi
```

Controlli prima di pubblicare:

```bash
JEKYLL_ENV=production bundle exec jekyll build
python3 tools/check_links.py    # link e immagini interni mancanti in _site/
```

## Dove si modifica cosa

| Cosa | Dove |
|---|---|
| Articoli | `_posts/` (meglio dal pannello `/admin/`); indirizzo = `/<slug>/` come su WordPress |
| Menu, email del piè di pagina | `_config.yml` (`menu`, `email`) |
| Presidente, vicepresidenti, consiglio | `_data/organigramma.yml` + foto 150×150 |
| Consigli precedenti | `_data/consigli-precedenti.yml` |
| Pagine di sezione (elenchi per categoria) | `assemblea.html`, `congressi.html`, `borse-di-studio.html` (Posizioni aperte), `premi.html`, `scuole.html`, `blog.html` (News, tutti) |
| Pagine di testo | `associazione.html`, `chi-siamo.html`, `statuto.html`, `iscrizione.html`, `macroaree-geografiche.html`, `soci-onorari.html` |
| Aspetto | `assets/css/main.css` (colori in `:root`, quelli del tema originale) |
| Pannello degli articoli | `admin/config.yml` (campi, categorie), `admin/index.html` (anteprima) |
| Redirect dai vecchi indirizzi | `nginx.conf` |

## Articoli dal pannello (Decap CMS)

- `publish_mode: editorial_workflow`: ogni articolo nuovo o modificato è un branch `cms/articoli/<slug>` +
  una pull request. Stati: Bozza → In revisione → Pronto. "Pubblica" fa il merge su `main` = deploy.
- Gli autori entrano con un account GitHub (collaboratori del repo con ruolo Write). Protezione di `main`:
  pull request obbligatoria e merge consentito solo a `francescolv` e `gianpaolotronca` (amministratori
  del repo, che possono anche fare push diretti): gli autori scrivono, il loro "Pubblica" fallisce.
- Login GitHub tramite il servizio OAuth condiviso `https://cms-auth.sintab.it` (repo `Sintab-srl/cms-oauth`,
  app Coolify `cms-oauth`) e l'OAuth App "Sintab CMS" dell'organizzazione; `base_url` in `admin/config.yml`.
- File caricati dal pannello: `assets/uploads/`. Campo "Allegati" per i PDF (elenco "Documenti" in fondo).
- Il testo degli articoli non passa da Liquid (`render_with_liquid: false`): `{{ }}` scritti dagli autori
  restano testo.
- Date: il pannello salva con il fuso (`+0100`/`+0200`); gli articoli importati sono in UTC (`+0000`),
  come li salvava WordPress.

## Pubblicazione

Coolify (build pack **Dockerfile**, porta **80**), come gli altri siti di `siti-jekyll`: a ogni push su `main`
ricostruisce l'immagine (Jekyll → nginx). **Non ancora messo online**: il sito vivo è ancora il WordPress
`wp-fisicatecnica-app` sul server Sintab.

## Cose da sapere

- **Importazione**: `tools/importa.py` (una tantum, serve un venv con beautifulsoup4, lxml, markdownify,
  pyyaml). Articoli dall'API REST convertiti in Markdown; immagini e PDF scaricati con **gli stessi percorsi**
  (`/wp-content/uploads/…`, ~140 MB di cui 81 MB di PDF) perché i PDF sono linkati anche da fuori. Immagini
  ridotte a 1600 px di lato lungo.
- **Contenuti della demo del tema tolti** (301 → home): pagine pricing, faq, about, portfolio, shop, header e
  footer del tema, tag (Crypto, NFT…), schede `/team/…` (301 → organigramma; 4 erano persone finte).
- **Contatti**: la pagina `/contact/` era quella della demo (telefono e email finti, form): 301 → Chi siamo.
  L'unica email del sito è quella del piè di pagina.
- **Elenchi per sezione**: su WordPress mostravano solo gli ultimi 8–12 articoli; ora tutti.
- 13 articoli erano solo in "Uncategorized": compaiono in News e in home, non nelle sezioni.
- Articolo `/𝗗𝗜𝗜𝟰𝗘𝗧-…/` (titolo in caratteri grassetto Unicode): nuovo indirizzo `/diii4et-2026-phd-school/`,
  301 dal vecchio.
- Link corretti rispetto all'originale: un link a `/congressi/resoconto-del-convegno-…` (404) e un riquadro
  "embed" della pagina Iscrizione dentro un articolo.
- Font Cabin (titoli) e Inter (testo) ospitati in `assets/fonts/`, niente Google Fonts.
