# Défaut de bague extérieure (outer_race_fault)

## 1. Description physique du défaut

Le défaut de bague extérieure correspond à une dégradation localisée
(piqûre, écaillage) de la surface de roulement de la bague fixe,
généralement solidaire du logement ou du carter de la machine.
Contrairement à la bague intérieure, la bague extérieure ne tourne pas :
si le défaut se situe dans la zone de charge fixe du roulement (ce qui
dépend de la direction de la charge appliquée, radiale ou axiale), les
impacts générés par le passage des éléments roulants sur le défaut se
produisent avec une amplitude relativement constante d'une rotation à
l'autre, sans la modulation observée pour un défaut de bague intérieure.

## 2. Fréquence caractéristique (BPFO)

La fréquence de passage des billes sur la bague extérieure (Ball Pass
Frequency, Outer race — BPFO) se calcule par :

```
BPFO = (n/2) × fr × (1 - (d/D) × cos(α))
```

avec les mêmes notations que pour la BPFI. La BPFO est généralement
inférieure à la BPFI pour une même géométrie de roulement, et présente
un spectre plus « propre », avec des harmoniques nettes de la fréquence
fondamentale mais peu ou pas de bandes latérales de modulation,
contrairement au défaut de bague intérieure.

## 3. Confusion documentée avec le défaut de bille (ball_fault)

**Point d'attention critique pour ce système** : le classifieur de la
Couche 1 présente une confusion structurelle significative entre
`outer_race_fault` et `ball_fault`, avec un recall de seulement 0.678
sur cette classe contre 0.872 pour `ball_fault` — la quasi-totalité des
164 erreurs de classification mesurées sur le jeu de test concernent
cette seule paire de classes.

L'explication physique retenue est la suivante : selon la géométrie
exacte du roulement (nombre de billes, diamètre primitif, angle de
contact), la fréquence BPFO et la fréquence caractéristique du défaut de
bille (BSF, voir fiche dédiée) peuvent être numériquement proches,
produisant des signatures d'impact à des cadences similaires. Sur une
image GASF de résolution réduite (32×32), cette proximité fréquentielle
se traduit par des motifs visuels difficiles à séparer, y compris pour
un œil humain entraîné, sans passer par une analyse spectrale plus fine
que ne permet pas la résolution actuelle de l'image.

Une tentative de correction par hard-negative mining (renforcement
ciblé de l'entraînement sur les paires confondues) a été testée sur ce
système et n'a pas amélioré le résultat global — la dégradation induite
sur les autres classes rendait le compromis défavorable. La décision
documentée est de conserver le modèle de base et de compenser cette
limitation connue par le mécanisme d'ambiguïté plutôt que de forcer une
séparation artificielle des deux classes.

## 4. Procédure d'inspection recommandée

1. Compte tenu de la confusion documentée avec `ball_fault`, toute
   classification `outer_race_fault` avec un flag d'ambiguïté actif
   doit être traitée comme potentiellement l'une ou l'autre classe lors
   de l'inspection physique — vérifier visuellement à la fois la piste
   de roulement de la bague extérieure et l'état des billes.
2. Si l'accès au logement le permet, une inspection visuelle directe de
   la bague extérieure est parfois possible sans démontage complet du
   roulement, contrairement au défaut de bague intérieure — profiter de
   cet accès facilité pour confirmer rapidement le diagnostic.
3. Analyser la fréquence dominante du signal brut si un outil d'analyse
   spectrale est disponible en complément du système GASF, afin de
   lever l'ambiguïté entre BPFO et BSF par une mesure directe plutôt que
   par la seule classification image.

## 5. Actions recommandées selon la sévérité

- **Défaut naissant** : surveillance renforcée et confirmation par
  inspection visuelle si accessible, en gardant à l'esprit le risque de
  confusion avec un défaut de bille pour orienter correctement
  l'inspection.
- **Défaut confirmé** : planifier le remplacement à moyen terme ; la
  progression d'un défaut de bague extérieure est généralement plus
  lente que celle d'un défaut de bague intérieure comparable, la zone
  endommagée n'étant pas systématiquement dans la zone de charge selon
  la direction de la charge appliquée.
- **Défaut avancé** : remplacement prioritaire, en particulier si le
  défaut est confirmé comme étant dans la zone de charge principale du
  roulement, où la progression s'accélère nettement.
