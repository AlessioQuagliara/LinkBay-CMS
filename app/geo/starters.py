"""Starter template precompilati per categoria (``templates_data/*.json``).

Lo scopo è non far partire l'utente da un form vuoto: selezionando il tipo di
attività (step "Identità") il wizard offre il pulsante "Carica esempio", che
popola offerte, FAQ e orari con testi credibili della categoria. I dati sono
solo testo strutturato (campi del form): NESSUN caricamento di PDF o allegati,
così ogni fatto resta leggibile identico in HTML, Markdown e JSON-LD per i bot
AI (principio GEO #1).

I JSON qui non vengono salvati direttamente: passano per la normale validazione
Pydantic del form (``SiteData``) quando l'utente salva.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

_DATA_DIR = Path(__file__).parent / "templates_data"

# tipo Schema.org scelto nel wizard -> file starter della categoria
STARTER_BY_SCHEMA_TYPE: dict[str, str] = {
    "Restaurant": "restaurant",
    "CafeOrCoffeeShop": "restaurant",
    "Bakery": "restaurant",
    "HairSalon": "beauty",
    "BeautySalon": "beauty",
    "MedicalBusiness": "professional",
    "ProfessionalService": "professional",
    "ExerciseGym": "fitness",
    "LocalBusiness": "craftsman",
}


def starter_for_schema_type(schema_type: str | None) -> str | None:
    return STARTER_BY_SCHEMA_TYPE.get((schema_type or "").strip())


@lru_cache(maxsize=16)
def _load(key: str) -> dict | None:
    path = _DATA_DIR / f"{key}.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_starter(key: str | None) -> dict | None:
    """Dizionario dello starter per chiave (restaurant/beauty/...). None se la
    chiave non è valida o il file non c'è (mai percorso arbitrario)."""
    if not key or not re.fullmatch(r"[a-z][a-z0-9_]{0,30}", key):
        return None
    return _load(key)


def starter_labels() -> dict[str, str]:
    """schema_type -> etichetta categoria, per il pulsante nel form."""
    out: dict[str, str] = {}
    for st, key in STARTER_BY_SCHEMA_TYPE.items():
        data = load_starter(key)
        if data:
            out[st] = data.get("label") or key
    return out
