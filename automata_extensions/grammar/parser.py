"""Notation une règle par ligne, alternatives | et déclaration facultative N:."""

from __future__ import annotations

import re

from .grammar import Grammar, Nonterminal, Terminal, production_from_symbols


class ParseError(ValueError):
    """Texte de grammaire ambigu ou invalide."""


def parse(source: str) -> Grammar:
    """Parse une grammaire compacte ou espacée, O(taille texte × nombre de noms).

    Axiome = premier membre gauche. N: déclare les noms multicaractères pour
    lever l'ambiguïté AB / A B. ∅ signifie aucune alternative, ε le mot vide.
    Les majuscules non déclarées sont refusées au lieu d'être lues en terminal.
    """
    raw, declared = {}, None
    for line_number, line in enumerate(source.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line.startswith("N:"):
            if declared is not None or raw:
                raise ParseError("La déclaration N: doit être unique et précéder les règles")
            declared = set(line[2:].split())
            continue
        if line.count("->") != 1 or "," in line or ";" in line:
            raise ParseError(f"Ligne {line_number} : écrire une seule règle A -> ... par ligne")
        left, right = map(str.strip, line.split("->"))
        if not left or any(c.isspace() for c in left) or left in raw:
            raise ParseError(f"Ligne {line_number} : membre gauche vide ou répété")
        if declared is not None and left not in declared:
            raise ParseError(f"Ligne {line_number} : {left} absent de N:")
        raw[left] = right.split("|")
    if not raw:
        raise ParseError("Aucune règle")
    names = set(raw) if declared is None else declared
    rules = {q: [] for q in names}
    for q, alternatives in raw.items():
        for text in alternatives:
            text = text.strip()
            if text == "∅":
                continue
            if text in {"", "ε", "λ", "epsilon", "lambda"}:
                rules[q].append(production_from_symbols(()))
                continue
            symbols = []
            for token in text.split():
                if token in names:
                    symbols.append(Nonterminal(token))
                    continue
                index = 0
                while index < len(token):
                    candidates = [
                        n
                        for n in names
                        if token.startswith(n, index)
                        and (declared is not None or re.fullmatch(r"[A-Z][0-9']*", n))
                    ]
                    if candidates:
                        name = max(candidates, key=len)
                        symbols.append(Nonterminal(name))
                        index += len(name)
                    else:
                        char = token[index]
                        if declared is None and char.isupper():
                            raise ParseError(
                                f"Non-terminal inconnu ou nom ambigu dans {token!r} ; utiliser N:"
                            )
                        symbols.append(Terminal(char))
                        index += 1
            rules[q].append(production_from_symbols(symbols))
    return Grammar(rules, next(iter(raw)))
