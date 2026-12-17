"""Exemples autonomes de toutes les API développées, utilisés par les tests et le PDF."""

from __future__ import annotations

import ast
import importlib
import inspect
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DFA = """from automata_extensions.fa import ExtendedDFA
d = ExtendedDFA(
    states={"0", "1"}, input_symbols={"a", "b"},
    transitions={"0": {"a": "1", "b": "0"},
                 "1": {"a": "0", "b": "1"}},
    initial_state="0", final_states={"0"},
)
"""
NFA = """from automata_extensions.fa import ExtendedNFA
n = ExtendedNFA(
    states={"s", "p", "f"}, input_symbols={"a", "b"},
    transitions={"s": {"": {"p"}}, "p": {"a": {"p"}, "b": {"f"}},
                 "f": {}}, initial_state="s", final_states={"f"},
)
"""
RG = """from automata_extensions.grammar import RegularGrammar
g = RegularGrammar({"S": [("a", "S"), ("b", None)]}, "S")
"""
GG = """from automata_extensions.grammar import parse
g = parse("S -> aS | b")
"""
RX = """from automata_extensions.regex.derivatives import (
    Empty, Epsilon, Symbol, Union, Concat, Star, EMPTY, EPS,
    accepts_regex, concat, derivative, nullable, parse_regex,
    simplify, solve_arden, solve_arden_system, star, to_dfa,
    to_nfa, to_regex_string, union,
)
r = parse_regex("(a|b)*a")
"""
GP = """from automata_extensions.grammar.grammar import (
    Grammar, Terminal, Nonterminal, Empty, Sequence, TerminalOnly,
    TerminalAndNonterminal, symbols_of, production_from_symbols,
)
"""


@dataclass(frozen=True)
class Example:
    """Une entrée de documentation avec son code réellement exécuté."""

    key: str
    signature: str
    description: str
    code: str
    needs_dot: bool = False


def inventory():
    """Objets publics définis localement, sans les méthodes héritées."""
    for path in sorted((ROOT / "automata_extensions").rglob("*.py")):
        if path.name == "__init__.py":
            continue
        module_name = ".".join(path.relative_to(ROOT).with_suffix("").parts)
        module = importlib.import_module(module_name)
        for node in ast.parse(path.read_text()).body:
            if not isinstance(node, (ast.ClassDef, ast.FunctionDef)) or node.name.startswith("_"):
                continue
            obj = getattr(module, node.name)
            yield module_name, node.name, obj
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    if isinstance(child, ast.FunctionDef) and not child.name.startswith("_"):
                        member = inspect.getattr_static(obj, child.name)
                        if isinstance(member, (classmethod, staticmethod)):
                            member = member.__func__
                        elif isinstance(member, property):
                            member = member.fget
                        yield module_name, node.name + "." + child.name, member


def method_call(obj, variable, method, arguments):
    """Les méthodes à argument obligatoire exigent un exemple explicite."""
    params = inspect.signature(obj).parameters
    required = [
        p
        for n, p in params.items()
        if n not in {"self", "cls"}
        and p.default is inspect.Parameter.empty
        and p.kind not in {p.VAR_KEYWORD, p.VAR_POSITIONAL}
    ]
    if required and method not in arguments:
        raise KeyError("Exemple manquant pour " + method)
    return f"{variable}.{method}({arguments.get(method, '')})"


def example(module, name, obj):
    owner, _, method = name.partition(".")
    dot = method in {"render", "svg", "png", "pdf", "to_svg"}
    code = None
    if owner in {"ExtendedDFA", "ExtendedFA"}:
        args = {
            "from_base": "d",
            "induced_subautomaton": '{"0"}',
            **{
                m: "d"
                for m in [
                    "product",
                    "union",
                    "intersection",
                    "difference",
                    "is_included_in",
                    "is_equivalent",
                    "is_disjoint_from",
                    "is_isomorphic_to",
                    "concatenate",
                    "concatenation",
                    "shuffle_product",
                    "synchronized_product",
                ]
            },
            **{
                m: '"0"'
                for m in [
                    "predecessors_graph",
                    "successors_graph",
                    "reachable_states",
                    "is_accessible",
                    "is_coaccessible",
                    "has_cycle_from",
                ]
            },
            **{m: '"aab"' for m in ["accepts", "run", "execution_trace", "animate", "derive_tree"]},
            "counterexample": "d.complement()",
            "left_quotient_word": '"a"',
            "right_quotient_word": '"a"',
            "is_morphism_to": 'd, {"0": "0", "1": "1"}',
            "quotient_by": '{"0": "0", "1": "1"}',
            "project": '{"a": "x", "b": None}',
            "render": '"automate.svg"',
            "svg": '"automate.svg"',
            "png": '"automate.png"',
            "pdf": '"automate.pdf"',
            "shortest_words": "limit=3",
        }
        code = DFA
        if not method:
            code += f"from {module} import {owner}\nprint(isinstance(d, {owner}))"
        elif method == "input_parameters":
            code += "print(sorted(d.input_parameters))"
        else:
            expr = method_call(obj, "d", method, args)
            if method == "iter_shortest_words":
                expr = f"list({expr})"
            elif method in {"dot", "tikz", "latex", "animate"}:
                expr += "[:120]"
            elif method == "graph":
                expr += ".source[:120]"
            code += f"print({expr})"
    elif owner == "ExtendedNFA":
        args = {
            "from_base": "n",
            "from_regex": '"a*b", input_symbols={"a", "b"}',
            "from_regex_thompson": '"a*b", input_symbols={"a", "b"}',
            "from_grammar": "g",
            "from_grammar_string": '"S -> abS | c"',
            "epsilon_closure": '"s"',
            "epsilon_closure_of_set": '{"s"}',
            "induced_subautomaton": '{"s", "p"}',
            **{
                m: "n"
                for m in [
                    "union",
                    "intersection",
                    "concatenate",
                    "concatenation",
                    "shuffle_product",
                    "shuffle",
                    "is_equivalent",
                ]
            },
            **{m: '"aab"' for m in ["accepts", "run", "execution_trace"]},
            "left_quotient_word": '"a"',
            "right_quotient_word": '"b"',
        }
        code = NFA + (RG if method == "from_grammar" else "")
        code += (
            f"print({method_call(obj, 'n', method, args)})" if method else 'print(n.accepts("aab"))'
        )
    elif owner == "ExtendedGNFA":
        code = DFA + "from automata_extensions.fa import ExtendedGNFA\ng = d.to_gnfa()\n"
        args = {"from_base": "g", "accepts": '"aa"', "accepts_input": '"aa"', "run": '"aa"'}
        code += (
            f"print({method_call(obj, 'g', method, args)})" if method else 'print(g.accepts("aa"))'
        )
    elif owner == "SyntacticMonoid":
        code = DFA + "m = d.syntactic_monoid()\n"
        code += (
            'print(m.multiply(m.identity, m.generators["a"]))'
            if method
            else "print(len(m), m.identity, list(m))"
        )
    elif owner in {"RegularGrammar", "DerivationTree"}:
        code = RG
        if owner == "DerivationTree":
            code += 't = g.derive_tree("aab")\n'
            args = {"to_svg": '"arbre.svg"'}
            code += f"print({method_call(obj, 't', method, args)})" if method else "print(t.word())"
        else:
            args = {
                m: '"aab"'
                for m in [
                    "accepts",
                    "derive",
                    "derive_tree",
                    "leftmost_derivation",
                    "rightmost_derivation",
                ]
            }
            code += (
                f"print({method_call(obj, 'g', method, args)})"
                if method
                else 'print(g.accepts("aab"))'
            )
    elif module.endswith("grammar.grammar"):
        values = {
            "Terminal": 'Terminal("a")',
            "Nonterminal": 'Nonterminal("S")',
            "Empty": "Empty()",
            "TerminalOnly": 'TerminalOnly("ab")',
            "TerminalAndNonterminal": 'TerminalAndNonterminal("ab", "S")',
            "Sequence": 'Sequence((Terminal("a"), Nonterminal("S")))',
            "symbols_of": 'symbols_of(TerminalAndNonterminal("a", "S"))',
            "production_from_symbols": 'production_from_symbols([Terminal("a"), Nonterminal("S")])',
        }
        if owner == "Grammar":
            code = GP + 'g = Grammar({"S": (TerminalOnly("a"),)}, "S")\n'
            if not method:
                code += 'print(g.accepts("a"))'
            elif method == "nonterminals":
                code += "print(sorted(g.nonterminals))"
            else:
                code += f"print({method_call(obj, 'g', method, {'accepts': chr(34) + 'a' + chr(34), 'derive': chr(34) + 'a' + chr(34)})})"
        else:
            code = GP + f"print({values[owner]})"
    elif module.endswith("grammar.parser"):
        code = "from automata_extensions.grammar import parse, ParseError\n"
        code += (
            'try:\n    parse("S -> a, A -> b")\nexcept ParseError as error:\n    print(error)'
            if owner == "ParseError"
            else 'g = parse("S -> abS | c")\nprint(g.to_nfa().accepts("abc"))'
        )
    elif module.endswith("grammar.regular"):
        code = (
            GG
            + "from automata_extensions.grammar.regular import (\n    grammar_to_regex, grammar_to_regex_ast, NotStronglyRegularError,\n)\n"
        )
        code += (
            'try:\n    parse("S -> aSb | ε").to_nfa()\nexcept NotStronglyRegularError as error:\n    print(error)'
            if owner == "NotStronglyRegularError"
            else f"print({owner}(g))"
        )
    elif module.endswith("regex.derivatives"):
        values = {
            "Empty": "Empty()",
            "Epsilon": "Epsilon()",
            "Symbol": 'Symbol("a")',
            "Union": 'Union(Symbol("a"), Symbol("b"))',
            "Concat": 'Concat(Symbol("a"), Symbol("b"))',
            "Star": 'Star(Symbol("a"))',
            "union": 'union(Symbol("a"), Symbol("b"))',
            "concat": 'concat(Symbol("a"), Symbol("b"))',
            "star": 'star(Symbol("a"))',
            "nullable": "nullable(r)",
            "derivative": 'derivative(r, "a")',
            "accepts_regex": 'accepts_regex(r, "abba")',
            "simplify": "simplify(r)",
            "parse_regex": 'parse_regex("a*b")',
            "to_dfa": 'to_dfa(r).accepts("abba")',
            "to_nfa": 'to_nfa(r).accepts("abba")',
            "to_regex_string": "to_regex_string(r)",
            "solve_arden": 'to_regex_string(solve_arden(Symbol("a"), Symbol("b")))',
            "solve_arden_system": 'tuple(map(to_regex_string, solve_arden_system([[Symbol("a")]], [Symbol("b")])))',
        }
        code = RX + f"print({values[owner]})"
    elif module.endswith("regex.elimination"):
        code = (
            DFA
            + "from automata_extensions.regex.elimination import automaton_to_regex\nprint(automaton_to_regex(d))"
        )
    if code is None:
        raise KeyError(f"Exemple manquant : {module}.{name}")
    try:
        sig = str(inspect.signature(obj))
    except (TypeError, ValueError):
        sig = ""
    return Example(module + "." + name, name + sig, inspect.getdoc(obj) or "", code + "\n", dot)


def all_examples():
    """Référence exhaustive et vérifiable des objets publics locaux."""
    return [example(*item) for item in inventory()]
