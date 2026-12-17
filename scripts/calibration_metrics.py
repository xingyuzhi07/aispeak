"""Compute calibration metrics only from explicitly filled human/model scores."""
import csv
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def calibration_status(rows: list[dict]) -> dict[str, dict]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["exam"], []).append(row)
    return {
        exam: {
            "samples": len(items),
            "raters": len({row["rater1_id"] for row in items} | {row["rater2_id"] for row in items}),
            "eligible": len(items) >= 200 and len({row["rater1_id"] for row in items} | {row["rater2_id"] for row in items}) >= 2,
        }
        for exam, items in grouped.items()
    }

def pearson(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2 or len(set(xs)) == 1 or len(set(ys)) == 1:
        return 0.0
    mean_x, mean_y = statistics.mean(xs), statistics.mean(ys)
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    denominator = math.sqrt(sum((x - mean_x) ** 2 for x in xs) * sum((y - mean_y) ** 2 for y in ys))
    return numerator / denominator if denominator else 0.0

def ranks(values: list[float]) -> list[float]:
    ordered = sorted((value, index) for index, value in enumerate(values))
    result = [0.0] * len(values)
    for rank, (_, index) in enumerate(ordered, start=1):
        result[index] = float(rank)
    return result

def main() -> None:
    rows = []
    with (ROOT / "docs/calibration_template.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if all(row[field].strip() for field in ("human_rater1", "human_rater2", "adjudicated", "model_estimate", "rater1_id", "rater2_id")):
                rows.append(row)
    if not rows:
        print("尚无同时填写两名评分者、人工仲裁分与模型分的样本，不能声称达到评分闸门。")
        return
    status = calibration_status(rows)
    for exam, summary in status.items():
        print(f"{exam}: 有效样本={summary['samples']}，评分者={summary['raters']}，达到样本/人数门槛={summary['eligible']}")
    if not any(summary["eligible"] for summary in status.values()):
        print("每考试至少 200 份有效样本且至少两名评分者；当前只能用于调试，不能宣称上线闸门通过。")
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["task_type"], []).append(row)
    for task, items in grouped.items():
        human = [float(row["adjudicated"]) for row in items]
        model = [float(row["model_estimate"]) for row in items]
        errors = [model_value - human_value for model_value, human_value in zip(model, human)]
        mae = statistics.mean(abs(error) for error in errors)
        within = statistics.mean(abs(error) <= (0.5 if task.startswith("ielts") else 1.0) for error in errors)
        spearman = pearson(ranks(human), ranks(model))
        bias = statistics.mean(errors)
        print(f"{task}: n={len(items)}, MAE={mae:.3f}, 容差内一致率={within:.1%}, Spearman={spearman:.3f}, bias={bias:.3f}")
    print("样本不足 PRD 要求的每考试 200 份与两名评分者时，只能用于调试，不能宣称上线闸门通过。")

if __name__ == "__main__":
    main()
