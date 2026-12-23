from dataclasses import dataclass, field
import random
import networkx as nx

from config import SimulationConfig


@dataclass
class NodeProfile:
    node_id: int
    role: str  # "normal", "selfish", "attacker"
    trust: float
    credits: float
    energy: float
    last_update_time: float = 0.0
    tasks_assigned: int = 0
    tasks_accepted: int = 0
    tasks_rejected: int = 0
    tasks_succeeded: int = 0
    tasks_failed: int = 0
    history: list[tuple[float, bool]] = field(default_factory=list)


def assign_roles(n_nodes: int, attacker_ratio: float, selfish_ratio: float, rng: random.Random) -> list[str]:
    n_attackers = int(n_nodes * attacker_ratio)
    n_selfish = int(n_nodes * selfish_ratio)
    n_normal = n_nodes - n_attackers - n_selfish

    if n_normal < 0:
        raise ValueError("attacker_ratio + selfish_ratio 1.0'dan büyük olamaz.")

    roles = ["attacker"] * n_attackers + ["selfish"] * n_selfish + ["normal"] * n_normal
    rng.shuffle(roles)
    return roles


def build_siot_graph(
    config: SimulationConfig,
    seed: int,
) -> tuple[nx.MultiGraph, dict[int, NodeProfile]]:
    """
    NetworkX MultiGraph üzerinde 5 SIoT ilişki katmanını (POR, CLOR, CWOR, SOR, OOR)
    ve düğüm profillerini oluşturur.
    """
    rng = random.Random(seed)
    graph = nx.MultiGraph()
    profiles: dict[int, NodeProfile] = {}

    roles = assign_roles(
        n_nodes=config.n_nodes,
        attacker_ratio=config.attacker_ratio,
        selfish_ratio=config.selfish_ratio,
        rng=rng,
    )

    for node_id in range(config.n_nodes):
        profiles[node_id] = NodeProfile(
            node_id=node_id,
            role=roles[node_id],
            trust=config.initial_trust,
            credits=config.initial_credits,
            energy=config.initial_energy,
        )
        graph.add_node(node_id, role=roles[node_id])

    all_nodes = list(range(config.n_nodes))
    for u in all_nodes:
        for rel in config.relations:
            possible_neighbors = [v for v in all_nodes if v != u]
            k = min(config.edges_per_relation, len(possible_neighbors))
            for v in rng.sample(possible_neighbors, k=k):
                # Aynı (u, v, rel) kenarını tekrar eklememek için basit kontrol
                existing = graph.get_edge_data(u, v) or {}
                if not any(attrs.get("relation") == rel for attrs in existing.values()):
                    latency = rng.uniform(*config.base_latency_range)
                    graph.add_edge(u, v, relation=rel, latency=latency)

    return graph, profiles


def get_edge_latency(
    graph: nx.MultiGraph,
    u: int,
    v: int,
    config: SimulationConfig,
    rng: random.Random,
) -> float:
    """
    İki düğüm arasındaki en düşük katman gecikmesini döndürür.
    Doğrudan sosyal bağ yoksa çoklu atlama / ceza gecikmesi üretir.
    """
    edge_data = graph.get_edge_data(u, v)
    if edge_data:
        return min(attrs["latency"] for attrs in edge_data.values())
    # Doğrudan komşu değilse en üst gecikme aralığının biraz üzerinde bir maliyet
    return config.base_latency_range[1] + rng.uniform(0.5, 2.5)


def get_neighbors(graph: nx.MultiGraph, node_id: int) -> list[int]:
    """Düğümün tüm ilişki katmanlarındaki benzersiz komşularını döndürür."""
    return list(graph.neighbors(node_id))