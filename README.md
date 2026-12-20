# Projet INF352 - Extension d'automata-lib

**Paul AMEDEGNATO** · Python 3.10+ · automata-lib 9.2.0 · Licence MIT

Extension pédagogique pour explorer, transformer et dessiner des automates finis.
Les **62 algorithmes du sujet** ont chacun un test numéroté dans
[tests/test_cahier_des_charges.py](tests/test_cahier_des_charges.py).
Les algorithmes sont écrits directement dans les classes et fonctions de
l'extension. `automata-lib` fournit les classes de base et la validation,
sans être modifiée.

## Découvrir le projet

- [Télécharger la présentation vidéo de Paul AMEDEGNATO (MP4, 241 Mio)](https://github.com/paulamd26/automata-extensions-inf352/releases/download/v1.0/AMEDEGNATO_Paul.mp4) ou [ouvrir la Release v1.0](https://github.com/paulamd26/automata-extensions-inf352/releases/tag/v1.0).
- [Consulter la documentation PDF](docs/Documentation_INF352.pdf) avec 189 exemples exécutables.
- [Explorer les automates en images](examples/Demonstration_INF352.ipynb).
- [Exécuter les 62 algorithmes dans le notebook](examples/Tous_les_algorithmes.ipynb).

### Suivre les 13 démonstrations

La page 2 du PDF donne accès au code et aux tests des 13 algorithmes retenus
pour la présentation. Les numéros des fiches correspondent aux sections du
notebook des 62 algorithmes.

| Question | Fiches dans l’ordre de la présentation |
|---|---|
| Pourquoi un mot est-il accepté ou refusé ? | 15 Reconnaissance · 16 Trace d’exécution |
| Quels états peut-on atteindre ou supprimer ? | 01 Parcours en profondeur · 02 Parcours en largeur · 03 États accessibles · 08 Émondage |
| Comment transformer un automate déterministe ? | 21 Complétion · 22 Complément · 32 Minimisation |
| Comment passer d’un automate non déterministe à un automate déterministe ? | 34 ε-fermeture · 35 Déterminisation |
| Comment construire un automate à partir d’une expression régulière ? | 51 Construction de Thompson |
| Comment une grammaire produit-elle un mot ? | 56 Arbre de dérivation |

## Installation

**Python 3.10 ou plus récent** est requis. Python 3.12 convient.
Vérifier la version avec `python3 --version` (macOS/Linux) ou `py --version` (Windows).

Récupérer le dépôt, puis se placer dans son dossier :

~~~bash
git clone https://github.com/paulamd26/automata-extensions-inf352.git
cd automata-extensions-inf352
~~~

### macOS et Linux

À la racine du projet :

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,notebook]"
python -m pytest -v
~~~

### Windows (PowerShell)

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,notebook]"
.\.venv\Scripts\python.exe -m pytest -v
~~~

Le raccourci facultatif `py setup_windows.py --notebook` effectue l'installation.
Le script Windows reste à valider sur Windows.

### Graphviz et notebooks

Installer le programme système [Graphviz](https://graphviz.org/download/) et
vérifier `dot -V`. Le paquet Python graphviz ne contient pas le programme dot.
Graphviz est nécessaire aux dessins SVG/PNG/PDF, pas aux autres algorithmes.
Le rendu utilise un processus séparé ; Manim et pygraphviz ne sont pas requis.

Sur macOS avec Homebrew :

~~~bash
brew install graphviz
dot -V
~~~

Pour ouvrir les notebooks dans l'environnement activé :

~~~bash
python -m jupyterlab examples/
~~~

Sous Windows, remplacer `python` par `.\.venv\Scripts\python.exe`.
Dans VS Code, ouvrir le dossier du projet, puis un `.ipynb`. Sélectionner le noyau
Python de `.venv` et cliquer sur « Exécuter tout » (*Run All*). Si une ancienne copie
du projet a déjà été importée, cliquer d'abord sur « Redémarrer le noyau » (*Restart Kernel*).


## Démarrage rapide

Cet automate reconnaît les mots contenant un nombre pair de `a` :

~~~python
from automata_extensions.fa import ExtendedDFA

automate = ExtendedDFA(
    states={"pair", "impair"},
    input_symbols={"a", "b"},
    transitions={
        "pair": {"a": "impair", "b": "pair"},
        "impair": {"a": "pair", "b": "impair"},
    },
    initial_state="pair",
    final_states={"pair"},
)

assert automate.accepts("aab")
assert not automate.accepts("ab")
assert automate.shortest_words() == [""]  # Le mot vide est accepté.
assert automate.minimize().is_equivalent(automate)
assert automate.complement().accepts("ab")
print(automate.run("aab"))
~~~

Construire un automate depuis une expression régulière ou une grammaire :

~~~python
from automata_extensions.fa import ExtendedNFA
from automata_extensions.grammar import RegularGrammar

nfa = ExtendedNFA.from_regex_thompson("(a|b)*abb")
dfa = nfa.to_dfa().minimize()
assert dfa.accepts("aabb")
assert not dfa.accepts("abab")
print(dfa.to_regex())

grammaire = RegularGrammar({"S": [("a", "S"), ("b", None)]}, "S")
assert grammaire.accepts("aab")
print(grammaire.derive_tree("aab").sequence())
~~~

Après installation de Graphviz, `automate.svg("automate.svg")` exporte le dessin
du premier exemple. Les algorithmes de calcul fonctionnent sans Graphviz.

## Fonctionnalités

| Domaine | Contenu |
|---|---|
| Graphe | BFS, DFS, accessibilité, coaccessibilité, émondage, SCC, cycles |
| Décisions | Langage vide/fini/universel, déterminisme, inclusion, équivalence, isomorphisme |
| Transformations | Complétion, complément, minimisation, automate résiduel, quotients |
| Langages | Union, intersection, différence, concaténation, étoile, miroir, shuffle, produit synchronisé |
| Regex | AST, parseur, simplification, dérivées, Thompson, élimination, Arden |
| Grammaires | Conversions, arbres, simplification, résolution fortement régulière |
| Algèbre | Myhill-Nerode, morphismes, monoïde syntaxique |
| Présentation | DOT, SVG, PNG, PDF, TikZ, LaTeX, animation HTML, mots les plus courts |

<details>
<summary>Voir les 62 algorithmes et leurs méthodes Python</summary>

| Numéro | Algorithme demandé | Implémentation |
|---|---|---|
| 1 | DFS itératif et récursif | `dfs` |
| 2 | BFS | `bfs` |
| 3 | États accessibles | `accessible_states` |
| 4 | Test d'accessibilité | `is_accessible` |
| 5 | États coaccessibles | `coaccessible_states` |
| 6 | Test de coaccessibilité | `is_coaccessible` |
| 7 | États utiles | `useful_states` |
| 8 | Émondage | `trim` DFA/NFA |
| 9 | Test émondé | `is_trim` |
| 10 | Composantes fortement connexes | `strongly_connected_components` |
| 11 | Cycle dans le graphe | `has_cycle` |
| 12 | Cycle depuis état | `has_cycle_from` |
| 13 | Langage vide | `is_empty` |
| 14 | Langage infini | `is_finite` (DFA graphe utile, NFA par DFA) |
| 15 | Reconnaissance | `accepts` : simulation locale DFA/NFA |
| 16 | Trace d'exécution | `execution_trace`, `run` |
| 17 | Atteignables depuis état | `reachable_states` |
| 18 | Prédécesseurs | `predecessors_graph` |
| 19 | Sous-automate induit | `induced_subautomaton` |
| 20 | Test complet | `is_complete` DFA |
| 21 | Complétion | `complete` DFA |
| 22 | Complément | `complement` DFA |
| 23 | Produit cartésien | `product` DFA |
| 24 | Inclusion | `is_included_in` DFA |
| 25 | Égalité de langages | `is_equivalent` DFA, NFA via DFA |
| 26 | Isomorphisme | `is_isomorphic_to` DFA (force brute si inaccessibles) |
| 27 | Préfixe-clos | `is_prefix_closed` DFA |
| 28 | Sous-langage préfixe-clos | `prefix_closed_sublanguage` DFA |
| 29 | États distinguables | `distinguishable_states` DFA |
| 30 | Classes Myhill–Nerode | `equivalence_classes` DFA |
| 31 | Test minimal | `is_minimal` DFA |
| 32 | Minimisation | `minimize` (remplissage de table local) |
| 33 | Test déterministe | `is_deterministic` DFA/NFA |
| 34 | ε-fermeture | `epsilon_closure` et `_of_set` |
| 35 | Déterminisation | `to_dfa` / `determinize` : sous-ensembles et fermetures ε locaux |
| 36 | Reverse | `reverse` DFA/NFA |
| 37 | Suppression des ε | `remove_epsilon_transitions` |
| 38 | Langage universel | `is_universal` DFA |
| 39 | Élimination états ε-AFEND | `to_regex` : élimination locale sur AST |
| 40 | Export DOT | `dot` |
| 41 | Export SVG/PDF/TikZ | `svg`, `pdf`, `tikz`, `latex`; TikZ simple |
| 42 | Union | DFA/NFA |
| 43 | Intersection | DFA/NFA |
| 44 | Différence | DFA |
| 45 | Concaténation | NFA et DFA (retour AFN-ε) |
| 46 | Étoile de Kleene | NFA et DFA (retour AFN-ε) |
| 47 | Quotient gauche | `left_quotient_word` DFA |
| 48 | Quotient droit | `right_quotient_word` DFA |
| 49 | Dérivées de Brzozowski | AST, parseur, simplification et dérivées |
| 50 | Automate de Brzozowski | `brzozowski_minimize` DFA |
| 51 | Regex → NFA, Thompson | `regex.to_nfa` construit un AFN-ε de Thompson ; `NFA.from_regex` reste un wrapper |
| 52 | NFA → DFA | `to_dfa` : construction locale des sous-ensembles accessibles |
| 53 | DFA → regex, élimination | `to_regex` : élimination locale sur AST |
| 54 | DFA → regex, Arden | `to_regex_arden` |
| 55 | Automate ↔ grammaire régulière | `to_grammar`, `ExtendedNFA.from_grammar` et `from_grammar_string` |
| 56 | Arbres de dérivation | `RegularGrammar.derive_tree` et export DOT/SVG |
| 57 | Lemme d'Arden | `solve_arden` |
| 58 | Systèmes d'équations rationnelles | `solve_arden_system` et `to_regex_arden` |
| 59 | Quotients Myhill–Nerode du langage | `myhill_nerode_quotients` |
| 60 | Automate résiduel | `residual_automaton` |
| 61 | Morphismes | `is_morphism_to`, `quotient_by`, `project` |
| 62 | Monoïde syntaxique | `syntactic_monoid` |

</details>

## Architecture

Les commentaires `# Algorithme 01` à `# Algorithme 62` dans `automata_extensions`
reprennent les numéros du sujet. Un même numéro peut apparaître dans les versions
DFA et NFA d'un algorithme. Les fonctions auxiliaires restent sans numéro.
Les méthodes communes, comme BFS et DFS, sont écrites dans `ExtendedFA`.
Les méthodes propres aux DFA et NFA sont dans `ExtendedDFA` et `ExtendedNFA`.

Quelques choix d'implémentation :

- **Déterminisation** : chaque état du DFA représente un ensemble d'états du NFA.
  Le calcul tient compte des transitions ε et ne construit que les ensembles accessibles.
  Les fermetures ε déjà calculées sont réutilisées pendant chaque appel.
- **Minimisation** : le remplissage d'une table repère les paires d'états
  distinguables. La variante de Brzozowski enchaîne deux fois les opérations
  de renversement et de déterminisation.
- **Inclusion** : pour vérifier que tout mot accepté par A l'est aussi par B,
  l'extension vérifie que le langage de la différence A ∖ B est vide.
- **Grammaires** : la conversion conserve l'alphabet et crée des états
  intermédiaires lorsqu'une règle produit plusieurs lettres successives.

~~~text
automata_extensions/
    fa/
        base.py                 # ExtendedFA : méthodes communes et dessins
        dfa.py                  # ExtendedDFA
        nfa.py                  # ExtendedNFA
        gnfa.py                 # ExtendedGNFA
    regex/                      # AST, dérivées, Thompson et élimination
    grammar/                    # Grammaires, parseur et solveur
tests/                          # Tests numérotés et cas complémentaires
examples/                       # Notebooks et exemples exécutables
docs/                           # PDF, explications et schémas
~~~

Chaque dossier Python contient un `__init__.py`.
`.venv` contient les dépendances locales. `__pycache__` et `.pytest_cache` sont
des caches automatiques, exclus du rendu par `.gitignore`.

## Tests

~~~bash
python -m pytest -v
python -m pytest tests/test_cahier_des_charges.py -v
python -m pytest tests/test_dfa.py -v
python -m pytest --cov=automata_extensions --cov-report=term-missing
python -m ruff check automata_extensions tests examples docs/build_documentation.py setup_windows.py
python -m ruff format --check automata_extensions tests examples docs/build_documentation.py setup_windows.py
python -m build
~~~

Le PDF de référence est fourni dans `docs/Documentation_INF352.pdf`.
Les exemples autonomes sont définis dans `examples/api_examples.py` et exécutés
par `tests/test_documentation.py`.

Pour régénérer le PDF et actualiser les extraits de code du notebook des
62 algorithmes (Graphviz requis) :

~~~bash
python -m pip install -e ".[docs]"
python docs/build_documentation.py --sync-notebooks
~~~

Le générateur exécute les 189 exemples avant de construire le PDF. Pour ouvrir
et exécuter les notebooks, installer l'extra `notebook`, puis lancer
`python -m jupyterlab examples/`.

### Validation de la version 1.0.0

Lors de la validation sous macOS avec Python 3.12.16, automata-lib 9.2.0
et Graphviz 16.1.2, **333 tests ont réussi, sans test ignoré**, dont les
62 tests numérotés et 189 exemples d'API. Les deux notebooks ont été exécutés
sans erreur. Les exports SVG, PNG et PDF ont également été vérifiés.

Les tests de `tests/test_local_algorithms.py` vérifient notamment que les
calculs locaux fonctionnent quand les méthodes correspondantes de la
bibliothèque d'origine sont désactivées.

## Conventions et limites

- Toutes les transformations créent un nouvel automate.
- Les opérations binaires de DFA exigent le même alphabet. Le produit synchronisé
  traite les alphabets différents.
- `minimize()` construit un **DFA minimal complet**. Dans cette convention,
  `is_minimal()` est faux sur un DFA partiel.
- `quotient_by()` refuse les fusions qui ne préservent pas transitions et finalité.
- Les heuristiques regex dites optimum ne garantissent pas la taille minimale.
- Déterminisation, regex et monoïde peuvent avoir une taille exponentielle.
- DFS récursif et Tarjan peuvent atteindre la limite de récursion.
- TikZ utilise un placement simple ; sa compilation nécessite une distribution TeX.
- Les calculs numérotés 01 à 62 sont locaux. Les outils complémentaires
  `from_regex`, `shuffle_product` et les adaptations GNFA réutilisent encore
  certaines méthodes d'automata-lib, indiquées dans le PDF.
- L'extension se concentre sur les automates finis ; elle ne réimplémente pas les
  automates à pile ni les machines de Turing.

## Auteur et licence

Bibliothèque d'origine : **automata-lib**, créée par **Caleb Evans** et ses
contributeurs : [projet d'origine](https://github.com/caleb531/automata).
L'extension de **Paul AMEDEGNATO** est sous licence MIT. [LICENSE](LICENSE)
conserve la mention de copyright originale de la version 9.2.0.
