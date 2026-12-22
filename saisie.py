"""Lecture et contrôle de ce que le patient a tapé dans le formulaire."""
import re

# champ : (nom affiché, minimum, maximum, nombre entier ?)
NOMBRES = {
    "taille_cm": ("Taille (cm)", 100, 230, False),
    "poids_kg": ("Poids aujourd'hui (kg)", 25, 300, False),
    "poids_6_mois_kg": ("Poids il y a 6 mois (kg)", 25, 300, False),
    "repas_par_jour": ("Repas par jour", 0, 10, True),
    "oeufs_semaine": ("Œufs", 0, 50, True),
    "viande_semaine": ("Viande", 0, 50, True),
    "poisson_semaine": ("Poisson", 0, 50, True),
    "legumineuses_semaine": ("Lentilles, haricots, pois chiches", 0, 50, True),
    "verres_eau_jour": ("Verres d'eau par jour", 0, 30, True),
    "nombre_chutes": ("Nombre de chutes", 0, 100, True),
}
IMC_POSSIBLE = (10, 70)  # en dehors, la taille ou le poids est sûrement mal saisi


def convertir(fiche):
    """Remplace les textes saisis par des nombres. La virgule est acceptée.

    Renvoie la liste des erreurs, en français. Une valeur refusée devient None.
    """
    erreurs = []
    for champ, (libelle, minimum, maximum, entier) in NOMBRES.items():
        texte = fiche.get(champ)
        fiche[champ] = None
        if texte is None or not str(texte).strip():
            continue
        propre = str(texte).strip().replace(",", ".")
        if not re.fullmatch(r"\d+(\.\d+)?", propre):
            erreurs.append(f"{libelle} : « {texte} » n'est pas un nombre. Écrivez seulement des chiffres.")
            continue
        valeur = float(propre)
        if entier and not valeur.is_integer():
            erreurs.append(f"{libelle} : écrivez un nombre entier, sans virgule.")
        elif not minimum <= valeur <= maximum:
            erreurs.append(f"{libelle} : écrivez un nombre entre {minimum} et {maximum}.")
        else:
            fiche[champ] = int(valeur) if entier else valeur

    taille, poids = fiche["taille_cm"], fiche["poids_kg"]
    if taille and poids:
        imc = poids / (taille / 100) ** 2
        if not IMC_POSSIBLE[0] <= imc <= IMC_POSSIBLE[1]:
            erreurs.append("La taille et le poids ne vont pas ensemble. Vérifiez les deux.")
    return erreurs


def normaliser_dossier(dossier):
    """« zfc 0417 » et « ZFC0417 » deviennent « ZFC-0417 »."""
    if not dossier:
        return None
    propre = dossier.strip().upper()
    morceaux = re.fullmatch(r"([A-Z]+)[\s_-]*(\d+)", propre)
    return f"{morceaux[1]}-{morceaux[2]}" if morceaux else propre
