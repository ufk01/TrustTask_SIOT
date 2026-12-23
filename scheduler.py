import random
import networkx as nx

from config import SimulationConfig
from graph_builder import NodeProfile, get_edge_latency, get_neighbors


def select_candidate_pool(
    graph: nx.MultiGraph,
    requester_id: int,
    config: SimulationConfig,
    rng: random.Random,
) -> list[int]:
    """
    İstekçi düğümün sosyal komşularına öncelik vererek, gerekirse ağdan
    tamamlayarak aday düğüm havuzu oluşturur.
    """
    all_nodes = [n for n in graph.nodes if n != requester_id]
    if not all_nodes:
        return []

    neighbors = [n for n in get_neighbors(graph, requester_id) if n != requester_id]
    unique_neighbors = list(dict.fromkeys(neighbors))
    rng.shuffle(unique_neighbors)

    pool_size = min(config.candidate_pool_size, len(all_nodes))
    candidates = unique_neighbors[:pool_size]

    if len(candidates) < pool_size:
        remaining = [n for n in all_nodes if n not in candidates]
        needed = pool_size - len(candidates)
        candidates.extend(rng.sample(remaining, k=min(needed, len(remaining))))

    return candidates


def compute_trust_task_score(
    node: NodeProfile,
    latency: float,
    config: SimulationConfig,
) -> float:
    """
    Modül C: Skor = (w_trust * Güven + w_credits * NormalizeKredi) / Gecikme
    """
    normalized_credits = min(max(node.credits, 0.0) / config.max_credit_norm, 1.0)
    safe_latency = max(latency, config.eps_latency)
    numerator = (config.w_trust * node.trust) + (config.w_credits * normalized_credits)
    return numerator / safe_latency

def filter_quarantined_candidates(candidates: list[int], profiles: dict, config) -> list[int]:
    if not config.enable_quarantine or not candidates:
        return candidates
    trusted_pool = [
        nid for nid in candidates
        if profiles[nid].trust >= config.quarantine_threshold
    ]
    return trusted_pool if trusted_pool else candidates

def schedule_trust_task(
    graph: nx.MultiGraph,
    profiles: dict[int, NodeProfile],
    requester_id: int,
    candidates: list[int],
    config: SimulationConfig,
    rng: random.Random,
) -> tuple[int, float]:
    """
    Adaylar arasından en yüksek TrustTask-SIoT skoruna sahip düğümü ve
    tahmini gecikmesini döndürür.
    """
    candidates = filter_quarantined_candidates(candidates, profiles, config)
    best_node = candidates[0]
    best_latency = get_edge_latency(graph, requester_id, best_node, config, rng)
    best_score = compute_trust_task_score(profiles[best_node], best_latency, config)

    for cand_id in candidates[1:]:
        latency = get_edge_latency(graph, requester_id, cand_id, config, rng)
        score = compute_trust_task_score(profiles[cand_id], latency, config)
        if score > best_score:
            best_score = score
            best_node = cand_id
            best_latency = latency

    return best_node, best_latency