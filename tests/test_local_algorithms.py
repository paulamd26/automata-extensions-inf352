"""Vérifie les constructions locales, y compris les AFN avec ε-transitions."""

import itertools
import random

import pytest
from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def words(alphabet="ab", maximum=4):
    return [
        "".join(letters)
        for size in range(maximum + 1)
        for letters in itertools.product(alphabet, repeat=size)
    ]


def random_nfa(seed):
    rng = random.Random(seed)
    return ExtendedNFA(
        states={0, 1, 2},
        input_symbols={"a", "b"},
        transitions={
            state: {
                symbol: {target for target in range(3) if rng.random() < 0.3}
                for symbol in ("", "a", "b")
            }
            for state in range(3)
        },
        initial_state=0,
        final_states={state for state in range(3) if rng.random() < 0.4},
    )


@pytest.mark.parametrize("seed", range(12))
def test_constructions_locales_contre_semantique_des_langages(seed):
    left, right = random_nfa(seed), random_nfa(seed + 100)
    before = left.input_parameters, right.input_parameters
    oracle_left = NFA(**left.input_parameters)
    oracle_right = NFA(**right.input_parameters)
    samples = words()
    accepted_left = {word: oracle_left.accepts_input(word) for word in samples}
    accepted_right = {word: oracle_right.accepts_input(word) for word in samples}
    deterministic = left.to_dfa()
    reverse = left.reverse()
    union = left.union(right)
    intersection = left.intersection(right)
    concatenation = left.concatenate(right)
    star = left.kleene_star()

    for word in samples:
        assert left.accepts(word) == accepted_left[word]
        assert deterministic.accepts(word) == accepted_left[word]
        assert deterministic.to_nfa().accepts(word) == accepted_left[word]
        assert reverse.accepts(word) == accepted_left[word[::-1]]
        assert union.accepts(word) == (accepted_left[word] or accepted_right[word])
        assert intersection.accepts(word) == (accepted_left[word] and accepted_right[word])
        assert concatenation.accepts(word) == any(
            accepted_left[word[:split]] and accepted_right[word[split:]]
            for split in range(len(word) + 1)
        )
        # Définition de L* : découper le mot en facteurs non vides de L.
        reachable = {0}
        for end in range(1, len(word) + 1):
            if any(start in reachable and accepted_left[word[start:end]] for start in range(end)):
                reachable.add(end)
        assert star.accepts(word) == (len(word) in reachable)
    assert (left.input_parameters, right.input_parameters) == before


@pytest.mark.parametrize("accepts_empty", [False, True])
def test_constructions_sur_alphabet_vide(accepts_empty):
    automaton = ExtendedNFA(
        states={None, (1, None)},
        input_symbols=set(),
        transitions={None: {"": {(1, None)}}, (1, None): {"": {None}}},
        initial_state=None,
        final_states={(1, None)} if accepts_empty else set(),
    )
    assert automaton.to_dfa().accepts("") == accepts_empty
    assert automaton.reverse().accepts("") == accepts_empty
    assert automaton.union(automaton).accepts("") == accepts_empty
    assert automaton.intersection(automaton).accepts("") == accepts_empty
    assert automaton.concatenate(automaton).accepts("") == accepts_empty
    assert automaton.kleene_star().accepts("")
    assert automaton.is_finite()


def test_operandes_standard_alphabets_distincts_et_noms_identiques():
    left = ExtendedNFA(
        states={0, 1},
        input_symbols={"a"},
        transitions={0: {"a": {1}}, 1: {}},
        initial_state=0,
        final_states={1},
    )
    right = DFA(
        states={0, 1},
        input_symbols={"b"},
        transitions={0: {"b": 1}, 1: {}},
        initial_state=0,
        final_states={1},
        allow_partial=True,
    )
    assert left.union(right).accepts("a")
    assert left.union(right).accepts("b")
    assert left.intersection(right).is_empty()
    assert left.concatenate(right).accepts("ab")
    assert not left.concatenate(right).accepts("ba")
    assert left.union(NFA.from_dfa(right)).accepts("b")


def test_reconnaissance_dfa_partiel_et_etat_none():
    automaton = ExtendedDFA(
        states={"start", None},
        input_symbols={"a"},
        transitions={"start": {"a": None}, None: {}},
        initial_state="start",
        final_states={None},
        allow_partial=True,
    )
    assert automaton.accepts("a")
    assert automaton.run("a")["accepted"]
    assert not automaton.accepts("")
    assert not automaton.accepts("aa")
    assert not automaton.accepts("b")


def test_calculs_du_sujet_sans_delegation_a_automata_lib(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Un calcul du sujet a été délégué à automata-lib")

    for name in [
        "accepts_input",
        "from_dfa",
        "reverse",
        "union",
        "intersection",
        "concatenate",
        "kleene_star",
    ]:
        monkeypatch.setattr(NFA, name, forbidden)
    monkeypatch.setattr(DFA, "accepts_input", forbidden)
    monkeypatch.setattr(DFA, "from_nfa", forbidden)

    left = ExtendedNFA.from_regex_thompson("a*b")
    right = ExtendedNFA.from_regex_thompson("ab")
    deterministic = left.to_dfa()
    assert deterministic.accepts("aab")
    assert deterministic.run("b")["accepted"]
    assert deterministic.to_nfa().accepts("b")
    assert deterministic.reverse().accepts("baa")
    assert left.union(right).accepts("ab")
    assert left.intersection(right).accepts("ab")
    assert left.concatenate(right).accepts("bab")
    assert left.kleene_star().accepts("babb")
    assert left.brzozowski_minimize().accepts("aab")
    assert left.to_grammar().accepts("aab")
