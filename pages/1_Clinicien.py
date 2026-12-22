"""Page 2 : vue du clinicien, signaux et décision (mission 2)."""
from datetime import date

import altair as alt
import streamlit as st

from database import COLONNES, enregistrer_decision, lire_decisions, lire_fiches
from pipeline import HEURES_MIN, compter_chutes, lire_pas, resumer_pas
from rules import NON_EVALUE, SIGNAL, a_verifier, evaluer, verifier_coherence

ACCEPTER = "Accepter"
ECARTER = "Écarter"


def date_fr(texte):
    return date.fromisoformat(texte).strftime("%d/%m/%Y")


def valeur(x, unite=""):
    return "inconnu" if x is None else f"{x}{unite}"


def resume_alimentaire(fiche):
    """Ce que dit la fiche sur l'alimentation, sans estimation de grammes."""
    proteines = {
        "œufs": fiche["oeufs_semaine"],
        "viande": fiche["viande_semaine"],
        "poisson": fiche["poisson_semaine"],
        "légumineuses": fiche["legumineuses_semaine"],
    }
    total = None if None in proteines.values() else sum(proteines.values())
    colonnes = st.columns(3)
    colonnes[0].metric("Repas par jour", valeur(fiche["repas_par_jour"]))
    colonnes[1].metric("Protéines par semaine", valeur(total, " fois"))
    colonnes[2].metric("Verres d'eau par jour", valeur(fiche["verres_eau_jour"]))
    st.markdown(
        "**Détail par semaine :** "
        + ", ".join(f"{nom} {valeur(n)}" for nom, n in proteines.items())
    )
    st.markdown(
        f"**Laitages par jour :** {valeur(fiche['produits_laitiers'])}  \n"
        f"**Autres boissons :** {valeur(fiche['autres_boissons'])}  \n"
        f"**Compléments :** {valeur(fiche['complements'])}"
    )


def graphique_pas(pas, date_visite, resume):
    """Pas par jour jusqu'à la visite. Un jour non valide laisse un trou."""
    donnees = pas[pas["date"] <= date_visite].copy()
    donnees.loc[donnees["insole_worn_h"] < HEURES_MIN, "steps"] = None
    axe_x = alt.X("date:T", title=None, axis=alt.Axis(format="%d/%m"))
    couches = [
        alt.Chart(donnees).mark_line(point=True).encode(
            x=axe_x,
            y=alt.Y("steps:Q", title="Pas par jour"),
            tooltip=[alt.Tooltip("date:T", format="%d/%m"), alt.Tooltip("steps:Q", title="pas")],
        )
    ]
    if resume:
        reference = alt.Data(values=[{"y": resume["reference"]}])
        couches.append(
            alt.Chart(reference).mark_rule(strokeDash=[6, 4], color="gray").encode(y="y:Q")
        )
    chutes = donnees[donnees["event"].fillna("").str.contains("fall", case=False)]
    if not chutes.empty:
        couches.append(alt.Chart(chutes).mark_rule(color="red").encode(x=axe_x))
    return alt.layer(*couches)


st.set_page_config(page_title="Vue clinicien")
st.title("Vue clinicien")
st.caption("L'application propose, le diététicien décide.")

if message := st.session_state.pop("message", None):
    st.success(message)

fiches = lire_fiches()
if not fiches:
    st.info("Aucune fiche enregistrée pour le moment.")
    st.stop()

decisions = lire_decisions()
pas_par_fiche = {f["id"]: lire_pas(f["dossier"]) for f in fiches}
resumes = {f["id"]: resumer_pas(pas_par_fiche[f["id"]], f["date_visite"]) for f in fiches}
resultats = {f["id"]: evaluer(f, resumes[f["id"]]) for f in fiches}


def nombre_signaux(fiche):
    return sum(r["statut"] == SIGNAL for r in resultats[fiche["id"]])


def etat(fiche):
    """« à revoir » si les signaux ont changé depuis la décision (fiche corrigée)."""
    decision = decisions.get(fiche["id"])
    if decision is None:
        return "à traiter"
    actuels = {r["regle"]: r["raison"] for r in resultats[fiche["id"]] if r["statut"] == SIGNAL}
    decides = {regle: c["raison"] for regle, c in decision["signaux"].items()}
    return "traité" if actuels == decides else "à revoir"


# Les fiches à traiter d'abord, puis celles qui ont le plus de signaux.
fiches.sort(key=lambda f: (etat(f) == "traité", -nombre_signaux(f)))

st.subheader("Patients")
st.dataframe(
    [
        {
            "Patient": f["nom"],
            "Dossier": f["dossier"],
            "Visite": date_fr(f["date_visite"]),
            "Signaux": nombre_signaux(f),
            "Non évalué": sum(r["statut"] == NON_EVALUE for r in resultats[f["id"]]),
            "État": etat(f),
        }
        for f in fiches
    ],
    hide_index=True,
)

par_id = {f["id"]: f for f in fiches}
fiche_id = st.selectbox(
    "Ouvrir une fiche",
    list(par_id),
    key="fiche_ouverte",
    format_func=lambda i: f"{par_id[i]['nom']} ({par_id[i]['dossier']}, {date_fr(par_id[i]['date_visite'])})",
)
fiche = par_id[fiche_id]
ancienne = decisions.get(fiche_id, {})

if st.button("Corriger cette fiche"):
    st.session_state["corriger_id"] = fiche_id
    st.switch_page("pages/0_Fiche_patient.py")
if ancienne and etat(fiche) == "à revoir":
    st.warning("Les signaux ont changé depuis la dernière décision. Merci de la revoir.")

with st.expander("Voir toutes les réponses du formulaire"):
    st.table(
        {
            "Champ": [nom.replace("_", " ") for nom in COLONNES],
            "Réponse": ["inconnu" if fiche[nom] is None else str(fiche[nom]) for nom in COLONNES],
        }
    )

chutes_csv = compter_chutes(pas_par_fiche[fiche_id], fiche["date_visite"])
if incoherences := verifier_coherence(fiche, chutes_csv):
    st.warning("**À vérifier avec le patient :**\n\n" + "\n".join(f"- {t}" for t in incoherences))

st.subheader("Résumé alimentaire")
resume_alimentaire(fiche)

if pas_par_fiche[fiche_id] is not None:
    st.subheader("Pas jusqu'à la visite")
    st.altair_chart(graphique_pas(pas_par_fiche[fiche_id], fiche["date_visite"], resumes[fiche_id]))
    st.caption("Gris : référence. Rouge : chute. Trou : semelle peu ou pas portée.")

if fiche["rapport_adn"] == "Oui":
    st.info("Rapport ADN : reçu, non utilisé dans les signaux. Test de bien-être, pas un test médical.")

st.subheader("Signaux et décision")
with st.form(f"decision_{fiche_id}", enter_to_submit=False):
    choix = {}
    for resultat in resultats[fiche_id]:
        regle = resultat["regle"]
        texte = f"**{regle} : {resultat['statut']}**. {resultat['raison']}"
        if resultat["statut"] != SIGNAL:
            (st.warning if resultat["statut"] == NON_EVALUE else st.success)(texte)
            continue
        st.error(texte)
        avant = ancienne.get("signaux", {}).get(regle, {})
        if avant.get("raison") != resultat["raison"]:
            avant = {}  # le signal a changé : la décision est à reprendre
        options = [ACCEPTER, ECARTER]
        deja_retenus = avant.get("retenus", [])
        st.markdown(f"À vérifier ({regle}), cochez ce que vous retenez :")
        retenus = [
            piste for piste in a_verifier(regle, fiche)
            if st.checkbox(
                piste, value=piste in deja_retenus, key=f"piste_{fiche_id}_{regle}_{piste}"
            )
        ]
        choix[regle] = {
            "retenus": retenus,
            "raison": resultat["raison"],
            "decision": st.radio(
                f"Décision ({regle})", options, horizontal=True,
                index=options.index(avant["decision"]) if avant else None,
                key=f"decision_{fiche_id}_{regle}",
            ),
            "motif": st.text_input(
                f"Motif, obligatoire si écarté ({regle})",
                value=avant.get("motif", ""), key=f"motif_{fiche_id}_{regle}",
            ).strip(),
        }
    note = st.text_area("Note du diététicien", value=ancienne.get("note", ""), key=f"note_{fiche_id}")
    nom = st.text_input(
        "Nom du diététicien *", value=ancienne.get("dieteticien", ""), key=f"nom_{fiche_id}"
    ).strip()
    envoye = st.form_submit_button("Enregistrer la décision", type="primary")

if envoye:
    if not nom:
        st.error("Indiquez le nom du diététicien.")
    elif any(c["decision"] is None for c in choix.values()):
        st.error("Choisissez « Accepter » ou « Écarter » pour chaque signal.")
    elif any(c["decision"] == ECARTER and not c["motif"] for c in choix.values()):
        st.error("Indiquez un motif pour chaque signal écarté.")
    else:
        enregistrer_decision(
            fiche_id,
            {"signaux": choix, "note": note.strip(), "dieteticien": nom, "date": date.today().isoformat()},
        )
        st.session_state["message"] = f"Décision enregistrée pour {fiche['nom']}."
        st.rerun()

if ancienne:
    st.caption(f"Dernière décision : {ancienne['dieteticien']}, le {date_fr(ancienne['date'])}.")
