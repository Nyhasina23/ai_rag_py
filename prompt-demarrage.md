On démarre le projet chatbot-rh : un chatbot agentique basé sur le RAG qui répond aux questions sur des
documents de type règlement intérieur, en citant ses sources.

Lis d'abord CLAUDE.md en entier. Il fixe l'architecture (clean architecture avec ports & adapters), les
règles de code, les choix techniques, les règles de sécurité et le contenu de l'étape 1. Respecte-le
pendant toute la session ; si une demande de ma part le contredit, signale-le avant d'agir.

Ce que j'attends en priorité :
- une architecture claire, maintenable et évolutive sur le long terme ;
- un code propre de niveau Python senior, facile à lire, bien structuré, sans redondance ;
- aucune dépendance à un fichier central qui ferait tout : changer de LLM, d'embeddings ou de base
  vectorielle doit se limiter à la config ou à un seul adapter ;
- des fichiers courts et focalisés, jamais des centaines de lignes dans un seul fichier ;
- des design patterns utilisés quand ils servent, jamais de sur-ingénierie.

Déroulé pour l'étape 1 :
1. Vérifie l'environnement (Python 3.12+, uv) et dis-moi ce qui manque.
2. Propose-moi le plan avant d'écrire du code : la liste des fichiers à créer, les signatures des ports
   (Protocol) et des modèles du domaine, et le rôle de chaque adapter. Attends ma validation.
3. Une fois validé : initialise le projet avec uv (pyproject avec ruff, mypy strict, pytest), .gitignore,
   .env.example (LLM_BASE_URL, LLM_API_KEY, LLM_MODEL et les réglages de chunking), puis implémente par
   couche : domain → application (+ tests avec fakes) → infrastructure → bootstrap → CLI.
4. Télécharge le PDF Acme dans data/sources/.
5. Je mets moi-même ma clé Groq dans .env : ne lis jamais et n'affiche jamais ce fichier.
6. À la fin : lance ruff, mypy et pytest, puis donne-moi les commandes pour ingérer et poser une question.
   Résume en quelques lignes les décisions de conception importantes (pas d'explication ligne par ligne).

Commence par les points 1 et 2, puis attends ma réponse.
