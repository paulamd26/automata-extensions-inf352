"""Tests indépendants de Graphviz système."""

import pytest

from automata_extensions.fa import ExtendedDFA
from automata_extensions.regex.derivatives import (
    Symbol,
    accepts_regex,
    concat,
    derivative,
    nullable,
    parse_regex,
    star,
    to_dfa,
    to_nfa,
    to_regex_string,
    union,
)


def test_derivation_de_brzozowski():
    r = concat(star(union(Symbol("a"), Symbol("b"))), Symbol("a"))
    assert accepts_regex(r, "abba")
    assert not accepts_regex(r, "abb")
    assert nullable(derivative(Symbol("a"), "a"))
    assert not nullable(derivative(Symbol("a"), "b"))
    expression = parse_regex("(a|b)*a")
    assert parse_regex(to_regex_string(expression)) == expression
    assert to_dfa(expression).is_equivalent(to_nfa(expression).to_dfa())
    with pytest.raises(ValueError):
        parse_regex("a|")


def test_exports_purs():
    a = ExtendedDFA(
        states={"q"},
        input_symbols={"a"},
        transitions={"q": {"a": "q"}},
        initial_state="q",
        final_states={"q"},
    )
    assert "digraph" in a.dot()
    assert "tikzpicture" in a.tikz()
    assert "documentclass" in a.latex()


def test_animation_html():
    a = ExtendedDFA(
        states={"s", "f"},
        input_symbols={"a"},
        transitions={"s": {"a": "f"}, "f": {"a": "f"}},
        initial_state="s",
        final_states={"f"},
    )
    animation = a.animate("a")
    assert "<!doctype html>" in animation
    assert "Étape suivante" in animation
    assert "Mot accepté" in animation
