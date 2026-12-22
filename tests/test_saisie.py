"""Tests de la saisie : virgule, limites, numéro de dossier."""
from pipeline import lire_pas
from saisie import NOMBRES, convertir, normaliser_dossier


def saisie(**valeurs):
    fiche = {**dict.fromkeys(NOMBRES), **valeurs}
    return fiche, convertir(fiche)


def test_la_virgule_est_acceptee():
    fiche, erreurs = saisie(poids_kg="68,5", taille_cm="172", repas_par_jour="2")
    assert erreurs == []
    assert (fiche["poids_kg"], fiche["taille_cm"], fiche["repas_par_jour"]) == (68.5, 172.0, 2)


def test_saisies_refusees_avec_un_message():
    for valeurs in ({"poids_kg": "685"}, {"taille_cm": "17"}, {"repas_par_jour": "2,5"},
                    {"poids_kg": "soixante"}, {"taille_cm": "100", "poids_kg": "300"}):
        assert len(saisie(**valeurs)[1]) == 1, valeurs


def test_numero_de_dossier():
    for texte in ("zfc-0417", "ZFC 0417", " zfc0417 "):
        assert normaliser_dossier(texte) == "ZFC-0417"
        assert lire_pas(texte) is not None
