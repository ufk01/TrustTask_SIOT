from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import statistics

import matplotlib.pyplot as plt

from sim_runner import RunMetrics


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * pct
    lower = math.floor(idx)
    upper = math.ceil(idx)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (idx - lower)


def aggregate_metrics(results: list[RunMetrics]) -> list[dict[str, object]]:
    grouped: dict[str, list[RunMetrics]] = defaultdict(list)
    for item in results:
        grouped[item.algorithm].append(item)

    rows: list[dict[str, object]] = []
    for algo, runs in grouped.items():
        success_rates = [r.succeeded_tasks / max(r.total_tasks, 1) for r in runs]
        accept_rates = [r.accepted_tasks / max(r.total_tasks, 1) for r in runs]
        attacker_rates = [r.attacker_assigned_tasks / max(r.total_tasks, 1) for r in runs]
        selfish_rates = [r.selfish_assigned_tasks / max(r.total_tasks, 1) for r in runs]
        avg_latencies = [statistics.mean(r.latencies) if r.latencies else 0.0 for r in runs]
        p95_latencies = [_percentile(r.latencies, 0.95) for r in runs]
        energies = [r.total_energy_spent for r in runs]
        payloads_mb = [r.total_payload_kb / 1024.0 for r in runs]

        attacker_trust = [
            r.final_trust_by_role.get("attacker", 0.0) for r in runs
        ]
        normal_trust = [
            r.final_trust_by_role.get("normal", 0.0) for r in runs
        ]

        rows.append(
            {
                "algorithm": algo,
                "runs": len(runs),
                "success_rate_mean": round(statistics.mean(success_rates), 4),
                "success_rate_std": round(statistics.stdev(success_rates) if len(runs) > 1 else 0.0, 4),
                "accept_rate_mean": round(statistics.mean(accept_rates), 4),
                "attacker_share_mean": round(statistics.mean(attacker_rates), 4),
                "selfish_share_mean": round(statistics.mean(selfish_rates), 4),
                "avg_latency_mean": round(statistics.mean(avg_latencies), 4),
                "p95_latency_mean": round(statistics.mean(p95_latencies), 4),
                "energy_spent_mean": round(statistics.mean(energies), 2),
                "payload_mb_mean": round(statistics.mean(payloads_mb), 2),
                "final_normal_trust": round(statistics.mean(normal_trust), 4),
                "final_attacker_trust": round(statistics.mean(attacker_trust), 4),
            }
        )

    rows.sort(key=lambda r: float(r["success_rate_mean"]), reverse=True)
    return rows


def print_summary_table(rows: list[dict[str, object]]) -> None:
    headers = [
        "Algoritma",
        "Başarı",
        "Saldırgan Payı",
        "Ort. Gecikme",
        "P95 Gecikme",
        "Enerji",
        "Güven (Normal/Saldırgan)",
    ]
    print("\n" + " | ".join(headers))
    print("-" * 105)
    for r in rows:
        trust_pair = f"{r['final_normal_trust']}/{r['final_attacker_trust']}"
        line = (
            f"{r['algorithm']:<18} | "
            f"{float(r['success_rate_mean']) * 100:>5.2f}% | "
            f"{float(r['attacker_share_mean']) * 100:>11.2f}% | "
            f"{float(r['avg_latency_mean']):>11.3f} | "
            f"{float(r['p95_latency_mean']):>11.3f} | "
            f"{float(r['energy_spent_mean']):>6.1f} | "
            f"{trust_pair}"
        )
        print(line)


def save_outputs(results: list[RunMetrics], output_dir: str) -> list[dict[str, object]]:
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    rows = aggregate_metrics(results)

    csv_path = out_path / "summary.csv"
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    json_path = out_path / "summary.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)

    plot_comparison_charts(results, rows, out_path)
    return rows


def plot_comparison_charts(
    results: list[RunMetrics],
    summary_rows: list[dict[str, object]],
    out_path: Path,
) -> None:
    algorithms = [str(r["algorithm"]) for r in summary_rows]
    success_pct = [float(r["success_rate_mean"]) * 100.0 for r in summary_rows]
    attacker_pct = [float(r["attacker_share_mean"]) * 100.0 for r in summary_rows]
    avg_lat = [float(r["avg_latency_mean"]) for r in summary_rows]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))

    axes[0].bar(algorithms, success_pct)
    axes[0].set_title("Görev Başarı Oranı (%)")
    axes[0].tick_params(axis="x", rotation=25)
    axes[0].set_ylim(0, 100)

    axes[1].bar(algorithms, attacker_pct)
    axes[1].set_title("Saldırgan Düğümlere Giden Pay (%)")
    axes[1].tick_params(axis="x", rotation=25)

    axes[2].bar(algorithms, avg_lat)
    axes[2].set_title("Ortalama Gecikme")
    axes[2].tick_params(axis="x", rotation=25)

    plt.tight_layout()
    plt.savefig(out_path / "benchmark_bars.png", dpi=150)
    plt.close(fig)

    # Zaman serisi: 50 adımlık pencere başarı oranları
    grouped_series: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for run in results:
        for step, rate in run.step_success_rates:
            grouped_series[run.algorithm][step].append(rate * 100.0)

    fig, ax = plt.subplots(figsize=(10, 4.5))
    for algo in algorithms:
        step_map = grouped_series.get(algo, {})
        steps = sorted(step_map.keys())
        means = [statistics.mean(step_map[s]) for s in steps]
        if steps:
            ax.plot(steps, means, label=algo)

    ax.set_title("Zamana Göre Görev Başarı Oranı (50 Adımlık Pencere)")
    ax.set_xlabel("Simülasyon Adımı")
    ax.set_ylabel("Başarı Oranı (%)")
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_path / "success_over_time.png", dpi=150)
    plt.close(fig)