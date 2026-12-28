"""Tests des 3 règles et du calcul des pas."""
import pandas as pd

from pipeline import compter_chutes, lire_pas, resumer_pas
from rules import (NON_EVALUE, PAS_DE_SIGNAL, SIGNAL, a_verifier, regle_alimentation,
                   regle_mobilite, regle_poids, verifier_coherence)


def fiche(**changements):
    """Un patient sans problème, que chaque test modifie."""
    base = {
        "date_naissance": "1955-03-14", "date_visite": "2026-11-25",
        "taille_cm": 172.0, "poids_kg": 74.0, "poids_6_mois_kg": 74.0,
        "perte_non_voulue": "Non", "appetit": "Normal", "probleme_macher": "Non",
        "repas_par_jour": 3, "chute_6_mois": "Non", "nombre_chutes": None,
        "oeufs_semaine": 3, "viande_semaine": 2, "poisson_semaine": 1, "legumineuses_semaine": 2,
    }
    return {**base, **changements}


def resume(ratio):
    return {"ratio": ratio, "recent": 5000 * ratio, "reference": 5000}


def test_patient_sans_probleme():
    assert regle_poids(fiche())["statut"] == PAS_DE_SIGNAL
    assert regle_alimentation(fiche())["statut"] == PAS_DE_SIGNAL
    assert regle_mobilite(fiche(), resume(1.0))["statut"] == PAS_DE_SIGNAL


def test_perte_de_5_pour_cent_pile_ne_signale_pas():
    cas = fiche(poids_6_mois_kg=80.0, poids_kg=76.0, perte_non_voulue="Oui")
    assert regle_poids(cas)["statut"] == PAS_DE_SIGNAL
    assert regle_poids({**cas, "poids_kg": 75.9})["statut"] == SIGNAL


def test_perte_voulue_ne_signale_pas():
    cas = fiche(poids_6_mois_kg=90.0, poids_kg=80.0, perte_non_voulue="Non")
    assert regle_poids(cas)["statut"] == PAS_DE_SIGNAL


def test_imc_22_et_age():
    cas = fiche(taille_cm=200.0, poids_kg=88.0, poids_6_mois_kg=88.0)
    assert regle_poids(cas)["statut"] == PAS_DE_SIGNAL
    assert regle_poids({**cas, "poids_kg": 87.9})["statut"] == SIGNAL
    plus_jeune = {**cas, "poids_kg": 80.0, "poids_6_mois_kg": 80.0, "date_naissance": "1956-11-26"}
    assert regle_poids(plus_jeune)["statut"] == PAS_DE_SIGNAL  # 69 ans


def test_donnee_absente_donne_non_evalue():
    assert regle_poids(fiche(poids_kg=None))["statut"] == NON_EVALUE
    assert regle_alimentation(fiche(appetit=None))["statut"] == NON_EVALUE
    assert regle_mobilite(fiche(), None)["statut"] == NON_EVALUE


def test_un_probleme_connu_signale_meme_si_le_reste_manque():
    assert regle_alimentation(fiche(appetit=None, probleme_macher="Oui"))["statut"] == SIGNAL
    assert regle_mobilite(fiche(chute_6_mois="Oui"), None)["statut"] == SIGNAL


def test_seuil_des_pas():
    assert regle_mobilite(fiche(), resume(0.70))["statut"] == PAS_DE_SIGNAL
    assert regle_mobilite(fiche(), resume(0.699))["statut"] == SIGNAL


def test_jours_non_portes_ignores():
    dates = pd.date_range("2026-09-01", "2026-10-31")
    pas = pd.DataFrame({"date": dates, "insole_worn_h": 12.0, "steps": 4000.0})
    pas.loc[pas.index[-3:], ["insole_worn_h", "steps"]] = [0, None]
    pas.loc[pas.index[-4], ["insole_worn_h", "steps"]] = [3, 500]
    assert resumer_pas(pas, "2026-10-31")["ratio"] == 1.0
    assert resumer_pas(pas, "2026-09-30") is None  # chevauche la référence


def test_donnees_de_hedi():
    bilan = resumer_pas(lire_pas("ZFC-0417"), "2026-11-25")
    assert round(bilan["reference"]) == 4657
    assert round(bilan["recent"]) == 2890
    assert bilan["jours_recents"] == 13


def test_duree_de_la_baisse_d_appetit():
    cas = fiche(appetit="Moins qu'avant", depuis_quand_appetit="2 semaines ou plus")
    assert "depuis 2 semaines ou plus" in regle_alimentation(cas)["raison"]
    assert "durée inconnue" in regle_alimentation(fiche(appetit="Moins qu'avant"))["raison"]


def test_pistes_adaptees_a_la_fiche():
    sans_douleur = a_verifier("Alimentation", fiche(appetit="Moins qu'avant"))
    assert "Orienter vers le dentiste" not in sans_douleur
    assert "Orienter vers le dentiste" in a_verifier("Alimentation", fiche(probleme_macher="Oui"))
    assert not any("chute" in p for p in a_verifier("Mobilité", fiche()))


def test_coherence_entre_fiche_et_csv():
    chutes = compter_chutes(lire_pas("ZFC-0417"), "2026-11-25")
    assert chutes == 1
    cas = fiche(chute_6_mois="Oui", nombre_chutes=1)
    assert verifier_coherence(cas, chutes) == []
    assert "2 dans la fiche, 1 dans le CSV" in verifier_coherence({**cas, "nombre_chutes": 2}, chutes)[0]
    assert verifier_coherence(fiche(), chutes)  # « Non », mais une chute dans le CSV
    assert verifier_coherence(fiche(), None) == []  # sans CSV, rien à comparer


def test_la_fiche_de_demonstration_declenche_les_3_signaux():
    from demo import FICHE_HEDI
    from rules import evaluer

    resultats = evaluer(FICHE_HEDI, resumer_pas(lire_pas("ZFC-0417"), "2026-11-25"))
    assert [r["statut"] for r in resultats] == [SIGNAL] * 3


def test_sans_proteines_signale_meme_si_appetit_et_mastication_vont_bien():
    zero = fiche(oeufs_semaine=0, viande_semaine=0, poisson_semaine=0, legumineuses_semaine=0)
    assert regle_alimentation(zero)["statut"] == SIGNAL
    assert any("protéines" in p for p in a_verifier("Alimentation", zero))


def test_seuil_des_proteines():
    sept = fiche(oeufs_semaine=3, viande_semaine=2, poisson_semaine=0, legumineuses_semaine=2)
    assert regle_alimentation(sept)["statut"] == PAS_DE_SIGNAL
    assert regle_alimentation({**sept, "legumineuses_semaine": 1})["statut"] == SIGNAL


def test_proteines_incompletes():
    assert regle_alimentation(fiche(viande_semaine=None, oeufs_semaine=0))["statut"] == NON_EVALUE
    assert regle_alimentation(fiche(viande_semaine=None, oeufs_semaine=7))["statut"] == PAS_DE_SIGNAL
