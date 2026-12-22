"""Page 1 : formulaire de la fiche patient (mission 1), saisie et correction."""
from datetime import date

import streamlit as st

from database import FicheExistante, enregistrer_fiche, lire_fiches, modifier_fiche
from saisie import convertir, normaliser_dossier

INCONNU = "Je ne sais pas"


# Fiche en cours de correction (choisie dans la vue clinicien), sinon vide.
# L'identifiant est aussi dans l'adresse, pour survivre à une actualisation (F5).
if "corriger_id" not in st.session_state and st.query_params.get("corriger", "").isdigit():
    st.session_state["corriger_id"] = int(st.query_params["corriger"])
id_corrige = st.session_state.get("corriger_id")
ancienne = next((f for f in lire_fiches() if f["id"] == id_corrige), {})
if ancienne:
    st.query_params["corriger"] = str(id_corrige)


def choix(question, champ, reponses=("Oui", "Non")):
    """Question à choix. « Je ne sais pas » ou aucune réponse donne None."""
    options = [*reponses, INCONNU]
    avant = ancienne.get(champ)
    index = options.index(avant) if avant in options else None
    reponse = st.radio(question, options, index=index, horizontal=True)
    return None if reponse == INCONNU else reponse


def nombre(question, champ):
    """Case libre : la virgule est acceptée, le contrôle se fait à l'enregistrement."""
    avant = ancienne.get(champ)
    valeur = "" if avant is None else f"{avant:g}".replace(".", ",")
    return st.text_input(question, value=valeur).strip() or None


def texte(question, champ):
    return st.text_input(question, value=ancienne.get(champ) or "").strip() or None


def jour(question, champ, defaut=None, **options):
    avant = ancienne.get(champ)
    valeur = date.fromisoformat(avant) if avant else defaut
    return st.date_input(question, value=valeur, format="DD/MM/YYYY", **options)


def trouver_erreurs(fiche):
    erreurs = []
    obligatoires = {
        "nom": "le nom",
        "date_naissance": "la date de naissance",
        "dossier": "le numéro de dossier",
        "date_visite": "la date de la visite",
    }
    manquants = [libelle for cle, libelle in obligatoires.items() if not fiche[cle]]
    if manquants:
        erreurs.append("Il manque : " + ", ".join(manquants) + ".")
    naissance, visite = fiche["date_naissance"], fiche["date_visite"]
    if naissance and visite and naissance >= visite:
        erreurs.append("La date de naissance doit être avant la date de la visite.")
    if visite and visite > date.today():
        erreurs.append("La date de la visite ne peut pas être dans le futur.")
    if fiche["chute_6_mois"] == "Non" and fiche["nombre_chutes"]:
        erreurs.append("Vous avez répondu « Non » pour la chute, mais indiqué un nombre de chutes.")
    if fiche["chute_6_mois"] == "Oui" and fiche["nombre_chutes"] == 0:
        erreurs.append("Vous avez répondu « Oui » pour la chute, mais indiqué 0 chute.")
    if fiche["appetit"] == "Normal" and fiche["depuis_quand_appetit"]:
        erreurs.append("Appétit « Normal » : ne répondez pas à « depuis quand ».")
    return erreurs


st.set_page_config(page_title="Fiche nutrition")
st.title("Fiche nutrition")
st.write("À remplir par le patient ou un proche. Si vous ne savez pas, laissez la case vide.")

# Changer le numéro du formulaire après un enregistrement le remet à vide.
numero = st.session_state.setdefault("numero_formulaire", 0)
if st.session_state.pop("enregistree", False):
    st.success("Merci, la fiche est enregistrée.")

if ancienne:
    st.warning(f"Correction de la fiche de {ancienne['nom']} ({ancienne['dossier']}).")
    if st.button("Annuler la correction"):
        del st.session_state["corriger_id"]
        st.query_params.clear()
        st.switch_page("pages/1_Clinicien.py")

with st.form(f"fiche_{numero}_{id_corrige}", enter_to_submit=False):
    fiche = {}

    st.header("1. Patient")
    fiche["nom"] = texte("Nom complet *", "nom")
    fiche["date_naissance"] = jour(
        "Date de naissance *", "date_naissance",
        min_value=date(1900, 1, 1), max_value=date.today(),
    )
    fiche["dossier"] = texte("Numéro de dossier *", "dossier")
    st.caption("Vous ne le connaissez pas ? Contactez le secrétariat : 00 000 000 (numéro fictif).")
    fiche["vit_avec"] = texte("Avec qui vivez-vous ?", "vit_avec")
    fiche["date_visite"] = jour("Date de la visite *", "date_visite", defaut=date.today())

    st.header("2. Corps")
    fiche["taille_cm"] = nombre("Taille (cm)", "taille_cm")
    fiche["poids_kg"] = nombre("Poids aujourd'hui (kg)", "poids_kg")
    fiche["poids_6_mois_kg"] = nombre("Poids il y a 6 mois (kg)", "poids_6_mois_kg")
    fiche["perte_non_voulue"] = choix("Avez-vous perdu du poids sans le vouloir ?", "perte_non_voulue")

    st.header("3. Alimentation")
    fiche["repas_par_jour"] = nombre("Repas par jour", "repas_par_jour")
    fiche["appetit"] = choix("Votre appétit", "appetit", ("Normal", "Moins qu'avant"))
    fiche["depuis_quand_appetit"] = choix(
        "Si vous mangez moins qu'avant, depuis quand ?", "depuis_quand_appetit",
        ("Moins de 2 semaines", "2 semaines ou plus"),
    )
    st.write("**Combien de fois par semaine mangez-vous :**")
    fiche["oeufs_semaine"] = nombre("Œufs", "oeufs_semaine")
    fiche["viande_semaine"] = nombre("Viande", "viande_semaine")
    fiche["poisson_semaine"] = nombre("Poisson", "poisson_semaine")
    fiche["legumineuses_semaine"] = nombre("Lentilles, haricots, pois chiches", "legumineuses_semaine")
    fiche["produits_laitiers"] = texte("Produits laitiers par jour (exemple : 1 yaourt)", "produits_laitiers")
    fiche["verres_eau_jour"] = nombre("Verres d'eau par jour", "verres_eau_jour")
    fiche["autres_boissons"] = texte(
        "Autres boissons par jour (thé, café, lait, soupe)", "autres_boissons"
    )
    fiche["probleme_macher"] = choix("Avez-vous des problèmes pour mâcher ?", "probleme_macher")
    fiche["detail_macher"] = texte("Si oui, lesquels ?", "detail_macher")
    fiche["complements"] = texte("Compléments alimentaires", "complements")

    st.header("4. Activité et santé")
    fiche["marche"] = texte("Comment marchez-vous en ce moment ?", "marche")
    fiche["chute_6_mois"] = choix("Êtes-vous tombé dans les 6 derniers mois ?", "chute_6_mois")
    fiche["nombre_chutes"] = nombre("Si oui, combien de fois ?", "nombre_chutes")
    fiche["semelle"] = choix("Utilisez-vous une semelle qui compte vos pas (semelle connectée) ?", "semelle")
    fiche["medicaments"] = texte("Médicaments", "medicaments")
    fiche["sorties"] = texte("Temps passé dehors, à la lumière du jour", "sorties")
    fiche["rapport_adn"] = choix("Avez-vous apporté un rapport ADN ?", "rapport_adn")

    envoye = st.form_submit_button(
        "Enregistrer la correction" if ancienne else "Enregistrer la fiche", type="primary"
    )

if envoye:
    fiche["dossier"] = normaliser_dossier(fiche["dossier"])
    erreurs = convertir(fiche) + trouver_erreurs(fiche)
    if erreurs:
        for erreur in erreurs:
            st.error(erreur)
    else:
        fiche["date_naissance"] = fiche["date_naissance"].isoformat()
        fiche["date_visite"] = fiche["date_visite"].isoformat()
        try:
            if ancienne:
                modifier_fiche(id_corrige, fiche)
            else:
                enregistrer_fiche(fiche)
        except FicheExistante:
            st.error("Une fiche existe déjà pour ce dossier à cette date.")
        else:
            st.session_state["numero_formulaire"] += 1
            if ancienne:
                del st.session_state["corriger_id"]
                st.query_params.clear()
                st.session_state["fiche_ouverte"] = id_corrige
                st.session_state["message"] = "Fiche corrigée. Vérifiez les signaux."
                st.switch_page("pages/1_Clinicien.py")
            st.session_state["enregistree"] = True
            st.rerun()
