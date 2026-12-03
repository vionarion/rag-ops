#!/usr/bin/env python3
"""CI quality gate: fails (exit 1) if retrieval metrics drop below thresholds.
Faithfulness is only gated when the judge actually ran (it is allowed to be
skipped, e.g. no LLM key in CI)."""
import json
import sys
from pathlib import Path

THRESHOLDS = {"hit_at_1": 0.50, "hit_at_3": 0.75, "hit_at_5": 0.85, "mrr": 0.60}
FAITHFULNESS_THRESHOLD = 0.70

metrics = json.loads((Path(__file__).resolve().parents[1] / "eval" / "metrics.json").read_text())
retrieval = metrics["retrieval"]
faithfulness = metrics["faithfulness"]

failures = []
for key, threshold in THRESHOLDS.items():
    value = retrieval[key]
    if value < threshold:
        failures.append(f"{key}={value:.3f} below threshold {threshold}")

if faithfulness.get("status") == "ok" and faithfulness["faithfulness"] < FAITHFULNESS_THRESHOLD:
    failures.append(f"faithfulness={faithfulness['faithfulness']:.2f} below threshold {FAITHFULNESS_THRESHOLD}")

if failures:
    print("QUALITY GATE FAILED:")
    for f in failures:
        print(f" - {f}")
    sys.exit(1)

print("Quality gate passed.")
