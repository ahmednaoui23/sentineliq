# SentinelIQ — maintenance prédictive de roulements, du signal au diagnostic expliqué

Un réseau siamois classe des images GASF de vibrations (CWRU). Un pipeline d'agents LangGraph
transforme cette classification — avec son incertitude — en diagnostic rédigé, sourcé, vérifié et
assorti d'un niveau d'urgence. Chaque exécution est tracée dans Langfuse.

```
image GASF 32x32
   │
   ▼
[1] Classifieur siamois (PyTorch) ── classe, distances aux 4 classes, confiance, flag d'ambiguïté
   │
   ▼
[2] API FastAPI ── POST /api/v1/classify · POST /api/v1/diagnose · GET /api/v1/health
   │
   ▼
[3] RAG ── 5 fiches techniques, chunks par section citables (ex. outer_race_fault#3)
   │
   ▼
[4] Agents LangGraph (Groq) ──  retrieve → diagnose → verify ─(échec)→ diagnose (retry)
   │                                                    └─(ok)→ escalate
   ▼
[5] Évaluation du pipeline complet          Langfuse : trace de chaque étape et de chaque appel LLM
```

## Résultats mesurés

**Classifieur** (jeu de test, 1150 images, 4 classes) : accuracy 85,8 %, F2 macro 0,881.
Faiblesse documentée : outer_race ↔ ball (recall outer_race 0,68), physiquement proches. Le flag
d'ambiguïté (seuil 0,5, calibré sur la distribution des marges) signale cette incertitude au lieu de la masquer.

**Expérience few-shot** (`python -m scripts.fewshot_experiment`) : la classification se fait par distance
au prototype de chaque classe. Combien d'exemples de support faut-il pour calibrer ces prototypes ?
(20 tirages aléatoires par ligne, évaluation sur tous les autres échantillons)

| exemples / classe | prototype (accuracy) | 3-NN (accuracy) |
|---|---|---|
| 1 | 0,765 ± 0,116 | 0,765 ± 0,116 |
| 3 | 0,857 ± 0,015 | 0,844 ± 0,041 |
| 5 | 0,864 ± 0,008 | 0,832 ± 0,043 |
| 20 | 0,871 ± 0,002 | 0,850 ± 0,013 |
| références complètes (jeu d'entraînement) | 0,875 | — |

Avec 5 exemples par classe, les prototypes retrouvent ~99 % de la performance des références complètes,
et battent un k-NN sur les mêmes supports. Limite : l'encodeur a été entraîné sur ces 4 classes (et sur une
partie de ces images) ; ce n'est pas du few-shot de classes inconnues, et ces chiffres, mesurés sur tout le
dataset, sont plus optimistes que le test officiel ci-dessus.

**Pipeline complet** : `python -m eval.run_eval --n 10 --provider groq` — résultats dans `eval/results/`.

## Démarrer (Windows / PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env            # renseigner GROQ_API_KEY et les clés LANGFUSE_*
copy <chemin>\CWRU_48k_load_1_CNN_data.npz data\

python -m scripts.check_setup                              # modèle, RAG, Groq, Langfuse : OK/KO
python -m scripts.demo --cls outer_race_fault --ambiguous  # un diagnostic complet
uvicorn app.main:app --reload --reload-exclude "venv/*"    # API : http://127.0.0.1:8000/docs
pytest -q                                                  # 23 tests, hors ligne (LLM factice)
python -m eval.run_eval --n 10 --provider groq             # évaluation du pipeline
```

## Choix de conception

- **Vérification à deux niveaux.** Contrôles déterministes (sources citées existantes, aucun langage
  catégorique, seconde classe nommée en cas d'ambiguïté) puis un LLM critique sur le support documentaire.
  En cas d'échec, l'agent de diagnostic est relancé avec les corrections demandées ; après 2 tentatives,
  le rapport est marqué non validé et escaladé à un humain (échec sûr).
- **Urgence décidée avant la rédaction.** La politique fixe l'urgence d'abord ; l'agent de diagnostic la reçoit
  et ne peut pas la contredire, ni inventer un stade de défaut (le classifieur ne mesure pas la sévérité).
  Corrigé après une mesure réelle : un premier jet recommandait « le prochain arrêt » alors que l'urgence était haute.
- **Escalade déterministe.** L'urgence dépend de la classe, de l'ambiguïté et de la tendance récente de
  l'équipement, pas d'un LLM : une décision d'urgence doit être auditable.
- **RAG lexical (TF-IDF) assumé.** Pour 5 documents, il est déterministe et testable hors ligne ; la
  récupération est guidée par la sortie du classifieur (document de la classe prédite, de la seconde classe
  si ambiguïté, fiche d'interprétation). L'interface `search()` permet de passer à pgvector/embeddings.
- **Observabilité isolée** dans `app/observability.py` : sans clés Langfuse, tout devient un no-op ;
  une panne de tracing ne casse jamais le diagnostic.
- **LLM factice pour les tests** : CI hors ligne, sans clé. Il valide le câblage, pas la qualité de Groq.

## Limites connues

- Le corpus RAG est rédigé pour ce projet (pas de manuels constructeurs) ; il est cohérent avec la
  littérature générale sur les défauts de roulements mais n'est pas une source industrielle certifiée.
- Contrôles d'évaluation partiellement circulaires avec l'agent de vérification ; étape suivante : LLM-juge indépendant.
- CWRU ne contient pas de séquences de dégradation jusqu'à la panne : l'évaluation du « moment d'escalade »
  n'est pas faisable avec ce jeu de données.
- Historique par équipement en mémoire (non persistant). Pas d'interface graphique : Swagger (`/docs`) et Langfuse servent de démonstration.