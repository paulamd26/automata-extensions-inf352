"""Adaptation des GNFA d'automata-lib au socle commun."""

from __future__ import annotations

from automata.fa.gnfa import GNFA
from automata.fa.nfa import NFA

from .base import ExtendedFA


class ExtendedGNFA(ExtendedFA, GNFA):
    """GNFA : arêtes étiquetées par des regex de la syntaxe automata-lib.

    Les parcours portent sur les arêtes non vides. Les calculs de langage
    passent par l'expansion des étiquettes en AFN, jamais par un comptage
    naïf des cycles du graphe généralisé.
    """

    def _edges(self):
        """Arêtes dont l'étiquette n'est pas le langage vide, O(|Q|²)."""
        for origin, row in self.transitions.items():
            for target, label in row.items():
                if label is not None:
                    yield origin, label, target

    @classmethod
    def from_base(cls, gnfa):
        """Copie d'un GNFA existant, O(|Q|²)."""
        return cls(
            states=set(gnfa.states),
            input_symbols=set(gnfa.input_symbols),
            transitions={q: dict(row) for q, row in gnfa.transitions.items()},
            initial_state=gnfa.initial_state,
            final_state=gnfa.final_state,
        )

    def to_nfa(self):
        """Développe chaque étiquette regex en AFN ; coût total des Thompson."""
        from .nfa import ExtendedNFA

        names = {q: ("state", i) for i, q in enumerate(sorted(self.states, key=repr))}
        states = set(names.values())
        transitions = {q: {} for q in states}
        for index, (p, label, q) in enumerate(self._edges()):
            fragment = NFA.from_regex(label, input_symbols=self.input_symbols)
            mapping = {r: ("edge", index, i) for i, r in enumerate(fragment.states)}
            states.update(mapping.values())
            for r, row in fragment.transitions.items():
                transitions[mapping[r]] = {
                    a: {mapping[t] for t in targets} for a, targets in row.items()
                }
            transitions[names[p]].setdefault("", set()).add(mapping[fragment.initial_state])
            for r in fragment.final_states:
                transitions[mapping[r]].setdefault("", set()).add(names[q])
        return ExtendedNFA(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=names[self.initial_state],
            final_states={names[self.final_state]},
        )

    def to_dfa(self):
        """Développe puis déterminise ; coût exponentiel au pire."""
        return self.to_nfa().to_dfa()

    def to_regex(self):
        """Expression en syntaxe classique ε/∅ par expansion et élimination d'états.

        Le coût et la taille de l'expression peuvent être exponentiels.
        """
        return self.to_nfa().to_regex()

    def accepts(self, word: str) -> bool:
        """Reconnaissance par expansion des regex ; coût de l'expansion + simulation."""
        return self.to_nfa().accepts(word)

    def accepts_input(self, input_str: str) -> bool:
        """Reconnaissance compatible automata-lib, même coût que accepts."""
        return self.accepts(input_str)

    def run(self, word):
        """Trace sur l'AFN développé, et non sur les arêtes regex atomiques."""
        return self.to_nfa().run(word)

    def is_finite(self):
        """Finitude via l'AFN ; une étoile peut être portée par une seule arête."""
        return self.to_nfa().is_finite()
