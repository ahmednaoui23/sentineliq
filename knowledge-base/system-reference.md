# Référence générale — Interprétation des sorties du classifieur SentinelIQ

## 1. Rôle de ce document

Ce document sert de référence transverse aux agents de diagnostic,
vérification et escalade (Couche 4) pour interpréter correctement les
sorties du classifieur (Couche 2) au-delà de la seule classe prédite. Il
complète les fiches spécifiques à chaque type de défaut.

## 2. Lecture correcte du champ « ambiguous »

Le flag d'ambiguïté n'est pas un indicateur de faible qualité du modèle,
mais un signal de proximité géométrique entre deux classes candidates
dans l'espace d'embedding 64D. Un cas marqué `ambiguous: true` signifie
que la marge entre la distance à la classe prédite et la distance à la
seconde classe la plus proche (`second_closest_class`) est inférieure au
seuil calibré empiriquement de 0.5. Ce seuil a été établi par analyse de
la distribution des marges sur les prédictions correctes et incorrectes
du jeu de test : la marge médiane des erreurs de classification (0.267)
est nettement inférieure à celle des prédictions correctes (0.525),
validant que ce seuil sépare effectivement les cas fiables des cas
douteux plutôt que d'être une valeur arbitraire.

**Conséquence pour l'agent de diagnostic** : un cas ambigu ne doit
jamais être présenté au technicien avec la même assurance qu'un cas non
ambigu, même si la classe prédite reste correcte in fine. Le rapport
doit explicitement mentionner la seconde classe candidate lorsque
`ambiguous` est vrai.

## 3. Cas particulier : ambiguïté entre outer_race_fault et ball_fault

Lorsque `predicted_class` et `second_closest_class` correspondent
précisément à la paire `outer_race_fault` / `ball_fault` (dans un sens
ou dans l'autre), il ne s'agit pas d'un cas d'ambiguïté générique mais
de la confusion structurelle spécifiquement documentée et connue de ce
système (voir fiches `outer_race_fault.md` et `ball_fault.md`). Ce cas
mérite un traitement particulier par l'agent de vérification : la
recommandation d'action doit couvrir les deux hypothèses plutôt que de
trancher arbitrairement en faveur de la classe prédite, et le rapport
doit explicitement citer cette confusion connue comme contexte pour le
technicien, plutôt que de la traiter comme une incertitude générique et
non expliquée.

## 4. Relation entre confiance et niveau d'urgence

La confiance du classifieur (dérivée de la distance à la classe
prédite) et la sévérité réelle du défaut physique sont deux dimensions
indépendantes qu'il ne faut pas confondre dans la logique d'escalade.
Un défaut peut être classifié avec une confiance élevée tout en étant à
un stade précoce (faible sévérité), et inversement un défaut avancé peut
produire un signal plus complexe et donc une confiance plus faible,
notamment lorsque plusieurs mécanismes de dégradation coexistent
(exemple : un défaut de bague avancé endommageant secondairement les
billes adjacentes).

**Principe pour l'agent d'escalade** : le niveau d'urgence ne doit pas
être dérivé uniquement de la confiance instantanée, mais croisé avec la
tendance historique récente du même équipement (progression de
l'amplitude ou de la fréquence des cas non-healthy dans le temps). Une
classification isolée, même à haute confiance, ne justifie une
escalade immédiate vers un technicien que si elle s'accompagne d'une
tendance de dégradation confirmée ou d'une classe de défaut avancé déjà
documentée comme progressant rapidement (voir fiche `inner_race_fault.md`
sur ce point spécifique).

## 5. Ce que l'agent de vérification doit systématiquement contrôler

1. **Cohérence ton/confiance** : le rapport rédigé par l'agent de
   diagnostic ne doit jamais employer un langage plus catégorique que
   ne le justifie la confiance réelle transmise par le classifieur — un
   score de confiance de 0.62 ne doit pas être présenté au technicien
   comme une certitude.
2. **Présence de citation** : toute affirmation technique sur la cause
   probable, le mécanisme physique, ou la procédure recommandée doit
   être rattachée à un passage identifiable des fiches de référence
   (Couche 3), jamais générée sans ancrage documentaire.
3. **Traitement explicite de l'ambiguïté** : si `ambiguous` est vrai,
   le rapport final doit le refléter (mention de la seconde classe
   candidate), plutôt que de trancher silencieusement comme si le
   résultat était certain.
