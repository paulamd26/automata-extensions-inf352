"""AFN étendu avec prise en charge explicite des ε-transitions (symbole '')."""

from collections import deque

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

from .base import ExtendedFA


class ExtendedNFA(ExtendedFA, NFA):
    """AFN non intrusif à API pédagogique ; toutes les opérations créent un objet."""

    _transition_targets_are_sets = True

    @classmethod
    def from_base(cls, nfa):
        """Copie profonde des tables de transition d'un NFA standard."""
        return cls(
            states=set(nfa.states),
            input_symbols=set(nfa.input_symbols),
            transitions={
                q: {a: set(targets) for a, targets in row.items()}
                for q, row in nfa.transitions.items()
            },
            initial_state=nfa.initial_state,
            final_states=set(nfa.final_states),
        )

    @classmethod
    def from_regex(cls, regex, input_symbols=None):
        """Construction regex→NFA, via l'implémentation automata-lib."""
        return cls.from_base(NFA.from_regex(regex, input_symbols=input_symbols))

    # Algorithme 55 : Automate ↔ grammaire régulière
    @classmethod
    def from_grammar(cls, grammar):
        """Construit un AFN à partir d'une grammaire régulière."""
        from automata_extensions.grammar import RegularGrammar
        from automata_extensions.grammar.grammar import Grammar

        if not isinstance(grammar, (RegularGrammar, Grammar)):
            raise TypeError("grammar doit être une instance de RegularGrammar ou Grammar")
        return grammar.to_nfa()

    # Algorithme 55 : Automate ↔ grammaire régulière
    @classmethod
    def from_grammar_string(cls, source):
        """Parse les productions régulières ``A -> aB | b | ε``."""

        from automata_extensions.grammar.parser import parse

        return cls.from_grammar(parse(source))

    # Algorithme 51 : Regex → NFA, Thompson
    @classmethod
    def from_regex_thompson(cls, regex, input_symbols=None):
        """Thompson local, syntaxe classique ε/∅/|/* ; O(taille de la regex)."""
        from automata_extensions.regex.derivatives import parse_regex, to_nfa

        result = to_nfa(parse_regex(regex))
        alphabet = set(result.input_symbols) if input_symbols is None else set(input_symbols)
        if not result.input_symbols <= alphabet:
            raise ValueError("L'alphabet ne contient pas tous les symboles de la regex")
        return cls(
            states=set(result.states),
            input_symbols=alphabet,
            transitions=result.transitions,
            initial_state=result.initial_state,
            final_states=set(result.final_states),
        )

    # Algorithme 34 : ε-fermeture
    def epsilon_closure_of_set(self, states):
        """Fermeture ε d'un ensemble, O(|Q|+|Eε|)."""
        visited = set(states)
        if not visited <= self.states:
            raise ValueError("États inconnus")
        stack = list(visited)
        while stack:
            q = stack.pop()
            for r in self.transitions.get(q, {}).get("", frozenset()):
                if r not in visited:
                    visited.add(r)
                    stack.append(r)
        return frozenset(visited)

    # Algorithme 34 : ε-fermeture
    def epsilon_closure(self, state):
        """Fermeture ε d'un état, O(|Q|+|Eε|)."""
        return self.epsilon_closure_of_set({state})

    # Algorithme 33 : Test déterministe
    def is_deterministic(self):
        """Déterministe ssi aucune ε-transition, ni choix multiple."""
        return all(
            symbol != "" and len(targets) <= 1
            for row in self.transitions.values()
            for symbol, targets in row.items()
        )

    # Algorithme 37 : Suppression des ε
    def remove_epsilon_transitions(self):
        """Suppression des ε-transitions par propagation, O(|Q|²|Σ|+|Q||Eε|)."""
        closures = {q: self.epsilon_closure(q) for q in self.states}
        finals = {q for q in self.states if closures[q] & self.final_states}
        transitions = {}
        for q in self.states:
            transitions[q] = {}
            for a in self.input_symbols:
                targets = set()
                for p in closures[q]:
                    for r in self.transitions[p].get(a, frozenset()):
                        targets.update(closures[r])
                if targets:
                    transitions[q][a] = targets
        return type(self)(
            states=set(self.states),
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=finals,
        )

    # Algorithme 37 : Suppression des ε
    def eliminate_lambda(self):
        """Alias pédagogique de suppression des ε-transitions."""
        return self.remove_epsilon_transitions()

    # Algorithme 35 : Déterminisation
    # Algorithme 52 : NFA → DFA
    def to_dfa(self):
        """Construit les sous-ensembles accessibles, avec fermetures ε.

        Les états du DFA sont des frozenset d'états du NFA. Les transitions
        vers l'ensemble vide sont omises : le résultat peut être partiel.
        Les fermetures ε calculées sont réutilisées pendant cet appel.
        Coût exponentiel au pire, en nombre de sous-ensembles accessibles.
        """
        from .dfa import ExtendedDFA

        initial = self.epsilon_closure(self.initial_state)
        closures = {frozenset({self.initial_state}): initial}
        symbols = sorted(self.input_symbols)
        states, queue = {initial}, deque([initial])
        transitions, finals = {}, set()
        while queue:
            active = queue.popleft()
            transitions[active] = {}
            if active & self.final_states:
                finals.add(active)
            for symbol in symbols:
                targets = frozenset(
                    target
                    for state in active
                    for target in self.transitions.get(state, {}).get(symbol, ())
                )
                if targets not in closures:
                    closures[targets] = self.epsilon_closure_of_set(targets)
                destination = closures[targets]
                if not destination:
                    continue
                transitions[active][symbol] = destination
                if destination not in states:
                    states.add(destination)
                    queue.append(destination)
        return ExtendedDFA(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=initial,
            final_states=finals,
            allow_partial=True,
        )

    # Algorithme 35 : Déterminisation
    def determinize(self):
        """Alias de to_dfa."""
        return self.to_dfa()

    # Algorithme 14 : Test de finitude du langage
    def is_finite(self):
        """Décision robuste même avec cycles exclusivement ε : délégation au DFA."""
        dfa = self.to_dfa()
        return dfa.is_finite()

    # Algorithme 13 : Langage vide
    def is_empty(self):
        """Vrai si aucun état final n'est accessible (ε inclus)."""
        return not (self.accessible_states() & self.final_states)

    # Algorithme 08 : Émondage
    def trim(self):
        """Émondage avec état initial conservé si langage vide, O(|Q|+|E|)."""
        useful = set(self.useful_states())
        if self.initial_state not in useful:
            useful = {self.initial_state}
        transitions = {
            q: {
                a: set(targets) & useful
                for a, targets in self.transitions[q].items()
                if set(targets) & useful
            }
            for q in useful
        }
        return type(self)(
            states=useful,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=set(self.final_states) & useful,
        )

    # Algorithme 19 : Sous-automate induit
    def induced_subautomaton(self, states):
        """Sous-automate induit ; état initial nécessaire."""
        states = set(states)
        if self.initial_state not in states or not states <= self.states:
            raise ValueError("Sous-ensemble invalide")
        transitions = {
            q: {a: set(t) & states for a, t in self.transitions[q].items() if set(t) & states}
            for q in states
        }
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=set(self.final_states) & states,
        )

    # Algorithme 36 : Reverse
    def reverse(self):
        """Inverse les arêtes et échange départ/finals, O(|Q|+|E|).

        Un nouveau départ rejoint les anciens états finals par ε.
        Les états sont renommés pour éviter toute collision de noms.
        """
        initial = (1, None)
        states = {(0, state) for state in self.states} | {initial}
        transitions = {state: {} for state in states}
        for origin, symbol, target in self._edges():
            transitions[(0, target)].setdefault(symbol, set()).add((0, origin))
        if self.final_states:
            transitions[initial][""] = {(0, state) for state in self.final_states}
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=initial,
            final_states={(0, self.initial_state)},
        )

    @classmethod
    def _as_nfa(cls, other):
        """Adapte un DFA/NFA standard ou étendu sans appeler ses algorithmes."""
        if isinstance(other, DFA):
            return cls(
                states=set(other.states),
                input_symbols=set(other.input_symbols),
                transitions={
                    state: {
                        symbol: {target}
                        for symbol, target in other.transitions.get(state, {}).items()
                    }
                    for state in other.states
                },
                initial_state=other.initial_state,
                final_states=set(other.final_states),
            )
        if not isinstance(other, NFA) and hasattr(other, "to_nfa"):
            other = other.to_nfa()
        if not isinstance(other, NFA):
            raise TypeError("L'opérande doit être un automate fini")
        return cls.from_base(other)

    # Algorithme 42 : Union
    def union(self, other):
        """Réunit deux AFN par un nouveau départ ε, O(|Q1|+|Q2|+|E1|+|E2|)."""
        other = self._as_nfa(other)
        initial = (2, None)
        states, transitions, finals = {initial}, {}, set()
        for side, automaton in enumerate((self, other)):
            for state in automaton.states:
                name = (side, state)
                states.add(name)
                transitions[name] = {
                    symbol: {(side, target) for target in targets}
                    for symbol, targets in automaton.transitions.get(state, {}).items()
                }
            finals.update((side, state) for state in automaton.final_states)
        transitions[initial] = {"": {(0, self.initial_state), (1, other.initial_state)}}
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols | other.input_symbols),
            transitions=transitions,
            initial_state=initial,
            final_states=finals,
        )

    # Algorithme 43 : Intersection
    def intersection(self, other):
        """Produit accessible des AFN ; les pas ε avancent indépendamment.

        Les lettres avancent simultanément dans les deux automates.
        Au plus |Q1|·|Q2| états ; coût proportionnel aux transitions du produit.
        """
        other = self._as_nfa(other)
        initial = (self.initial_state, other.initial_state)
        states, queue = {initial}, deque([initial])
        transitions, finals = {}, set()
        alphabet = self.input_symbols | other.input_symbols
        while queue:
            origin = queue.popleft()
            left, right = origin
            row_left = self.transitions.get(left, {})
            row_right = other.transitions.get(right, {})
            transitions[origin] = {}
            if left in self.final_states and right in other.final_states:
                finals.add(origin)
            for symbol in sorted(alphabet | {""}):
                if symbol == "":
                    targets = {(state, right) for state in row_left.get("", ())}
                    targets.update((left, state) for state in row_right.get("", ()))
                else:
                    targets = {
                        (p, q) for p in row_left.get(symbol, ()) for q in row_right.get(symbol, ())
                    }
                if targets:
                    transitions[origin][symbol] = targets
                for target in targets - states:
                    states.add(target)
                    queue.append(target)
        return type(self)(
            states=states,
            input_symbols=set(alphabet),
            transitions=transitions,
            initial_state=initial,
            final_states=finals,
        )

    # Algorithme 45 : Concaténation
    def concatenate(self, other):
        """Relie les finals du premier AFN au départ du second par ε.

        Les renommages rendent les deux ensembles d'états disjoints.
        Coût O(|Q1|+|Q2|+|E1|+|E2|).
        """
        other = self._as_nfa(other)
        states, transitions = set(), {}
        for side, automaton in enumerate((self, other)):
            for state in automaton.states:
                name = (side, state)
                states.add(name)
                transitions[name] = {
                    symbol: {(side, target) for target in targets}
                    for symbol, targets in automaton.transitions.get(state, {}).items()
                }
        for state in self.final_states:
            transitions[(0, state)].setdefault("", set()).add((1, other.initial_state))
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols | other.input_symbols),
            transitions=transitions,
            initial_state=(0, self.initial_state),
            final_states={(1, state) for state in other.final_states},
        )

    # Algorithme 45 : Concaténation
    def concatenation(self, other):
        """Alias de concatenate."""
        return self.concatenate(other)

    # Algorithme 46 : Étoile de Kleene
    def kleene_star(self):
        """Ajoute un départ final et des retours ε, O(|Q|+|E|)."""
        initial = (1, None)
        states = {(0, state) for state in self.states} | {initial}
        transitions = {
            (0, state): {
                symbol: {(0, target) for target in targets}
                for symbol, targets in self.transitions.get(state, {}).items()
            }
            for state in self.states
        }
        transitions[initial] = {"": {(0, self.initial_state)}}
        for state in self.final_states:
            transitions[(0, state)].setdefault("", set()).add((0, self.initial_state))
        return type(self)(
            states=states,
            input_symbols=set(self.input_symbols),
            transitions=transitions,
            initial_state=initial,
            final_states={(0, state) for state in self.final_states} | {initial},
        )

    def shuffle_product(self, other):
        """Entrelacement des langages, via l'opération d'automata-lib."""
        if isinstance(other, DFA):
            other = NFA.from_dfa(other)
        elif hasattr(other, "to_nfa"):
            other = other.to_nfa()
        return type(self).from_base(super().shuffle_product(other))

    def shuffle(self, other):
        """Alias pédagogique de ``shuffle_product``."""
        return self.shuffle_product(other)

    def to_nfa(self):
        """Copie de l'AFN étendu."""
        return type(self).from_base(self)

    # Algorithme 39 : Élimination états ε-AFEND
    def to_regex(self):
        """Expression classique par élimination locale d'états, coût exponentiel."""
        from automata_extensions.regex.elimination import automaton_to_regex

        return automaton_to_regex(self)

    # Algorithme 54 : DFA → regex, Arden
    def to_regex_arden(self):
        """Expression par Arden après déterminisation ; coût exponentiel au pire."""
        return self.to_dfa().to_regex_arden()

    def to_regex_optimum(self):
        """Élimination avec trois heuristiques, coût exponentiel au pire."""
        from automata_extensions.regex.elimination import automaton_to_regex

        return automaton_to_regex(self, optimize=True)

    def to_regex_arden_optimum(self):
        """Choisit une des expressions équivalentes les plus courtes calculées."""
        return min((self.to_regex_arden(), self.to_regex_optimum()), key=len)

    # Algorithme 47 : Quotient gauche
    def left_quotient_word(self, word):
        """Quotient gauche par mot via déterminisation, coût exponentiel au pire."""
        return self.to_dfa().left_quotient_word(word)

    # Algorithme 48 : Quotient droit
    def right_quotient_word(self, word):
        """Quotient droit par mot via déterminisation, coût exponentiel au pire."""
        return self.to_dfa().right_quotient_word(word)

    # Algorithme 50 : Automate de Brzozowski
    def brzozowski_minimize(self):
        """Minimisation par double reverse/déterminisation, coût exponentiel."""
        return self.to_dfa().brzozowski_minimize()

    # Algorithme 15 : Reconnaissance
    def accepts(self, word):
        """Simule les états actifs avec fermetures ε, O(|word|·(|Q|+|E|))."""
        active = self.epsilon_closure(self.initial_state)
        for symbol in word:
            if symbol not in self.input_symbols:
                return False
            targets = {
                target
                for state in active
                for target in self.transitions.get(state, {}).get(symbol, ())
            }
            active = self.epsilon_closure_of_set(targets)
            if not active:
                return False
        return bool(active & self.final_states)

    # Algorithme 16 : Trace d'exécution
    def execution_trace(self, word):
        """Trace des ensembles d'états après chaque lettre, O(|word|·|E|)."""
        active = self.epsilon_closure(self.initial_state)
        trace = [active]
        for symbol in word:
            if symbol not in self.input_symbols:
                trace.append(frozenset())
                active = frozenset()
                continue
            targets = set()
            for q in active:
                targets.update(self.transitions[q].get(symbol, frozenset()))
            active = self.epsilon_closure_of_set(targets)
            trace.append(active)
        return trace

    # Algorithme 16 : Trace d'exécution
    def run(self, word):
        """Trace complète et verdict d'acceptation, O(|word|·|E|)."""
        trace = self.execution_trace(word)
        return {
            "word": word,
            "active_states": trace,
            "accepted": bool(trace[-1] & self.final_states),
        }

    # Algorithme 25 : Égalité de langages
    def is_equivalent(self, other):
        """Équivalence de langage via déterminisation."""
        return self.to_dfa().is_equivalent(other.to_dfa() if hasattr(other, "to_dfa") else other)
