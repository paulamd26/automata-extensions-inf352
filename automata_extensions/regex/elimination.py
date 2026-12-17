"""Élimination d'états sur AST, indépendante de la syntaxe regex amont."""

from __future__ import annotations

from .derivatives import EMPTY, EPS, Symbol, concat, star, to_regex_string, union


# Algorithme 39 : Élimination états ε-AFEND
# Algorithme 53 : DFA → regex, élimination
def automaton_to_regex(automaton, optimize=False) -> str:
    """Élimine les états d'un DFA/NFA ; ∅ pour le langage vide.

    Trois ordres bornés si optimize=True, sans garantie d'optimalité. Le nombre
    d'opérations est cubique, mais la taille des expressions est exponentielle.
    """
    orders = [sorted(automaton.states, key=repr)]
    if optimize:
        orders.append(list(reversed(orders[0])))
        degree = {q: 0 for q in automaton.states}
        for q, _, r in automaton._edges():
            degree[q] += 1
            degree[r] += 1
        orders.append(sorted(automaton.states, key=lambda q: (degree[q], repr(q))))

    def eliminate(order):
        start, end = object(), object()
        edges = {}
        for q, symbol, r in automaton._edges():
            edges[q, r] = union(edges.get((q, r), EMPTY), EPS if symbol == "" else Symbol(symbol))
        edges[start, automaton.initial_state] = EPS
        for q in automaton.final_states:
            edges[q, end] = EPS
        active = set(order) | {start, end}
        for pivot in order:
            others = active - {pivot}
            loop = star(edges.get((pivot, pivot), EMPTY))
            incoming = [q for q in others if (q, pivot) in edges]
            outgoing = [r for r in others if (pivot, r) in edges]
            for q in incoming:
                for r in outgoing:
                    via = concat(concat(edges[q, pivot], loop), edges[pivot, r])
                    edges[q, r] = union(edges.get((q, r), EMPTY), via)
            edges = {(q, r): value for (q, r), value in edges.items() if q != pivot and r != pivot}
            active.remove(pivot)
        return to_regex_string(edges.get((start, end), EMPTY))

    return min(map(eliminate, orders), key=len)
