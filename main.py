import argparse
from dataclasses import replace

from config import DEFAULT_CONFIG, SimulationConfig, SENSITIVITY_ATTACKER_RATIOS
from metrics import print_summary_table, save_outputs
from scheduler import schedule_trust_task
from sim_runner import (
    get_experiment_suites,
    run_benchmark_suite,
    run_single_simulation,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="TrustTask-SIoT CLI")
    parser.add_argument(
        "--mode",
        type=str,
        default="benchmark",
        choices=["benchmark", "ablation", "search", "sensitivity"],
        help="Çalıştırma modu: benchmark | ablation | search | sensitivity",
    )
    parser.add_argument("--nodes", type=int, default=DEFAULT_CONFIG.n_nodes)
    parser.add_argument("--steps", type=int, default=DEFAULT_CONFIG.total_steps)
    parser.add_argument("--w-trust", type=float, default=DEFAULT_CONFIG.w_trust)
    parser.add_argument("--w-credits", type=float, default=DEFAULT_CONFIG.w_credits)
    parser.add_argument("--decay-lambda", type=float, default=DEFAULT_CONFIG.decay_lambda)
    parser.add_argument("--output-dir", type=str, default=DEFAULT_CONFIG.output_dir)
    return parser.parse_args()


def run_ablation_only(config: SimulationConfig):
    results = []
    for seed in config.seeds:
        full_cfg = replace(config, w_trust=0.6, w_credits=0.4, decay_lambda=0.05)
        results.append(
            run_single_simulation("TrustTask-SIoT", schedule_trust_task, full_cfg, seed)
        )

        no_credit_cfg = replace(config, w_trust=1.0, w_credits=0.0)
        results.append(
            run_single_simulation("Ablation-NoCredit", schedule_trust_task, no_credit_cfg, seed)
        )

        no_decay_cfg = replace(config, decay_lambda=0.0)
        results.append(
            run_single_simulation("Ablation-NoDecay", schedule_trust_task, no_decay_cfg, seed)
        )
    return results


def run_grid_search(config: SimulationConfig):
    """(w_trust, w_credits, decay_lambda) kombinasyonlarını hızla tarar."""
    grid = [
        (0.8, 0.2, 0.05),
        (0.6, 0.4, 0.05),
        (0.5, 0.5, 0.05),
        (0.6, 0.4, 0.10),
    ]
    results = []
    first_seed = config.seeds[0] if config.seeds else 42

    for w_t, w_c, lam in grid:
        cfg = replace(config, w_trust=w_t, w_credits=w_c, decay_lambda=lam)
        label = f"Grid(wT={w_t},wC={w_c},lam={lam})"
        results.append(
            run_single_simulation(label, schedule_trust_task, cfg, first_seed)
        )
    return results


def run_base_benchmark(config: SimulationConfig):
    results = []
    suites = get_experiment_suites(config)
    for seed in config.seeds:
        for algo_name, sched_fn in suites.items():
            results.append(run_single_simulation(algo_name, sched_fn, config, seed))
    return results



def run_sensitivity_suite(config: SimulationConfig):
    results = []
    suites = get_experiment_suites(config)

    for ratio in SENSITIVITY_ATTACKER_RATIOS:
        ratio_cfg = replace(config, attacker_ratio=ratio)
        for seed in config.seeds:
            for algo_name, sched_fn in suites.items():
                results.append(
                    run_single_simulation(
                        f"{algo_name}@atk={ratio:.2f}",
                        sched_fn,
                        ratio_cfg,
                        seed,
                    )
                )
    return results



def main() -> None:
    args = parse_args()
    config: SimulationConfig = replace(
        DEFAULT_CONFIG,
        n_nodes=args.nodes,
        total_steps=args.steps,
        w_trust=args.w_trust,
        w_credits=args.w_credits,
        decay_lambda=args.decay_lambda,
        output_dir=args.output_dir,
    )

    if args.mode == "benchmark":
        results = run_benchmark_suite(config)
        out_dir = f"{config.output_dir}/benchmark"
    elif args.mode == "ablation":
        results = run_ablation_only(config)
        out_dir = f"{config.output_dir}/ablation"
    elif args.mode == "search":
        results = run_grid_search(config)
        out_dir = f"{config.output_dir}/search"
    elif args.mode == "sensitivity":
        results = run_sensitivity_suite(config)
        out_dir = f"{config.output_dir}/sensitivity"
    else:
        results = run_base_benchmark(config)
        out_dir = config.output_dir

    rows = save_outputs(results, out_dir)
    print_summary_table(rows)
    print(f"\n[{args.mode}] Çıktılar kaydedildi: {out_dir}/")


if __name__ == "__main__":
    main()