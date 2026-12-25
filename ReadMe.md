TrustTask-SIoT
Güven, sanal kredi teşvik mekanizması ve gecikme optimizasyonunu tek bir Python simülasyon çekirdeğinde birleştiren bütünleşik SIoT (Sosyal Nesnelerin İnterneti) görev atama motoru.
---
INSTALLATION
---
Creating and activating a virtual environment:
```bash
# 1. Sanal ortam oluştur
python -m venv env

# 2. Sanal ortamı aktif et (Windows)
env\Scripts\activate

# (macOS / Linux için)
# source env/bin/activate
```
Installing required Python libraries:
```bash
python -m pip install -r requirements.txt
```
Uninstalling required Python libraries:
```bash
python -m pip uninstall -y -r requirements.txt
```
```
(Opsiyonel) Paketi düzenlenebilir (editable) modda ve geliştirici bağımlılıklarıyla kurmak için:
```bash
python -m pip install -e ".[dev]"
```
Downloading all dependencies and sub-dependencies into a separate folder (`offline_pkgs`):
```bash
python -m pip download -r requirements.txt -d offline_pkgs
```
Installing strictly from the `offline_pkgs` folder:
```bash
python -m pip install --no-index --find-links=offline_pkgs -r requirements.txt
```
---
RUNNING THE PROJECT (Scripts)
---
With the convenience of `package.json` in Node.js, you can manage the project using `poethepoet` with the following commands:
To Run Full Benchmark (TrustTask-SIoT, Random, Latency-Only + Ablations):
```bash
  poe benchmark
  ```
To Run Quick Smoke Test (100 nodes, 200 steps):
```bash
  poe quick
  ```
To Run Ablation Experiments Only (NoCredit / NoDecay):
```bash
  poe ablation
  ```
To Run Hyperparameter Grid Search (`w_trust`, `w_credits`, `decay_lambda`):
```bash
  poe search
  ```
To Clean Cached Files and Output Folder:
```bash
  poe clean
  ```
(Optional) To run directly via the CLI without using `poe`:
```bash
python -u trusttask_siot/main.py --mode benchmark --nodes 200 --steps 1000
```
---
PROJECT STRUCTURE
---
```text
trusttask_siot/
├── config.py          # 200 düğüm, %20 OOA/BMA, %20 bencil, w1, w2, lambda
├── graph_builder.py   # NetworkX ile POR/CLOR/SOR/OOR/CWOR çizgesi
├── trust_wallet.py    # Modül A (Güven + zaman aşınımı) & Modül B (Kredi cüzdanı)
├── scheduler.py       # Modül C (Skor bazlı görev atama)
├── baselines.py       # Rastgele (Random) ve Sadece-Gecikme (Latency-Only)
├── sim_runner.py      # SimPy ile 1.000 adımlık olay simülasyonu
├── metrics.py         # CSV/JSON özetleri ve matplotlib grafikleri
└── main.py            # CLI ve poe görev giriş noktası
```
---
OUTPUTS
---
Once the simulation is complete, the results are saved to the `outputs/` directory:
`summary.csv` / `summary.json`: Algorithm-based success rate, attacker share, average/p95 latency, energy, and trust scores.
`benchmark_bars.png`: Comparative bar charts across different algorithms.
`success_over_time.png`: A curve showing the task success rate over time, calculated using 50-step windows.
