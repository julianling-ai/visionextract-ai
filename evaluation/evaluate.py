"""Run a paid sample set explicitly, or recompute metrics offline."""

import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from statistics import mean

from fastapi.testclient import TestClient

from app.main import app
from app.vision import PROMPT_VERSION

HERE = Path(__file__).resolve().parent
DATASETS = {
    "illustrations": (HERE / "ground_truth.json", HERE.parent / "samples" / "images"),
    "photos": (HERE / "photos" / "ground_truth.json", HERE.parent / "samples" / "photos"),
}


def load_truth(dataset):
    return json.loads(DATASETS[dataset][0].read_text())


TRUTH = load_truth("illustrations")


def categories(names, truth=TRUTH):
    names = (s.strip().casefold() for s in names)
    return {truth["aliases"].get(s, s) for s in names}


def summarize(rows, truth=TRUTH):
    correct = predicted = expected = 0
    for row in rows:
        actual = categories(row["predictions"], truth) if row["status"] == 200 else set()
        gold = categories(truth["samples"][row["image"]], truth)
        expected += len(gold)
        predicted += len(actual)
        correct += len(actual & gold)
    costs = [Decimal(r["cost_usd"]) for r in rows if r["cost_usd"] != "N/A"]
    return {
        "samples": len(rows),
        "schema_success": mean(r["status"] == 200 for r in rows),
        "correct": correct, "predicted": predicted, "expected": expected,
        "precision": correct / predicted if predicted else None,
        "recall": correct / expected if expected else None,
        "mean_latency_ms": mean(r["latency_ms"] for r in rows),
        "cost_coverage": len(costs),
        "known_cost_usd": str(sum(costs)) if costs else "N/A",
        "mean_cost_usd": str(sum(costs) / len(rows)) if len(costs) == len(rows) else "N/A",
    }


def run(path, start, count, dataset):
    truth = load_truth(dataset)
    folder = DATASETS[dataset][1]
    previous = read(path) if path.exists() else []
    samples = list(truth["samples"])
    if [row["image"] for row in previous] != samples[:start] or len(previous) != start:
        raise SystemExit("Use the next unrecorded index or a fresh output path.")
    with TestClient(app) as client, path.open("a") as out:
        for name in samples[start:start + count]:
            mime = "image/png" if name.endswith(".png") else "image/jpeg"
            data = (folder / name).read_bytes()
            response = client.post("/analyze", files={"file": (name, data, mime)})
            body = response.json()
            row = {
                "image": name, "date": datetime.now(timezone.utc).isoformat(),
                "model": response.headers.get("x-model"), "prompt": PROMPT_VERSION,
                "status": response.status_code, "error": body.get("code"),
                "predictions": [x["name"] for x in body.get("objects", [])],
                "latency_ms": int(response.headers["x-latency-ms"]),
                "attempts": int(response.headers["x-attempts"]),
                "cost_usd": response.headers["x-cost-usd"],
            }
            print(json.dumps(row), file=out, flush=True)
            print(name, row["status"], row["cost_usd"], flush=True)
            if row["cost_usd"] == "N/A" or Decimal(row["cost_usd"]) > Decimal("0.05"):
                print("Check provider billing before continuing.")
                break


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--dataset", choices=DATASETS, default="illustrations",
                        help="Reference labels and image folder (default: illustrations).")
    parser.add_argument("--live", action="store_true", help="Send paid requests.")
    parser.add_argument("--start", type=int, default=0, choices=range(10))
    parser.add_argument("--count", type=int, default=1, choices=range(1, 5))
    args = parser.parse_args()
    if args.live:
        run(args.path, args.start, args.count, args.dataset)
    truth = load_truth(args.dataset)
    rows = read(args.path)
    if not rows or [r["image"] for r in rows] != list(truth["samples"])[:len(rows)]:
        parser.error("Check --dataset and the order of the recorded samples.")
    print(json.dumps(summarize(rows, truth), indent=2))
