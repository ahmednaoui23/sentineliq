# Défaut de bague intérieure (inner_race_fault)

## 1. Description physique du défaut

Le défaut de bague intérieure correspond à une dégradation localisée de
la surface de roulement de la bague solidaire de l'arbre en rotation
(piqûre, écaillage, fissure de fatigue). Contrairement à un défaut de
bague extérieure, la bague intérieure tourne avec l'arbre : la zone
endommagée traverse donc périodiquement la zone de charge du roulement,
ce qui module l'amplitude des impacts générés à chaque passage d'un
élément roulant sur le défaut.

## 2. Mécanisme de génération

À chaque rotation, chaque bille (ou rouleau) qui passe sur la zone
endommagée de la bague intérieure produit un impact mécanique bref. Le
nombre d'impacts par rotation dépend de la géométrie du roulement
(nombre d'éléments roulants, diamètre de la bille, diamètre primitif,
angle de contact). Ce phénomène génère une famille de fréquences
caractéristiques dans le spectre vibratoire, avec une modulation
d'amplitude à la fréquence de rotation de l'arbre — signature qui
distingue ce défaut d'un défaut de bague extérieure, où la zone de
charge reste fixe dans l'espace.

## 3. Fréquence caractéristique (BPFI)

La fréquence de passage des billes sur la bague intérieure (Ball Pass
Frequency, Inner race — BPFI) se calcule par :

```
BPFI = (n/2) × fr × (1 + (d/D) × cos(α))
```

où `n` est le nombre d'éléments roulants, `fr` la fréquence de rotation
de l'arbre, `d` le diamètre d'une bille, `D` le diamètre primitif du
roulement, et `α` l'angle de contact. La BPFI est généralement la plus
élevée des quatre fréquences caractéristiques de défaut (BPFO, BPFI,
BSF, FTF), et s'accompagne typiquement de bandes latérales espacées de
`fr` autour de la fréquence fondamentale et de ses harmoniques — signe
distinctif de la modulation d'amplitude liée à la rotation de la bague
défectueuse dans la zone de charge.

## 4. Signature sur l'image GASF

Le passage périodique du défaut dans la zone de charge produit un motif
répétitif à forte régularité sur l'image GASF, avec une texture plus
structurée et des diagonales marquées comparé à un signal sain, reflet
direct de la périodicité impulsionnelle du signal temporel sous-jacent.

## 5. Performance de détection du classifieur (Couche 1)

Cette classe présente la meilleure performance de détection du système,
avec un recall de 0.977 et une precision de 0.971 sur le jeu de test —
la confusion avec les autres classes de défaut reste marginale, la
signature BPFI étant suffisamment distincte des signatures de bague
extérieure et de bille pour être bien séparée par le réseau siamois.

## 6. Procédure d'inspection recommandée

1. Confirmer la classification par analyse spectrale complémentaire
   (FFT) si disponible, en recherchant la BPFI calculée et ses bandes
   latérales.
2. Inspecter visuellement la bague intérieure lors du prochain arrêt
   programmé — l'accès direct nécessite généralement le démontage
   complet du roulement, contrairement à certains défauts de bague
   extérieure parfois visibles sans démontage complet selon la
   conception du logement.
3. Vérifier l'historique de charge et de lubrification de l'équipement,
   les défauts de bague intérieure étant souvent accélérés par une
   charge radiale excessive ou un défaut d'alignement de l'arbre.

## 7. Actions recommandées selon la sévérité

- **Défaut naissant (faible amplitude, confiance modérée)** : renforcer
  la fréquence de surveillance, planifier une inspection lors du
  prochain arrêt de maintenance préventive, sans urgence immédiate.
- **Défaut confirmé (amplitude significative, confiance élevée)** :
  planifier le remplacement du roulement dans un horizon court, un
  défaut de bague intérieure progressant généralement plus rapidement
  qu'un défaut de bague extérieure comparable une fois initié, du fait
  du passage répété du point de charge sur la zone endommagée.
- **Défaut avancé (dégradation sévère, signal fortement impulsionnel)** :
  arrêt et remplacement immédiat recommandés, le risque de rupture
  catastrophique de la bague augmentant fortement au-delà de ce stade.
