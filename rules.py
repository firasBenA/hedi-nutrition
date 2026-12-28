"""Les 3 règles : poids, alimentation, mobilité (mission 3).

Chaque règle répond « signal », « pas de signal » ou « non évalué », avec sa raison.
L'application propose, le diététicien décide.
"""
from datetime import date

SIGNAL = "signal"
PAS_DE_SIGNAL = "pas de signal"
NON_EVALUE = "non évalué"

PERTE_MAX_POURCENT = 5  # perte non voulue en 6 mois (critère GLIM)
IMC_MIN = 22            # à partir de 70 ans (critère GLIM)
AGE_SENIOR = 70
SEUIL_PAS = 0.70        # choix personnel, sans source
PROTEINES_MIN = 7       # prises par semaine ; seuil provisoire, à valider
CHAMPS_PROTEINES = ("oeufs_semaine", "viande_semaine", "poisson_semaine", "legumineuses_semaine")


def _resultat(regle, statut, raisons):
    return {"regle": regle, "statut": statut, "raison": " ; ".join(raisons)}


def _nombre(valeur):
    return f"{valeur:.1f}".replace(".", ",")


def age_a_la_visite(fiche):
    naissance = date.fromisoformat(fiche["date_naissance"])
    visite = date.fromisoformat(fiche["date_visite"])
    return visite.year - naissance.year - (
        (visite.month, visite.day) < (naissance.month, naissance.day)
    )


def regle_poids(fiche):
    signaux, inconnus, informations = [], [], []
    taille = fiche.get("taille_cm")
    poids = fiche.get("poids_kg")
    avant = fiche.get("poids_6_mois_kg")
    non_voulue = fiche.get("perte_non_voulue")

    if non_voulue != "Non":
        if poids is None or avant is None:
            inconnus.append("poids actuel ou ancien inconnu")
        else:
            # Comparaison sur la valeur non arrondie.
            perte = (avant - poids) * 100 / avant
            if perte > PERTE_MAX_POURCENT:
                detail = "" if non_voulue == "Oui" else " (non voulue ? à confirmer)"
                signaux.append(f"perte de {_nombre(perte)} % en 6 mois{detail}")
            elif perte > 0:
                informations.append(f"perte de {_nombre(perte)} % en 6 mois")
            else:
                informations.append("pas de perte de poids")
    else:
        informations.append("pas de perte non voulue déclarée")

    age = age_a_la_visite(fiche)
    if age >= AGE_SENIOR:
        if poids is None or taille is None:
            inconnus.append("IMC impossible à calculer")
        else:
            imc = poids / (taille / 100) ** 2
            if imc < IMC_MIN:
                signaux.append(f"IMC {_nombre(imc)} sous {IMC_MIN} à {age} ans")
            else:
                informations.append(f"IMC {_nombre(imc)}")

    if signaux:
        return _resultat("Poids", SIGNAL, signaux)
    if inconnus:
        return _resultat("Poids", NON_EVALUE, inconnus)
    return _resultat("Poids", PAS_DE_SIGNAL, informations)


def total_proteines(fiche):
    """(prises connues par semaine, True si les 4 réponses sont remplies)."""
    valeurs = [fiche.get(champ) for champ in CHAMPS_PROTEINES]
    return sum(v for v in valeurs if v is not None), None not in valeurs


def regle_alimentation(fiche):
    appetit = fiche.get("appetit")
    macher = fiche.get("probleme_macher")
    signaux, inconnus = [], []

    if appetit == "Moins qu'avant":
        depuis = {
            "Moins de 2 semaines": " depuis moins de 2 semaines",
            "2 semaines ou plus": " depuis 2 semaines ou plus",
        }.get(fiche.get("depuis_quand_appetit"), " (durée inconnue)")
        signaux.append("appétit diminué" + depuis)
    elif appetit is None:
        inconnus.append("appétit inconnu")
    if macher == "Oui":
        detail = fiche.get("detail_macher")
        signaux.append("problème pour mâcher" + (f" ({detail})" if detail else ""))
    elif macher is None:
        inconnus.append("mastication inconnue")
    total, complet = total_proteines(fiche)
    if total < PROTEINES_MIN:
        # Avec une réponse manquante, le vrai total peut dépasser le seuil.
        if complet:
            signaux.append(f"protéines {total} fois par semaine (moins de {PROTEINES_MIN})")
        else:
            inconnus.append("protéines : réponses incomplètes")

    repas = fiche.get("repas_par_jour")
    contexte = [] if repas is None else [f"{repas} repas par jour"]
    if signaux:
        return _resultat("Alimentation", SIGNAL, signaux + contexte)
    if inconnus:
        return _resultat("Alimentation", NON_EVALUE, inconnus + contexte)
    return _resultat("Alimentation", PAS_DE_SIGNAL, ["appétit normal, mastication sans problème, protéines suffisantes en fréquence"] + contexte)


def regle_mobilite(fiche, resume_pas):
    """resume_pas vient de pipeline.resumer_pas, ou vaut None."""
    chute = fiche.get("chute_6_mois")
    nombre = fiche.get("nombre_chutes")
    signaux, inconnus, informations = [], [], []

    if chute == "Oui" or (nombre or 0) > 0:
        signaux.append(f"{nombre} chute(s) en 6 mois" if nombre else "chute dans les 6 mois")
    elif chute is None:
        inconnus.append("chute inconnue")
    else:
        informations.append("pas de chute")

    if resume_pas is None:
        inconnus.append("nombre de pas non évalué : pas de données de semelle exploitables pour ce dossier")
    else:
        texte = (
            f"pas à {resume_pas['ratio'] * 100:.0f} % de la référence "
            f"({resume_pas['recent']:.0f} contre {resume_pas['reference']:.0f})"
        )
        (signaux if resume_pas["ratio"] < SEUIL_PAS else informations).append(texte)

    if signaux:
        return _resultat("Mobilité", SIGNAL, signaux)
    if inconnus:
        return _resultat("Mobilité", NON_EVALUE, inconnus + informations)
    return _resultat("Mobilité", PAS_DE_SIGNAL, informations)


def verifier_coherence(fiche, chutes_csv=None):
    """Réponses qui se contredisent. Ce ne sont pas des signaux : à vérifier avec le patient."""
    alertes = []
    declarees = fiche.get("nombre_chutes")
    if fiche.get("chute_6_mois") == "Non":
        declarees = 0
    if chutes_csv is not None:
        if declarees is not None and declarees != chutes_csv:
            alertes.append(f"Chutes : {declarees} dans la fiche, {chutes_csv} dans le CSV de la semelle.")
        if fiche.get("semelle") == "Non":
            alertes.append("La fiche indique « pas de semelle », mais des données de pas existent.")

    poids, avant = fiche.get("poids_kg"), fiche.get("poids_6_mois_kg")
    if fiche.get("perte_non_voulue") == "Oui" and None not in (poids, avant) and poids >= avant:
        alertes.append("Perte de poids déclarée, mais le poids n'a pas baissé.")
    if None not in (poids, avant) and abs(poids - avant) > 0.3 * avant:
        alertes.append("Le poids a changé de plus de 30 % en 6 mois : vérifiez les deux valeurs.")
    return alertes


def a_verifier(regle, fiche):
    """Pistes proposées au diététicien pour un signal. Il coche ce qu'il retient."""
    if regle == "Poids":
        return [
            "Chercher la cause de la perte de poids",
            "Faire une évaluation de la dénutrition (MNA-SF)",
            "Contrôler le poids chaque semaine",
        ]
    if regle == "Alimentation":
        pistes = []
        if fiche.get("probleme_macher") == "Oui":
            pistes += ["Orienter vers le dentiste", "Adapter la texture des aliments"]
        if fiche.get("appetit") == "Moins qu'avant":
            if fiche.get("depuis_quand_appetit") is None:
                pistes.append("Demander depuis quand il mange moins")
            pistes.append("Enrichir les repas et proposer des collations")
        total, complet = total_proteines(fiche)
        if complet and total < PROTEINES_MIN:
            pistes.append("Estimer l'apport en protéines et vérifier la fonction rénale avec le médecin")
        return pistes + ["Faire le point sur les boissons de la journée"]
    pistes = []
    if fiche.get("chute_6_mois") == "Oui" or (fiche.get("nombre_chutes") or 0) > 0:
        pistes.append("Demander un avis médical après la chute (tension, médicaments)")
    return pistes + ["Faire un test de marche sur 4 m", "Demander ce qui limite la marche"]


def evaluer(fiche, resume_pas=None):
    return [regle_poids(fiche), regle_alimentation(fiche), regle_mobilite(fiche, resume_pas)]
