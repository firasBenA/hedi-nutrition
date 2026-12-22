"""Lecture du CSV des pas : jours valides, référence, 14 jours avant la visite."""
from pathlib import Path

import pandas as pd

from saisie import normaliser_dossier

DONNEES = Path(__file__).parent / "data"
FICHIERS = {"ZFC-0417": "hedi_daily_steps.csv"}  # un fichier de pas par dossier

HEURES_MIN = 8            # un jour compte si la semelle est portée au moins 8 h
JOURS_REFERENCE = 30      # la référence est prise sur les 30 premiers jours
MIN_JOURS_REFERENCE = 14  # jours valides nécessaires pour la référence
JOURS_RECENTS = 14        # période observée avant la visite (jour de visite inclus)
MIN_JOURS_RECENTS = 7     # jours valides nécessaires sur cette période


def lire_pas(dossier):
    """Renvoie les données de pas du dossier, ou None s'il n'y en a pas."""
    fichier = FICHIERS.get(normaliser_dossier(dossier))
    if fichier is None:
        return None
    return pd.read_csv(DONNEES / fichier, parse_dates=["date"])


def resumer_pas(pas, date_visite):
    """Compare les pas récents à la référence du patient.

    Les jours non portés ou trop courts sont ignorés, jamais comptés comme zéro.
    Renvoie None s'il n'y a pas assez de jours valides pour comparer.
    """
    if pas is None or pas.empty:
        return None
    visite = pd.Timestamp(date_visite)
    fin_reference = pas["date"].min() + pd.Timedelta(days=JOURS_REFERENCE - 1)
    debut_recent = visite - pd.Timedelta(days=JOURS_RECENTS - 1)
    if debut_recent <= fin_reference:
        return None  # la période récente chevauche la référence

    valides = pas[(pas["insole_worn_h"] >= HEURES_MIN) & pas["steps"].notna()]
    reference = valides.loc[valides["date"] <= fin_reference, "steps"]
    recents = valides.loc[valides["date"].between(debut_recent, visite), "steps"]
    if len(reference) < MIN_JOURS_REFERENCE or len(recents) < MIN_JOURS_RECENTS:
        return None

    return {
        "reference": float(reference.mean()),
        "recent": float(recents.mean()),
        "ratio": float(recents.mean() / reference.mean()),
        "jours_reference": len(reference),
        "jours_recents": len(recents),
    }


def compter_chutes(pas, date_visite):
    """Chutes notées dans le CSV des 6 mois avant la visite, ou None sans données."""
    if pas is None:
        return None
    visite = pd.Timestamp(date_visite)
    periode = pas["date"].between(visite - pd.DateOffset(months=6), visite)
    if not periode.any():
        return None
    return int(pas.loc[periode, "event"].fillna("").str.contains("fall", case=False).sum())
