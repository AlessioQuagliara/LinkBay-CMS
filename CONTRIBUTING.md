# Contribuire

Grazie! LinkBay GEO è un micro-CMS piccolo di proposito: prima di proporre
una funzionalità chiediti se può restare sotto le ~5.000 righe di Python che
servono oggi.

## Setup da zero

```bash
git clone <repo> && cd linkbay-geo
cp .env.example .env                  # imposta SECRET_KEY
python3 -m venv venv && venv/bin/pip install -r requirements-dev.txt
docker compose up -d db
venv/bin/flask --app run.py init-db   # schema (solo dev; prod usa Alembic)
venv/bin/python run.py
```

## Regole del codice

- **Unica fonte di verità**: un fatto del sito esiste una volta sola in
  `sites.data` e viene renderizzato dai template di `app/geo/templates/`.
  Se aggiungi un campo, aggiungi (a) il modello Pydantic in `schema.py`,
  (b) il ramo in `render.py`, (c) l'input in `edit.html`, (d) la voce nel
  test di parità in `test_geo.py`.
- **Test prima di tutto**: `venv/bin/python -m pytest -q` deve essere verde.
  La parità HTML↔Markdown e l'assenza di `Set-Cookie` sui tenant sono
  contratti GEO, non dettagli implementativi.
- **Niente dipendenze pesanti**: il target è un VPS economico. Ogni nuova
  libreria va giustificata nel PR.
- I testi utente passano da Flask-Babel (`_()` / `lazy_gettext`); il
  template del sito pubblico è volutamente italiano-only nell'MVP — le
  stringhe della dashboard restano localizzate.
- CSS dei siti pubblici: si tocca `app/geo/templates/page.html.j2`, poi
  `./scripts/build_geo_css.sh` e si commita il `geo-<hash>.css` generato.
  La dashboard usa Tailwind/daisyUI via CDN: non toccarla a meno che non ci
  sia un motivo concreto.
- Migrazioni: mai modificare `0001_baseline`; aggiungi una revisione
  (`alembic revision -m "..."`) con autogenerate e relazionare nel PR.

## Stile

- Python: 4 spazi, type hints dove aiutano, commenti solo per il "perché".
- Messaggi di commit: imperativo, una riga di subject < 72 caratteri.
- Lingua del codice: commenti e messaggi in italiano/inglese secondo il
  file che modifichi (i moduli storici restano in italiano).

## Segnalare problemi di sicurezza

Apri una issue pubblica solo per problemi già risolti in release. Per tutto
il resto (vulnerabilità attive) scrivi in privato al maintainer (email nel
README). Non includere dati di produzione.
