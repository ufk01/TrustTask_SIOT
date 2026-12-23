import math
import random
import networkx as nx

from config import SimulationConfig
from graph_builder import NodeProfile, get_neighbors


def compute_indirect_trust(
    graph: nx.MultiGraph,
    profiles: dict[int, NodeProfile],
    target_id: int,
    config: SimulationConfig,
    rng: random.Random,
) -> float:
    """
    Hedef düğümün komşularından dolaylı itibar puanı toplar.
    Saldırgan (attacker) komşular OOA/BMA (yanlış olumlu/olumsuz öneri) üretebilir.
    """
    neighbors = get_neighbors(graph, target_id)
    if not neighbors:
        return config.neutral_trust

    weighted_sum = 0.0
    weight_total = 0.0

    for nb_id in neighbors:
        nb = profiles[nb_id]
        reported_trust = profiles[target_id].trust

        if nb.role == "attacker" and rng.random() < config.attacker_bad_recommendation_prob:
            # Saldırgan komşu itibarı ya şişirir (OOA/ballot-stuffing) ya da çökertir (BMA/bad-mouthing)
            reported_trust = rng.choice([0.05, 0.98])

        # Komşunun kendi güveni düşükse önerisinin ağırlığı azalır
        nb_weight = max(0.05, nb.trust)
        weighted_sum += nb_weight * reported_trust
        weight_total += nb_weight

    if weight_total == 0.0:
        return config.neutral_trust
    return max(0.0, min(1.0, weighted_sum / weight_total))


def evaluate_task_acceptance(
    node: NodeProfile,
    config: SimulationConfig,
    rng: random.Random,
) -> bool:
    """
    Düğümün görevi kabul edip etmeyeceğini belirler.
    Bencil (selfish) düğümler enerjisi eşiğin altındaysa yüksek oranda reddeder.
    """
    if node.energy <= 1.0:
        return False

    if node.role == "selfish" and node.energy < config.selfish_min_energy_to_accept:
        # Pil koruma amacıyla görev reddi
        return rng.random() < 0.15

    if node.role == "attacker":
        # Saldırganlar manipülasyon için çoğu görevi kabul eder
        return rng.random() < 0.90

    return rng.random() < 0.85


def execute_task_outcome(
    node: NodeProfile,
    config: SimulationConfig,
    rng: random.Random,
) -> bool:
    """
    Görevin başarıyla tamamlanıp tamamlanmadığını simüle eder.
    Saldırganlar sahte tamamlama (false completion) üretebilir.
    """
    if node.role == "attacker":
        # Gerçekte güvenilir değil ama sahte olumlu raporlayabilir
        return rng.random() < config.attacker_false_completion_prob

    if node.role == "selfish":
        # Enerjisi düşükse özensiz/başarısız iş çıkarma ihtimali artar
        base_prob = 0.72 if node.energy >= config.selfish_min_energy_to_accept else 0.45
        return rng.random() < base_prob

    return rng.random() < 0.92


def update_trust_and_wallet(
    graph: nx.MultiGraph,
    profiles: dict[int, NodeProfile],
    node_id: int,
    current_time: float,
    accepted: bool,
    succeeded: bool | None,
    config: SimulationConfig,
    rng: random.Random,
) -> None:
    """
    Modül A (zaman aşınımı + doğrudan/dolaylı güven) ve
    Modül B (teşvik cüzdanı + enerji tüketimi) güncellemelerini yapar.
    """
    node = profiles[node_id]
    dt = max(0.0, current_time - node.last_update_time)
    node.last_update_time = current_time

    # 1. Zaman aşınımı (λ) ile nötr değere yakınsama
    decayed_trust = config.neutral_trust + (node.trust - config.neutral_trust) * math.exp(
        -config.decay_lambda * dt
    )

    # 2. Dolaylı itibar
    indirect_trust = compute_indirect_trust(graph, profiles, node_id, config, rng)

    # 3. Modül B: Kredi ve enerji güncellemesi
    node.tasks_assigned += 1
    if not accepted:
        node.tasks_rejected += 1
        node.credits = max(0.0, node.credits - config.credit_reject_penalty)
        observation = 0.15
    else:
        node.tasks_accepted += 1
        node.credits += config.credit_accept_reward
        node.energy = max(0.0, node.energy - config.energy_task_cost)

        if succeeded:
            node.tasks_succeeded += 1
            node.credits += config.credit_success_reward
            observation = 1.0
        else:
            node.tasks_failed += 1
            node.credits = max(0.0, node.credits - config.credit_fail_penalty)
            observation = 0.0

    # 4. Modül A: Birleşik güven skoru
    direct_and_decay = config.trust_alpha * decayed_trust + (1.0 - config.trust_alpha) * observation
    combined_trust = (
        1.0 - config.indirect_trust_weight
    ) * direct_and_decay + config.indirect_trust_weight * indirect_trust

    node.trust = max(0.0, min(1.0, combined_trust))
    node.history.append((current_time, bool(accepted and succeeded)))