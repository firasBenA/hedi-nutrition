"""Enregistrement et lecture des fiches dans SQLite.

Une réponse inconnue est enregistrée comme NULL, jamais comme zéro.
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

CHEMIN = Path(__file__).parent / "fiches.db"

COLONNES = {
    # 1. Patient
    "nom": "TEXT NOT NULL",
    "date_naissance": "TEXT NOT NULL",
    "dossier": "TEXT NOT NULL",
    "vit_avec": "TEXT",
    "date_visite": "TEXT NOT NULL",
    # 2. Corps
    "taille_cm": "REAL",
    "poids_kg": "REAL",
    "poids_6_mois_kg": "REAL",
    "perte_non_voulue": "TEXT",
    # 3. Alimentation
    "repas_par_jour": "INTEGER",
    "appetit": "TEXT",
    "depuis_quand_appetit": "TEXT",
    "oeufs_semaine": "INTEGER",
    "viande_semaine": "INTEGER",
    "poisson_semaine": "INTEGER",
    "legumineuses_semaine": "INTEGER",
    "produits_laitiers": "TEXT",
    "verres_eau_jour": "INTEGER",
    "autres_boissons": "TEXT",
    "probleme_macher": "TEXT",
    "detail_macher": "TEXT",
    "complements": "TEXT",
    # 4. Activité et santé
    "marche": "TEXT",
    "chute_6_mois": "TEXT",
    "nombre_chutes": "INTEGER",
    "semelle": "TEXT",
    "medicaments": "TEXT",
    "sorties": "TEXT",
    "rapport_adn": "TEXT",
}


class FicheExistante(Exception):
    """Une fiche existe déjà pour ce dossier à cette date."""


def connecter():
    con = sqlite3.connect(CHEMIN)
    con.row_factory = sqlite3.Row
    champs = ", ".join(f"{nom} {type_}" for nom, type_ in COLONNES.items())
    con.execute(
        "CREATE TABLE IF NOT EXISTS fiches ("
        f"id INTEGER PRIMARY KEY, {champs}, UNIQUE (dossier, date_visite))"
    )
    # Ajoute aux anciennes bases les colonnes créées depuis, sans toucher aux fiches.
    existantes = {ligne["name"] for ligne in con.execute("PRAGMA table_info(fiches)")}
    for nom, type_ in COLONNES.items():
        if nom not in existantes:
            con.execute(f"ALTER TABLE fiches ADD COLUMN {nom} {type_}")
    con.execute(
        "CREATE TABLE IF NOT EXISTS decisions ("
        "fiche_id INTEGER PRIMARY KEY REFERENCES fiches (id), contenu TEXT NOT NULL)"
    )
    return con


def enregistrer_fiche(fiche):
    noms = ", ".join(COLONNES)
    valeurs = ", ".join(f":{nom}" for nom in COLONNES)
    with closing(connecter()) as con:
        try:
            with con:
                con.execute(f"INSERT INTO fiches ({noms}) VALUES ({valeurs})", fiche)
        except sqlite3.IntegrityError as erreur:
            if "UNIQUE" in str(erreur):
                raise FicheExistante from erreur
            raise


def modifier_fiche(fiche_id, fiche):
    """Remplace les réponses d'une fiche existante."""
    champs = ", ".join(f"{nom} = :{nom}" for nom in COLONNES)
    with closing(connecter()) as con:
        try:
            with con:
                con.execute(f"UPDATE fiches SET {champs} WHERE id = :id", {**fiche, "id": fiche_id})
        except sqlite3.IntegrityError as erreur:
            if "UNIQUE" in str(erreur):
                raise FicheExistante from erreur
            raise


def lire_fiches():
    with closing(connecter()) as con:
        lignes = con.execute("SELECT * FROM fiches ORDER BY date_visite DESC, id DESC")
        return [dict(ligne) for ligne in lignes]


def enregistrer_decision(fiche_id, contenu):
    """Enregistre la décision du diététicien. Une nouvelle décision remplace l'ancienne."""
    with closing(connecter()) as con, con:
        con.execute(
            "INSERT OR REPLACE INTO decisions (fiche_id, contenu) VALUES (?, ?)",
            (fiche_id, json.dumps(contenu, ensure_ascii=False)),
        )


def lire_decisions():
    with closing(connecter()) as con:
        lignes = con.execute("SELECT fiche_id, contenu FROM decisions")
        return {ligne["fiche_id"]: json.loads(ligne["contenu"]) for ligne in lignes}
