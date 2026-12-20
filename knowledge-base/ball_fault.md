# Défaut d'élément roulant (ball_fault)

## 1. Description physique du défaut

Le défaut de bille (ou de rouleau selon le type de roulement) correspond
à une dégradation localisée de la surface d'un ou plusieurs éléments
roulants — piqûre, écaillage, ou usure irrégulière. Contrairement aux
défauts de bague, ce défaut se manifeste par un impact à chaque fois que
la zone endommagée de la bille entre en contact successivement avec la
bague intérieure puis la bague extérieure au cours de sa propre rotation
sur elle-même, en plus de son orbite autour de l'axe du roulement — un
mécanisme cinématique plus complexe que pour un défaut de bague fixe.

## 2. Fréquence caractéristique (BSF)

La fréquence de défaut de bille (Ball Spin Frequency — BSF) se calcule
par :

```
BSF = (D/(2×d)) × fr × (1 - ((d/D) × cos(α))²)
```

avec les mêmes notations que pour BPFI/BPFO. Un défaut de bille produit
généralement des impacts à une cadence de 2×BSF (deux contacts par
rotation propre de la bille — un avec chaque bague), ainsi que des
bandes latérales à la fréquence de rotation de la cage (FTF, Fundamental
Train Frequency), reflet du déplacement orbital de la bille défectueuse
autour du roulement.

## 3. Confusion documentée avec le défaut de bague extérieure

Comme détaillé dans la fiche `outer_race_fault`, ce système présente une
confusion structurelle bidirectionnelle entre `ball_fault` et
`outer_race_fault` : bien que le recall sur `ball_fault` (0.872) soit
meilleur que sur `outer_race_fault` (0.678), la matrice de confusion du
classifieur montre que l'essentiel des erreurs sur les deux classes se
produit précisément entre elles. La proximité numérique possible entre
BSF et BPFO selon la géométrie du roulement, combinée à la résolution
limitée de l'image GASF (32×32), explique cette difficulté de
séparation — un facteur structurel documenté plutôt qu'une faiblesse
corrigible simplement par plus de données d'entraînement.

Un signal supplémentaire utile pour différencier les deux cas en
pratique : un défaut de bille produit souvent une signature plus
irrégulière d'une rotation à l'autre que celle d'un défaut de bague
extérieure, car la bille tourne également sur elle-même de façon non
parfaitement synchrone avec son orbite — cette irrégularité n'est
cependant pas toujours capturée fidèlement par une image GASF de
résolution réduite, ce qui explique pourquoi elle n'aide pas
systématiquement la classification automatique.

## 4. Procédure d'inspection recommandée

1. Comme pour `outer_race_fault`, traiter toute classification
   `ball_fault` avec flag d'ambiguïté actif comme potentiellement l'une
   ou l'autre des deux classes lors de l'inspection physique.
2. L'inspection visuelle des billes nécessite systématiquement un
   démontage complet du roulement — contrairement à certains cas de
   défaut de bague extérieure inspectables sans démontage complet,
   prévoir un arrêt plus long pour confirmer ce diagnostic
   physiquement.
3. Vérifier l'état de la cage lors du démontage : un défaut de bille
   avancé peut endommager la cage par frottement anormal, un signe
   indirect confirmant la sévérité du défaut au-delà de la seule bille
   concernée.

## 5. Actions recommandées selon la sévérité

- **Défaut naissant** : surveillance renforcée, en gardant à l'esprit
  la possible confusion avec un défaut de bague extérieure pour ne pas
  écarter à tort l'hypothèse lors d'une inspection rapide.
- **Défaut confirmé** : planifier le remplacement à moyen terme ; un
  défaut de bille progresse généralement de façon plus imprévisible
  qu'un défaut de bague, du fait de la cinématique combinée de rotation
  propre et d'orbite de la bille.
- **Défaut avancé** : remplacement prioritaire, avec attention
  particulière à l'état de la cage lors du démontage, un défaut de
  bille sévère pouvant entraîner une défaillance en cascade affectant
  plusieurs composants du roulement simultanément.
