"""Tests fonctionnels des automates déterministes."""

import pytest

from automata_extensions.fa import ExtendedDFA
from automata_extensions.regex import accepts_regex, parse_regex, solve_arden


@pytest.fixture
def dfa():
    return ExtendedDFA(
        states={"0", "1", "2", "inaccessible"},
        input_symbols={"a", "b"},
        transitions={
            "0": {"a": "1", "b": "0"},
            "1": {"a": "2", "b": "1"},
            "2": {"a": "2", "b": "2"},
            "inaccessible": {"a": "inaccessible", "b": "inaccessible"},
        },
        initial_state="0",
        final_states={"2"},
    )


def test_accessibilite_coaccessibilite(dfa):
    assert dfa.accessible_states() == {"0", "1", "2"}
    assert dfa.coaccessible_states() == {"0", "1", "2"}
    assert not dfa.is_accessible("inaccessible")
    assert not dfa.is_trim()
    assert set(dfa.trim().states) == {"0", "1", "2"}


def test_parcours(dfa):
    assert dfa.bfs() == ["0", "1", "2"]
    assert set(dfa.dfs()) == {"0", "1", "2"}
    assert set(dfa.dfs(recursive=True)) == {"0", "1", "2"}
    assert dfa.has_cycle()
    assert dfa.has_cycle_from("0")


def test_complement_et_complete():
    a = ExtendedDFA(
        states={"q"},
        input_symbols={"a", "b"},
        transitions={"q": {"a": "q"}},
        initial_state="q",
        final_states={"q"},
        allow_partial=True,
    )
    b = a.complete()
    assert b.is_complete()
    assert len(b.states) == 2
    assert a.accepts("")
    assert b.complement().accepts("b")
    assert not b.complement().accepts("a")
    assert a.transitions["q"] == {"a": "q"}


def test_langages(dfa):
    a = dfa.trim().complete()
    assert a.is_equivalent(dfa)
    assert a.is_included_in(dfa)
    assert a.intersection(a).is_equivalent(a)
    assert a.union(a).is_equivalent(a)
    assert a.difference(a).is_empty()
    assert a.counterexample(a) is None
    assert a.is_equivalent(a.minimize())


def test_inclusion_et_contre_exemple():
    even = ExtendedDFA(
        states={"p", "i"},
        input_symbols={"a"},
        transitions={"p": {"a": "i"}, "i": {"a": "p"}},
        initial_state="p",
        final_states={"p"},
    )
    all_words = ExtendedDFA(
        states={"q"},
        input_symbols={"a"},
        transitions={"q": {"a": "q"}},
        initial_state="q",
        final_states={"q"},
    )
    assert even.is_included_in(all_words)
    assert not all_words.is_included_in(even)
    assert even.counterexample(all_words) == "a"
    assert even.is_finite() is False
    assert not even.is_universal()


def test_minimisation_et_quotients(dfa):
    a = dfa.trim().complete()
    assert a.is_minimal()
    assert len(a.equivalence_classes()) == len(a.states)
    assert a.left_quotient_word("a").accepts("a")
    assert a.right_quotient_word("a").accepts("a")
    assert a.to_nfa().to_dfa().is_equivalent(a)


def test_isomorphisme():
    a = ExtendedDFA(
        states={"p", "q"},
        input_symbols={"a"},
        transitions={"p": {"a": "q"}, "q": {"a": "p"}},
        initial_state="p",
        final_states={"p"},
    )
    b = ExtendedDFA(
        states={"x", "y"},
        input_symbols={"a"},
        transitions={"x": {"a": "y"}, "y": {"a": "x"}},
        initial_state="x",
        final_states={"x"},
    )
    assert a.is_isomorphic_to(b)


def test_trace(dfa):
    assert len(dfa.execution_trace("aab")) == 3
    assert dfa.run("aab")["accepted"]
    assert not dfa.run("ab")["accepted"]


def test_prefix_clos():
    d = ExtendedDFA(
        states={"s", "t"},
        input_symbols={"a"},
        transitions={"s": {"a": "t"}, "t": {"a": "t"}},
        initial_state="s",
        final_states={"s"},
    )
    assert d.is_prefix_closed()
    assert d.prefix_closed_sublanguage().is_prefix_closed()


def test_arden_residuels_monoide_et_morphismes():
    dfa = ExtendedDFA(
        states={"0", "1", "2", "inaccessible"},
        input_symbols={"a"},
        transitions={
            "0": {"a": "1"},
            "1": {"a": "2"},
            "2": {"a": "0"},
            "inaccessible": {"a": "inaccessible"},
        },
        initial_state="0",
        final_states={"0"},
    )
    residual = dfa.residual_automaton()
    assert residual.is_equivalent(dfa)
    assert residual.is_minimal()
    assert len(dfa.myhill_nerode_quotients()) == 3

    monoid = dfa.syntactic_monoid()
    assert len(monoid) == 3
    assert monoid.multiply(monoid.identity, monoid.identity) == monoid.identity

    identity = {state: state for state in dfa.states}
    assert dfa.is_morphism_to(dfa, identity)
    assert dfa.quotient_by(identity).is_equivalent(dfa)


def test_arden_conversion_and_disjointness():
    coefficient = parse_regex("a")
    constant = parse_regex("b")
    solution = solve_arden(coefficient, constant)
    assert accepts_regex(solution, "aaab")
    assert not accepts_regex(solution, "aa")

    dfa = ExtendedDFA(
        states={"s", "f"},
        input_symbols={"a", "b"},
        transitions={"s": {"a": "s", "b": "f"}, "f": {}},
        initial_state="s",
        final_states={"f"},
        allow_partial=True,
    )
    arden_regex = parse_regex(dfa.to_regex_arden())
    words = [""]
    previous = [""]
    for length in range(1, 5):
        previous = [word + symbol for word in previous for symbol in "ab"]
        words.extend(previous)
    assert all(accepts_regex(arden_regex, word) == dfa.accepts(word) for word in words)
    assert not dfa.is_disjoint_from(dfa)


def test_morphism_projection_and_regular_operations():
    dfa = ExtendedDFA(
        states={"s", "a", "f", "dead"},
        input_symbols={"a", "b"},
        transitions={
            "s": {"a": "a", "b": "dead"},
            "a": {"a": "dead", "b": "f"},
            "f": {"a": "dead", "b": "dead"},
            "dead": {"a": "dead", "b": "dead"},
        },
        initial_state="s",
        final_states={"f"},
    )
    projected = dfa.project({"a": "", "b": "x"})
    assert projected.accepts("x")
    assert not projected.accepts("xx")
    with pytest.raises(ValueError):
        dfa.quotient_by({state: "merged" for state in dfa.states})
    assert dfa.concatenate(dfa).accepts("abab")
    assert not dfa.concatenate(dfa).accepts("ab")
    assert dfa.kleene_star().accepts("")
