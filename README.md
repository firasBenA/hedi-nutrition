# Hédi : fiche nutrition numérique

Exercice avec une personne et des données inventées.
L'application propose des signaux, le diététicien décide.

## Rendu

### 1. Formulaire et vue clinicien

https://hedi-nutrition-5dvj7sdzsghjwkxfjeudpd.streamlit.app

Le menu à gauche permet de passer de la fiche patient à la vue clinicien.

### 2. Les 3 règles, en mots simples

L'application propose, le diététicien décide.

1. **Poids :** il a perdu plus de 5 % en 6 mois sans le vouloir, ou il est trop mince après 70 ans (IMC sous 22).
2. **Alimentation :** il a moins d'appétit, ou du mal à mâcher, ou il mange des protéines moins de 7 fois par semaine.
3. **Mobilité :** il est tombé dans les 6 derniers mois, ou il marche moins de 70 % de ses pas habituels.

### 3. Trouve les erreurs

| Erreur | Pourquoi c'est faux | Correction |
|---|---|---|
| L'ADN (ACTN3 XX) fixe 1,6 g de protéines par kg | La preuve est faible et on ne connaît pas l'état des reins. | Le diététicien fixe l'objectif après évaluation. |
| Le nom, la date de naissance et le dossier sont enregistrés avec l'ADN | L'ADN est une donnée très sensible. | Ne pas enregistrer les gènes. |
| Le plan alimentaire est envoyé directement au patient | Personne ne le vérifie. | Le diététicien le valide d'abord. |
| Perdre 6 kg serait normal à son âge | Il a perdu 8 % sans le vouloir, et plus de 5 % en 6 mois est une alerte. | Signaler et chercher la cause. |

### 4. Essaie en vrai

**Testé par :** Firas Ben Achour. **Durée :** 5 minutes.

Ce qui peut perdre ou ralentir :

1. Le numéro de dossier est obligatoire, et mon père ne le connaît peut-être pas par cœur.
2. Les mots « semelle connectée » ne sont pas clairs.
3. L'écriture est trop petite.

Ce que j'ai changé : un bouton « Texte plus grand » et une question plus claire (« une semelle qui compte vos pas »).

J'ai aussi ajouté, sous le numéro de dossier, le contact du secrétariat (numéro fictif).

Ce que je changerais : faire remplir le numéro de dossier par l'accueil.

[Journal de décisions](rendu/4_journal.md)

La version en ligne n'a pas de mot de passe : n'y saisir que des données inventées.
Elle démarre avec la fiche fictive de Hédi et peut être effacée à tout redémarrage.

## Lancer l'application

    pip install -r requirements.txt
    streamlit run app.py


## Règles

Chaque règle répond « signal », « pas de signal » ou « non évalué », avec sa raison.

| Règle | Signal si | Origine |
|---|---|---|
| Poids | Perte non voulue > 5 % en 6 mois, ou IMC < 22 à partir de 70 ans | Critères GLIM |
| Alimentation | Appétit diminué, problème pour mâcher, ou moins de 7 prises de protéines par semaine | Causes connues d'un apport réduit ; le seuil de 7 est provisoire |
| Mobilité | Chute dans les 6 mois, ou pas < 70 % de la référence | Choix personnel |

Une donnée absente ne vaut jamais « tout va bien » : sans signal connu, la règle
répond « non évalué ».

Pas : jours portés au moins 8 h ; référence sur les 30 premiers jours ;
comparaison sur les 14 jours avant la visite (au moins 7 jours valides).
Ces durées, le seuil de 70 % et le seuil de 7 prises de protéines sont des choix personnels, non validés.
Les protéines comptées sont les œufs, la viande, le poisson et les légumineuses, pas les laitages.
La règle des protéines a été ajoutée le 28/12/2026, après le retour sur le cas.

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
