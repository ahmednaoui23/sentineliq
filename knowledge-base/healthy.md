# Roulement sain (healthy) — Référence de base

## 1. Définition et contexte

Un roulement est classé « sain » lorsque ses composants — bague intérieure,
bague extérieure, éléments roulants (billes), cage — ne présentent aucun
défaut de surface détectable et que le jeu interne reste dans la plage de
conception du fabricant. C'est l'état de référence sur lequel repose tout
le système de détection : sans une caractérisation fiable du signal sain,
aucune classe de défaut ne peut être distinguée par contraste.

## 2. Signature vibratoire attendue

Un roulement en bon état produit un signal vibratoire dominé par le bruit
de fond stochastique et les harmoniques de rotation de l'arbre (1×, 2×,
3× la fréquence de rotation), sans pics d'impact périodiques marqués aux
fréquences caractéristiques de défaut (BPFO, BPFI, BSF, FTF — détaillées
dans les fiches de défaut spécifiques). L'amplitude globale du signal
(RMS) reste stable dans le temps ; toute dérive progressive de l'amplitude
ou l'apparition de composantes fréquentielles nouvelles constitue un
signal d'alerte précoce, même avant qu'un défaut ne soit formellement
classifiable.

Sur l'image GASF (Gramian Angular Summation Field) générée à partir de ce
signal, l'absence de motifs périodiques nets se traduit par une texture
relativement homogène et peu structurée, contrairement aux motifs
répétitifs caractéristiques d'un défaut localisé.

## 3. Facteurs de dégradation à surveiller

Même en l'absence de défaut détecté, plusieurs facteurs accélèrent
l'usure et justifient une surveillance continue plutôt qu'une confiance
absolue dans un résultat « healthy » isolé :

- **Lubrification** : un film lubrifiant insuffisant ou dégradé
  augmente le frottement métal-métal et accélère l'apparition de défauts
  de surface, souvent avant qu'ils ne soient détectables vibratoirement.
- **Charge et vitesse** : un fonctionnement au-delà des paramètres
  nominaux (charge radiale/axiale excessive, vitesse de rotation hors
  plage) réduit la durée de vie utile même sans défaut initial.
- **Contamination** : particules abrasives, humidité, ou produits
  chimiques du procédé industriel (fibres textiles, poussières dans le
  contexte manufacturier) peuvent s'infiltrer et initier une usure
  prématurée.
- **Désalignement et balourd** : bien que ces défauts se manifestent
  différemment des défauts de roulement proprement dits, un
  désalignement d'arbre non corrigé stresse mécaniquement le roulement
  et accélère indirectement l'apparition de défauts de bague ou de bille.

## 4. Procédure de surveillance recommandée

1. **Ligne de base** : établir la signature vibratoire de référence à la
   mise en service ou après toute maintenance majeure, dans des
   conditions de charge et vitesse connues et documentées.
2. **Surveillance périodique** : comparer les mesures successives à
   cette ligne de base plutôt qu'à des seuils absolus génériques,
   chaque installation ayant ses propres caractéristiques de bruit de
   fond.
3. **Tendance plutôt que valeur ponctuelle** : une évolution progressive
   du niveau RMS ou de l'énergie dans les bandes de fréquence
   caractéristiques doit déclencher une inspection, même si la
   classification instantanée reste « healthy ».
4. **Corrélation multi-capteurs** si disponible : la confirmation d'une
   anomalie par plusieurs points de mesure (radial, axial) réduit le
   risque de faux positif lié à un artefact de mesure isolé.

## 5. Action recommandée

Aucune intervention corrective nécessaire pour un roulement classifié
« healthy » avec une confiance élevée et une marge d'ambiguïté
importante. Poursuivre la surveillance selon le cycle standard de
maintenance conditionnelle. En cas de confiance faible ou de marge
d'ambiguïté proche du seuil calibré (0.5 dans le système SentinelIQ),
une inspection manuelle de confirmation reste recommandée avant de
clore le cycle de surveillance, conformément au principe du système de
ne jamais afficher plus de certitude que ce que les données permettent.
