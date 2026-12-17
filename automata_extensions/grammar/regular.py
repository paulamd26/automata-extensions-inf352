"""Résolution des équations de grammaires fortement régulières par SCC."""

from __future__ import annotations

import networkx as nx

from automata_extensions.regex.derivatives import (
    EMPTY,
    EPS,
    Concat,
    Empty,
    Epsilon,
    Star,
    Symbol,
    Union,
    concat,
    solve_arden_system,
    star,
    to_regex_string,
    union,
)

from .grammar import Terminal, symbols_of


class NotStronglyRegularError(ValueError):
    """Conversion refusée : ne prouve pas que le langage est non régulier."""


def _reverse(expr):
    if isinstance(expr, (Empty, Epsilon, Symbol)):
        return expr
    if isinstance(expr, Union):
        return union(_reverse(expr.left), _reverse(expr.right))
    if isinstance(expr, Concat):
        return concat(_reverse(expr.right), _reverse(expr.left))
    if isinstance(expr, Star):
        return star(_reverse(expr.inner))
    raise TypeError(type(expr))


def grammar_to_regex_ast(grammar):
    """AST de la plus petite solution ; refus des composantes hors critère.

    Substitution des composantes acycliques, Arden à droite ou sur les mots
    renversés à gauche ; composante singleton mixte A*CB*. Coût exponentiel.
    """
    grammar = grammar.simplify()
    graph = nx.DiGraph()
    graph.add_nodes_from(grammar.nonterminals)
    for q, ps in grammar.productions.items():
        for p in ps:
            for s in symbols_of(p):
                if not isinstance(s, Terminal):
                    graph.add_edge(q, s.name)
    components = list(nx.strongly_connected_components(graph))
    solved = {}
    pending = list(components)

    def expression(symbols):
        result = EPS
        for s in symbols:
            result = concat(result, Symbol(s.symbol) if isinstance(s, Terminal) else solved[s.name])
        return result

    while pending:
        component = next(
            c for c in pending if all(t in c or t in solved for q in c for t in graph.successors(q))
        )
        names = sorted(component)
        index = {q: i for i, q in enumerate(names)}
        constants = [EMPTY for _ in names]
        right = [[EMPTY for _ in names] for _ in names]
        left = [[EMPTY for _ in names] for _ in names]
        directions = set()
        for q in names:
            for p in grammar.productions[q]:
                symbols = symbols_of(p)
                positions = [
                    i
                    for i, s in enumerate(symbols)
                    if not isinstance(s, Terminal) and s.name in component
                ]
                if not positions:
                    constants[index[q]] = union(constants[index[q]], expression(symbols))
                    continue
                if len(positions) != 1:
                    raise NotStronglyRegularError(
                        f"Composante {names} : plusieurs non-terminaux récursifs dans une production"
                    )
                pos = positions[0]
                target = index[symbols[pos].name]
                if pos == len(symbols) - 1:
                    right[index[q]][target] = union(
                        right[index[q]][target], expression(symbols[:pos])
                    )
                    # Les règles unitaires sont compatibles avec les deux orientations.
                    if pos:
                        directions.add("right")
                elif pos == 0:
                    left[index[q]][target] = union(left[index[q]][target], expression(symbols[1:]))
                    directions.add("left")
                else:
                    raise NotStronglyRegularError(
                        f"Composante {names} : récursion au milieu, par exemple aSb"
                    )
        if len(component) == 1:
            value = concat(concat(star(right[0][0]), constants[0]), star(left[0][0]))
            solved[names[0]] = value
        elif directions == {"left", "right"}:
            raise NotStronglyRegularError(f"Composante {names} : orientations récursives mélangées")
        elif directions == {"left"}:
            coefficients = [
                [union(_reverse(left[i][j]), _reverse(right[i][j])) for j in range(len(names))]
                for i in range(len(names))
            ]
            values = solve_arden_system(coefficients, [_reverse(c) for c in constants])
            solved.update({q: _reverse(values[index[q]]) for q in names})
        else:
            values = solve_arden_system(right, constants)
            solved.update({q: values[index[q]] for q in names})
        pending.remove(component)
    return solved[grammar.start]


def grammar_to_regex(grammar) -> str:
    """Expression classique ε/∅ de la grammaire ; même coût que la résolution AST."""
    return to_regex_string(grammar_to_regex_ast(grammar))
