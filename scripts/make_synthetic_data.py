"""Generate the small synthetic CSV used to test inspect_dataset (deterministic, no real people)."""

from __future__ import annotations

import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "samples" / "synthetic_customers.csv"


def main(n: int = 200, seed: int = 7) -> None:
    rng = random.Random(seed)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["customer_id", "age", "monthly_spend", "plan", "is_active", "churned"])
        for i in range(n):
            age = "" if rng.random() < 0.05 else str(rng.randint(18, 75))
            spend = "NA" if rng.random() < 0.08 else f"{rng.uniform(5, 300):.2f}"
            plan = rng.choice(["basic", "plus", "pro"])
            active = rng.choice(["true", "false"])
            churned = str(int(rng.random() < 0.25))
            writer.writerow([f"C{i:04d}", age, spend, plan, active, churned])
    print(f"Wrote {n} rows to {OUT}")


if __name__ == "__main__":
    main()
