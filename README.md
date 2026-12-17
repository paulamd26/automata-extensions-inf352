# Projet INF352 - Extension d'automata-lib

**Paul AMEDEGNATO** · Python 3.10+ · automata-lib 9.2.0 · Licence MIT

Extension pédagogique pour explorer, transformer et dessiner des automates finis.
Les **62 algorithmes du sujet** ont chacun un test numéroté dans
[tests/test_cahier_des_charges.py](tests/test_cahier_des_charges.py).
Les algorithmes sont écrits directement dans les classes et fonctions de
l'extension. `automata-lib` fournit les classes de base et la validation,
sans être modifiée.

## Découvrir le projet

- [Documentation PDF exhaustive](docs/Documentation_INF352.pdf) : API et exemples exécutables.
- [Notebook avec les dessins](examples/Demonstration_INF352.ipynb).
- [Démonstration des 62 algorithmes](examples/Tous_les_algorithmes.ipynb).

## Installation

**Python 3.10 ou plus récent** est requis. Python 3.12 convient.
Vérifier la version avec `python3 --version` (macOS/Linux) ou `py --version` (Windows).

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

## Premier exemple : un nombre pair de a

Les lettres b ne changent pas la parité. Le mot vide est accepté.

~~~python
from automata_extensions.fa import ExtendedDFA

automate = ExtendedDFA(
    states={"pair", "impair"}, input_symbols={"a", "b"},
    transitions={
        "pair": {"a": "impair", "b": "pair"},
        "impair": {"a": "pair", "b": "impair"},
    },
    initial_state="pair", final_states={"pair"},
)

print(automate.accepts("aab"))           # True
print(automate.accepts("ab"))            # False
print(automate.bfs())                   # ['pair', 'impair']
print(automate.run("aab")["accepted"])   # True

complement = automate.complement()
print(complement.accepts("ab"))         # True
print(automate.accepts("ab"))            # False : original conservé
~~~

![Automate de parité](docs/assets/parite.svg)

Dans un notebook, après la construction précédente :

~~~python
from IPython.display import HTML, SVG, display

display(SVG(automate.svg("parite.svg").read_text(encoding="utf-8")))
display(HTML(automate.animate("aab")))
~~~

`svg()` crée un fichier et renvoie son chemin ; `animate()` renvoie du HTML.

### Expression régulière vers automate

~~~python
from automata_extensions.fa import ExtendedNFA

afn = ExtendedNFA.from_regex_thompson("(a|b)*ab")
print(afn.accepts("aab"))       # True
print(afn.accepts("aba"))       # False
print(afn.shortest_words())    # ['ab']
print(afn.to_dfa().accepts("aab"))  # True
~~~

`from_regex()` réutilise le parseur d'automata-lib.
`from_regex_thompson()` utilise notre parseur : |, concaténation, *, parenthèses,
ε, ∅ et échappement par \.
Les sorties `to_regex()` et `to_regex_arden()` utilisent cette syntaxe classique ;
les relire avec `parse_regex()` ou `from_regex_thompson()`.

### Grammaire vers automate

~~~python
from automata_extensions.grammar import parse

g = parse("S -> abS | c")
print(g.to_nfa().accepts("ababc"))  # True
print(g.to_nfa().accepts("aba"))    # False
print(g.to_regex())               # (ab)*c
~~~

Une règle par ligne ; la première définit l'axiome. Les grammaires fortement
régulières sont aussi convertibles. Les autres sont refusées explicitement.
Un refus ne prouve pas que le langage est non régulier.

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
python -m ruff check automata_extensions tests examples setup_windows.py
python -m ruff format --check automata_extensions tests examples setup_windows.py
python -m build
~~~

Le PDF de référence est fourni dans `docs/Documentation_INF352.pdf`. Pour ouvrir
et exécuter les notebooks du dossier `examples/`, installe l'extra notebook puis
lance `python -m jupyterlab examples/` (facultatif).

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
