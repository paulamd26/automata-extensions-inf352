"""AST, analyse et conversion d'expressions rationnelles."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True)
class Empty:
    """Langage vide."""


@dataclass(frozen=True)
class Epsilon:
    """Langage du mot vide."""


@dataclass(frozen=True)
class Symbol:
    """Langage singleton {char}."""

    char: str

    def __post_init__(self):
        if len(self.char) != 1:
            raise ValueError("Un symbole rationnel doit contenir un caractère")


@dataclass(frozen=True)
class Union:
    """Union de deux expressions."""

    left: RegexAST
    right: RegexAST


@dataclass(frozen=True)
class Concat:
    """Concaténation de deux expressions."""

    left: RegexAST
    right: RegexAST


@dataclass(frozen=True)
class Star:
    """Étoile de Kleene d'une expression."""

    inner: RegexAST


RegexAST: TypeAlias = Empty | Epsilon | Symbol | Union | Concat | Star
EMPTY, EPS = Empty(), Epsilon()


def union(a: RegexAST, b: RegexAST) -> RegexAST:
    """Union canonique associative, commutative et idempotente, O(n log n).

    Cette normalisation évite de créer une infinité d'AST distincts pour les
    mêmes dérivées modulo les identités de l'union.
    """
    terms = set()
    stack = [a, b]
    while stack:
        node = stack.pop()
        if isinstance(node, Union):
            stack.extend((node.left, node.right))
        elif node != EMPTY:
            terms.add(node)
    ordered = sorted(terms, key=repr)
    if not ordered:
        return EMPTY
    result = ordered[0]
    for node in ordered[1:]:
        result = Union(result, node)
    return result


def concat(a: RegexAST, b: RegexAST) -> RegexAST:
    """Concaténation avec simplifications élémentaires."""
    if a == EMPTY or b == EMPTY:
        return EMPTY
    terms = []
    stack = [b, a]
    while stack:
        node = stack.pop()
        if isinstance(node, Concat):
            stack.extend((node.right, node.left))
        elif node == EMPTY:
            return EMPTY
        elif node != EPS:
            terms.append(node)
    result = EPS
    for node in terms:
        result = node if result == EPS else Concat(result, node)
    return result


def star(a: RegexAST) -> RegexAST:
    """Étoile avec simplifications élémentaires."""
    if a in (EMPTY, EPS):
        return EPS
    if isinstance(a, Star):
        return a
    return Star(a)


def nullable(expr: RegexAST) -> bool:
    """Test ε∈L(expr), O(taille AST)."""
    if isinstance(expr, (Epsilon, Star)):
        return True
    if isinstance(expr, (Empty, Symbol)):
        return False
    if isinstance(expr, Union):
        return nullable(expr.left) or nullable(expr.right)
    if isinstance(expr, Concat):
        return nullable(expr.left) and nullable(expr.right)
    raise TypeError(type(expr))


# Algorithme 49 : Dérivées de Brzozowski
def derivative(expr: RegexAST, symbol: str) -> RegexAST:
    """Dérivée ∂_symbol L(expr), O(taille AST hors réécriture)."""
    if isinstance(expr, (Empty, Epsilon)):
        return EMPTY
    if isinstance(expr, Symbol):
        return EPS if expr.char == symbol else EMPTY
    if isinstance(expr, Union):
        return union(derivative(expr.left, symbol), derivative(expr.right, symbol))
    if isinstance(expr, Concat):
        first = concat(derivative(expr.left, symbol), expr.right)
        return union(first, derivative(expr.right, symbol)) if nullable(expr.left) else first
    if isinstance(expr, Star):
        return concat(derivative(expr.inner, symbol), expr)
    raise TypeError(type(expr))


def accepts_regex(expr: RegexAST, word: str) -> bool:
    """Décide si word appartient au langage défini par l'AST."""
    for char in word:
        expr = derivative(expr, char)
    return nullable(expr)


def simplify(expr: RegexAST) -> RegexAST:
    """Simplifie récursivement un AST par les identités élémentaires."""
    if isinstance(expr, (Empty, Epsilon, Symbol)):
        return expr
    if isinstance(expr, Union):
        return union(simplify(expr.left), simplify(expr.right))
    if isinstance(expr, Concat):
        return concat(simplify(expr.left), simplify(expr.right))
    if isinstance(expr, Star):
        return star(simplify(expr.inner))
    raise TypeError(type(expr))


def parse_regex(source: str) -> RegexAST:
    """Parse les lettres, parenthèses, l'union ``|``, la concaténation et ``*``.

    ``ε`` désigne le mot vide, ``∅`` le langage vide et ``\\`` échappe le
    caractère spécial suivant.
    """
    tokens = []
    index = 0
    while index < len(source):
        char = source[index]
        if char == "\\":
            index += 1
            if index == len(source):
                raise ValueError("Échappement incomplet à la fin de l'expression")
            tokens.append(("symbol", source[index]))
        elif char in "()|*ε∅":
            tokens.append((char, char))
        elif char.isspace():
            raise ValueError("Les espaces doivent être échappés pour être des symboles")
        else:
            tokens.append(("symbol", char))
        index += 1

    position = 0

    def peek():
        return tokens[position][0] if position < len(tokens) else None

    def parse_union():
        nonlocal position
        if peek() == "|":
            raise ValueError("Alternative vide dans l'expression")
        result = parse_concat()
        while peek() == "|":
            position += 1
            if peek() in (None, ")", "|"):
                raise ValueError("Alternative vide dans l'expression")
            result = union(result, parse_concat())
        return result

    def parse_concat():
        nonlocal position
        parts = []
        while peek() not in (None, ")", "|"):
            parts.append(parse_repeat())
        if not parts:
            return EPS
        result = parts[0]
        for part in parts[1:]:
            result = concat(result, part)
        return result

    def parse_repeat():
        nonlocal position
        result = parse_atom()
        while peek() == "*":
            position += 1
            result = star(result)
        return result

    def parse_atom():
        nonlocal position
        token = peek()
        if token is None:
            raise ValueError("Expression rationnelle incomplète")
        kind, value = tokens[position]
        position += 1
        if kind == "symbol":
            return Symbol(value)
        if kind == "ε":
            return EPS
        if kind == "∅":
            return EMPTY
        if kind == "(":
            if peek() == ")":
                position += 1
                return EPS
            result = parse_union()
            if peek() != ")":
                raise ValueError("Parenthèse fermante manquante")
            position += 1
            return result
        raise ValueError(f"Symbole inattendu : {value!r}")

    if not tokens:
        return EPS
    expression = parse_union()
    if position != len(tokens):
        raise ValueError(f"Symbole inattendu : {tokens[position][1]!r}")
    return simplify(expression)


def _symbols(expr: RegexAST) -> set[str]:
    if isinstance(expr, Symbol):
        return {expr.char}
    if isinstance(expr, (Union, Concat)):
        return _symbols(expr.left) | _symbols(expr.right)
    if isinstance(expr, Star):
        return _symbols(expr.inner)
    if isinstance(expr, (Empty, Epsilon)):
        return set()
    raise TypeError(type(expr))


def to_dfa(expr: RegexAST, input_symbols=None):
    """Construit le DFA des dérivées accessibles de ``expr``."""
    from automata_extensions.fa import ExtendedDFA

    alphabet = _symbols(expr)
    if input_symbols is not None:
        alphabet |= set(input_symbols)
    initial = simplify(expr)
    queue = deque([initial])
    states = {initial}
    transitions = {}
    finals = set()
    while queue:
        state = queue.popleft()
        if nullable(state):
            finals.add(state)
        transitions[state] = {}
        for char in sorted(alphabet):
            target = simplify(derivative(state, char))
            transitions[state][char] = target
            if target not in states:
                states.add(target)
                queue.append(target)
    return ExtendedDFA(
        states=states,
        input_symbols=alphabet,
        transitions=transitions,
        initial_state=initial,
        final_states=finals,
    )


def to_regex_string(expr: RegexAST) -> str:
    """Sérialise un AST avec parenthèses ne préservant pas d'ambiguïté."""

    def render(node, parent_precedence=0):
        if isinstance(node, Empty):
            return "∅"
        if isinstance(node, Epsilon):
            return "ε"
        if isinstance(node, Symbol):
            return "\\" + node.char if node.char in r"\()|*ε∅" or node.char.isspace() else node.char
        if isinstance(node, Union):
            text, precedence = (f"{render(node.left, 1)}|{render(node.right, 1)}", 1)
        elif isinstance(node, Concat):
            text, precedence = (f"{render(node.left, 2)}{render(node.right, 2)}", 2)
        elif isinstance(node, Star):
            text, precedence = f"{render(node.inner, 3)}*", 3
        else:
            raise TypeError(type(node))
        return f"({text})" if precedence < parent_precedence else text

    return render(simplify(expr))


# Algorithme 51 : Regex → NFA, Thompson
def to_nfa(expr: RegexAST):
    """Construit un AFN-ε par construction de Thompson à partir de l'AST."""
    from automata_extensions.fa import ExtendedNFA

    states = set()
    transitions = {}
    counter = 0

    def state():
        nonlocal counter
        value = f"__thompson_{counter}"
        counter += 1
        states.add(value)
        transitions[value] = {}
        return value

    def edge(origin, symbol, target):
        transitions[origin].setdefault(symbol, set()).add(target)

    def build(node):
        start, end = state(), state()
        if isinstance(node, Empty):
            return start, end
        if isinstance(node, Epsilon):
            edge(start, "", end)
        elif isinstance(node, Symbol):
            edge(start, node.char, end)
        elif isinstance(node, Union):
            left_start, left_end = build(node.left)
            right_start, right_end = build(node.right)
            edge(start, "", left_start)
            edge(start, "", right_start)
            edge(left_end, "", end)
            edge(right_end, "", end)
        elif isinstance(node, Concat):
            left_start, left_end = build(node.left)
            right_start, right_end = build(node.right)
            edge(start, "", left_start)
            edge(left_end, "", right_start)
            edge(right_end, "", end)
        elif isinstance(node, Star):
            inner_start, inner_end = build(node.inner)
            edge(start, "", end)
            edge(start, "", inner_start)
            edge(inner_end, "", end)
            edge(inner_end, "", inner_start)
        else:
            raise TypeError(type(node))
        return start, end

    initial, final = build(simplify(expr))
    return ExtendedNFA(
        states=states,
        input_symbols=_symbols(expr),
        transitions=transitions,
        initial_state=initial,
        final_states={final},
    )


# Algorithme 57 : Lemme d'Arden
def solve_arden(coefficient: RegexAST, constant: RegexAST) -> RegexAST:
    """Résout ``X = coefficient·X ∪ constant`` si la solution est unique."""
    if nullable(coefficient):
        raise ValueError("Le coefficient doit être non nullable")
    return concat(star(coefficient), constant)


# Algorithme 58 : Systèmes d'équations rationnelles
def solve_arden_system(
    coefficients: Sequence[Sequence[RegexAST]],
    constants: Sequence[RegexAST],
) -> tuple[RegexAST, ...]:
    """Plus petite solution de ``X_i = B_i ∪ Σ A_ij X_j`` par élimination.

    Les coefficients annulables sont permis : la solution minimale reste
    A*B, mais l'unicité n'est alors pas garantie. Taille exponentielle au pire.
    """
    size = len(constants)
    if len(coefficients) != size:
        raise ValueError("Le nombre de lignes doit correspondre aux constantes")
    rows = []
    for row in coefficients:
        if len(row) != size:
            raise ValueError("La matrice des coefficients doit être carrée")
        rows.append([value for value in row])
    values = list(constants)

    for pivot in range(size):
        loop = rows[pivot][pivot]
        loop_star = star(loop)
        pivot_constant = concat(loop_star, values[pivot])
        pivot_row = [
            EMPTY if column == pivot else concat(loop_star, rows[pivot][column])
            for column in range(size)
        ]
        for row_index in range(size):
            if row_index == pivot:
                continue
            factor = rows[row_index][pivot]
            if factor == EMPTY:
                continue
            values[row_index] = union(values[row_index], concat(factor, pivot_constant))
            for column in range(size):
                if column != pivot and pivot_row[column] != EMPTY:
                    rows[row_index][column] = union(
                        rows[row_index][column],
                        concat(factor, pivot_row[column]),
                    )
            rows[row_index][pivot] = EMPTY
        values[pivot] = pivot_constant
        rows[pivot] = pivot_row
        rows[pivot][pivot] = EMPTY

    solutions = [EMPTY] * size
    for row_index in range(size - 1, -1, -1):
        expression = values[row_index]
        for column, coefficient in enumerate(rows[row_index]):
            if coefficient != EMPTY:
                expression = union(expression, concat(coefficient, solutions[column]))
        solutions[row_index] = expression
    return tuple(solutions)
