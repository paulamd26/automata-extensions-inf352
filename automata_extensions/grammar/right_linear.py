"""Grammaires linéaires droites : productions A -> aB ou A -> ε."""

import subprocess
from collections import deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DerivationTree:
    """Arbre syntaxique d'une dérivation d'une grammaire régulière."""

    nonterminal: str
    terminal: str
    child: "DerivationTree | None" = None

    def word(self):
        """Mot terminal lu aux feuilles."""
        suffix = "" if self.child is None else self.child.word()
        return self.terminal + suffix

    def sequence(self):
        """Étapes successives de la dérivation gauche."""
        result = [self.nonterminal]
        prefix = ""
        node = self
        while True:
            prefix += node.terminal
            if node.child is None:
                result.append(prefix)
                return tuple(result)
            result.append(prefix + node.child.nonterminal)
            node = node.child

    def to_dot(self):
        """Description Graphviz de l'arbre de dérivation."""
        lines = ["digraph derivation {", "  node [shape=box];"]
        counter = 0

        def visit(tree, parent=None):
            nonlocal counter
            node_id = f"n{counter}"
            counter += 1
            lines.append(f'  {node_id} [label="{_dot_escape(tree.nonterminal)}"];')
            if parent is not None:
                lines.append(f"  {parent} -> {node_id};")
            terminal_id = f"n{counter}"
            counter += 1
            label = tree.terminal if tree.terminal else "ε"
            lines.append(f'  {terminal_id} [label="{_dot_escape(label)}"];')
            lines.append(f"  {node_id} -> {terminal_id};")
            if tree.child is not None:
                visit(tree.child, node_id)

        visit(self)
        lines.append("}")
        return "\n".join(lines)

    def to_svg(self, filename="derivation.svg", engine="dot"):
        """Rend l'arbre en SVG via Graphviz."""
        output = Path(filename)
        if output.suffix.lower() != ".svg":
            raise ValueError("Le fichier de sortie doit avoir l'extension .svg")
        subprocess.run(
            [engine, "-Tsvg", "-o", str(output)],
            input=self.to_dot(),
            text=True,
            capture_output=True,
            check=True,
        )
        return output


def _dot_escape(text):
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


@dataclass(frozen=True)
class RegularGrammar:
    """Grammaire immuable avec productions normalisées.

    rules : dictionnaire non-terminal -> liste (terminal, non-terminal|None).
    Complexity: construction O(|P|), reconnaissance par NFA O(|w|·|P|).
    """

    rules: dict
    start: str
    alphabet: frozenset[str] | None = None

    def __post_init__(self):
        normalized = {
            str(q): tuple((str(a), str(r) if r is not None else None) for a, r in productions)
            for q, productions in self.rules.items()
        }
        if self.start not in normalized:
            raise ValueError("Symbole initial absent des règles")
        for productions in normalized.values():
            for a, r in productions:
                if r is not None and r not in normalized:
                    raise ValueError("Production non régulière ou cible inconnue")
        from types import MappingProxyType

        object.__setattr__(self, "rules", MappingProxyType(normalized))
        used = frozenset(c for ps in normalized.values() for word, _ in ps for c in word)
        alphabet = used if self.alphabet is None else frozenset(self.alphabet)
        if not used <= alphabet or any(len(c) != 1 for c in alphabet):
            raise ValueError("Alphabet invalide ou incomplet")
        object.__setattr__(self, "alphabet", alphabet)

    # Algorithme 55 : Automate ↔ grammaire régulière
    def to_nfa(self):
        """Grammaire → AFN, O(|P|)."""
        from automata_extensions.fa import ExtendedNFA

        sink = "__final__"
        while sink in self.rules:
            sink += "_"
        states = set(self.rules) | {sink}
        alphabet = set(self.alphabet)
        transitions = {q: {} for q in states}
        finals = {sink}
        counter = 0
        for q, productions in self.rules.items():
            for a, r in productions:
                alphabet.update(a)
                if not a and r is None:
                    finals.add(q)
                else:
                    destination = sink if r is None else r
                    if not a:
                        transitions[q].setdefault("", set()).add(destination)
                        continue
                    origin = q
                    for i, symbol in enumerate(a):
                        if i == len(a) - 1:
                            target = destination
                        else:
                            target = f"__grammar_{counter}"
                            counter += 1
                            while target in states:
                                target = f"__grammar_{counter}"
                                counter += 1
                            states.add(target)
                            transitions[target] = {}
                        transitions[origin].setdefault(symbol, set()).add(target)
                        origin = target
        return ExtendedNFA(
            states=states,
            input_symbols=alphabet,
            transitions=transitions,
            initial_state=self.start,
            final_states=finals,
        )

    def accepts(self, word):
        """Reconnaissance via l'automate associé."""
        return self.to_nfa().accepts(word)

    def derive(self, word):
        """Renvoie une dérivation gauche valide ou None (BFS), O(|P|·|w|)."""
        queue = deque([(self.start, 0, (self.start,))])
        seen = set()
        while queue:
            q, i, path = queue.popleft()
            if (q, i) in seen:
                continue
            seen.add((q, i))
            for a, r in self.rules[q]:
                if a == "" and r is None and i == len(word):
                    return path + (word,)
                if word.startswith(a, i) and r is not None:
                    ni = i + len(a)
                    queue.append((r, ni, path + (word[:ni] + r,)))
                elif r is None and a and word.startswith(a, i) and i + len(a) == len(word):
                    return path + (word,)
        return None

    # Algorithme 56 : Arbres de dérivation
    def derive_tree(self, word):
        """Construit un arbre de dérivation du mot, ou ``None`` s'il est rejeté."""
        queue = deque([(self.start, 0, ())])
        seen = set()
        while queue:
            nonterminal, offset, path = queue.popleft()
            configuration = (nonterminal, offset)
            if configuration in seen:
                continue
            seen.add(configuration)
            for terminal, target in self.rules[nonterminal]:
                if not word.startswith(terminal, offset):
                    continue
                next_offset = offset + len(terminal)
                step = (nonterminal, terminal, target)
                if target is None:
                    if next_offset == len(word):
                        steps = path + (step,)
                        tree = None
                        for lhs, symbol, _ in reversed(steps):
                            tree = DerivationTree(lhs, symbol, tree)
                        return tree
                else:
                    queue.append((target, next_offset, path + (step,)))
        return None

    def leftmost_derivation(self, word):
        """Retourne les étapes d'une dérivation gauche du mot."""
        tree = self.derive_tree(word)
        return None if tree is None else tree.sequence()

    def rightmost_derivation(self, word):
        """Retourne les étapes d'une dérivation droite du mot."""
        return self.leftmost_derivation(word)

    def to_grammar(self):
        """Vue Grammar générale de cette grammaire régulière, O(taille productions)."""
        from .grammar import Grammar, Nonterminal, Terminal, production_from_symbols

        return Grammar(
            {
                q: [
                    production_from_symbols(
                        [Terminal(c) for c in terminal]
                        + ([] if target is None else [Nonterminal(target)])
                    )
                    for terminal, target in ps
                ]
                for q, ps in self.rules.items()
            },
            self.start,
            self.alphabet,
        )

    def simplify(self, eliminate_epsilon=False, eliminate_unit=False, merge_equivalent=False):
        """Simplifie via Grammar, résultat Grammar ; epsilon peut être exponentiel."""
        return self.to_grammar().simplify(eliminate_epsilon, eliminate_unit, merge_equivalent)

    def to_regex(self):
        """Expression classique de la grammaire par Arden, coût exponentiel au pire."""
        return self.to_grammar().to_regex()
