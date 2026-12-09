# Distribution de garmin-codemode-mcp

État au 9 décembre 2026. Objectif : zéro dépense, un maximum de personnes qui connaissent et installent le serveur.

Règle de lecture : tout ce qui demande un compte, un jeton, une publication ou une soumission est une étape de Nathan.

## Où on en est (9 décembre 2026, nuit)

| Canal | État |
|---|---|
| PyPI | Fait : `garmin-codemode-mcp` 0.1.1 |
| Registre MCP officiel | Fait : `io.github.bidulelabs/garmin-codemode` 0.1.1 |
| Release GitHub et `.mcpb` | Fait : v0.1.1, `.mcpb` avec l'icône |
| Description et topics GitHub | Fait |
| Icône du plugin et du `.mcpb` | Fait (PR #5) |
| Glama | Fiche réclamée (`glama.json`, PR #10) et synchronisée. Note 0.1.0 : outils A (4,1/5), cohérence A, maintenance C. La 0.1.1 sera reconstruite par la publication automatique de Glama, note à relire ensuite. Badge dans le README. |
| Sécurité | Test de sécurité fait, correctifs dans la 0.1.1 (PR #12). Dependabot, secret scanning, CodeQL et signalement privé activés. |
| awesome-mcp-servers | Entrée prête (action 4), PR à ouvrir sur le go de Nathan |
| Annuaire Anthropic (plugin) | À soumettre par Nathan (action 3) |
| mcp.so, Smithery | À soumettre par Nathan |
| Lancement public | Possible : les correctifs de sécurité sont publiés |

## Constat de départ

- Le dépôt `bidulelabs/garmin-codemode-mcp` est public. Les topics GitHub sont posés (mcp, mcp-server, model-context-protocol, garmin, garmin-connect, code-mode, claude) mais la description reste vide, et `garmin-codemode-mcp` n'existe pas sur PyPI (le nom est libre, vérifié le 9 décembre).
- Le registre MCP officiel contient déjà 25 serveurs Garmin (recherche `garmin` sur `registry.modelcontextprotocol.io`). Le plus connu, `Taxuspt/garmin_mcp`, a 1 614 étoiles et publie `garmin-mcp` sur PyPI. Être listé ne suffit donc pas : ce qui nous distingue (3 outils, coût de contexte fixe, réponses calculées dans un bac à sable) doit apparaître avec des chiffres. Ces chiffres viennent de la PR 2.
- La bibliothèque `cyberjunky/python-garminconnect` a 3 315 étoiles et une catégorie Discussions "Show and tell" où des serveurs MCP voisins ont déjà été présentés.
- Frein principal à l'adoption : il faut installer `uv` avec une commande dans un terminal. La connexion Garmin, elle, se fait depuis le 9 décembre dans une page du navigateur ouverte par le serveur (PR #4, essayée sur un vrai compte).

## Ce que la branche prépare déjà

| Fichier | Rôle | Statut |
|---|---|---|
| `.github/workflows/release.yml` | Sur tag `v*` : tests, build, PyPI (trusted publishing), registre MCP (OIDC), release GitHub avec le `.whl`, le `.tar.gz` et le `.mcpb` | Inerte tant que PyPI n'est pas configuré. Jamais exécuté. |
| `scripts/set-version.sh` | Met la même version dans `pyproject.toml`, `uv.lock`, `server.json`, `plugin/` et `mcpb/`. Le workflow échoue si le tag ne correspond pas aux fichiers. | Lancé en local avec 0.1.0, aucun changement. |
| `server.json` | Fiche du registre MCP, nom `io.github.bidulelabs/garmin-codemode` | Valide contre le schéma 2025-12-11 |
| `README.md` | Ligne `mcp-name:` (preuve de propriété exigée par le registre pour PyPI), badges PyPI, installation en `uvx garmin-codemode-mcp`, liens en un clic Cursor et VS Code, commande Codex, plugin Claude Code | Les commandes PyPI ne marchent qu'après la publication (voir ordre de fusion) |
| `plugin/` et `.claude-plugin/marketplace.json` | Plugin Claude Code et Cowork, et marketplace dans le dépôt lui-même | `claude plugin validate --strict` passe, marketplace valide |
| `mcpb/` | Bundle Claude Desktop (`manifest.json` qui lance `uvx garmin-codemode-mcp==<version>`) | `mcpb validate` et `mcpb pack` passent |
| `glama.json` | Réclamation de la fiche Glama (maintainer `nathg31`, à vérifier) | Non testé |
| `docs/launch-posts.md` | Brouillons Show HN et Reddit en anglais | Chiffres en placeholders |

Ordre : la PR 1 (le serveur) est fusionnée. Fusionner cette PR, puis poser le tag dans la même minute si possible. Le README et le plugin annoncent une version PyPI qui n'existe qu'après le tag.

## Plan classé

Classement par portée utile divisée par l'effort. "CI" = automatisé par `release.yml` une fois la configuration faite.

| Rang | Action | Audience | Effort de Nathan | CI | Qui |
|---|---|---|---|---|---|
| 1 | PyPI + tag `v0.1.0` | Tout le monde : `uvx garmin-codemode-mcp` devient possible, et tous les autres canaux en dépendent | 20 min | Oui | Nathan (compte PyPI) |
| 2 | Registre MCP officiel | Source de données des annuaires (PulseMCP annonce la reprendre à la réouverture de ses soumissions) et des clients qui interrogent le registre | 0 min de plus | Oui, même tag | Nathan (rôle Owner de l'organisation) |
| 3 | Annuaire Anthropic (plugin) | Annuaire de claude.ai : utilisateurs de Claude Code et de Cowork | 45 min + attente de revue | Non | Nathan (plan Claude payant) |
| 4 | Glama puis `awesome-mcp-servers` | 98 983 étoiles pour la liste, Glama est son prérequis | 40 min | Non | Nathan (compte GitHub) |
| 5 | Show HN, r/ClaudeAI, r/mcp, Discussions de garminconnect | Plus gros pic de visibilité, une seule fois | 2 h dont la présence dans les commentaires | Non | Nathan, texte écrit à la main |
| 6 | Smithery avec le `.mcpb` | Annuaire de serveurs, taille d'audience non trouvée | 15 min | Non | Nathan (compte Smithery) |
| 7 | mcp.so | Annuaire, taille non trouvée | 5 min | Non | Nathan |
| 8 | Description de la fiche GitHub (les topics sont faits) | Recherche GitHub | 2 min | Non | Un admin de l'organisation (Nathan n'a que le droit maintain) |

Déjà fait par la branche, sans action : liens en un clic Cursor et VS Code, commande Codex, marketplace Claude Code dans le dépôt, `.mcpb` sideload pour Claude Desktop.

## Action 1 : PyPI et tag (rang 1) et registre MCP (rang 2)

Un seul tag déclenche PyPI, le registre MCP et la release GitHub. Le trusted publishing évite tout jeton : GitHub prouve son identité à PyPI.

Étapes de Nathan :

1. Créer un compte sur pypi.org, avec double authentification.
2. Sur pypi.org, "Your projects", "Publishing", "Add a new pending publisher" (GitHub). Remplir : nom du projet `garmin-codemode-mcp`, propriétaire `bidulelabs`, dépôt `garmin-codemode-mcp`, workflow `release.yml`, environnement `pypi`.
3. Sur GitHub, dépôt, Settings, Environments, "New environment", nom exact `pypi`. Ajouter Nathan comme relecteur obligatoire pour garder un clic de validation avant chaque publication. Cette étape demande un admin du dépôt : Nathan n'a que le droit maintain, donc un admin de l'organisation (stephpasquini) la fait, ou accorde le droit admin sur le dépôt.
4. Obtenir le rôle Owner de l'organisation `bidulelabs` pour Nathan, ce que seul un Owner existant (stephpasquini) peut accorder. Le registre MCP n'accorde un espace de noms `io.github.<organisation>/` qu'aux Owners, et la connexion interactive du CLI ne fonctionne pas pour une organisation (issue 1468 du registre). La connexion OIDC depuis GitHub Actions, utilisée par le workflow, fonctionne.
5. Fusionner la PR de distribution (la PR 1 est déjà fusionnée). Vérifier que la version de `pyproject.toml` est celle voulue, sinon `scripts/set-version.sh X.Y.Z` et un commit.
6. Poser le tag :

```bash
git tag v0.1.0
git push origin v0.1.0
```

7. Valider le déploiement `pypi` dans l'onglet Actions. Surveiller les quatre jobs : `build`, `publish-pypi`, `publish-mcp-registry`, `github-release`.
8. Vérifier :

```bash
curl -s https://pypi.org/pypi/garmin-codemode-mcp/json | jq -r .info.version
curl -s "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.bidulelabs/garmin-codemode" | jq '.servers[].server.name'
uvx --from garmin-codemode-mcp garmin-codemode-mcp-login
```

Pièges :

- Une version PyPI ne se remplace jamais. Si `publish-pypi` réussit et qu'un job suivant échoue, relancer seulement le job en échec (le registre MCP est relancé en boucle 5 fois pour laisser PyPI se propager). Un vrai défaut dans le paquet se corrige en 0.1.1.
- Le job `publish-pypi` échoue si l'éditeur en attente n'est pas configuré exactement comme à l'étape 2 (nom du workflow et de l'environnement compris).
- Le registre MCP est en préversion : "breaking changes or data resets may occur".
- Le workflow n'a jamais tourné. Premier tag = premier test. Si l'on veut une répétition sans risque, créer d'abord le même éditeur en attente sur test.pypi.org et copier le workflow sur un dépôt de test (non fait ici).

## Action 3 : annuaire Anthropic, plugin (rang 3)

Fait important : l'annuaire n'accepte plus les extensions Desktop `.mcpb` ("the directory no longer accepts local MCP servers packaged as desktop extensions"). Un serveur local passe par un plugin. C'est le dossier `plugin/`.

Où il s'exécute (tableau officiel de support) : Claude Code et Cowork (session sur l'ordinateur de l'utilisateur) chargent le serveur local, le chat de claude.ai l'ignore. Le public est donc Claude Code et Cowork, pas le chat web ni mobile.

Étapes de Nathan, après l'action 1 (le plugin fige `garmin-codemode-mcp==0.1.0`, qui doit exister sur PyPI) :

1. Avoir un plan claude.ai payant (Pro, Max, Ultra, Team ou Enterprise). Les comptes gratuits ne peuvent pas soumettre. La fiche appartient à l'organisation du compte qui soumet : choisir le bon compte dès le départ.
2. Aller sur claude.ai/directory/manage, "Submit new", "Plugin bundle".
3. Renseigner le dépôt `https://github.com/bidulelabs/garmin-codemode-mcp` et le dossier du plugin : `plugin`.
4. Cliquer "Validate", corriger tout ce qui est marqué "Blocks", valider de nouveau. Attendu : une mention "Runs a pinned npx or uvx package", qui met la version en attente d'un relecteur humain (ce n'est pas un rejet). Le README du plugin décrit tout ce que le plugin exécute et envoie, comme demandé par le scan de sécurité.
5. Soumettre. Les versions suivantes sont reprises automatiquement depuis la branche suivie, avec un nouveau scan à chaque commit. Le champ `version` de `plugin/.claude-plugin/plugin.json` doit monter à chaque version : `set-version.sh` s'en charge.

Point à décider par Nathan : facultativement `privacyPolicyUrl` dans `plugin.json` (non exigé par la liste de contrôle). L'icône est en place (`plugin/icon.png`).

Sans attendre la revue, la marketplace du dépôt marche dès que la branche est poussée :

```bash
claude plugin marketplace add bidulelabs/garmin-codemode-mcp
claude plugin install garmin-codemode@bidulelabs
```

Piège de séquence : la branche suivie contient un plugin figé sur la version à publier. Entre la fusion d'une montée de version et la fin du job PyPI, le plugin pointe vers une version pas encore publiée. Fusionner la montée de version et pousser le tag dans la même minute.

## Action 4 : Glama puis awesome-mcp-servers (rang 4)

`punkpeye/awesome-mcp-servers` (98 983 étoiles) exige, pour chaque nouvelle entrée, un lien retour vers une fiche Glama (badge dans le README ou lien depuis le site). Faire donc Glama d'abord.

Glama :

1. Sur glama.ai/mcp/servers, ajouter le serveur avec l'URL GitHub (Glama indexe aussi seul les dépôts publics, la fiche existe peut-être déjà mais sans propriétaire).
2. Se connecter avec GitHub pour réclamer la fiche. Le dépôt est dans une organisation : `glama.json` à la racine est déjà prêt, avec `maintainers: ["nathg31"]`. Vérifier que c'est bien le compte GitHub qui réclame, sinon corriger le fichier puis recommencer la réclamation.
3. Pour obtenir un score : sur la page du score, configurer le build Dockerfile, "Deploy", puis "Make Release" avec la version.
4. Copier le badge de la page du score dans le README (adresse attendue : `https://glama.ai/mcp/servers/bidulelabs/garmin-codemode-mcp/badges/score.svg`, à confirmer sur la page, un badge peut s'afficher avant tout score).

awesome-mcp-servers :

1. Forker le dépôt, éditer `README.md`, ajouter dans la section "🏃 Sports" (où sont déjà plusieurs serveurs Garmin), en respectant l'ordre alphabétique (entre `bartokulus/openfoot-mcp` et `cloudbet/sports-mcp-server` au 9 décembre) :

```markdown
- [bidulelabs/garmin-codemode-mcp](https://github.com/bidulelabs/garmin-codemode-mcp) [![bidulelabs/garmin-codemode-mcp MCP server](https://glama.ai/mcp/servers/bidulelabs/garmin-codemode-mcp/badges/score.svg)](https://glama.ai/mcp/servers/bidulelabs/garmin-codemode-mcp) 🐍 🏠 🍎 🪟 🐧 - Garmin Connect in code mode: three tools, the model writes a Python script and only its answer reaches the context. Writes workouts, asks before each run.
```

2. Ouvrir la PR avec un titre clair et la mention du lien Glama dans la description (les liens retour sont vérifiés avant fusion).

## Action 5 : lancement public (rang 5)

À faire une fois que 1 à 3 sont en place et que la PR 2 a des chiffres. Les brouillons sont dans `docs/launch-posts.md`.

| Lieu | Audience (estimations de sites de suivi, à vérifier) | Règles connues |
|---|---|---|
| Show HN | Pic de trafic de quelques heures | Il faut pouvoir essayer sans inscription. Texte écrit à la main : les consignes de HN demandent de ne pas poster de texte généré ni retouché par un modèle. Ne demander de votes à personne. Rester dans les commentaires. |
| r/ClaudeAI | environ 1,27 million (novembre 2026) | Projet gratuit, détail de l'usage de Claude, peu de promotion, pas de lien de parrainage, seuil de karma. Lire la barre latérale avant. |
| r/mcp | environ 90 000 à 120 000 | Étiquette Showcase, divulgation, serveur réellement utilisable. Écrire aux modérateurs en cas de doute. |
| r/ClaudeCode | environ 390 000 | Même esprit que r/ClaudeAI. |
| Discussions de `python-garminconnect` (Show and tell) | 3 315 étoiles, audience très ciblée, des serveurs MCP voisins y sont déjà présentés | Ouvrir une discussion dans "Show and tell", dire que le serveur est construit sur la bibliothèque et en remercier l'auteur. |
| r/Garmin (environ 650 000) et r/trailrunning (environ 410 000) | Coureurs, pas développeurs | Promotion souvent restreinte : demander aux modérateurs d'abord, et présenter une réponse chiffrée à une question de coureur, pas l'architecture. Ne pas commencer par là. |

Conseils :

- Étaler les publications sur plusieurs jours. Un message par lieu, adapté, jamais copié.
- Dire que le projet n'est pas affilié à Garmin.
- Si la comparaison avec `garmin_mcp` est publiée, la faire correcte et reproductible (PR 2). Prévenir son auteur avant est une politesse qui évite un mauvais départ. Ne rien poster dans ses issues.
- Les chiffres du prototype (19 à 58 % de coût en moins avec Sonnet 5.5) ne doivent pas servir tels quels : attendre la PR 2.

## Autres canaux (rangs 6 à 8)

- Smithery : une extension locale s'y publie sous forme de bundle MCPB, plus par `smithery.yaml`. Télécharger `garmin-codemode-mcp.mcpb` depuis la release, puis `smithery mcp publish ./garmin-codemode-mcp.mcpb -n bidulelabs/garmin-codemode` après connexion à son compte. Le manifeste est de type `python` parce que le CLI Smithery ne reconnaît que node, python et binary (d'après la pull request d'un projet qui a migré, non vérifié directement).
- mcp.so : formulaire de soumission, seul champ obligatoire l'URL du dépôt. Il propose une option payante à 39 dollars (publication sans revue, mise en avant) : ne pas la prendre, l'objectif est zéro dépense.
- PulseMCP : les soumissions sont fermées pour l'instant, la page dit publier d'abord sur le registre MCP officiel. Rien à faire, c'est l'action 2.
- Fiche GitHub : les topics sont déjà posés. La description n'a pas pu l'être, car Nathan n'a que le droit maintain sur le dépôt. Un admin de l'organisation (stephpasquini) lance, ou accorde le droit admin à Nathan :

```bash
gh repo edit bidulelabs/garmin-codemode-mcp \
  --description "Garmin Connect MCP server in code mode: the model writes a Python script, only its answer reaches the context"
```

- Claude Desktop : l'annuaire n'accepte plus les `.mcpb`, mais le fichier de la release s'ouvre d'un double clic. Il lance `uvx`, donc `uv` doit être installé, et la connexion Garmin se fait ensuite dans une page du navigateur, à la première question.
- Cursor, VS Code, Codex : liens et commande dans le README. À vérifier une fois poussé : GitHub doit afficher les liens `cursor://` et `vscode:` comme des liens cliquables. Sinon, passer par `https://insiders.vscode.dev/redirect?url=<lien vscode encodé>` pour VS Code et lister seulement le JSON pour Cursor.

## Ce qui a été vérifié, et ce qui ne l'a pas été

Vérifié en local : `server.json` contre le schéma 2025-12-11 (description de 98 caractères, limite 100) ; `claude plugin validate ./plugin --strict` et `claude plugin validate .` ; `mcpb validate` et `mcpb pack` ; `set-version.sh 0.1.0` sans différence ; syntaxe YAML de `release.yml`.

Non vérifié : l'exécution de `release.yml` (aucun tag poussé), la validation du portail de l'annuaire (elle contrôle plus que la CLI), `uvx garmin-codemode-mcp==0.1.0` (rien sur PyPI), l'affichage des liens Cursor et VS Code sur GitHub, le badge Glama, les règles actuelles de chaque subreddit (seulement des résumés tiers trouvés). Les tailles d'audience viennent de sites de suivi aux chiffres divergents : ce sont des ordres de grandeur.

## Sources

- Registre MCP : `docs/modelcontextprotocol-io/quickstart.mdx`, `package-types.mdx`, `authentication.mdx`, `github-actions.mdx` du dépôt `modelcontextprotocol/registry`.
- MCPB : `MANIFEST.md` du dépôt `modelcontextprotocol/mcpb`.
- Plugins Claude : code.claude.com/docs/en/plugins/publish.md et manifest-reference.md ; claude.com/docs/directory/publish ; claude.com/docs/plugins/pre-submission-checklist ; claude.com/docs/plugins/platform-support.
- `punkpeye/awesome-mcp-servers`, `CONTRIBUTING.md` et `README.md`.
- Pages de soumission de PulseMCP et de mcp.so ; documentation de Smithery via la recherche web ; modèles de liens Cursor et VS Code relevés dans des README publics (auth0-mcp-server, mcp-server-kubernetes).
