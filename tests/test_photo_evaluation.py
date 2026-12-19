"""Verify the archived photo run without contacting the model provider."""

from hashlib import sha256
from pathlib import Path

import pytest

from app.vision import data_url
from evaluation.evaluate import DATASETS, categories, load_truth, read, run, summarize

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "evaluation" / "photos" / "first.jsonl"


def test_photo_inputs_are_frozen_and_decodable():
    labels, folder = DATASETS["photos"]
    truth = load_truth("photos")
    checks = RECORDS.with_name("SHA256SUMS").read_text().splitlines()
    files = {ROOT / name: digest for digest, name in (line.split() for line in checks)}
    assert files.keys() == {labels, *folder.glob("*.jpg")}
    assert set(truth["samples"]) == {p.name for p in folder.glob("*.jpg")}
    for path, digest in files.items():
        assert sha256(path.read_bytes()).hexdigest() == digest
    for name, reference in truth["samples"].items():
        assert data_url((folder / name).read_bytes(), "image/jpeg").startswith("data:image/jpeg;")
        assert len(categories(reference, truth)) == len(reference)


def test_first_photo_run():
    truth = load_truth("photos")
    rows = read(RECORDS)
    assert [r["image"] for r in rows] == list(truth["samples"])
    result = summarize(rows, truth)
    assert result["samples"] == result["cost_coverage"] == 10
    assert result["schema_success"] == 1
    assert result["precision"] == 86 / 116
    assert result["recall"] == 86 / 105
    assert result["mean_latency_ms"] == 4684.5
    assert result["known_cost_usd"] == "0.0019871"


def test_aliases_are_local_to_each_dataset():
    assert categories(["Mug", "coffee cup"]) == {"mug"}
    assert categories(["Mug", "coffee cup"], load_truth("photos")) == {"cup"}


def test_wrong_dataset_stops_before_upload(tmp_path):
    path = tmp_path / "partial.jsonl"
    first = RECORDS.read_text().splitlines()[0]
    path.write_text(first)
    with pytest.raises(SystemExit, match="next unrecorded index"):
        run(path, 1, 1, "illustrations")
    assert path.read_text() == first
