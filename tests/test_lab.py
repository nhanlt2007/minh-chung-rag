import json

import pytest

from tools.audit_lab import audit
from tools.lab import external, metrics
from tools.probe import grade, normalize, overlap


def test_recorded_experiments():
    audit()


def test_multi_reference_order_and_misses():
    assert metrics([[2, 7], [0]], 5) == [0.25, 0.25, 0.193426, 0]
    assert metrics([[2, 1]], 2) == [1, 1, 1, 1]


def test_unknown_dataset(tmp_path):
    f = tmp_path / "dataset.json"
    f.write_text("{}")
    with pytest.raises(ValueError):
        external(f)


@pytest.mark.parametrize(
    "index,span,present,want",
    [
        (1, "Hà Nội", 1, "exact"),
        (True, "Hà Nội", 1, "malformed"),
        (2, "Hà Nội", 1, "wrong_source"),
        (1, "Hà Nam", 1, "untraced"),
        (1, "Hà Nội", 0, "other_quote"),
        (1, "Hà", 1, "other_span"),
        (None, "", 0, "declined"),
        (0, "Hà", 1, "malformed"),
    ],
)
def test_provenance(index, span, present, want):
    raw = json.dumps({"id": index, "answer": span})
    refs = {normalize("Hà Nội")}
    status = grade(raw, ["Hà Nội", "Tại Hà Nội"], refs, present)
    assert status == want
    score = overlap(raw, refs, status)
    assert score == {"exact": 1, "other_span": 0.666667}.get(want, 0)


def test_e5_loader_pins_both_calls(monkeypatch):
    """Verify the options actually passed through **settings without loading weights."""
    import sys
    from types import SimpleNamespace
    from unittest.mock import Mock

    from app.core import E5, MODEL, REVISION

    tokenizer, model = Mock(), Mock()
    monkeypatch.setitem(sys.modules, "torch", Mock())
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(AutoModel=model, AutoTokenizer=tokenizer))
    E5()
    options = {"revision": REVISION, "local_files_only": True, "trust_remote_code": False}
    tokenizer.from_pretrained.assert_called_once_with(MODEL, **options)
    model.from_pretrained.assert_called_once_with(MODEL, use_safetensors=True, **options)
    assert REVISION == "d128750597153bb5987e10b1c3493a34e5a4502a"
