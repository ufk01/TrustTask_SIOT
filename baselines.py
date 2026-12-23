import random
import networkx as nx

from config import SimulationConfig
from graph_builder import NodeProfile, get_edge_latency


def schedule_random(
    graph: nx.MultiGraph,
    profiles: dict[int, NodeProfile],
    requester_id: int,
    candidates: list[int],
    config: SimulationConfig,
    rng: random.Random,
) -> tuple[int, float]:
    """
    Rastgele (Random) kıyaslama algoritması: adaylar arasından eşit olasılıkla
    bir düğüm seçer.
    """
    del profiles  # Arayüz uyumu için korunur
    chosen_id = rng.choice(candidates)
    latency = get_edge_latency(graph, requester_id, chosen_id, config, rng)
    return chosen_id, latency


def schedule_latency_only(
    graph: nx.MultiGraph,
    profiles: dict[int, NodeProfile],
    requester_id: int,
    candidates: list[int],
    config: SimulationConfig,
    rng: random.Random,
) -> tuple[int, float]:
    """
    Sadece-Gecikme (Latency-Only) kıyaslama algoritması: güven ve kredi
    puanını yok sayarak en düşük gecikmeye sahip adayı seçer.
    """
    del profiles  # Arayüz uyumu için korunur
    best_node = candidates[0]
    best_latency = get_edge_latency(graph, requester_id, best_node, config, rng)

    for cand_id in candidates[1:]:
        latency = get_edge_latency(graph, requester_id, cand_id, config, rng)
        if latency < best_latency:
            best_latency = latency
            best_node = cand_id

    return best_node, best_latency


def schedule_trust_only(
    graph: nx.MultiGraph,
    profiles: dict[int, NodeProfile],
    requester_id: int,
    candidates: list[int],
    config: SimulationConfig,
    rng: random.Random,
) -> tuple[int, float]:
    """
    Adaylar arasından kredi ve gecikme hesabı yapmadan yalnızca en yüksek
    güven (trust) puanına sahip düğümü seçer.
    """
    best_node = max(candidates, key=lambda nid: profiles[nid].trust)
    best_latency = get_edge_latency(graph, requester_id, best_node, config, rng)
    return best_node, best_latency