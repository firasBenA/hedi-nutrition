"""Point d'entrée : menu entre la fiche patient et la vue clinicien."""
import streamlit as st

from demo import charger_demo

charger_demo()

fiche = st.Page("pages/0_Fiche_patient.py", title="Fiche patient", default=True)
clinicien = st.Page("pages/1_Clinicien.py", title="Clinicien")
page = st.navigation([fiche, clinicien])

# Quitter la fiche abandonne la correction en cours.
if page.title != fiche.title:
    st.session_state.pop("corriger_id", None)

page.run()
