from dataclasses import dataclass, field, replace
import random
from typing import Callable

import networkx as nx
import simpy

from baselines import schedule_latency_only, schedule_random, schedule_trust_only
from config import DEFAULT_CONFIG, SimulationConfig
from graph_builder import NodeProfile, build_siot_graph
from scheduler import schedule_trust_task, select_candidate_pool
from trust_wallet import (
    evaluate_task_acceptance,
    execute_task_outcome,
    update_trust_and_wallet,
)

SchedulerFn = Callable[
    [nx.MultiGraph, dict[int, NodeProfile], int, list[int], SimulationConfig, random.Random],
    tuple[int, float],
]


@dataclass
class RunMetrics:
    algorithm: str
    seed: int
    total_tasks: int = 0
    accepted_tasks: int = 0
    rejected_tasks: int = 0
    succeeded_tasks: int = 0
    failed_tasks: int = 0
    attacker_assigned_tasks: int = 0
    selfish_assigned_tasks: int = 0
    latencies: list[float] = field(default_factory=list)
    total_energy_spent: float = 0.0
    total_payload_kb: float = 0.0
    step_success_rates: list[tuple[int, float]] = field(default_factory=list)
    final_trust_by_role: dict[str, float] = field(default_factory=dict)
    final_credits_by_role: dict[str, float] = field(default_factory=dict)


def run_single_simulation(
    algorithm_name: str,
    scheduler_fn: SchedulerFn,
    config: SimulationConfig,
    seed: int,
) -> RunMetrics:
    rng = random.Random(seed)
    graph, profiles = build_siot_graph(config=config, seed=seed)
    initial_energy_total = sum(p.energy for p in profiles.values())

    env = simpy.Environment()
    metrics = RunMetrics(algorithm=algorithm_name, seed=seed)

    window_total = 0
    window_success = 0
    window_size = 50

    def task_generator(sim_env: simpy.Environment) -> None:
        nonlocal window_total, window_success

        for step in range(config.total_steps):
            if config.enable_dynamic_roles and step == config.role_switch_step:
                _apply_role_switch(profiles, config, rng)
            requester_id = rng.randrange(config.n_nodes)
            candidates = select_candidate_pool(graph, requester_id, config, rng)
            if not candidates:
                yield sim_env.timeout(config.task_arrival_interval)
                continue

            chosen_id, latency = scheduler_fn(
                graph, profiles, requester_id, candidates, config, rng
            )
            chosen_node = profiles[chosen_id]

            metrics.total_tasks += 1
            window_total += 1
            metrics.latencies.append(latency)
            metrics.total_payload_kb += config.payload_kb_per_task

            if chosen_node.role == "attacker":
                metrics.attacker_assigned_tasks += 1
            elif chosen_node.role == "selfish":
                metrics.selfish_assigned_tasks += 1

            accepted = evaluate_task_acceptance(chosen_node, config, rng)
            succeeded: bool | None = None

            if accepted:
                metrics.accepted_tasks += 1
                succeeded = execute_task_outcome(chosen_node, config, rng)
                if succeeded:
                    metrics.succeeded_tasks += 1
                    window_success += 1
                else:
                    metrics.failed_tasks += 1
            else:
                metrics.rejected_tasks += 1

            update_trust_and_wallet(
                graph=graph,
                profiles=profiles,
                node_id=chosen_id,
                current_time=float(sim_env.now),
                accepted=accepted,
                succeeded=succeeded,
                config=config,
                rng=rng,
            )

            if (step + 1) % window_size == 0:
                rate = window_success / max(window_total, 1)
                metrics.step_success_rates.append((step + 1, rate))
                window_total = 0
                window_success = 0

            yield sim_env.timeout(config.task_arrival_interval)

    env.process(task_generator(env))
    env.run(until=config.total_steps * config.task_arrival_interval + 1.0)

    final_energy_total = sum(p.energy for p in profiles.values())
    metrics.total_energy_spent = max(0.0, initial_energy_total - final_energy_total)

    for role in ("normal", "selfish", "attacker"):
        role_nodes = [p for p in profiles.values() if p.role == role]
        if role_nodes:
            metrics.final_trust_by_role[role] = sum(p.trust for p in role_nodes) / len(role_nodes)
            metrics.final_credits_by_role[role] = sum(p.credits for p in role_nodes) / len(role_nodes)

    return metrics


def get_experiment_suites(base_config: SimulationConfig) -> dict[str, SchedulerFn]:
    """Ana kıyaslama ve ablasyon koşularını tanımlar."""
    return {
        "TrustTask-SIoT": schedule_trust_task,
        "Trust-Only": schedule_trust_only,
        "Random": schedule_random,
        "Latency-Only": schedule_latency_only,
    }


def run_benchmark_suite(config: SimulationConfig = DEFAULT_CONFIG) -> list[RunMetrics]:
    all_results: list[RunMetrics] = []
    suites = get_experiment_suites(config)

    for seed in config.seeds:
        for algo_name, sched_fn in suites.items():
            all_results.append(run_single_simulation(algo_name, sched_fn, config, seed))

        # Ablasyon 1: Sadece güven (w_credits = 0)
        no_credit_cfg = replace(config, w_trust=1.0, w_credits=0.0)
        all_results.append(
            run_single_simulation("Ablation-NoCredit", schedule_trust_task, no_credit_cfg, seed)
        )

        # Ablasyon 2: Zaman aşımı kapalı (decay_lambda = 0)
        no_decay_cfg = replace(config, decay_lambda=0.0)
        all_results.append(
            run_single_simulation("Ablation-NoDecay", schedule_trust_task, no_decay_cfg, seed)
        )

    return all_results


def _apply_role_switch(profiles: dict, config, rng: random.Random) -> None:
    normal_ids = [nid for nid, p in profiles.items() if p.role == "normal"]
    attacker_ids = [nid for nid, p in profiles.items() if p.role == "attacker"]
    k = int(min(len(normal_ids), len(attacker_ids)) * config.role_switch_ratio)
    if k <= 0:
        return

    new_attackers = rng.sample(normal_ids, k=k)
    reformed_nodes = rng.sample(attacker_ids, k=k)

    for nid in new_attackers:
        profiles[nid].role = "attacker"
    for nid in reformed_nodes:
        profiles[nid].role = "normal"