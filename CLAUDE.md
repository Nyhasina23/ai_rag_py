# CLAUDE.md — Chatbot RH agentique (RAG)

## Le projet

Un chatbot agentique basé sur le RAG qui répond aux questions sur des documents de type « entreprise »
(règlement intérieur, discipline, rappels d'informations importantes), en citant le document, l'article
et la page d'où vient chaque réponse. Le projet doit pouvoir grandir sur le long terme : chaque nouvelle
couche (agent, garde-fous, cache, API…) s'ajoute sans réécrire l'existant.

Toujours répondre en **français**. Code, noms et docstrings en **anglais**.

## Principes d'architecture (non négociables)

1. **Clean architecture, simple à lire.** Trois couches + un point d'assemblage :
   - `domain/` : les modèles métier et les **ports** (interfaces). Aucune dépendance externe
     (pas de chromadb, openai, pymupdf… ici).
   - `application/` : les cas d'usage (ingérer des documents, répondre à une question). Ne dépend que de `domain/`.
   - `infrastructure/` : les **adapters** qui implémentent les ports avec une librairie précise.
   - `interfaces/` : les points d'entrée (CLI et API FastAPI). Ils appellent les cas d'usage.
   - `bootstrap.py` : **seul endroit** qui choisit les adapters à partir de la config et les injecte.
2. **Les dépendances pointent vers l'intérieur** : `interfaces → application → domain ← infrastructure`.
   Le domaine et l'application ne connaissent jamais un fournisseur.
3. **Changer de fournisseur = config ou un seul fichier.**
   - Passer de Groq à Gemini (API compatible OpenAI) : seulement `.env`.
   - Ajouter un fournisseur avec un autre SDK : un nouvel adapter dans `infrastructure/` + une ligne dans
     `bootstrap.py`. Aucun autre fichier ne change.
   - Même règle pour les embeddings, la base vectorielle, le lecteur de PDF et la stratégie de découpage.
4. **Pas de sur-ingénierie.** Un port n'existe que s'il a, ou aura clairement, plusieurs implémentations
   (LLM, embeddings, base vectorielle, loader, chunker). Pas de couche, de classe ou de pattern « au cas où » (YAGNI).
   Si une solution simple suffit, la prendre.

## Règles de code (niveau développeur Python senior)

- **Fichiers courts et focalisés** : une responsabilité par fichier, idéalement < 150 lignes, **jamais > 300**.
  Fonctions courtes (< ~30 lignes). Au-delà, découper.
- **Pas de redondance (DRY)** : une logique n'existe qu'à un endroit. Factoriser dès la deuxième répétition réelle.
- **SOLID appliqué avec bon sens**, surtout : responsabilité unique, dépendre d'abstractions (ports), ouvert à
  l'extension (nouvel adapter) sans modifier l'existant.
- **Design patterns utilisés quand ils servent**, et nommés clairement :
  - *Ports & Adapters* pour toutes les dépendances externes ;
  - *Dependency Injection* par constructeur (pas de globals, pas de singletons cachés) ;
  - *Factory* dans `bootstrap.py` pour construire les adapters depuis la config ;
  - *Strategy* pour les variantes interchangeables (découpage, recherche, reranking) ;
  - *Use case / Service* : une classe par cas d'usage avec une méthode publique claire (`execute` ou `__call__`).
- **Typage complet** (annotations partout, `mypy --strict` propre). Ports en `typing.Protocol`.
  Modèles du domaine en `dataclass(frozen=True, slots=True)` ; validation des entrées externes et de la
  config en Pydantic.
- **Conventions** : PEP 8, noms explicites (pas d'abréviations obscures), `snake_case` / `PascalCase`,
  imports absolus, pas d'`import *`. Formatage et lint avec **ruff**, types avec **mypy**.
- **Configuration** : uniquement via `pydantic-settings` lisant `.env`. Aucune valeur en dur (modèle, URL,
  tailles de chunk, chemins) dans le code métier.
- **Erreurs** : exceptions métier dédiées dans `domain/errors.py`. Les adapters traduisent les erreurs des
  librairies en erreurs métier. Jamais de `except Exception: pass`.
- **Logs** : module `logging`, pas de `print` hors des interfaces CLI.
- **Prompts** : dans des fichiers texte (`application/prompts/`), pas dans des chaînes Python.
- **Docstrings** courtes, sur les classes et fonctions publiques : le *pourquoi*, pas la paraphrase du code.
  Pas de commentaires évidents.
- **Tests** (pytest) : les cas d'usage sont testés avec des **fakes** des ports (aucun appel réseau).
  Les adapters ont des tests d'intégration séparés (`tests/integration/`), marqués et optionnels.
- Avant de considérer une tâche finie : `ruff check`, `ruff format`, `mypy` et `pytest` passent.

## Règles de sécurité et de données

- Uniquement des **PDF publics** dans `data/sources/`. Jamais de documents internes d'une vraie entreprise
  (on utilise une API de LLM gratuite qui peut conserver les requêtes).
- Clés d'API dans `.env`, jamais commité, **jamais lu ni affiché par Claude**. `.env.example` liste les
  variables sans valeurs.
- `.gitignore` : `.env`, `.venv/`, `data/index/`, `__pycache__/`, `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`.

## Choix techniques

- Python 3.12+, **uv** (`uv add`, `uv run`).
- PDF : **PyMuPDF**, page par page, en gardant le numéro de page.
- Embeddings : **sentence-transformers**, petit modèle **multilingue**, en local sur CPU (PDF en anglais et
  en français, questions souvent en français).
- Base vectorielle : **Chroma**, persistée dans `data/index/`.
- LLM : **API gratuite Groq** via un adapter « compatible OpenAI » (librairie `openai` + `base_url`),
  **Gemini gratuit** en secours via le même adapter. Pas de LLM local.
  Variables : `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.
  Limites Groq gratuites : ~30 requêtes/min, ~1 000/jour, ~8 000 tokens/min → 3 à 5 passages courts par question.

## Structure du projet

```text
chatbot-rh/
├── pyproject.toml            # dépendances + config ruff, mypy, pytest
├── .env.example
├── data/
│   ├── sources/              # PDF publics
│   └── index/                # base Chroma (générée, non commitée)
├── evaluation/
│   ├── questions.toml        # questions-test et réponses attendues
│   └── results/              # scores enregistrés
├── src/chatbot_rh/
│   ├── domain/
│   │   ├── models.py         # Page, Chunk, Citation, Answer, RetrievedChunk…
│   │   ├── ports.py          # DocumentLoader, Chunker, Embedder, VectorStore, LLMClient (Protocol)
│   │   └── errors.py
│   ├── application/
│   │   ├── ingest_documents.py   # use case : charger → découper → vectoriser → indexer
│   │   ├── answer_question.py    # use case : chercher → construire le prompt → générer → citer
│   │   ├── retrieve_passages.py  # use case : trouver les passages (mesurable sans LLM)
│   │   ├── prompt_builder.py
│   │   ├── reply_parser.py       # réponse brute du LLM → Answer (citations vérifiées, refus)
│   │   └── prompts/              # gabarits .txt
│   ├── infrastructure/
│   │   ├── loaders/pymupdf_loader.py
│   │   ├── chunking/             # article_chunker.py (défaut), fixed_size_chunker.py (repli)
│   │   ├── embeddings/sentence_transformer_embedder.py
│   │   ├── vector_stores/chroma_store.py
│   │   ├── viewers/pdf_viewer.py # pages du PDF en image, passage surligné
│   │   └── llm/openai_compatible_client.py
│   ├── evaluation/           # questions-test, règles de notation, rapport
│   ├── interfaces/
│   │   ├── api/              # app.py (FastAPI), schemas.py, static/ (page web)
│   │   └── cli/              # ingest.py, ask.py, evaluate.py, serve.py
│   ├── config.py             # Settings (pydantic-settings)
│   └── bootstrap.py          # composition root : Settings → adapters → use cases
└── tests/
    ├── fakes.py              # implémentations en mémoire des ports
    ├── unit/
    └── integration/
```

Les couches futures se rangent dans la même logique, sans casser l'existant :
garde-fous et agent → `application/` (+ ports si besoin) ; cache, sessions, recherche mots-clés, reranker
→ ports + adapters ; API FastAPI → `interfaces/api/` ; évaluation → `evaluation/`.
**Ne créer un dossier ou un fichier que quand l'étape en cours en a besoin.**

## Parcours (où on en est)

1. RAG minimal (terminé)
2. Découpage par article (nouvelle Strategy de chunking) + citations + refus poli (terminé)
3. Jeu de questions-test et score de départ (terminé) : `uv run evaluate`, référence pour l'étape 4 dans `evaluation/results/before-hybrid-search.json`
4. **Recherche hybride** (BM25 + vecteurs, RRF) + reranking ← ÉTAPE EN COURS
5. Utilisateurs et droits d'accès (filtre de métadonnées). L'API FastAPI et l'interface web (`uv run serve`) sont déjà
   faites, avant l'étape 4 : page HTML/CSS/JS sans framework, à la place de Streamlit
6. Agent avec outils typés + mémoire de session
7. Garde-fous d'entrée et de sortie, escalade RH
8. Cache sémantique, fallback LLM, observabilité, Docker

Mettre à jour « ÉTAPE EN COURS » quand le critère de fin d'une étape est rempli.

## Étape 1 — RAG minimal

Document : handbook Acme (PDF public, anglais) :
https://microsoft.github.io/mcs-labs/labs/mcs-orchestration/company_policies_sample.pdf

Livrables :
- Domaine : modèles + ports nécessaires (loader, chunker, embedder, vector store, LLM).
- Adapters : PyMuPDF, découpage taille fixe avec chevauchement (taille et chevauchement en config),
  sentence-transformers, Chroma, client compatible OpenAI.
- Use cases `IngestDocuments` et `AnswerQuestion` ; le prompt impose de répondre uniquement avec le
  contexte, de citer la page, et de dire « je ne sais pas » sinon.
- `bootstrap.py` + CLI : `uv run ingest` et `uv run ask "question"`.
- Tests unitaires des use cases avec fakes.

Terminé quand : 4 questions dont la réponse est dans le PDF reçoivent une bonne réponse avec la page,
1 question hors document reçoit « je ne sais pas », et ruff, mypy et pytest passent.
