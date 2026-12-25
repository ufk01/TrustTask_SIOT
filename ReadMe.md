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
├── config.py          # 200 nodes, 20% OOA/BMA, 20% selfish, w1, w2, lambda
├── graph_builder.py   # POR/CLOR/SOR/OOR/CWOR graph construction using NetworkX
├── trust_wallet.py    # Module A (Trust + time decay) & Module B (Credit wallet)
├── scheduler.py       # Module C (Score-based task assignment)
├── baselines.py       # Random and Latency-Only approaches
├── sim_runner.py      # 1,000-step event simulation using SimPy
├── metrics.py         # CSV/JSON summaries and matplotlib plots
└── main.py            # CLI and task entry point
```
---
OUTPUTS
---
Once the simulation is complete, the results are saved to the `outputs/` directory:
`summary.csv` / `summary.json`: Algorithm-based success rate, attacker share, average/p95 latency, energy, and trust scores.
`benchmark_bars.png`: Comparative bar charts across different algorithms.
`success_over_time.png`: A curve showing the task success rate over time, calculated using 50-step windows.
