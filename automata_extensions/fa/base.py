"""Méthodes communes aux automates finis étendus : parcours, conversions et dessins."""

from __future__ import annotations

import json
import subprocess
from collections import deque
from itertools import islice, product
from pathlib import Path

from automata.fa.fa import FA


class ExtendedFA(FA):
    """Base abstraite : analyse, rendu et opérations communs aux automates finis."""

    @property
    def input_parameters(self) -> dict:
        """Paramètres reconstructibles, collectés sur tout le MRO, O(nombre d'attributs)."""
        names = {
            name
            for cls in type(self).__mro__
            for name in getattr(cls, "__slots__", ())
            if not name.startswith("_")
        }
        from inspect import signature

        accepted = signature(type(self)).parameters
        return {name: getattr(self, name) for name in names if name in accepted}

    def copy(self):
        """Copie indépendante du même type, sans copier les caches, O(|Q|+|E|)."""
        return type(self)(**self.input_parameters)

    def iter_shortest_words(self):
        """Itère les mots les plus courts, sans doublons, par BFS des sous-ensembles.

        S'arrête au premier niveau acceptant ; pas de déterminisation complète.
        Coût exponentiel au pire, proportionnel aux configurations explorées et
        aux mots produits. Les transitions epsilon ne coûtent aucune lettre.
        """
        nfa = self.to_nfa()
        start = nfa.epsilon_closure(nfa.initial_state)
        level = {start}
        seen = {start}
        layers = []
        while level and not any(s & nfa.final_states for s in level):
            edges, next_level = {}, set()
            for active in level:
                for symbol in sorted(nfa.input_symbols):
                    targets = set().union(*(nfa.transitions[q].get(symbol, ()) for q in active))
                    target = nfa.epsilon_closure_of_set(targets)
                    if target and target not in seen:
                        edges[active, symbol] = target
                        next_level.add(target)
            layers.append(edges)
            seen.update(next_level)
            level = next_level
        finals = {s for s in level if s & nfa.final_states}
        if not finals:
            return
        # Éliminer les branches qui n'atteignent pas un final au bon niveau.
        viable = [set() for _ in range(len(layers) + 1)]
        viable[-1] = finals
        for i in range(len(layers) - 1, -1, -1):
            viable[i] = {q for (q, _), r in layers[i].items() if r in viable[i + 1]}
        stack = [(start, "", 0)]
        while stack:
            active, word, depth = stack.pop()
            if depth == len(layers):
                yield word
                continue
            for symbol in sorted(nfa.input_symbols, reverse=True):
                target = layers[depth].get((active, symbol))
                if target in viable[depth + 1]:
                    stack.append((target, word + symbol, depth + 1))

    def shortest_words(self, limit: int | None = None) -> list[str]:
        """Liste des mots acceptés de longueur minimale ; limite entière >= 0.

        Même coût que iter_shortest_words, plus la mémoire de la liste produite.
        """
        if limit is not None and (not isinstance(limit, int) or limit < 0):
            raise ValueError("limit doit être un entier positif ou nul")
        return list(islice(self.iter_shortest_words(), limit))

    def _edges(self):
        """Itère sur (origine, symbole, destination), O(|E|)."""
        for q, row in self.transitions.items():
            for symbol, targets in row.items():
                if getattr(self, "_transition_targets_are_sets", False):
                    for target in targets:
                        yield q, symbol, target
                else:
                    yield q, symbol, targets

    def successors_graph(self, state):
        """Successeurs directs, O(|E|)."""
        self._check_state(state)
        return frozenset(r for q, _, r in self._edges() if q == state)

    # Algorithme 18 : Prédécesseurs
    def predecessors_graph(self, state):
        """Prédécesseurs directs, O(|E|)."""
        self._check_state(state)
        return frozenset(q for q, _, r in self._edges() if r == state)

    def _check_state(self, state):
        if state not in self.states:
            raise ValueError(f"État inconnu : {state!r}")

    # Algorithme 02 : BFS
    def bfs(self, start=None):
        """Parcours en largeur, O(|Q|+|E|)."""
        start = self.initial_state if start is None else start
        self._check_state(start)
        adj = {q: set() for q in self.states}
        for q, _, r in self._edges():
            adj[q].add(r)
        seen = {start}
        queue = deque([start])
        order = []
        while queue:
            q = queue.popleft()
            order.append(q)
            for r in sorted(adj[q], key=str):
                if r not in seen:
                    seen.add(r)
                    queue.append(r)
        return order

    # Algorithme 01 : DFS itératif et récursif
    def dfs(self, start=None, recursive=False):
        """Parcours en profondeur itératif ou récursif, O(|Q|+|E|)."""
        start = self.initial_state if start is None else start
        self._check_state(start)
        adj = {q: set() for q in self.states}
        for q, _, r in self._edges():
            adj[q].add(r)
        order, seen = [], set()
        if recursive:

            def visit(q):
                if q in seen:
                    return
                seen.add(q)
                order.append(q)
                for r in sorted(adj[q], key=str):
                    visit(r)

            visit(start)
        else:
            stack = [start]
            while stack:
                q = stack.pop()
                if q in seen:
                    continue
                seen.add(q)
                order.append(q)
                stack.extend(reversed(sorted(adj[q], key=str)))
        return order

    # Algorithme 03 : États accessibles
    # Algorithme 17 : Atteignables depuis état
    def reachable_states(self, state):
        """États atteignables depuis state (ε inclus), O(|Q|+|E|)."""
        return frozenset(self.bfs(start=state))

    # Algorithme 03 : États accessibles
    def accessible_states(self):
        """États accessibles depuis l'état initial, O(|Q|+|E|)."""
        return self.reachable_states(self.initial_state)

    # Algorithme 04 : Test d'accessibilité
    def is_accessible(self, state):
        """Teste l'accessibilité d'un état, O(|Q|+|E|)."""
        self._check_state(state)
        return state in self.accessible_states()

    # Algorithme 05 : États coaccessibles
    def coaccessible_states(self):
        """États qui peuvent atteindre un état final, O(|Q|+|E|)."""
        reverse = {q: set() for q in self.states}
        for q, _, r in self._edges():
            reverse[r].add(q)
        seen = set(self.final_states)
        queue = deque(seen)
        while queue:
            for q in reverse[queue.popleft()]:
                if q not in seen:
                    seen.add(q)
                    queue.append(q)
        return frozenset(seen)

    # Algorithme 06 : Test de coaccessibilité
    def is_coaccessible(self, state):
        """Teste la coaccessibilité, O(|Q|+|E|)."""
        self._check_state(state)
        return state in self.coaccessible_states()

    # Algorithme 07 : États utiles
    def useful_states(self):
        """Intersection accessible/coaccessible, O(|Q|+|E|)."""
        return self.accessible_states() & self.coaccessible_states()

    # Algorithme 09 : Test émondé
    def is_trim(self):
        """Vrai si tous les états sont utiles, O(|Q|+|E|)."""
        return self.useful_states() == self.states

    # Algorithme 13 : Langage vide
    def is_empty(self):
        """Langage vide si aucun final n'est accessible, O(|Q|+|E|)."""
        return not (self.accessible_states() & self.final_states)

    # Algorithme 10 : Composantes fortement connexes
    def strongly_connected_components(self):
        """Tarjan : composantes fortement connexes, O(|Q|+|E|)."""
        adj = {q: set() for q in self.states}
        for q, _, r in self._edges():
            adj[q].add(r)
        indices, low, stack, on_stack, components = {}, {}, [], set(), []
        counter = 0

        def visit(v):
            nonlocal counter
            indices[v] = low[v] = counter
            counter += 1
            stack.append(v)
            on_stack.add(v)
            for w in adj[v]:
                if w not in indices:
                    visit(w)
                    low[v] = min(low[v], low[w])
                elif w in on_stack:
                    low[v] = min(low[v], indices[w])
            if low[v] == indices[v]:
                part = set()
                while True:
                    w = stack.pop()
                    on_stack.remove(w)
                    part.add(w)
                    if w == v:
                        break
                components.append(frozenset(part))

        for q in sorted(self.states, key=str):
            if q not in indices:
                visit(q)
        return components

    # Algorithme 12 : Cycle depuis état
    def has_cycle_from(self, state):
        """Détecte un cycle accessible depuis state, O(|Q|+|E|)."""
        reachable = self.reachable_states(state)
        loops = {q for q, _, r in self._edges() if q == r}
        for component in self.strongly_connected_components():
            if not component.intersection(reachable):
                continue
            if len(component) > 1:
                return True
            q = next(iter(component))
            if q in loops:
                return True
        return False

    # Algorithme 11 : Cycle dans le graphe
    def has_cycle(self):
        """Détecte un cycle dans tout le graphe, O(|Q|+|E|)."""
        loops = {q for q, _, r in self._edges() if q == r}
        return any(len(c) > 1 or bool(c & loops) for c in self.strongly_connected_components())

    def is_strongly_connected(self) -> bool:
        """Tous les états appartiennent à une même SCC, O(|Q|+|E|)."""
        return len(self.strongly_connected_components()) == 1

    # Algorithme 14 : Test de finitude du langage
    def is_finite(self):
        """Langage fini ssi aucun cycle utile (ε inclus), O(|Q|+|E|)."""
        useful = self.useful_states()
        loops = {q for q, _, r in self._edges() if q == r}
        for component in self.strongly_connected_components():
            if not (component & useful):
                continue
            if len(component) > 1 or component & loops:
                return False
        return True

    def synchronized_product(self, other, state_name=None, is_final=None):
        """Produit parallèle : lettres communes synchrones, privées indépendantes.

        Renvoie ExtendedNFA. Les epsilon-transitions sont privées. state_name
        doit être injective sur les couples accessibles. Coût O(|Q1||Q2||Σ|)
        pour des DFA ; proportionnel aux paires de transitions pour des NFA.
        """
        from .nfa import ExtendedNFA

        left, right = ExtendedNFA._as_nfa(self), ExtendedNFA._as_nfa(other)
        alphabet = left.input_symbols | right.input_symbols
        shared = left.input_symbols & right.input_symbols
        initial = (left.initial_state, right.initial_state)
        names, pairs, transitions, finals = {}, {}, {}, set()

        def name(pair):
            if pair not in names:
                value = pair if state_name is None else state_name(*pair)
                if value in pairs and pairs[value] != pair:
                    raise ValueError("state_name associe le même nom à deux couples")
                names[pair], pairs[value] = value, pair
            return names[pair]

        queue, seen = deque([initial]), {initial}
        while queue:
            pair = queue.popleft()
            p, q = pair
            origin = name(pair)
            transitions[origin] = {}
            if is_final(p, q) if is_final else p in left.final_states and q in right.final_states:
                finals.add(origin)
            for symbol in sorted(alphabet | {""}):
                a = left.transitions.get(p, {}).get(symbol, ())
                b = right.transitions.get(q, {}).get(symbol, ())
                if symbol == "":
                    targets = {(r, q) for r in a} | {(p, r) for r in b}
                elif symbol in shared:
                    targets = set(product(a, b))
                elif symbol in left.input_symbols:
                    targets = {(r, q) for r in a}
                else:
                    targets = {(p, r) for r in b}
                if targets:
                    transitions[origin][symbol] = {name(r) for r in targets}
                for target in targets - seen:
                    seen.add(target)
                    queue.append(target)
        return ExtendedNFA(
            states=set(names.values()),
            input_symbols=set(alphabet),
            transitions=transitions,
            initial_state=name(initial),
            final_states=finals,
        )

    def to_gnfa(self):
        """Convertit en automate généralisé, O(|Q|²+|E|)."""
        from .gnfa import ExtendedGNFA

        return ExtendedGNFA.from_nfa(self.to_nfa())

    # Algorithme 55 : Automate ↔ grammaire régulière
    def to_grammar(self):
        """Grammaire linéaire à droite équivalente, O(|Q|+|E|) après conversion AFN.

        Un GNFA développe d'abord ses étiquettes regex. Une transition epsilon
        devient une production unitaire ; un état final reçoit la production ε.
        """
        from automata_extensions.grammar import RegularGrammar

        nfa = self.to_nfa()
        names = {state: f"Q{index}" for index, state in enumerate(sorted(nfa.states, key=repr))}
        rules = {name: [] for name in names.values()}
        for origin, symbol, target in nfa._edges():
            rules[names[origin]].append((symbol, names[target]))
        for state in nfa.final_states:
            rules[names[state]].append(("", None))
        return RegularGrammar(rules, names[nfa.initial_state], frozenset(nfa.input_symbols))

    # Algorithme 56 : Arbres de dérivation
    def derive_tree(self, word):
        """Arbre de dérivation du mot via la grammaire régulière associée, ou None.

        O(|P|·|w|) configurations, plus mémoire des chemins copiés par BFS.
        """
        return self.to_grammar().derive_tree(word)

    # Algorithme 40 : Export DOT
    def dot(self):
        """Retourne le code DOT, O(|Q|+|E|)."""
        names = {q: f"s{i}" for i, q in enumerate(sorted(self.states, key=str))}
        lines = [
            "digraph automaton {",
            "  rankdir=LR;",
            "  node [shape=circle];",
            "  __start [shape=point];",
            f"  __start -> {names[self.initial_state]};",
        ]
        for q in sorted(self.states, key=str):
            label = str(q).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            shape = "doublecircle" if q in self.final_states else "circle"
            lines.append(f'  {names[q]} [label="{label}", shape={shape}];')
        for q, a, r in sorted(self._edges(), key=lambda e: tuple(map(str, e))):
            sym = "ε" if a == "" else str(a)
            sym = sym.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            lines.append(f'  {names[q]} -> {names[r]} [label="{sym}"];')
        lines.append("}")
        return "\n".join(lines)

    def graph(self):
        """Objet graphviz.Source sans lancer dot, O(|Q|+|E|)."""
        from graphviz import Source

        return Source(self.dot())

    # Algorithme 41 : Export SVG/PDF/TikZ
    def render(self, filename, engine="dot"):
        """Rend un SVG, PNG ou PDF via dot.exe en sous-processus, O(rendu Graphviz)."""
        out = Path(filename)
        fmt = out.suffix.removeprefix(".").lower()
        if fmt not in {"svg", "pdf", "png"}:
            raise ValueError("Format attendu : .svg, .png ou .pdf")
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [engine, f"-T{fmt}", "-o", str(out)],
            input=self.dot(),
            text=True,
            capture_output=True,
            check=True,
        )
        return out

    # Algorithme 41 : Export SVG/PDF/TikZ
    def svg(self, filename="automate.svg"):
        """Exporte un SVG avec Graphviz."""
        return self.render(filename)

    # Algorithme 41 : Export SVG/PDF/TikZ
    def png(self, filename="automate.png"):
        """Exporte un PNG avec Graphviz."""
        return self.render(filename)

    # Algorithme 41 : Export SVG/PDF/TikZ
    def pdf(self, filename="automate.pdf"):
        """Exporte un PDF avec Graphviz."""
        return self.render(filename)

    # Algorithme 41 : Export SVG/PDF/TikZ
    def tikz(self):
        """Export TikZ autonome (placements simples en ligne). O(|Q|+|E|)."""
        ordered = sorted(self.states, key=str)
        names = {q: f"q{i}" for i, q in enumerate(ordered)}
        lines = [
            r"\begin{tikzpicture}[->,>=stealth,auto,semithick,"
            r" every state/.style={draw,circle,minimum size=7mm}]"
        ]
        for i, q in enumerate(ordered):
            opts = ["state"]
            if q == self.initial_state:
                opts.append("initial")
            if q in self.final_states:
                opts.append("accepting")
            label = _latex_escape(str(q))
            lines.append(rf"\node[{','.join(opts)}] ({names[q]}) at ({3 * i},0) {{{label}}};")
        for q, a, r in self._edges():
            sym = r"\varepsilon" if a == "" else r"\text{" + _latex_escape(str(a)) + "}"
            path = "loop above" if q == r else "bend left=25"
            lines.append(rf"\path ({names[q]}) edge[{path}] node{{$ {sym} $}} ({names[r]});")
        lines.append(r"\end{tikzpicture}")
        return "\n".join(lines)

    # Algorithme 41 : Export SVG/PDF/TikZ
    def latex(self):
        """Document LaTeX autonome contenant le diagramme TikZ."""
        return (
            r"\documentclass{standalone}"
            + "\n"
            + r"\usepackage{tikz}"
            + "\n"
            + r"\usepackage{amsmath}"
            + "\n"
            + r"\usetikzlibrary{automata,positioning,arrows.meta}"
            + "\n"
            + r"\begin{document}"
            + "\n"
            + self.tikz()
            + "\n"
            + r"\end{document}"
        )

    def animate(self, word):
        """Construit une animation HTML autonome de l'exécution d'un mot."""
        nfa = self.to_nfa()
        trace = nfa.execution_trace(word)
        steps = [
            {
                "state": ", ".join(map(str, sorted(active, key=repr))) or "∅",
                "symbol": "départ" if i == 0 else word[i - 1],
            }
            for i, active in enumerate(trace)
        ]
        accepted = bool(trace[-1] & nfa.final_states)

        payload = (
            json.dumps(
                {"steps": steps, "accepted": accepted},
                ensure_ascii=True,
            )
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("&", "\\u0026")
        )
        return f"""<!doctype html>
<html lang="fr">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Exécution de l'automate</title>
<style>
body {{ font: 16px system-ui, sans-serif; margin: 2rem; }}
.state {{ font-size: 1.5rem; font-weight: 700; }}
.result {{ margin: 1rem 0; }}
button {{ padding: .5rem 1rem; }}
</style>
<h1>Simulation de l'automate</h1>
<p id="step"></p>
<p class="state" id="state"></p>
<p class="result" id="result"></p>
<button id="next" type="button">Étape suivante</button>
<script>
const run = {payload};
let index = 0;
const step = document.getElementById("step");
const state = document.getElementById("state");
const result = document.getElementById("result");
const button = document.getElementById("next");
function render() {{
  const current = run.steps[index];
  step.textContent = `Étape ${{index}} / ${{run.steps.length - 1}} — symbole : ${{current.symbol}}`;
  state.textContent = current.state;
  result.textContent = index === run.steps.length - 1
    ? (run.accepted ? "Mot accepté" : "Mot rejeté")
    : "";
  button.disabled = index === run.steps.length - 1;
}}
button.addEventListener("click", () => {{ index += 1; render(); }});
render();
</script>
</html>"""


def _latex_escape(text):
    replacements = {
        "\\": r"\textbackslash{}",
        "{": r"\{",
        "}": r"\}",
        "$": r"\$",
        "&": r"\&",
        "#": r"\#",
        "%": r"\%",
        "_": r"\_",
        "^": r"\textasciicircum{}",
        "~": r"\textasciitilde{}",
    }
    return "".join(replacements.get(char, char) for char in text)
