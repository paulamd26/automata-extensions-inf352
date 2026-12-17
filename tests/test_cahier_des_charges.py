"""Un test nommé pour chacun des 62 algorithmes du sujet (pages 15-16).

Les tests de régression complètent ces exemples avec les cas limites.
"""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.grammar import RegularGrammar
from automata_extensions.regex.derivatives import (
    EPS,
    Symbol,
    accepts_regex,
    derivative,
    nullable,
    parse_regex,
    solve_arden,
    solve_arden_system,
    to_nfa,
)


@pytest.fixture
def d():
    return ExtendedDFA(
        states={"0", "1", "2", "inaccessible"},
        input_symbols={"a", "b"},
        transitions={
            "0": {"a": "1", "b": "0"},
            "1": {"a": "2", "b": "1"},
            "2": {"a": "0", "b": "2"},
            "inaccessible": {"a": "inaccessible", "b": "inaccessible"},
        },
        initial_state="0",
        final_states={"0"},
    )


@pytest.fixture
def n():
    return ExtendedNFA(
        states={"s", "p", "f"},
        input_symbols={"a", "b"},
        transitions={"s": {"": {"p"}}, "p": {"a": {"p"}, "b": {"f"}}, "f": {}},
        initial_state="s",
        final_states={"f"},
    )


def test_01_dfs_iteratif_et_recursif(d):
    assert d.dfs() == ["0", "1", "2"]
    assert d.dfs(recursive=True) == ["0", "1", "2"]


def test_02_bfs(d):
    assert d.bfs() == ["0", "1", "2"]


def test_03_etats_accessibles(d):
    assert d.accessible_states() == frozenset({"0", "1", "2"})


def test_04_test_accessibilite(d):
    assert d.is_accessible("2")
    assert not d.is_accessible("inaccessible")


def test_05_etats_coaccessibles(d):
    assert d.coaccessible_states() == frozenset({"0", "1", "2"})


def test_06_test_coaccessibilite(d):
    assert d.is_coaccessible("2")
    assert not d.is_coaccessible("inaccessible")


def test_07_etats_utiles(d):
    assert d.useful_states() == frozenset({"0", "1", "2"})


def test_08_emondage(d):
    trimmed = d.trim()
    assert trimmed.states == {"0", "1", "2"}
    assert "inaccessible" in d.states
    assert trimmed.is_equivalent(d)


def test_09_test_emonde(d):
    assert not d.is_trim()
    assert d.trim().is_trim()


def test_10_composantes_fortement_connexes(d):
    assert set(d.strongly_connected_components()) == {
        frozenset({"0", "1", "2"}),
        frozenset({"inaccessible"}),
    }


def test_11_cycle_global(d):
    assert d.has_cycle()


def test_12_cycle_depuis_etat(d):
    assert d.has_cycle_from("0")


def test_13_langage_vide(d):
    assert d.difference(d).is_empty()
    assert not d.is_empty()


def test_14_langage_infini(d, n):
    assert not d.is_finite()
    assert not n.is_finite()


def test_15_reconnaissance(d):
    assert d.accepts("aaab")
    assert not d.accepts("aab")


def test_16_trace_execution(d, n):
    assert d.execution_trace("ab") == [("0", "a", "1"), ("1", "b", "1")]
    assert n.execution_trace("b") == [frozenset({"s", "p"}), frozenset({"f"})]
    assert n.run("b")["accepted"]


def test_17_atteignables_depuis_etat(d):
    assert d.reachable_states("1") == {"0", "1", "2"}


def test_18_predecesseurs(d):
    assert d.predecessors_graph("0") == {"0", "2"}


def test_19_sous_automate_induit(d):
    sub = d.induced_subautomaton({"0", "1"})
    assert sub.states == {"0", "1"}
    assert "a" not in sub.transitions["1"]


def test_20_test_complet(d):
    assert d.is_complete()
    assert not d.induced_subautomaton({"0", "1"}).is_complete()


def test_21_completion(d):
    partial = d.induced_subautomaton({"0", "1"})
    assert partial.complete().is_complete()
    assert len(partial.complete().states) == 3
    assert len(partial.states) == 2


def test_22_complement(d):
    c = d.complement()
    assert c.accepts("a")
    assert not c.accepts("aaa")


def test_23_produit_cartesien(d):
    p = d.product(d)
    assert len(p.states) == 3
    assert p.accepts("aaa")
    assert not p.accepts("aa")


def test_24_inclusion(d):
    assert d.is_included_in(d.union(d.complement()))
    assert not d.complement().is_included_in(d)


def test_25_egalite_langages(d):
    assert d.is_equivalent(d.trim())
    assert not d.is_equivalent(d.complement())


def test_26_isomorphisme(d):
    assert d.is_isomorphic_to(d.copy())
    assert not d.is_isomorphic_to(d.trim())


def test_27_prefixe_clos(d):
    assert not d.is_prefix_closed()
    assert d.union(d.complement()).is_prefix_closed()


def test_28_plus_grand_sous_langage_prefixe_clos(d):
    prefix = d.prefix_closed_sublanguage()
    assert prefix.is_prefix_closed()
    assert prefix.is_included_in(d)
    assert prefix.accepts("bbb")
    assert not prefix.accepts("aaa")  # son préfixe "a" n'appartient pas à L


def test_29_etats_distinguables(d):
    assert frozenset({"0", "1"}) in d.distinguishable_states()
    assert frozenset({"1", "2"}) in d.distinguishable_states()


def test_30_classes_equivalence(d):
    classes = d.equivalence_classes()
    assert len(classes) == 4
    assert frozenset({"0"}) in classes


def test_31_test_minimal(d):
    assert not d.is_minimal()
    assert d.trim().is_minimal()


def test_32_minimisation(d):
    minimal = d.minimize()
    assert len(minimal.states) == 3
    assert minimal.is_equivalent(d)


def test_33_test_deterministe(d, n):
    assert d.is_deterministic()
    assert not n.is_deterministic()


def test_34_epsilon_fermetures(n):
    assert n.epsilon_closure("s") == {"s", "p"}
    assert n.epsilon_closure_of_set({"s", "f"}) == {"s", "p", "f"}


def test_35_determinisation(n):
    a = n.determinize()
    assert isinstance(a, ExtendedDFA)
    assert a.accepts("aab")
    assert not a.accepts("aba")


def test_36_renversement(n):
    reverse = n.reverse()
    assert reverse.accepts("baa")
    assert not reverse.accepts("aab")


def test_37_elimination_epsilon(n):
    a = n.remove_epsilon_transitions()
    assert all("" not in row for row in a.transitions.values())
    assert a.is_equivalent(n)


def test_38_langage_universel(d):
    assert not d.is_universal()
    assert d.union(d.complement()).is_universal()


def test_39_elimination_etats_epsilon_afn(n):
    r = parse_regex(n.to_regex())
    assert accepts_regex(r, "aab")
    assert not accepts_regex(r, "aba")


def test_40_export_dot(d):
    text = d.dot()
    assert "digraph" in text
    assert "doublecircle" in text
    assert "inaccessible" in text


def test_41_exports_svg_pdf_tikz(d, tmp_path):
    import shutil

    assert "tikzpicture" in d.tikz()
    assert "documentclass" in d.latex()
    assert "digraph" in d.graph().source
    if shutil.which("dot") is not None:
        assert d.svg(tmp_path / "a.svg").is_file()
        assert d.pdf(tmp_path / "a.pdf").is_file()


def test_42_union(n):
    other = ExtendedNFA.from_regex("b", input_symbols={"a", "b"})
    result = n.union(other)
    assert result.accepts("b")
    assert result.accepts("aab")
    assert not result.accepts("ba")


def test_43_intersection(n):
    other = ExtendedNFA.from_regex("aa*b", input_symbols={"a", "b"})
    result = n.intersection(other)
    assert result.accepts("ab")
    assert not result.accepts("b")


def test_44_difference(d):
    assert d.difference(d).is_empty()
    assert d.difference(d.complement()).is_equivalent(d)


def test_45_concatenation(n):
    result = n.concatenate(n)
    assert result.accepts("abab")
    assert not result.accepts("ab")


def test_46_etoile_kleene(n):
    result = n.kleene_star()
    assert result.accepts("")
    assert result.accepts("ababb")
    assert not result.accepts("a")


def test_47_quotient_gauche(d):
    result = d.left_quotient_word("a")
    assert result.accepts("aa")
    assert not result.accepts("a")


def test_48_quotient_droit(d):
    result = d.right_quotient_word("a")
    assert result.accepts("aa")
    assert not result.accepts("a")


def test_49_derivees_brzozowski():
    r = parse_regex("ab")
    assert nullable(derivative(derivative(r, "a"), "b"))
    assert not nullable(derivative(r, "a"))


def test_50_automate_brzozowski(d):
    a = d.brzozowski_minimize()
    assert a.is_equivalent(d)
    assert len(a.states) == 3


def test_51_thompson():
    a = to_nfa(parse_regex("(a|b)*ab"))
    assert a.accepts("aab")
    assert not a.accepts("aba")
    assert any("" in row for row in a.transitions.values())


def test_52_conversion_nfa_dfa(n):
    assert n.to_dfa().to_nfa().is_equivalent(n)


def test_53_conversion_dfa_regex_elimination(d):
    r = parse_regex(d.to_regex())
    assert accepts_regex(r, "aaab")
    assert not accepts_regex(r, "aab")


def test_54_conversion_dfa_regex_arden(d):
    r = parse_regex(d.to_regex_arden())
    assert accepts_regex(r, "aaab")
    assert not accepts_regex(r, "aab")


def test_55_conversions_grammaire(n):
    g = n.to_grammar()
    restored = ExtendedNFA.from_grammar(g)
    assert restored.is_equivalent(n)
    assert ExtendedNFA.from_grammar_string("S -> abS | c").accepts("abc")


def test_56_arbre_derivation():
    g = RegularGrammar({"S": [("a", "S"), ("b", None)]}, "S")
    t = g.derive_tree("aab")
    assert t.word() == "aab"
    assert t.sequence() == ("S", "aS", "aaS", "aab")
    assert "digraph" in t.to_dot()


def test_57_lemme_arden():
    r = solve_arden(Symbol("a"), Symbol("b"))
    assert accepts_regex(r, "aaab")
    assert not accepts_regex(r, "aaa")


def test_58_systeme_equations():
    # X = aX + bY ; Y = ε. Donc X = a*b.
    from automata_extensions.regex.derivatives import EMPTY

    x, y = solve_arden_system([[Symbol("a"), Symbol("b")], [EMPTY, EMPTY]], [EMPTY, EPS])
    assert accepts_regex(x, "aab")
    assert not accepts_regex(x, "aba")
    assert nullable(y)


def test_59_quotients_myhill_nerode(d):
    assert len(d.myhill_nerode_quotients()) == 3


def test_60_automate_residuel(d):
    a = d.residual_automaton()
    assert len(a.states) == 3
    assert a.is_minimal()
    assert a.is_equivalent(d)


def test_61_morphismes(d):
    identity = {q: q for q in d.states}
    assert d.is_morphism_to(d, identity)
    assert d.quotient_by(identity).is_equivalent(d)
    projected = d.project({"a": "x", "b": ""})
    assert projected.accepts("xxx")
    assert not projected.accepts("xx")


def test_62_monoide_syntaxique(d):
    m = d.syntactic_monoid()
    assert len(m) == 3
    assert all(m.multiply(m.identity, element) == element for element in m)
    assert all(m.multiply(element, m.identity) == element for element in m)
