"""Tests de l'enregistrement : ancienne base et correction d'une fiche."""
import sqlite3

import database


def test_ancienne_base_completee_puis_fiche_corrigee(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "CHEMIN", tmp_path / "test.db")
    anciennes = [n for n in database.COLONNES if n not in ("depuis_quand_appetit", "autres_boissons")]
    con = sqlite3.connect(database.CHEMIN)
    champs = ", ".join(f"{n} {database.COLONNES[n]}" for n in anciennes)
    con.execute(f"CREATE TABLE fiches (id INTEGER PRIMARY KEY, {champs}, UNIQUE (dossier, date_visite))")
    con.execute(
        "INSERT INTO fiches (nom, date_naissance, dossier, date_visite) "
        "VALUES ('A', '1950-01-01', 'X', '2026-11-25')"
    )
    con.commit()
    con.close()

    fiche = database.lire_fiches()[0]
    assert fiche["nom"] == "A" and fiche["autres_boissons"] is None

    database.modifier_fiche(fiche["id"], {**fiche, "autres_boissons": "thé"})
    fiches = database.lire_fiches()
    assert len(fiches) == 1 and fiches[0]["autres_boissons"] == "thé"
