from dataclasses import dataclass, field

SENSITIVITY_ATTACKER_RATIOS: tuple[float, ...] = (0.10, 0.20, 0.30, 0.40)


@dataclass(frozen=True)
class SimulationConfig:
    # Ağ ve topoloji
    n_nodes: int = 200
    relations: tuple[str, ...] = ("POR", "CLOR", "CWOR", "SOR", "OOR")
    edges_per_relation: int = 3
    seeds: tuple[int, ...] = (42, 101, 202, 303, 404, 505, 606, 707, 808, 909)

    # Rol dağılımı (P2, P6, P10 senaryoları)
    attacker_ratio: float = 0.20
    selfish_ratio: float = 0.20

    # SimPy olay akışı
    total_steps: int = 1000
    task_arrival_interval: float = 1.0
    candidate_pool_size: int = 12
    base_latency_range: tuple[float, float] = (1.0, 5.0)

    # Modül A: Dinamik güven ve zaman aşınımı (λ)
    initial_trust: float = 0.5
    neutral_trust: float = 0.5
    decay_lambda: float = 0.05
    trust_alpha: float = 0.8          # Eski (decay edilmiş) güven ağırlığı
    indirect_trust_weight: float = 0.25  # Komşu referansı katkısı

    # Modül B: Teşvik cüzdanı
    initial_credits: float = 10.0
    max_credit_norm: float = 20.0
    credit_accept_reward: float = 0.5
    credit_reject_penalty: float = 1.5
    credit_success_reward: float = 2.0
    credit_fail_penalty: float = 3.0
    selfish_min_energy_to_accept: float = 35.0

    # Modül C: Skor bazlı görev atama
    w_trust: float = 0.6
    w_credits: float = 0.4
    eps_latency: float = 1e-3

    # Enerji ve veri yükü modeli
    initial_energy: float = 100.0
    energy_task_cost: float = 0.35
    energy_relay_cost: float = 0.05
    payload_kb_per_task: float = 12.0

    # Saldırgan davranış olasılıkları (OOA / BMA / ayrımcı manipülasyon)
    attacker_false_completion_prob: float = 0.65
    attacker_bad_recommendation_prob: float = 0.70

    # Çıktı dizini
    output_dir: str = "outputs"
    extra_tags: dict[str, str] = field(default_factory=dict)

    # Güven güncelleme ve karantina parametreleri
    trust_reward: float = 0.04
    trust_penalty_fail: float = 0.14        # Başarısız görevde sert ceza
    trust_penalty_reject: float = 0.03      # Reddetmede hafif ceza
    quarantine_threshold: float = 0.32      # Bu eşiğin altındaki düğümler adaydan elenir
    enable_quarantine: bool = True

    # Dinamik saldırı (On-Off Attack) parametreleri
    enable_dynamic_roles: bool = True
    role_switch_step: int = 500             # 1000 adımlık koşunun tam ortası
    role_switch_ratio: float = 0.25         # Normal <-> Saldırgan yer değiştirecek oran
    
    #metrics
    benchmark_bars_png = "benchmark_bars.png"


DEFAULT_CONFIG = SimulationConfig()