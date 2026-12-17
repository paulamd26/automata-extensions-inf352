"""Tests NFA et grammaires."""

from automata_extensions.fa import ExtendedNFA
from automata_extensions.grammar import RegularGrammar


def test_epsilon_fermeture_et_determinisation():
    n = ExtendedNFA(
        states={"s", "p", "f"},
        input_symbols={"a"},
        transitions={"s": {"": {"p"}}, "p": {"a": {"f"}}, "f": {}},
        initial_state="s",
        final_states={"f"},
    )
    assert n.epsilon_closure("s") == {"s", "p"}
    assert n.accepts("a")
    assert not n.accepts("")
    assert n.remove_epsilon_transitions().accepts("a")
    assert n.to_dfa().accepts("a")
    assert n.execution_trace("a")[-1] == {"f"}
    assert n.is_finite()


def test_nfa_cycle_epsilon_et_langage_fini():
    n = ExtendedNFA(
        states={"s", "f"},
        input_symbols={"a"},
        transitions={"s": {"": {"s", "f"}}, "f": {}},
        initial_state="s",
        final_states={"f"},
    )
    assert n.accepts("")
    assert n.is_finite()  # Cycle epsilon seul = langage fini


def test_nfa_ops():
    a = ExtendedNFA.from_regex("a", input_symbols={"a", "b"})
    b = ExtendedNFA.from_regex("b", input_symbols={"a", "b"})
    assert a.union(b).accepts("b")
    assert a.concatenate(b).accepts("ab")
    assert a.kleene_star().accepts("aaa")
    assert a.reverse().accepts("a")
    shuffled = a.shuffle_product(b)
    assert shuffled.accepts("ab")
    assert shuffled.accepts("ba")
    assert not shuffled.accepts("aa")


def test_grammaire():
    g = RegularGrammar({"S": [("a", "S"), ("b", None)]}, "S")
    assert g.accepts("aaab")
    assert not g.accepts("aba")
    assert g.derive("aaab") is not None
    automaton = ExtendedNFA.from_grammar_string("S -> aS | b")
    assert automaton.accepts("aaab")
    assert not automaton.accepts("aba")
    tree_grammar = automaton.to_grammar()
    tree = tree_grammar.derive_tree("aaab")
    assert tree is not None
    assert tree.word() == "aaab"
    assert tree.sequence()[0] == tree_grammar.start
    assert "digraph" in tree.to_dot()
    assert ExtendedNFA.from_grammar(g).accepts("aab")
