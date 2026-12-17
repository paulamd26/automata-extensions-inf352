"""Représentation immuable de productions hors-contexte et simplification."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from types import MappingProxyType


@dataclass(frozen=True)
class Terminal:
    """Un caractère terminal, par exemple Terminal('a')."""

    symbol: str

    def __post_init__(self):
        if len(self.symbol) != 1:
            raise ValueError("Un terminal doit contenir exactement un caractère")


@dataclass(frozen=True)
class Nonterminal:
    """Nom d'un non-terminal, par exemple Nonterminal('S')."""

    name: str


@dataclass(frozen=True)
class Empty:
    """Production du mot vide."""


@dataclass(frozen=True)
class TerminalOnly:
    """Production d'un mot terminal (éventuellement plusieurs caractères)."""

    terminal: str


@dataclass(frozen=True)
class TerminalAndNonterminal:
    """Mot terminal suivi d'un non-terminal, production linéaire à droite."""

    terminal: str
    nonterminal: str


@dataclass(frozen=True)
class Sequence:
    """Suite arbitraire de Terminal/Nonterminal ; tuple requis."""

    symbols: tuple[Terminal | Nonterminal, ...]


def symbols_of(production) -> tuple[Terminal | Nonterminal, ...]:
    """Vue uniforme d'une production, O(longueur du membre droit)."""
    if isinstance(production, Empty):
        return ()
    if isinstance(production, TerminalOnly):
        return tuple(Terminal(c) for c in production.terminal)
    if isinstance(production, TerminalAndNonterminal):
        return tuple(Terminal(c) for c in production.terminal) + (
            Nonterminal(production.nonterminal),
        )
    if isinstance(production, Sequence):
        return production.symbols
    raise TypeError(f"Production inconnue : {production!r}")


def production_from_symbols(symbols):
    """Construit la forme spécialisée d'une séquence, O(longueur)."""
    symbols = tuple(symbols)
    if not symbols:
        return Empty()
    if all(isinstance(s, Terminal) for s in symbols):
        return TerminalOnly("".join(s.symbol for s in symbols))
    if (
        isinstance(symbols[-1], Nonterminal)
        and len(symbols) > 1
        and all(isinstance(s, Terminal) for s in symbols[:-1])
    ):
        return TerminalAndNonterminal("".join(s.symbol for s in symbols[:-1]), symbols[-1].name)
    return Sequence(symbols)


@dataclass(frozen=True)
class Grammar:
    """Grammaire hors-contexte immuable, dictionnaire de productions par nom.

    La conversion en automate est réservée à la classe fortement régulière.
    Une grammaire refusée n'est pas nécessairement de langage non régulier.
    """

    productions: dict
    start: str
    terminals: frozenset[str] | None = None

    def __post_init__(self):
        normalized = {q: tuple(dict.fromkeys(values)) for q, values in self.productions.items()}
        if self.start not in normalized:
            raise ValueError("Axiome absent des productions")
        alphabet = set()
        for values in normalized.values():
            for p in values:
                for s in symbols_of(p):
                    if isinstance(s, Nonterminal) and s.name not in normalized:
                        raise ValueError(f"Non-terminal sans déclaration : {s.name}")
                    if isinstance(s, Terminal):
                        alphabet.add(s.symbol)
        if self.terminals is not None and not alphabet <= self.terminals:
            raise ValueError("Alphabet incomplet")
        object.__setattr__(self, "productions", MappingProxyType(normalized))
        object.__setattr__(
            self, "terminals", frozenset(alphabet if self.terminals is None else self.terminals)
        )

    @property
    def nonterminals(self) -> frozenset[str]:
        """Noms des non-terminaux, O(|N|)."""
        return frozenset(self.productions)

    def is_right_linear(self) -> bool:
        """Teste la forme terminal* puis au plus un non-terminal, O(taille grammaire)."""
        for values in self.productions.values():
            for p in values:
                symbols = symbols_of(p)
                if any(isinstance(s, Nonterminal) for s in symbols[:-1]):
                    return False
        return True

    def __str__(self):
        lines = ["N: " + " ".join(sorted(self.nonterminals))]
        for q in [self.start] + sorted(self.nonterminals - {self.start}):
            values = self.productions[q]
            if values:
                alternatives = [
                    " ".join(
                        s.name if isinstance(s, Nonterminal) else s.symbol for s in symbols_of(p)
                    )
                    or "ε"
                    for p in values
                ]
                lines.append(q + " -> " + " | ".join(alternatives))
            else:
                lines.append(q + " -> ∅")
        return "\n".join(lines)

    def simplify(self, eliminate_epsilon=False, eliminate_unit=False, merge_equivalent=False):
        """Supprime les symboles inutiles et, sur option, ε/unitaires et doublons.

        Retourne une nouvelle grammaire. L'élimination epsilon peut produire
        exponentiellement de nouvelles règles. Fusion structurelle par partition,
        sans prétendre décider l'équivalence générale des grammaires.
        """
        rules = {q: {symbols_of(p) for p in ps} for q, ps in self.productions.items()}
        nullable = set()
        while True:
            new = {
                q
                for q, ps in rules.items()
                if any(
                    all(isinstance(s, Nonterminal) and s.name in nullable for s in p) for p in ps
                )
            }
            if new <= nullable:
                break
            nullable |= new
        if eliminate_epsilon:
            rules = {
                q: {
                    tuple(s for s in choice if s is not None)
                    for p in ps
                    for choice in product(
                        *[
                            (s, None) if isinstance(s, Nonterminal) and s.name in nullable else (s,)
                            for s in p
                        ]
                    )
                    if any(s is not None for s in choice)
                }
                for q, ps in rules.items()
            }
            if self.start in nullable:
                rules[self.start].add(())
        if eliminate_unit:
            result = {}
            for q in rules:
                seen, stack = {q}, [q]
                while stack:
                    for p in rules[stack.pop()]:
                        if len(p) == 1 and isinstance(p[0], Nonterminal) and p[0].name not in seen:
                            seen.add(p[0].name)
                            stack.append(p[0].name)
                result[q] = {
                    p
                    for target in seen
                    for p in rules[target]
                    if not (len(p) == 1 and isinstance(p[0], Nonterminal))
                    and (p or not eliminate_epsilon or q == self.start)
                }
            rules = result
        productive = set()
        while True:
            new = {
                q
                for q, ps in rules.items()
                if any(all(isinstance(s, Terminal) or s.name in productive for s in p) for p in ps)
            }
            if new <= productive:
                break
            productive |= new
        rules = {
            q: {p for p in ps if all(isinstance(s, Terminal) or s.name in productive for s in p)}
            for q, ps in rules.items()
            if q in productive or q == self.start
        }
        reachable, stack = {self.start}, [self.start]
        while stack:
            for p in rules[stack.pop()]:
                for s in p:
                    if isinstance(s, Nonterminal) and s.name not in reachable:
                        reachable.add(s.name)
                        stack.append(s.name)
        rules = {q: ps for q, ps in rules.items() if q in reachable}
        if merge_equivalent:
            classes = {q: 0 for q in rules}
            while True:
                signatures, updated = {}, {}
                for q in sorted(rules):
                    signature = frozenset(
                        tuple(
                            ("n", classes[s.name])
                            if isinstance(s, Nonterminal)
                            else ("t", s.symbol)
                            for s in p
                        )
                        for p in rules[q]
                    )
                    updated[q] = signatures.setdefault(signature, len(signatures))
                if all(
                    (classes[p] == classes[q]) == (updated[p] == updated[q])
                    for p in rules
                    for q in rules
                ):
                    classes = updated
                    break
                classes = updated
            representatives = {
                v: min(q for q in rules if classes[q] == v) for v in set(classes.values())
            }
            representatives[classes[self.start]] = self.start
            rules = {
                representatives[classes[q]]: {
                    tuple(
                        Nonterminal(representatives[classes[s.name]])
                        if isinstance(s, Nonterminal)
                        else s
                        for s in p
                    )
                    for p in ps
                }
                for q, ps in rules.items()
            }
        normalized = {
            q: tuple(production_from_symbols(p) for p in sorted(ps, key=lambda p: (not p, repr(p))))
            for q, ps in rules.items()
        }
        return Grammar(normalized, self.start, self.terminals)

    def to_regex(self) -> str:
        """Expression de la grammaire fortement régulière, ∅ si vide ; coût exponentiel."""
        from .regular import grammar_to_regex

        return grammar_to_regex(self)

    def to_nfa(self):
        """AFN de Thompson après résolution des composantes ; coût exponentiel."""
        from automata_extensions.regex.derivatives import to_nfa

        from .regular import grammar_to_regex_ast

        result = to_nfa(grammar_to_regex_ast(self))
        return type(result)(
            states=result.states,
            input_symbols=self.terminals,
            transitions=result.transitions,
            initial_state=result.initial_state,
            final_states=result.final_states,
        )

    def accepts(self, word: str) -> bool:
        """Reconnaissance pour la classe fortement régulière via l'AFN associé."""
        return self.to_nfa().accepts(word)

    def derive(self, word: str):
        """Dérivation gauche BFS pour une grammaire linéaire à droite, sinon erreur.

        Les dérivations générales ne sont pas bornées arbitrairement : elles ne
        sont pas exposées ici. O(|P|·|w|) configurations, plus copie des traces.
        """
        if not self.is_right_linear():
            raise ValueError("Les dérivations exigent une grammaire linéaire à droite")
        from .right_linear import RegularGrammar

        rules = {}
        for q, ps in self.productions.items():
            rules[q] = []
            for p in ps:
                symbols = symbols_of(p)
                target = (
                    symbols[-1].name if symbols and isinstance(symbols[-1], Nonterminal) else None
                )
                terminal = "".join(s.symbol for s in symbols if isinstance(s, Terminal))
                rules[q].append((terminal, target))
        return RegularGrammar(rules, self.start).derive(word)
