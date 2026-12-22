# Hédi : fiche nutrition numérique

Exercice avec une personne et des données inventées.
L'application propose des signaux, le diététicien décide.

## Rendu

- Application en ligne (formulaire et vue clinicien) : https://hedi-nutrition-5dvj7sdzsghjwkxfjeudpd.streamlit.app
- [Les règles en mots simples](rendu/1_regles.md)
- [Trouve les erreurs](rendu/2_trouve_les_erreurs.md)
- [Essaie en vrai](rendu/3_essaie_en_vrai.md)
- [Journal de décisions](rendu/4_journal.md)

La version en ligne n'a pas de mot de passe : n'y saisir que des données inventées.
Elle démarre avec la fiche fictive de Hédi et peut être effacée à tout redémarrage.

## Lancer l'application

    pip install -r requirements.txt
    streamlit run app.py

## Lancer les tests

    python -m pytest

## Règles

Chaque règle répond « signal », « pas de signal » ou « non évalué », avec sa raison.

| Règle | Signal si | Origine |
|---|---|---|
| Poids | Perte non voulue > 5 % en 6 mois, ou IMC < 22 à partir de 70 ans | Critères GLIM |
| Alimentation | Appétit diminué, ou problème pour mâcher | Causes connues d'un apport réduit |
| Mobilité | Chute dans les 6 mois, ou pas < 70 % de la référence | Choix personnel |

Une donnée absente ne vaut jamais « tout va bien » : sans signal connu, la règle
répond « non évalué ».

Pas : jours portés au moins 8 h ; référence sur les 30 premiers jours ;
comparaison sur les 14 jours avant la visite (au moins 7 jours valides).
Ces durées et le seuil de 70 % sont des choix personnels, non validés.

Un signal n'est pas un diagnostic : GLIM demande un dépistage et une évaluation.

## Rapport ADN

**Décision : le rapport reste au dossier, mais ne déclenche aucun signal.**
L'ADN peut poser une question, seul le corps du patient donne la réponse.

Le test : sans le rapport, les signaux de Hédi sont les mêmes (perte de 6 kg,
douleur en mâchant, chute). Avec le rapport seul, on n'en voit aucun.

| Conseil du rapport | Décision | Raison |
|---|---|---|
| ACTN3 : +30 % de protéines | Refusé | Preuve limitée. Apport actuel et fonction rénale inconnus. Un besoin plus élevé viendrait de la perte de poids, pas du gène. |
| VDR : contrôler la vitamine D | À discuter avec le médecin | Hédi sort rarement. C'est cette raison qui compte, pas le gène. |
| MTHFR : légumes verts, prise de sang possible | Pas d'action spéciale | Les porteurs d'une variante utilisent tous les types de folates ([CDC](https://www.cdc.gov/folic-acid/data-research/mthfr)). |

L'application note seulement qu'un rapport a été reçu. Les résultats génétiques
ne sont pas enregistrés : ils sont très sensibles et ne servent à aucune règle.

La décision changerait avec un test médical prescrit par un médecin, si son
résultat modifie vraiment les soins.

## Vue clinicien

La liste des patients montre d'abord les fiches à traiter. Pour chaque fiche :
un résumé alimentaire, des pistes « à vérifier » sous chaque signal (le
diététicien coche celles qu'il retient), les signaux avec leur raison, les pas jusqu'à la visite, puis la décision du
diététicien (accepter ou écarter, avec un motif si écarté, son nom et la date).

Un contrôle de cohérence compare la fiche au CSV (nombre de chutes, semelle)
et repère une perte de poids déclarée sans baisse de poids. Le CSV commence le
01/09 : une chute plus ancienne n'y figure pas.

Le bouton « Corriger cette fiche » rouvre le formulaire. Si les signaux
changent, la fiche passe « à revoir ».

## Limites

- Sans donnée de semelle et sans chute, la mobilité reste « non évalué » : on
  ne peut pas dire que la marche va bien.
- Actualiser la page efface ce qui a été tapé et pas encore enregistré.
- Pas de connexion ni de chiffrement : à ne pas utiliser avec de vraies données.
- Une correction remplace les réponses, sans historique.
- Une nouvelle décision remplace l'ancienne, sans historique.
- Les pas ne sont disponibles que pour le dossier de démonstration ZFC-0417.
- Les signaux sont calculés à la visite : aucune surveillance entre deux visites.
- Les seuils personnels n'ont pas été validés cliniquement.
