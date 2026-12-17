"""Chaque objet public développé possède un exemple autonome fonctionnel."""

import contextlib
import io
import shutil

import pytest

from examples.api_examples import all_examples


@pytest.mark.parametrize("example", all_examples(), ids=lambda e: e.key)
def test_exemple_documentation(example, tmp_path, monkeypatch):
    if example.needs_dot and shutil.which("dot") is None:
        pytest.skip("Cet exemple demande le binaire Graphviz dot")
    monkeypatch.chdir(tmp_path)
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(example.code, example.key, "exec"), {})
