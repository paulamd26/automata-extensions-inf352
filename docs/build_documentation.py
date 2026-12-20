"""Génère la référence PDF à partir du code et des exemples exécutés.

Depuis la racine : python docs/build_documentation.py
Aucune donnée d'authentification ni publication réseau.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import inspect
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples.api_examples import all_examples  # noqa: E402


def run_example(code, directory):
    """Exécute un exemple autonome et renvoie la sortie réellement observée."""
    output = io.StringIO()
    previous = Path.cwd()
    try:
        os.chdir(directory)
        with contextlib.redirect_stdout(output):
            exec(compile(code, "<exemple>", "exec"), {})
    finally:
        os.chdir(previous)
    return output.getvalue().strip()


def algorithm_tests():
    """Lit les 62 exemples numérotés et leurs corps exécutables."""
    tree = ast.parse((ROOT / "tests/test_cahier_des_charges.py").read_text())
    return [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]


def algorithm_sources():
    """Associe chaque numéro du sujet aux définitions à afficher dans le notebook."""
    from automata_extensions.fa import ExtendedDFA, ExtendedFA, ExtendedNFA
    from automata_extensions.fa.dfa import SyntacticMonoid
    from automata_extensions.grammar.right_linear import RegularGrammar
    from automata_extensions.regex.derivatives import (
        derivative,
        solve_arden,
        solve_arden_system,
        to_nfa,
    )
    from automata_extensions.regex.elimination import automaton_to_regex

    return {
        1: (ExtendedFA.dfs,),
        2: (ExtendedFA.bfs,),
        3: (ExtendedFA.accessible_states, ExtendedFA.reachable_states),
        4: (ExtendedFA.is_accessible,),
        5: (ExtendedFA.coaccessible_states,),
        6: (ExtendedFA.is_coaccessible,),
        7: (ExtendedFA.useful_states,),
        8: (ExtendedDFA.trim, ExtendedNFA.trim),
        9: (ExtendedFA.is_trim,),
        10: (ExtendedFA.strongly_connected_components,),
        11: (ExtendedFA.has_cycle,),
        12: (ExtendedFA.has_cycle_from,),
        13: (ExtendedFA.is_empty,),
        14: (ExtendedFA.is_finite, ExtendedNFA.is_finite),
        15: (ExtendedDFA.accepts, ExtendedNFA.accepts),
        16: (
            ExtendedDFA.execution_trace,
            ExtendedDFA.run,
            ExtendedNFA.execution_trace,
            ExtendedNFA.run,
        ),
        17: (ExtendedFA.reachable_states,),
        18: (ExtendedFA.predecessors_graph,),
        19: (ExtendedDFA.induced_subautomaton, ExtendedNFA.induced_subautomaton),
        20: (ExtendedDFA.is_complete,),
        21: (ExtendedDFA.complete,),
        22: (ExtendedDFA.complement,),
        23: (ExtendedDFA.product,),
        24: (ExtendedDFA.is_included_in,),
        25: (ExtendedDFA.is_equivalent, ExtendedDFA.counterexample),
        26: (ExtendedDFA.is_isomorphic_to,),
        27: (ExtendedDFA.is_prefix_closed,),
        28: (ExtendedDFA.prefix_closed_sublanguage,),
        29: (ExtendedDFA.distinguishable_states, ExtendedDFA.pair_table),
        30: (ExtendedDFA.equivalence_classes,),
        31: (ExtendedDFA.is_minimal,),
        32: (ExtendedDFA.minimize,),
        33: (ExtendedDFA.is_deterministic, ExtendedNFA.is_deterministic),
        34: (ExtendedNFA.epsilon_closure, ExtendedNFA.epsilon_closure_of_set),
        35: (ExtendedNFA.determinize, ExtendedNFA.to_dfa),
        36: (ExtendedNFA.reverse, ExtendedDFA.reverse),
        37: (ExtendedNFA.remove_epsilon_transitions,),
        38: (ExtendedDFA.is_universal,),
        39: (ExtendedNFA.to_regex, automaton_to_regex),
        40: (ExtendedFA.dot,),
        41: (
            ExtendedFA.svg,
            ExtendedFA.pdf,
            ExtendedFA.tikz,
            ExtendedFA.render,
        ),
        42: (ExtendedNFA.union, ExtendedDFA.union),
        43: (ExtendedNFA.intersection, ExtendedDFA.intersection),
        44: (ExtendedDFA.difference,),
        45: (ExtendedNFA.concatenate, ExtendedDFA.concatenate),
        46: (ExtendedNFA.kleene_star, ExtendedDFA.kleene_star),
        47: (ExtendedDFA.left_quotient_word,),
        48: (ExtendedDFA.right_quotient_word, ExtendedDFA._state_after),
        49: (derivative,),
        50: (ExtendedDFA.brzozowski_minimize,),
        51: (to_nfa,),
        52: (ExtendedNFA.to_dfa,),
        53: (ExtendedDFA.to_regex,),
        54: (ExtendedDFA.to_regex_arden,),
        55: (ExtendedFA.to_grammar, ExtendedNFA.from_grammar, RegularGrammar.to_nfa),
        56: (RegularGrammar.derive_tree,),
        57: (solve_arden,),
        58: (solve_arden_system,),
        59: (ExtendedDFA.myhill_nerode_quotients,),
        60: (ExtendedDFA.residual_automaton,),
        61: (ExtendedDFA.is_morphism_to, ExtendedDFA.quotient_by, ExtendedDFA.project),
        62: (ExtendedDFA.syntactic_monoid, SyntacticMonoid.multiply),
    }


def algorithm_markdown(node, sources):
    """Affiche les définitions du projet au-dessus de l'exemple à exécuter."""
    _, number, title = node.name.split("_", 2)
    number = int(number)
    notes = {
        3: "Le parcours en largeur utilisé par `reachable_states()` est au nº 02.",
        11: "Le calcul des composantes fortement connexes est au nº 10.",
        12: "Le calcul des composantes fortement connexes est au nº 10.",
        14: "Pour un NFA, le code convertit d’abord l’automate en DFA avec `to_dfa()` (nº 52).",
        15: "La reconnaissance est simulée localement, avec des fermetures ε pour le NFA.",
        17: "Le code de `bfs()` apparaît au nº 02.",
        24: "Le code de la différence est au nº 44 et celui du test du langage vide au nº 13.",
        30: "Le calcul des paires distinguables est au nº 29.",
        31: "Le calcul des classes d’équivalence est au nº 30.",
        32: "Le calcul des classes d’équivalence est au nº 30.",
        35: "La construction locale explore les sous-ensembles accessibles et leurs fermetures ε.",
        36: "Le code inverse les transitions et ajoute un nouveau départ ε vers les anciens finals.",
        38: "Le complément est au nº 22 et le test du langage vide au nº 13.",
        41: "Les exports SVG et PDF appellent Graphviz. Le code TikZ est construit dans l’extension.",
        42: "Le NFA ajoute un départ ε commun ; le DFA utilise le produit du nº 23.",
        43: "Le NFA construit un produit avec des pas ε indépendants ; le DFA utilise le nº 23.",
        44: "La différence utilise le produit du nº 23 avec un critère d’acceptation différent.",
        45: "Le code relie les finals du premier NFA au départ du second par ε.",
        46: "Un nouveau départ final accepte ε ; les anciens finals rebouclent par ε.",
        52: "La même construction locale par sous-ensembles est expliquée au nº 35.",
        53: "Le code de `automaton_to_regex()`, partagé avec les NFA, est affiché au nº 39.",
        54: "Le code de `solve_arden_system()` est au nº 58.",
        59: "Le code de `residual_automaton()` est au nº 60.",
    }
    parts = [f"## {number:02d}. {title.replace('_', ' ').capitalize()}", "### Implémentation"]
    if number in notes:
        parts.append(notes[number])
    for function in sources[number]:
        path = Path(inspect.getsourcefile(function)).relative_to(ROOT)
        lines, start = inspect.getsourcelines(function)
        code = textwrap.dedent("".join(lines)).rstrip()
        link = f"[{path.name}, ligne {start}](../{path.as_posix()}#L{start})"
        parts.append(f"`{function.__qualname__}()` dans {link}.\n\n```python\n{code}\n```")
    test_link = "[test unitaire](../tests/test_cahier_des_charges.py)"
    parts.append(f"### Exemple à exécuter\n\nL’exemple reprend le {test_link} `{node.name}`.")
    return "\n\n".join(parts)


def build_pdf(examples, results):
    """Construit la référence avec polices Unicode embarquées et exemples complets."""
    from matplotlib import get_data_path
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        Image,
        IndexingFlowable,
        KeepTogether,
        PageBreak,
        Paragraph,
        Preformatted,
        SimpleDocTemplate,
        Spacer,
        Table,
    )

    fontdir = Path(get_data_path()) / "fonts" / "ttf"
    for name, file in [
        ("Body", "DejaVuSans.ttf"),
        ("Strong", "DejaVuSans-Bold.ttf"),
        ("Code", "DejaVuSansMono.ttf"),
    ]:
        pdfmetrics.registerFont(TTFont(name, str(fontdir / file)))
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("BodyFR", fontName="Body", fontSize=9, leading=13, spaceAfter=8))
    styles.add(
        ParagraphStyle(
            "TitleFR",
            fontName="Strong",
            fontSize=27,
            leading=33,
            textColor=colors.HexColor("#15354d"),
            spaceAfter=18,
        )
    )
    styles.add(
        ParagraphStyle(
            "H1FR",
            fontName="Strong",
            fontSize=17,
            leading=22,
            textColor=colors.HexColor("#15354d"),
            spaceAfter=12,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "H2FR",
            fontName="Strong",
            fontSize=11,
            leading=15,
            textColor=colors.HexColor("#126d75"),
            spaceBefore=12,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            "SmallFR",
            fontName="Body",
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#425466"),
            spaceAfter=6,
            wordWrap="CJK",
        )
    )
    styles.add(
        ParagraphStyle(
            "CodeFR",
            fontName="Code",
            fontSize=7.3,
            leading=10,
            leftIndent=7,
            rightIndent=7,
            borderPadding=7,
            backColor=colors.HexColor("#f1f5f8"),
            spaceAfter=10,
            alignment=TA_LEFT,
        )
    )
    styles.add(
        ParagraphStyle(
            "OutputFR",
            fontName="Code",
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#286148"),
            spaceAfter=8,
        )
    )

    # Les numéros restent ceux du sujet. L'ordre est celui de la présentation orale.
    parcours = [
        (15, "Reconnaissance", "accepts"),
        (16, "Trace d’exécution", "execution_trace, run"),
        (1, "Parcours en profondeur", "dfs"),
        (2, "Parcours en largeur", "bfs"),
        (3, "États accessibles", "accessible_states"),
        (8, "Émondage", "trim"),
        (21, "Complétion", "complete"),
        (22, "Complément", "complement"),
        (32, "Minimisation", "minimize"),
        (34, "Epsilon-fermeture", "epsilon_closure"),
        (35, "Déterminisation", "determinize, to_dfa"),
        (51, "Construction de Thompson", "parse_regex, to_nfa"),
        (56, "Arbre de dérivation", "derive_tree"),
    ]

    class Sommaire(IndexingFlowable):
        """La première passe collecte les pages, la suivante crée les liens."""

        def __init__(self):
            super().__init__()
            self.pages = {}
            self.row_height = 23

        def beforeBuild(self):
            self.previous, self.pages = self.pages, {}

        def isSatisfied(self):
            return self.previous == self.pages

        def notify(self, kind, stuff):
            if kind == "Repere":
                key, page = stuff
                self.pages[key] = page

        def wrap(self, availWidth, availHeight):
            self.width, self.height = availWidth, self.row_height * (len(parcours) + 1)
            return self.width, self.height

        def draw(self):
            c = self.canv
            y = self.height - self.row_height
            c.setFillColor(colors.HexColor("#15354d"))
            c.rect(0, y, self.width, self.row_height, fill=1, stroke=0)
            c.setFont("Strong", 8.5)
            c.setFillColor(colors.white)
            for x, label in [(9, "Ordre"), (50, "Fiche"), (89, "Algorithme"), (265, "Méthode")]:
                c.drawString(x, y + 8, label)
            c.drawCentredString(411, y + 8, "Code")
            c.drawCentredString(457, y + 8, "Test")
            for i, (n, title, method) in enumerate(parcours, 1):
                y -= self.row_height
                c.setFillColor(colors.HexColor("#eef5f6" if i % 2 else "#f9fbfc"))
                c.rect(0, y, self.width, self.row_height, fill=1, stroke=0)
                c.setFillColor(colors.HexColor("#15354d"))
                c.setFont("Body", 9.2)
                c.drawCentredString(23, y + 8, str(i))
                c.drawString(89, y + 8, title)
                c.setFont("Code", 8)
                c.drawString(265, y + 8, method)
                c.setFillColor(colors.HexColor("#096765"))
                c.setFont("Strong", 9)
                c.drawCentredString(63, y + 8, f"{n:02}")
                for label, x in [("code", 411), ("test", 457)]:
                    key = f"{label}-{n}"
                    if key in self.previous:
                        c.drawCentredString(x, y + 8, str(self.previous[key]))
                        c.linkRect(
                            "",
                            key,
                            (x - 21, y, x + 21, y + self.row_height),
                            relative=1,
                            thickness=0,
                        )

    class ReferenceDocTemplate(SimpleDocTemplate):
        """Ajoute les signets de la référence et les destinations du sommaire."""

        def afterFlowable(self, flowable):
            if isinstance(flowable, Preformatted) and flowable.lines:
                match = re.match(r"def test_(\d+)_", flowable.lines[0])
                if match:
                    key = f"test-{int(match[1])}"
                    self.canv.bookmarkPage(key)
                    self.notify("Repere", (key, self.page))
            if not isinstance(flowable, Paragraph):
                return
            title = flowable.getPlainText()
            if flowable.style.name == "H1FR":
                level = 0
                self.bookmark_count = getattr(self, "bookmark_count", 0) + 1
                key = f"section-{self.bookmark_count}"
            elif flowable.style.name == "H2FR" and title.startswith("Algorithme "):
                level = 1
                key = f"code-{int(title.split()[1])}"
                self.notify("Repere", (key, self.page))
            else:
                return
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, level=level)

    target = ROOT / "docs" / "Documentation_INF352.pdf"
    doc = ReferenceDocTemplate(
        str(target),
        pagesize=(210 * mm, 297 * mm),
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=19 * mm,
        bottomMargin=18 * mm,
        title="Documentation INF352 - Paul AMEDEGNATO",
        author="Paul AMEDEGNATO",
    )
    story = []

    def p(text, style="BodyFR"):
        return Paragraph(escape(text).replace("\n", "<br/>"), styles[style])

    def codeblock(code):
        # Le texte reste du Python exact : pas de coupure artificielle d'une ligne.
        longest = max(
            (pdfmetrics.stringWidth(line, "Code", 7.3) for line in code.splitlines()), default=1
        )
        size = min(7.3, 7.3 * (doc.width - 22) / max(longest, 1))
        style = ParagraphStyle(
            "FitCode", parent=styles["CodeFR"], fontSize=size, leading=max(size * 1.35, 8)
        )
        return Preformatted(code.rstrip(), style)

    def diagramme(dot, largeur, hauteur):
        """Conserve les proportions du dessin Graphviz pour la projection."""
        data = subprocess.run(
            ["dot", "-Tpng", "-Gdpi=220"],
            input=dot.encode("utf-8"),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
        return Image(io.BytesIO(data), width=largeur, height=hauteur, kind="proportional")

    graph = """digraph G {
        rankdir=LR
        graph [pad=0.1, nodesep=0.4, ranksep=0.78, bgcolor="white"]
        node [shape=circle, style=filled, fillcolor="#e8f4f3", color="#126d75",
              fontname="Helvetica", fontsize=16, fontcolor="#15354d", penwidth=1.5]
        edge [fontname="Helvetica", fontsize=16, color="#345568", fontcolor="#15354d"]
        debut [shape=point, width=0.09, fillcolor="#15354d"]
    """
    dfa = (
        graph
        + """
        debut -> 0
        0 [shape=doublecircle]
        0 -> 1 -> 2 [label=a]
        2 -> 0 [label=a]
        0 -> 0 [label=b]
        1 -> 1 [label=b]
        2 -> 2 [label=b]
        inaccessible [shape=ellipse, fillcolor="#f4f5f6", color="#74828a"]
        inaccessible -> inaccessible [label="a, b"]
        2 -> inaccessible [style=invis]
    }"""
    )
    nfa = (
        graph
        + """
        debut -> s
        s -> p [label="ε"]
        p -> p [label=a]
        p -> f [label=b]
        f [shape=doublecircle]
    }"""
    )
    styles.add(
        ParagraphStyle(
            "Intro",
            parent=styles["BodyFR"],
            fontSize=10,
            leading=15,
            textColor=colors.HexColor("#20394b"),
            spaceAfter=9,
        )
    )
    styles.add(
        ParagraphStyle(
            "Label",
            fontName="Strong",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#126d75"),
            spaceAfter=10,
        )
    )

    def reperes(rows, widths, *, header=False):
        """Tableaux courts pour la projection, sans texte de narration."""
        navy = colors.HexColor("#15354d")
        teal = colors.HexColor("#126d75")
        rules = [
            ("FONTNAME", (0, 0), (-1, -1), "Body"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("TEXTCOLOR", (0, 0), (-1, -1), navy),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("FONTNAME", (0, 0), (0, -1), "Strong"),
            ("TEXTCOLOR", (0, 0), (0, -1), teal),
            (
                "ROWBACKGROUNDS",
                (0, int(header)),
                (-1, -1),
                [colors.HexColor("#eef5f6"), colors.HexColor("#f9fbfc")],
            ),
        ]
        if header:
            rules += [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Strong"),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ]
        return Table(rows, colWidths=widths, style=rules, hAlign="LEFT")

    story += [
        p("INF352    /    AUTOMATES FINIS", "Label"),
        Spacer(1, 5 * mm),
        p("Extension pédagogique\nd’automata-lib", "TitleFR"),
        p("Paul AMEDEGNATO   ·   Université Grenoble Alpes   ·   2026", "Intro"),
        p("Python 3.10+    /    automata-lib 9.2.0    /    Licence MIT", "Label"),
        Spacer(1, 6 * mm),
        p("Organisation du dépôt", "H1FR"),
        p("Le paquet automata_extensions", "H2FR"),
        reperes(
            [
                ("fa/base.py", "Parcours, états utiles et dessins"),
                ("fa/dfa.py", "Automates déterministes et minimisation"),
                ("fa/nfa.py", "Transitions ε et déterminisation"),
                ("fa/gnfa.py", "Automates à transitions étiquetées par des expressions"),
                ("regex/", "Analyse, dérivées et construction de Thompson"),
                ("grammar/", "Règles de production et arbres de dérivation"),
            ],
            [140, 340],
        ),
        Spacer(1, 4 * mm),
        p("Du code à la démonstration", "H2FR"),
        reperes(
            [
                ("tests/", "62 tests numérotés et vérifications complémentaires"),
                ("examples/", "Exemples Python et deux notebooks exécutables"),
                ("docs/", "Référence de l’API, générateur et illustrations"),
                ("video/", "Guide de présentation et de sauvegarde"),
            ],
            [140, 340],
        ),
        Spacer(1, 4 * mm),
        p("Installation à la racine du dépôt", "H2FR"),
        p("README.md   ·   pyproject.toml   ·   requirements.txt   ·   setup_windows.py", "Intro"),
        codeblock('python -m pip install -e ".[dev,notebook]"\npython -m pytest -q'),
        PageBreak(),
        p("INF352    /    PRÉSENTATION DU PROJET", "Label"),
        p("Du mot à l’automate", "H1FR"),
        reperes(
            [
                ("Reconnaître", "Quel chemin explique le verdict sur un mot ?"),
                (
                    "Transformer",
                    "Quels états peut-on retirer ou fusionner sans changer le langage ?",
                ),
                ("Construire", "Comment passer d’une expression à un automate ?"),
                ("Dériver", "Quelles règles de grammaire produisent le mot ?"),
            ],
            [108, 372],
        ),
        Spacer(1, 6 * mm),
        p("13 démonstrations parmi les 62 algorithmes", "H2FR"),
        p(
            "Les numéros de fiche suivent le sujet. Les colonnes Code et Test donnent accès aux pages correspondantes.",
            "BodyFR",
        ),
        Spacer(1, 2 * mm),
        Sommaire(),
        Spacer(1, 5 * mm),
        p("Un même exercice, trois supports", "H2FR"),
        p(
            "Fiche 15    ·    ExtendedDFA.accepts    →    test_15_reconnaissance    →    notebook, section 15",
            "Intro",
        ),
        p(
            "Les 62 sections de Tous_les_algorithmes.ipynb reprennent les exemples de "
            "test_cahier_des_charges.py et affichent les résultats obtenus."
        ),
        PageBreak(),
        p("INF352    /    EXEMPLES DE RÉFÉRENCE", "Label"),
        p("Deux automates sur le même alphabet", "H1FR"),
        p(
            "Σ = {a, b}      ·      Flèche entrante pour le départ      ·      Double cercle pour un état final",
            "Intro",
        ),
        Spacer(1, 3 * mm),
        p("d    /    Compteur modulo trois   ·   DFA", "H2FR"),
        diagramme(dfa, 450, 154),
        Spacer(1, 3 * mm),
        p("Condition d’acceptation     ·     Le nombre de a est un multiple de trois.", "Intro"),
        Spacer(1, 3 * mm),
        p("n    /    Langage a*b   ·   NFA avec ε-transition", "H2FR"),
        diagramme(nfa, 330, 125),
        Spacer(1, 3 * mm),
        p("Condition d’acceptation     ·     Zéro ou plusieurs a suivis d’un seul b.", "Intro"),
        Spacer(1, 3 * mm),
        p("Comparer les verdicts", "H2FR"),
        reperes(
            [
                ("Mot", "ε", "b", "aab", "aaab", "aba"),
                ("Compteur d", "accepté", "accepté", "refusé", "accepté", "refusé"),
                ("Automate n", "refusé", "accepté", "accepté", "accepté", "refusé"),
            ],
            [110, 74, 74, 74, 74, 74],
            header=True,
        ),
        Spacer(1, 6 * mm),
        Paragraph(
            '<link href="#code-15" color="#126d75"><u>Fiche 15 · Reconnaissance</u></link>'
            '     /     <link href="#test-15" color="#126d75"><u>Test sur aaab et aab</u></link>',
            styles["Intro"],
        ),
    ]
    topics = [
        (
            "Analyse commune",
            "BFS et DFS utilisent une file et une pile ; les états coaccessibles "
            "s'obtiennent sur les arêtes renversées. Tarjan calcule les SCC. Coût usuel O(Q+E), "
            "hors tri destiné à rendre les parcours reproductibles. Les boucles sont collectées "
            "en une passe pour les tests de cycle.",
        ),
        (
            "Transformations DFA",
            "Complétion et complément : O(Q·Sigma). Produit accessible, inclusion "
            "et contre-exemple : O(Q1·Q2·Sigma), plus la taille des mots mémorisés. La minimisation "
            "locale utilise le remplissage de table, O(Q³·Sigma). Brzozowski effectue deux "
            "renversements et déterminisations : exponentiel au pire.",
        ),
        (
            "NFA et conversions",
            "Les fermetures epsilon sont des parcours de graphe. La suppression "
            "epsilon propage les destinations et la finalité. Thompson est local et linéaire en taille "
            "d'AST. La déterminisation explore localement les sous-ensembles avec fermetures epsilon. "
            "Les fermetures déjà calculées sont mémorisées pendant l'appel pour éviter les "
            "parcours répétés, au prix d'une mémoire temporaire supplémentaire.",
        ),
        (
            "Expressions régulières",
            "L'union est normalisée modulo associativité, commutativité et "
            "idempotence afin de stabiliser les dérivées. L'élimination d'états et la résolution "
            "d'Arden peuvent produire une expression de taille exponentielle.",
        ),
        (
            "Grammaires",
            "Les productions régulières sont converties en transitions, en découpant les "
            "mots terminaux. Les grammaires générales sont résolues par SCC, substitution et Arden "
            "sur la classe fortement régulière. La méthode refuse les formes hors critère ; "
            "elle ne décide pas la régularité de toute grammaire hors-contexte.",
        ),
        (
            "Algèbre",
            "Les résiduels accessibles correspondent aux classes du DFA minimal complet. "
            "Le monoïde syntaxique est construit en fermant les transformations par les lettres "
            "sur ce DFA ; il peut comporter jusqu'à Q^Q éléments.",
        ),
        (
            "Code réutilisé",
            "Les algorithmes 01 à 62 sont écrits dans les classes et fonctions de l'extension. "
            "automata-lib fournit les classes de base et la validation. Le parseur de compatibilité "
            "from_regex et le shuffle_product complémentaire réutilisent encore automata-lib. "
            "GNFA.from_dfa/from_nfa et la syntaxe de ses étiquettes "
            "restent celles de la bibliothèque. NetworkX fournit les SCC du solveur de grammaires.",
        ),
    ]
    story += [
        PageBreak(),
        p("Partie I - Les 62 algorithmes du sujet", "H1FR"),
        p(
            "Les fiches complètes sont classées dans l’ordre du sujet. Le sommaire de la page 2 "
            "permet de suivre les 13 démonstrations dans l’ordre de la vidéo. Les numéros "
            "correspondent au cahier des charges, au notebook Tous_les_algorithmes.ipynb et "
            "aux fonctions test_01 à test_62 de tests/test_cahier_des_charges.py."
        ),
    ]

    algorithm_sources_by_number = algorithm_sources()
    algorithm_tests_by_number = {int(node.name.split("_")[1]): node for node in algorithm_tests()}
    algorithm_public_keys = {
        f"{function.__module__}.{function.__qualname__}"
        for functions in algorithm_sources_by_number.values()
        for function in functions
        if not function.__name__.startswith("_")
    }
    examples_by_key = {entry.key: entry for entry in examples}

    for number in range(1, 63):
        node = algorithm_tests_by_number[number]
        _, _, title = node.name.split("_", 2)
        story.append(
            p(
                f"Algorithme {number:02d} - {title.replace('_', ' ').capitalize()}",
                "H2FR",
            )
        )
        story.append(
            p(
                "Implémentation locale dans l'extension. Les méthodes affichées ici sont "
                "celles qui portent directement ce numéro dans le code.",
                "SmallFR",
            )
        )
        for function in algorithm_sources_by_number[number]:
            path = Path(inspect.getsourcefile(function)).relative_to(ROOT)
            source_lines, start = inspect.getsourcelines(function)
            code = textwrap.dedent("".join(source_lines)).rstrip()
            story.append(
                p(
                    f"{function.__qualname__}() - {path.as_posix()}, ligne {start}",
                    "SmallFR",
                )
            )
            story.append(codeblock(code))
            key = f"{function.__module__}.{function.__qualname__}"
            example = examples_by_key.get(key)
            if example is not None:
                story.append(p("Exemple minimal copier-coller-exécuter", "SmallFR"))
                story.append(codeblock(example.code))
                output = results[example.key]
                if output.startswith("NON EXÉCUTÉ"):
                    story.append(p(output, "SmallFR"))
                else:
                    wrapped = [
                        piece for line in output.splitlines() for piece in textwrap.wrap(line, 88)
                    ] or ["(aucune sortie)"]
                    story.append(Preformatted("\n".join(wrapped[:5]), styles["OutputFR"]))
        story.append(p("Test unitaire associé", "SmallFR"))
        story.append(codeblock(ast.unparse(node)))

    story += [
        PageBreak(),
        p("Partie II - API complémentaires", "H1FR"),
        p(
            "Les éléments suivants ne sont pas de nouveaux numéros du cahier des charges. "
            "Ils regroupent les helpers, alias, wrappers, conversions pratiques, fonctions "
            "de visualisation et autres objets publics documentés par le projet."
        ),
        p("Index des API complémentaires", "H2FR"),
    ]
    complement_examples = [entry for entry in examples if entry.key not in algorithm_public_keys]
    module_groups = {}
    for entry in complement_examples:
        module = (
            ".".join(entry.key.split(".")[:-2])
            if entry.key.split(".")[-2][0].isupper()
            else entry.key.rsplit(".", 1)[0]
        )
        module_groups.setdefault(module, []).append(entry)
    for module, entries in module_groups.items():
        story.append(p(module, "H2FR"))
        for e in entries:
            story.append(p(e.key, "SmallFR"))
    story.append(PageBreak())
    previous_module = None
    for number, entry in enumerate(complement_examples, 1):
        parts = entry.key.split(".")
        module = ".".join(parts[:-2]) if parts[-2][0].isupper() else ".".join(parts[:-1])
        module_heading = [p(module, "H1FR")] if module != previous_module else []
        previous_module = module
        signature_lines = "\n".join(
            textwrap.wrap(entry.signature, width=92, break_long_words=False)
        )
        block = module_heading + [
            p(f"API {number:03d} · {parts[-1]}", "H2FR"),
            codeblock(signature_lines),
        ]
        description = entry.description.replace("–", "-").replace("—", "-")
        block.append(p(description))
        block.append(p("Exemple autonome", "SmallFR"))
        block.append(codeblock(entry.code))
        output = results[entry.key]
        if output.startswith("NON EXÉCUTÉ"):
            block.append(p(output, "SmallFR"))
        else:
            wrapped = [
                piece for line in output.splitlines() for piece in textwrap.wrap(line, 88)
            ] or ["(aucune sortie)"]
            short = wrapped[:5]
            label = (
                "Sortie observée" if len(wrapped) <= 5 else "Sortie observée (extrait, 5 lignes)"
            )
            block.append(p(label, "SmallFR"))
            block.append(Preformatted("\n".join(short), styles["OutputFR"]))
        story.append(KeepTogether(block))
    story += [PageBreak(), p("Annexe : détails internes", "H1FR")]
    for path in sorted((ROOT / "automata_extensions").rglob("*.py")):
        tree = ast.parse(path.read_text())
        internals = [
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef)
            and n.name.startswith("_")
            and not n.name.startswith("__")
        ]
        if internals:
            story.append(p(str(path.relative_to(ROOT)), "H2FR"))
            for node in internals:
                story.append(
                    p(
                        node.name
                        + " : "
                        + (ast.get_docstring(node) or "Fonction auxiliaire locale."),
                        "SmallFR",
                    )
                )
    story += [
        p("Limites de validation", "H2FR"),
        p(
            "Les tests ont été exécutés sous macOS avec Graphviz. L’installation sous Windows "
            "et la compilation LaTeX restent à vérifier."
        ),
        p("Références", "H2FR"),
        p(
            "Sujet : projet_automata.06.pdf, INF352, Université Grenoble Alpes, 2026. "
            "La bibliothèque automata-lib de Caleb Evans et de ses contributeurs est disponible "
            "sur https://github.com/caleb531/automata. Sa licence MIT figure dans LICENSE. "
            "Les exemples sont définis dans examples/api_examples.py et vérifiés par pytest. "
            "Le PDF est régénéré avec python docs/build_documentation.py."
        ),
    ]

    story += [
        p("Installation et exemples", "H2FR"),
        p(
            f"Version 1.0.0 · Python 3.10+ · automata-lib 9.2.0 · Licence MIT · {len(examples)} entrées publiques"
        ),
        codeblock(
            'python -m pip install -e ".[dev,docs,notebook]"\n'
            "python -m pytest -v\n"
            "python -m jupyterlab examples/"
        ),
        p(
            "Exécuter ces commandes à la racine du dépôt dans un environnement virtuel. "
            "Graphviz dot est nécessaire aux rendus SVG, PNG et PDF. Chaque exemple autonome "
            "inclut ses imports et ses données. Les résultats proviennent de son exécution. "
            "L’ordre des ensembles peut varier et les sorties longues sont abrégées."
        ),
        PageBreak(),
        p("Architecture, algorithmes et complexités", "H1FR"),
        p("Conventions", "H2FR"),
        p(
            "Les transformations créent de nouveaux automates. Les opérations ensemblistes "
            "sur DFA demandent le même alphabet. minimize() produit un DFA minimal complet. "
            "Les quotients par mot sont left_quotient_word et right_quotient_word."
        ),
        p(
            "La syntaxe locale comprend ε, ∅, |, la concaténation, l’étoile, les parenthèses "
            "et l’échappement. Les expressions produites par to_regex et to_regex_arden "
            "peuvent être relues avec parse_regex ou from_regex_thompson."
        ),
    ]
    for title, text in topics:
        story += [p(title, "H2FR"), p(text)]

    def page_footer(canvas, document):
        canvas.setStrokeColor(colors.HexColor("#d7e2e8"))
        canvas.line(doc.leftMargin, 15 * mm, 210 * mm - doc.rightMargin, 15 * mm)
        canvas.setFont("Body", 7)
        canvas.setFillColor(colors.HexColor("#52667a"))
        canvas.drawString(doc.leftMargin, 10 * mm, "INF352 · Paul AMEDEGNATO · Référence 1.0.0")
        canvas.drawRightString(210 * mm - doc.rightMargin, 10 * mm, str(document.page))

    doc.multiBuild(story, onFirstPage=page_footer, onLaterPages=page_footer)
    print("PDF :", target)


def sync_notebooks():
    """Synchronise les extraits de code sans réécrire les exemples des notebooks."""
    import nbformat

    path = ROOT / "examples" / "Tous_les_algorithmes.ipynb"
    notebook = nbformat.read(path, as_version=4)
    sources = algorithm_sources()
    nodes = {int(node.name.split("_")[1]): node for node in algorithm_tests()}
    for cell in notebook.cells:
        if cell.cell_type == "markdown" and cell.source.startswith("## "):
            number = int(cell.source.split(".", 1)[0].split()[-1])
            cell.source = algorithm_markdown(nodes[number], sources)
    nbformat.write(notebook, path)


def main():
    """Exécute les exemples avant de construire la référence PDF."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sync-notebooks",
        action="store_true",
        help="Actualiser les extraits du notebook des 62 algorithmes",
    )
    args = parser.parse_args()
    examples = all_examples()
    results = {}
    with tempfile.TemporaryDirectory(prefix="inf352-docs-") as directory:
        for entry in examples:
            if entry.needs_dot and shutil.which("dot") is None:
                raise SystemExit("Graphviz dot est requis pour exécuter tous les exemples du PDF.")
            results[entry.key] = run_example(entry.code, directory)
    build_pdf(examples, results)
    if args.sync_notebooks:
        sync_notebooks()
    print(len(examples), "exemples exécutés avec succès.")


if __name__ == "__main__":
    main()
