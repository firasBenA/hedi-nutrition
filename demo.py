"""Fiche fictive de Hédi, ajoutée seulement si la base est vide (démonstration en ligne)."""
from database import COLONNES, enregistrer_fiche, lire_fiches

FICHE_HEDI = {
    **dict.fromkeys(COLONNES),
    "nom": "Hédi Mansour", "date_naissance": "1955-03-14", "dossier": "ZFC-0417",
    "vit_avec": "ma fille", "date_visite": "2026-11-25",
    "taille_cm": 172.0, "poids_kg": 68.0, "poids_6_mois_kg": 74.0, "perte_non_voulue": "Oui",
    "repas_par_jour": 2, "appetit": "Moins qu'avant",
    "oeufs_semaine": 2, "viande_semaine": 1, "poisson_semaine": 0, "legumineuses_semaine": 3,
    "produits_laitiers": "1 yaourt", "verres_eau_jour": 3,
    "probleme_macher": "Oui", "detail_macher": "dentier douloureux", "complements": "aucun",
    "marche": "marche moins depuis la chute d'octobre", "chute_6_mois": "Oui", "nombre_chutes": 1,
    "semelle": "Oui", "medicaments": "médicament pour la tension", "sorties": "sort rarement",
    "rapport_adn": "Oui",
}


def charger_demo():
    if not lire_fiches():
        enregistrer_fiche(FICHE_HEDI)
