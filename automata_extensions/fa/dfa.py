"""Automate déterministe étendu ; automata-lib demeure inchangé."""

from collections import deque
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, TypeAlias

from automata.fa.dfa import DFA

from .base import ExtendedFA

Transformation: TypeAlias = tuple[int, ...]


@dataclass(frozen=True)
class SyntacticMonoid:
    """Monoïde fini des transformations d'états induites par les mots."""

    states: tuple[object, ...]
    elements: frozenset[Transformation]
    generators: Mapping[str, Transformation]
    identity: Transformation

    def __post_init__(self):
        object.__setattr__(self, "generators", MappingProxyType(dict(self.generators)))

    # Algorithme 62 : Monoïde syntaxique
    def multiply(self, first: Transformation, second: Transformation) -> Transformation:
        """Produit correspondant à la lecture de ``first`` puis ``second``."""
        if first not in self.elements or second not in self.elements:
            raise ValueError("Les facteurs doivent appartenir au monoïde")
        return tuple(second[state] for state in first)

    def __len__(self):
        return len(self.elements)

    def __iter__(self):
        return iter(self.elements)


class ExtendedDFA(ExtendedFA, DFA):
    """DFA avec algorithmes pédagogiques et retours immuables."""

    @classmethod
    def from_base(cls, dfa):
        """Recrée un DFA étendu équivalent, O(|Q|+|E|)."""
        return cls(
            states=set(dfa.states),
            input_symbols=set(dfa.input_symbols),
            transitions={q: dict(t) for q, t in dfa.transitions.items()},
            initial_state=dfa.initial_state,
            final_states=set(dfa.final_states),
            allow_partial=getattr(dfa, "allow_partial", False),
        )

    # Algorithme 08 : Émondage
    def trim(self):
        """Supprime les états inutiles, sans altérer self, O(|Q|+|E|).

        Un DFA doit avoir un état initial. Si le langage est vide,
        renvoie un DFA à un état non final.
        """
        useful = self.useful_states()
        if not useful or self.initial_state not in useful:
            return type(self)(
                states={"__empty__"},
                input_symbols=set(self.input_symbols),
                transitions={"__empty__": {}},
                initial_state="__empty__",
                final_states=set(),
                allow_partial=True,
            )
        transitions = {
            q: {a: r for a, r in self.transitions[q].items() if r in useful} for q in useful
        }
        return type(self)(
            states=set(useful),
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=set(self.final_states & useful),
            allow_partial=True,
        )

    # Algorithme 19 : Sous-automate induit
    def induced_subautomaton(self, states):
        """Restriction induite ; initial obligatoire dans states, O(|Q|+|E|)."""
        states = set(states)
        if not states <= self.states or self.initial_state not in states:
            raise ValueError("États invalides ou état initial absent")
        transitions = {
            q: {a: r for a, r in self.transitions[q].items() if r in states} for q in states
        }
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=set(self.final_states & states),
            allow_partial=True,
        )

    # Algorithme 20 : Test complet
    def is_complete(self):
        """Teste la totalité des transitions, O(|Q|·|Σ|)."""
        return all(set(self.transitions[q]) == set(self.input_symbols) for q in self.states)

    # Algorithme 33 : Test déterministe
    def is_deterministic(self):
        """Un DFA est déterministe par définition."""
        return True

    # Algorithme 21 : Complétion
    def complete(self, trap="__sink__"):
        """Ajoute un puits uniquement si nécessaire, O(|Q|·|Σ|)."""
        if self.is_complete():
            return type(self).from_base(self)
        while trap in self.states:
            trap += "_"
        states = set(self.states) | {trap}
        transitions = {
            q: {a: self.transitions[q].get(a, trap) for a in self.input_symbols}
            for q in self.states
        }
        transitions[trap] = {a: trap for a in self.input_symbols}
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=set(self.final_states),
        )

    # Algorithme 22 : Complément
    def complement(self, *, retain_names=False, minify=False):
        """Inverse les finals après complétion, O(|Q|·|Σ|)."""
        dfa = self.complete()
        result = type(self)(
            states=set(dfa.states),
            input_symbols=set(dfa.input_symbols),
            transitions={q: dict(row) for q, row in dfa.transitions.items()},
            initial_state=dfa.initial_state,
            final_states=set(dfa.states - dfa.final_states),
        )
        return result.minimize(keep_original_names=retain_names) if minify else result

    # Algorithme 38 : Langage universel
    def is_universal(self):
        """Langage universel ssi le complément est vide."""
        return self.complement().is_empty()

    # Algorithme 23 : Produit cartésien
    def product(self, other, is_final=None):
        """Produit synchronisé accessible, O(|Q1|·|Q2|·|Σ|)."""
        if self.input_symbols != other.input_symbols:
            raise ValueError("Les alphabets doivent être identiques")
        left, right = self.complete(), type(self).from_base(other).complete()
        if is_final is None:

            def is_final(p, q):
                return p in left.final_states and q in right.final_states

        initial = (left.initial_state, right.initial_state)
        queue, states, transitions, final = deque([initial]), {initial}, {}, set()
        while queue:
            p, q = queue.popleft()
            pair = (p, q)
            if is_final(p, q):
                final.add(pair)
            transitions[pair] = {}
            for a in sorted(self.input_symbols):
                target = (left.transitions[p][a], right.transitions[q][a])
                transitions[pair][a] = target
                if target not in states:
                    states.add(target)
                    queue.append(target)
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=initial,
            final_states=final,
        )

    # Algorithme 43 : Intersection
    def intersection(self, other):
        """Intersection de langages via produit, O(|Q1||Q2||Σ|)."""
        return self.product(other)

    # Algorithme 42 : Union
    def union(self, other):
        """Union de langages via produit, O(|Q1||Q2||Σ|)."""
        a, b = self.complete(), type(self).from_base(other).complete()
        return a.product(b, lambda p, q: p in a.final_states or q in b.final_states)

    # Algorithme 44 : Différence
    def difference(self, other):
        """L(self) privé de L(other), O(|Q1||Q2||Σ|)."""
        a, b = self.complete(), type(self).from_base(other).complete()
        return a.product(b, lambda p, q: p in a.final_states and q not in b.final_states)

    # Algorithme 24 : Inclusion
    def is_included_in(self, other):
        """Décide l'inclusion en testant L1\\L2 vide."""
        return self.difference(other).is_empty()

    def is_disjoint_from(self, other):
        """Teste si l'intersection des deux langages est vide."""
        return self.intersection(other).is_empty()

    # Algorithme 25 : Égalité de langages
    def is_equivalent(self, other):
        """Équivalence de langages : différence symétrique vide."""
        return self.counterexample(other) is None

    # Algorithme 25 : Égalité de langages
    def counterexample(self, other):
        """Plus court mot distinguant les deux DFA, ou None, O(|Q1||Q2||Σ|)."""
        if self.input_symbols != other.input_symbols:
            raise ValueError("Alphabets distincts")
        left, right = self.complete(), type(self).from_base(other).complete()
        start = (left.initial_state, right.initial_state)
        queue = deque([(start, "")])
        seen = {start}
        while queue:
            (p, q), word = queue.popleft()
            if (p in left.final_states) != (q in right.final_states):
                return word
            for a in sorted(self.input_symbols):
                pair = (left.transitions[p][a], right.transitions[q][a])
                if pair not in seen:
                    seen.add(pair)
                    queue.append((pair, word + a))
        return None

    # Algorithme 26 : Isomorphisme
    def is_isomorphic_to(self, other):
        """Recherche un renommage bijectif respectant état initial, finals et transitions.

        O(|Q|²+|E|) sur des DFA accessibles ; on compare les états
        inaccessibles via exploration exhaustive des permutations (factoriel).
        """
        if self.input_symbols != other.input_symbols or len(self.states) != len(other.states):
            return False

        def extend(mapping, p, q):
            mapping = dict(mapping)
            queue = deque([(p, q)])
            while queue:
                p, q = queue.popleft()
                if p in mapping:
                    if mapping[p] != q:
                        return None
                    continue
                if q in mapping.values() or ((p in self.final_states) != (q in other.final_states)):
                    return None
                mapping[p] = q
                for symbol in self.input_symbols:
                    a, b = self.transitions[p], other.transitions[q]
                    if (symbol in a) != (symbol in b):
                        return None
                    if symbol in a:
                        queue.append((a[symbol], b[symbol]))
            return mapping

        def search(mapping):
            if mapping is None:
                return False
            if len(mapping) == len(self.states):
                return True
            p = next(q for q in sorted(self.states, key=repr) if q not in mapping)
            return any(search(extend(mapping, p, q)) for q in other.states - set(mapping.values()))

        return search(extend({}, self.initial_state, other.initial_state))

    # Algorithme 16 : Trace d'exécution
    def execution_trace(self, word):
        """Triplets (origine, lettre, destination) ; O(|word|)."""
        q, trace = self.initial_state, []
        for a in word:
            if a not in self.input_symbols or a not in self.transitions[q]:
                return trace
            target = self.transitions[q][a]
            trace.append((q, a, target))
            q = target
        return trace

    # Algorithme 16 : Trace d'exécution
    def run(self, word):
        """Trace avec verdict et rejet explicite, O(|word|)."""
        trace = self.execution_trace(word)
        accepted = self.accepts(word)
        return {"word": word, "transitions": trace, "accepted": accepted}

    # Algorithme 15 : Reconnaissance
    def accepts(self, word):
        """Simule la lecture du mot dans le DFA, O(|word|)."""
        state = self.initial_state
        for symbol in word:
            row = self.transitions.get(state, {})
            if symbol not in self.input_symbols or symbol not in row:
                return False
            state = row[symbol]
        return state in self.final_states

    # Algorithme 32 : Minimisation
    def minimize(self, keep_original_names=False):
        """DFA minimal complet, classes nommées par frozenset ou représentant.

        Raffinement de table local, O(|Q|³|Σ|) au pire. Les états inaccessibles
        sont retirés ; le résiduel vide est conservé s'il est accessible.
        """
        dfa = self.complete()
        accessible = dfa.accessible_states()
        groups = [c & accessible for c in dfa.equivalence_classes() if c & accessible]
        names = {c: min(c, key=repr) if keep_original_names else c for c in groups}
        mapping = {q: names[c] for c in groups for q in c}
        return type(self)(
            states=set(names.values()),
            input_symbols=set(dfa.input_symbols),
            transitions={
                names[c]: {a: mapping[dfa.transitions[next(iter(c))][a]] for a in dfa.input_symbols}
                for c in groups
            },
            initial_state=mapping[dfa.initial_state],
            final_states={mapping[q] for q in dfa.final_states & accessible},
        )

    # Algorithme 29 : États distinguables
    def pair_table(self):
        """Table paire -> round de distinction (None si équivalente), O(|Q|³|Σ|)."""
        dfa = self.complete()
        states = sorted(dfa.states, key=repr)
        table = {
            frozenset((p, q)): (0 if (p in dfa.final_states) != (q in dfa.final_states) else None)
            for i, p in enumerate(states)
            for q in states[i + 1 :]
        }
        round_number = 1
        while True:
            newly_marked = []
            for pair, mark in table.items():
                if mark is not None:
                    continue
                p, q = tuple(pair)
                if any(
                    table.get(frozenset((dfa.transitions[p][a], dfa.transitions[q][a]))) is not None
                    for a in dfa.input_symbols
                ):
                    newly_marked.append(pair)
            if not newly_marked:
                return table
            for pair in newly_marked:
                table[pair] = round_number
            round_number += 1

    def pair_table_str(self, show_round=False):
        """Table triangulaire ASCII ; x = distinguable, . = équivalente, O(|Q|³|Σ|)."""
        states = sorted(self.complete().states, key=repr)
        table = self.pair_table()
        lines = ["    " + " ".join(map(str, states[:-1]))]
        for i, p in enumerate(states[1:], 1):
            marks = [table[frozenset((p, q))] for q in states[:i]]
            lines.append(
                str(p)
                + " : "
                + " ".join("." if m is None else str(m) if show_round else "x" for m in marks)
            )
        return "\n".join(lines)

    def print_pair_table(self, show_round=False):
        """Affiche la table triangulaire sur stdout, O(|Q|³|Σ|)."""
        print(self.pair_table_str(show_round))

    # Algorithme 29 : États distinguables
    def distinguishable_states(self):
        """Paires distinguables par raffinement de table, O(|Q|³|Σ|) au pire."""
        return frozenset(pair for pair, mark in self.pair_table().items() if mark is not None)

    # Algorithme 30 : Classes Myhill–Nerode
    def equivalence_classes(self):
        """Partition des états en classes de Myhill–Nerode."""
        dfa = self.complete()
        distinct = dfa.distinguishable_states()
        classes = []
        for q in sorted(dfa.states, key=str):
            for group in classes:
                if frozenset({q, next(iter(group))}) not in distinct:
                    group.add(q)
                    break
            else:
                classes.append({q})
        return [frozenset(group) for group in classes]

    # Algorithme 31 : Test minimal
    def is_minimal(self):
        """Minimal ssi accessible et toutes les classes sont singletons."""
        return (
            self.is_complete()
            and self.accessible_states() == self.states
            and all(len(c) == 1 for c in self.equivalence_classes())
        )

    # Algorithme 27 : Préfixe-clos
    def is_prefix_closed(self):
        """Tout préfixe d'un mot accepté est accepté, O(|Q|+|E|)."""
        return self.useful_states() <= self.final_states

    # Algorithme 28 : Sous-langage préfixe-clos
    def prefix_closed_sublanguage(self):
        """Plus grand sous-langage préfixe-clos de L, O(|Q||Σ|).

        Un mot n'est conservé que si lui-même et tous ses préfixes
        appartiennent à L. Dès le premier état non final, on va au puits.
        """
        dfa = self.complete()
        name = "__reject__"
        while name in dfa.states:
            name += "_"
        transitions = {}
        for q in dfa.states:
            transitions[q] = {}
            for a, r in dfa.transitions[q].items():
                transitions[q][a] = r if q in dfa.final_states and r in dfa.final_states else name
        transitions[name] = {a: name for a in dfa.input_symbols}
        return type(self)(
            states=set(dfa.states) | {name},
            input_symbols=set(dfa.input_symbols),
            transitions=transitions,
            initial_state=dfa.initial_state,
            final_states=set(dfa.final_states),
        )

    # Algorithme 47 : Quotient gauche
    def left_quotient_word(self, word):
        """Quotient gauche par un mot : w^-1L, O(|word|+|Q||Σ|)."""
        dfa = self.complete()
        q = dfa.initial_state
        for a in word:
            if a not in dfa.input_symbols:
                return type(self).from_base(DFA.empty_language(set(dfa.input_symbols)))
            q = dfa.transitions[q][a]
        return type(self)(
            states=set(dfa.states),
            input_symbols=set(dfa.input_symbols),
            transitions={p: dict(row) for p, row in dfa.transitions.items()},
            initial_state=q,
            final_states=set(dfa.final_states),
        )

    # Algorithme 48 : Quotient droit
    def right_quotient_word(self, word):
        """Quotient droit Lw^-1 : nouveaux finaux atteignant F via w."""
        dfa = self.complete()
        finals = {
            q
            for q in dfa.states
            if all(a in dfa.input_symbols for a in word)
            and self._state_after(dfa, q, word) in dfa.final_states
        }
        return type(self)(
            states=set(dfa.states),
            input_symbols=set(dfa.input_symbols),
            transitions={q: dict(t) for q, t in dfa.transitions.items()},
            initial_state=dfa.initial_state,
            final_states=finals,
        )

    # Algorithme 60 : Automate résiduel
    def residual_automaton(self):
        """Construit l'automate des quotients gauches accessibles du langage."""
        dfa = self.complete()
        accessible = dfa.accessible_states()
        classes = [group for group in dfa.equivalence_classes() if group & accessible]
        state_for = {state: group for group in classes for state in group}
        transitions = {}
        finals = set()
        for group in classes:
            representative = next(iter(group))
            transitions[group] = {
                symbol: state_for[dfa.transitions[representative][symbol]]
                for symbol in dfa.input_symbols
            }
            if group & dfa.final_states:
                finals.add(group)
        return type(self)(
            states=set(classes),
            input_symbols=set(dfa.input_symbols),
            transitions=transitions,
            initial_state=state_for[dfa.initial_state],
            final_states=finals,
        )

    # Algorithme 59 : Quotients Myhill–Nerode du langage
    def myhill_nerode_quotients(self):
        """Retourne les quotients gauches distincts accessibles du langage."""
        return frozenset(self.residual_automaton().states)

    # Algorithme 61 : Morphismes
    def is_morphism_to(self, other, state_map):
        """Teste un morphisme préservant l'initial, les finals et les transitions."""
        if self.input_symbols != other.input_symbols or set(state_map) != self.states:
            return False
        if not set(state_map.values()) <= other.states:
            return False
        if state_map[self.initial_state] != other.initial_state:
            return False
        if any(
            (state in self.final_states) != (state_map[state] in other.final_states)
            for state in self.states
        ):
            return False
        for state in self.states:
            for symbol in self.input_symbols:
                target = self.transitions[state].get(symbol)
                other_target = other.transitions[state_map[state]].get(symbol)
                if target is None:
                    if other_target is not None:
                        return False
                elif other_target != state_map[target]:
                    return False
        return True

    # Algorithme 61 : Morphismes
    def quotient_by(self, state_map):
        """Fusionne les états selon un quotient déterministe bien défini."""
        if set(state_map) != self.states:
            raise ValueError("Le morphisme doit associer chaque état une fois")
        states = set(state_map.values())
        if not states:
            raise ValueError("Le quotient doit contenir au moins un état")
        finality = {}
        for state, quotient_state in state_map.items():
            is_final = state in self.final_states
            if quotient_state in finality and finality[quotient_state] != is_final:
                raise ValueError("La fusion ne préserve pas les états finaux")
            finality[quotient_state] = is_final
        transitions = {}
        missing = object()
        for state in self.states:
            quotient_state = state_map[state]
            row_with_missing = {
                symbol: (
                    missing
                    if symbol not in self.transitions[state]
                    else state_map[self.transitions[state][symbol]]
                )
                for symbol in self.input_symbols
            }
            if quotient_state in transitions:
                existing = {
                    symbol: transitions[quotient_state].get(symbol, missing)
                    for symbol in self.input_symbols
                }
                if existing != row_with_missing:
                    raise ValueError("La fusion ne préserve pas les transitions")
            else:
                transitions[quotient_state] = {
                    symbol: target
                    for symbol, target in row_with_missing.items()
                    if target is not missing
                }
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=state_map[self.initial_state],
            final_states={state_map[state] for state in self.final_states},
            allow_partial=not self.is_complete(),
        )

    # Algorithme 61 : Morphismes
    def project(self, symbol_map):
        """Applique un morphisme de mots aux étiquettes et renvoie un AFN-ε."""
        if set(symbol_map) != self.input_symbols:
            raise ValueError("Le morphisme doit définir chaque symbole d'entrée")
        if any(value is not None and not isinstance(value, str) for value in symbol_map.values()):
            raise TypeError("Chaque image doit être une chaîne ou None")
        from .nfa import ExtendedNFA

        states = set(self.states)
        transitions = {state: {} for state in states}
        alphabet = set()
        counter = 0

        def fresh_state():
            nonlocal counter
            candidate = f"__project_{counter}"
            counter += 1
            while candidate in states:
                candidate = f"__project_{counter}"
                counter += 1
            states.add(candidate)
            transitions[candidate] = {}
            return candidate

        for origin, symbol, destination in self._edges():
            path = list(symbol_map[symbol] or "")
            alphabet.update(path)
            if not path:
                transitions[origin].setdefault("", set()).add(destination)
                continue
            current = origin
            for index, output_symbol in enumerate(path):
                target = destination if index == len(path) - 1 else fresh_state()
                transitions[current].setdefault(output_symbol, set()).add(target)
                current = target
        return ExtendedNFA(
            states=states,
            input_symbols=alphabet,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=set(self.final_states),
        )

    # Algorithme 48 : Quotient droit
    @staticmethod
    def _state_after(dfa, q, word):
        for a in word:
            q = dfa.transitions[q][a]
        return q

    # Algorithme 36 : Reverse
    def reverse(self):
        """Automate miroir par inversion locale des transitions, O(|Q|+|E|)."""
        return self.to_nfa().reverse()

    def to_nfa(self):
        """Remplace chaque destination par un singleton, O(|Q|+|E|)."""
        from .nfa import ExtendedNFA

        return ExtendedNFA(
            states=set(self.states),
            input_symbols=set(self.input_symbols),
            transitions={
                state: {
                    symbol: {target} for symbol, target in self.transitions.get(state, {}).items()
                }
                for state in self.states
            },
            initial_state=self.initial_state,
            final_states=set(self.final_states),
        )

    def to_dfa(self):
        """Copie sous type ExtendedDFA."""
        return type(self).from_base(self)

    # Algorithme 53 : DFA → regex, élimination
    def to_regex(self):
        """Expression classique (ε, ∅) par élimination d'états, coût exponentiel."""
        from automata_extensions.regex.elimination import automaton_to_regex

        return automaton_to_regex(self)

    def to_regex_optimum(self):
        """Meilleure de trois heuristiques d'élimination ; pas d'optimum garanti."""
        from automata_extensions.regex.elimination import automaton_to_regex

        return automaton_to_regex(self, optimize=True)

    def to_regex_arden_optimum(self):
        """Choisit la plus courte entre Arden et les heuristiques d'élimination."""
        return min((self.to_regex_arden(), self.to_regex_optimum()), key=len)

    # Algorithme 54 : DFA → regex, Arden
    def to_regex_arden(self):
        """Convertit en expression rationnelle par résolution d'Arden."""
        from automata_extensions.regex.derivatives import (
            EMPTY,
            EPS,
            Symbol,
            solve_arden_system,
            to_regex_string,
            union,
        )

        states = sorted(self.states, key=str)
        indices = {state: index for index, state in enumerate(states)}
        coefficients = [[EMPTY for _ in states] for _ in states]
        constants = [EPS if state in self.final_states else EMPTY for state in states]
        for origin, symbol, destination in self._edges():
            row, column = indices[origin], indices[destination]
            coefficients[row][column] = union(coefficients[row][column], Symbol(symbol))
        solution = solve_arden_system(coefficients, constants)
        return to_regex_string(solution[indices[self.initial_state]])

    # Algorithme 62 : Monoïde syntaxique
    def syntactic_monoid(self):
        """Construit le monoïde de transformations du DFA minimal."""
        minimal = self.complete().minimize()
        states = tuple(sorted(minimal.states, key=str))
        indices = {state: index for index, state in enumerate(states)}
        generators = {
            symbol: tuple(indices[minimal.transitions[state][symbol]] for state in states)
            for symbol in sorted(minimal.input_symbols)
        }
        identity = tuple(range(len(states)))
        elements = {identity}
        queue = deque([identity])
        while queue:
            current = queue.popleft()
            for generator in generators.values():
                result = tuple(generator[state] for state in current)
                if result not in elements:
                    elements.add(result)
                    queue.append(result)
        return SyntacticMonoid(
            states=states,
            elements=frozenset(elements),
            generators=generators,
            identity=identity,
        )

    # Algorithme 45 : Concaténation
    def concatenate(self, other):
        """Concatène les langages et renvoie un AFN-ε."""
        return self.to_nfa().concatenate(other.to_nfa() if hasattr(other, "to_nfa") else other)

    # Algorithme 45 : Concaténation
    def concatenation(self, other):
        """Alias de concatenate, résultat ExtendedNFA, coût linéaire en entrée."""
        return self.concatenate(other)

    # Algorithme 46 : Étoile de Kleene
    def kleene_star(self):
        """Construit un AFN-ε reconnaissant l'étoile de Kleene du langage."""
        return self.to_nfa().kleene_star()

    def shuffle_product(self, other):
        """Construit l'entrelacement des langages sous forme d'AFN-ε."""
        return self.to_nfa().shuffle_product(other.to_nfa() if hasattr(other, "to_nfa") else other)

    # Algorithme 50 : Automate de Brzozowski
    def brzozowski_minimize(self):
        """Deux renversements et déterminisations, puis DFA équivalent."""

        def reverse_determinize(dfa):
            reverse = {q: {a: set() for a in dfa.input_symbols} for q in dfa.states}
            for q, a, r in dfa._edges():
                reverse[r][a].add(q)
            initial = frozenset(dfa.final_states)
            seen, queue, transitions, finals = {initial}, deque([initial]), {}, set()
            while queue:
                active = queue.popleft()
                transitions[active] = {}
                if dfa.initial_state in active:
                    finals.add(active)
                for a in dfa.input_symbols:
                    target = frozenset().union(*(reverse[q][a] for q in active))
                    transitions[active][a] = target
                    if target not in seen:
                        seen.add(target)
                        queue.append(target)
            return type(self)(
                states=seen,
                input_symbols=set(dfa.input_symbols),
                transitions=transitions,
                initial_state=initial,
                final_states=finals,
            )

        dfa = self.complete()
        accessible = dfa.induced_subautomaton(dfa.accessible_states())
        return reverse_determinize(reverse_determinize(accessible))
