"""Cas limites et comparaisons avec des oracles indépendants."""

import copy
import itertools
import pickle
import random
import shutil

import pytest
from automata.fa.dfa import DFA

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA
from automata_extensions.grammar import NotStronglyRegularError, ParseError, parse
from automata_extensions.grammar.grammar import Terminal
from automata_extensions.regex import accepts_regex, parse_regex, to_dfa, to_nfa, to_regex_string


def words(alphabet="ab", maximum=4):
    return ["".join(w) for n in range(maximum + 1) for w in itertools.product(alphabet, repeat=n)]


@pytest.fixture
def partial():
    return ExtendedDFA(
        states={"s", "f"},
        input_symbols={"a", "b"},
        transitions={"s": {"a": "f"}, "f": {}},
        initial_state="s",
        final_states={"f"},
        allow_partial=True,
    )


@pytest.mark.parametrize("kind", ["dfa", "nfa", "gnfa"])
def test_copy_roundtrip_and_immutability(partial, kind):
    original = {"dfa": partial, "nfa": partial.to_nfa(), "gnfa": partial.to_gnfa()}[kind]
    for duplicate in [
        original.copy(),
        copy.deepcopy(original),
        pickle.loads(pickle.dumps(original)),
    ]:
        assert duplicate is not original
        assert type(duplicate) is type(original)
        assert all(duplicate.accepts(w) == original.accepts(w) for w in words())
    with pytest.raises(AttributeError):
        original.initial_state = "changed"


def test_partial_empty_alphabet_and_sink(partial):
    assert len(partial.syntactic_monoid()) == 3
    assert partial.minimize().is_complete()
    assert partial.minimize().is_minimal()
    assert not partial.is_minimal()  # convention : DFA minimal complet
    for finals in [set(), {"s"}]:
        a = ExtendedDFA(
            states={"s"},
            input_symbols=set(),
            transitions={"s": {}},
            initial_state="s",
            final_states=finals,
        )
        assert a.is_finite()
        assert a.shortest_words() == ([""] if finals else [])
        assert a.minimize().accepts("") == bool(finals)
        assert accepts_regex(parse_regex(a.to_regex()), "") == bool(finals)


def test_conversion_grammaire_conserve_alphabet_inutilise(partial):
    restored = partial.to_grammar().to_nfa()
    assert restored.input_symbols == partial.input_symbols
    assert restored.is_equivalent(partial)
    general = partial.to_grammar().to_grammar()
    assert general.to_nfa().input_symbols == partial.input_symbols
    assert general.to_nfa().is_equivalent(partial)


def test_relations_avec_dfa_original(partial):
    original = DFA(**partial.input_parameters)
    assert partial.is_equivalent(original)
    assert partial.intersection(original).is_equivalent(partial)
    assert partial.union(original).is_equivalent(partial)


def test_isomorphism_distinguishes_missing_edge(partial):
    assert partial.is_isomorphic_to(partial.copy())
    complete = partial.complete()
    assert not partial.is_isomorphic_to(complete)
    d = ExtendedDFA(
        states=set(range(60)),
        input_symbols={"a"},
        transitions={q: {"a": (q + 1) % 60} for q in range(60)},
        initial_state=0,
        final_states={0},
    )
    assert d.is_isomorphic_to(d.copy())  # sans recherche factorielle accessible


@pytest.mark.parametrize("seed", range(12))
def test_dfa_random_against_base(seed):
    rng = random.Random(seed)
    states = set(range(4))
    transitions = {q: {a: rng.randrange(4) for a in "ab" if rng.random() < 0.8} for q in states}
    finals = {q for q in states if rng.random() < 0.5}
    a = ExtendedDFA(
        states=states,
        input_symbols={"a", "b"},
        transitions=transitions,
        initial_state=0,
        final_states=finals,
        allow_partial=True,
    )
    oracle = DFA(**a.input_parameters)
    minimized = a.minimize()
    assert len(minimized.states) == len(oracle.to_complete().minify().to_complete().states)
    regexes = [
        parse_regex(a.to_regex()),
        parse_regex(a.to_regex_arden()),
        parse_regex(a.to_regex_optimum()),
    ]
    for w in words(maximum=5):
        accepted = oracle.accepts_input(w)
        assert minimized.accepts(w) == accepted
        assert a.complete().accepts(w) == accepted
        assert a.complement().accepts(w) != accepted
        assert a.trim().accepts(w) == accepted
        assert a.brzozowski_minimize().accepts(w) == accepted
        assert all(accepts_regex(r, w) == accepted for r in regexes)
    assert a.is_finite() == oracle.isfinite()
    witness = a.counterexample(a.complement())
    assert witness is not None
    assert a.accepts(witness) != a.complement().accepts(witness)


@pytest.mark.parametrize(
    "source", ["∅", "ε", "(a|aa)*", "((a|b)*a)*", "(ab|ba)*", "(a|b)*a(a|b)*", r"\*|\ |\ε"]
)
def test_regex_derivatives_terminate_and_match_thompson(source):
    r = parse_regex(source)
    a, b = to_dfa(r), to_nfa(r)
    assert parse_regex(to_regex_string(r)) == r
    assert all(a.accepts(w) == b.accepts(w) == accepts_regex(r, w) for w in words("ab* ε", 3))


def test_nfa_shortest_and_animation():
    n = ExtendedNFA(
        states={"s", "p", "f"},
        input_symbols={"a"},
        transitions={"s": {"": {"p"}, "a": {"p", "f"}}, "p": {"a": {"f"}}, "f": {}},
        initial_state="s",
        final_states={"f"},
    )
    assert n.shortest_words() == ["a"]
    assert "Mot accepté" in n.animate("a")
    assert n.run("a")["accepted"]
    branching = ExtendedNFA.from_regex("(a|b)(a|b)(a|b)")
    assert branching.shortest_words(limit=3) == ["aaa", "aab", "aba"]
    assert len(branching.shortest_words()) == 8
    assert branching.shortest_words(limit=0) == []
    with pytest.raises(ValueError):
        branching.shortest_words(limit=-1)


def test_shortest_does_not_determinize(monkeypatch):
    n = ExtendedNFA.from_regex("(a|b)*a(a|b)(a|b)|c")
    monkeypatch.setattr(ExtendedNFA, "to_dfa", lambda self: pytest.fail("Déterminisation complète"))
    assert n.shortest_words() == ["c"]


def test_synchronized_product_with_epsilon_and_private_letters():
    a = ExtendedNFA.from_regex("ab", input_symbols={"a", "b"})
    b = ExtendedNFA.from_regex("ac", input_symbols={"a", "c"})
    product = a.synchronized_product(b)
    assert product.shortest_words() == ["abc", "acb"]
    assert not product.accepts("ab")
    assert a.synchronized_product(a).is_equivalent(a.intersection(a))
    c = ExtendedNFA.from_regex("c", input_symbols={"c"})
    assert a.synchronized_product(c).is_equivalent(a.shuffle_product(c))
    assert a.to_dfa().synchronized_product(b).is_equivalent(product)
    with pytest.raises(ValueError):
        a.synchronized_product(b, state_name=lambda p, q: "collision")


def grammar_language(grammar, maximum=4):
    """Point fixe indépendant des mots bornés, sans utiliser le solveur regex."""
    languages = {q: set() for q in grammar.nonterminals}
    from automata_extensions.grammar.grammar import symbols_of

    while True:
        updated = {q: set(values) for q, values in languages.items()}
        for q, ps in grammar.productions.items():
            for p in ps:
                terms = [
                    {s.symbol} if isinstance(s, Terminal) else languages[s.name]
                    for s in symbols_of(p)
                ]
                for combination in itertools.product(*terms):
                    w = "".join(combination)
                    if len(w) <= maximum:
                        updated[q].add(w)
        if updated == languages:
            return languages[grammar.start]
        languages = updated


@pytest.mark.parametrize(
    "source",
    [
        "S -> abS | bcS | bbS | a | b",
        "S -> AB | aA\nA -> a\nB -> b",
        "S -> aS | Sb | c",
        "S -> A | B\nA -> aA | bB | ε\nB -> cA",
        "S -> XY\nX -> aX | b\nY -> Yc | d",
        "S -> A\nA -> S | a",
        "S -> A\nA -> S",
        "S -> A b\nA -> S a | ε",
    ],
)
def test_grammar_solver_against_fixed_point(source):
    g = parse(source)
    expected = grammar_language(g)
    automaton = g.to_nfa()
    assert {w for w in words("abcd", 4) if automaton.accepts(w)} == expected
    assert parse(str(g)).productions == g.productions
    for options in itertools.product([False, True], repeat=3):
        simplified = g.simplify(*options)
        assert grammar_language(simplified) == expected
        assert simplified.simplify(*options).productions == simplified.productions


@pytest.mark.parametrize("source", ["S -> aSb | ε", "S -> SS | a", "S -> aA\nA -> Sb | c"])
def test_unsupported_grammar_refused(source):
    with pytest.raises(NotStronglyRegularError):
        parse(source).to_nfa()


@pytest.mark.parametrize(
    "source", ["S -> AB | aA, A -> a, B -> b", "Start -> aStart | b", "N: S\nT -> a"]
)
def test_ambiguous_grammar_refused(source):
    with pytest.raises(ParseError):
        parse(source)


def test_gnfa_finiteness_and_label_expansion():
    g = ExtendedGNFA(
        states={"s", "f"},
        input_symbols={"a"},
        transitions={"s": {"s": None, "f": "a*"}},
        initial_state="s",
        final_state="f",
    )
    assert not g.has_cycle()  # graphe sans cycle, langage pourtant infini
    assert not g.is_finite()
    assert g.accepts("aaa")


@pytest.mark.skipif(shutil.which("dot") is None, reason="Binaire Graphviz dot absent")
def test_real_graphviz_exports(partial, tmp_path):
    for extension, signature in [("svg", b"<?xml"), ("pdf", b"%PDF"), ("png", b"\x89PNG")]:
        output = getattr(partial, extension)(tmp_path / ("automate." + extension))
        assert output.read_bytes().startswith(signature)
    tree = parse("S -> abS | c").to_nfa().to_grammar().derive_tree("abc")
    assert tree.to_svg(tmp_path / "tree.svg").read_bytes().startswith(b"<?xml")


def test_html_and_tex_escape_labels():
    name = "</script>_&{%"
    a = ExtendedDFA(
        states={name},
        input_symbols={"a"},
        transitions={name: {"a": name}},
        initial_state=name,
        final_states={name},
    )
    assert "</script>_" not in a.animate("a")
    assert r"\&" in a.tikz()
    assert r"\%" in a.tikz()
