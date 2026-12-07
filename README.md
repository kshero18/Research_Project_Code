# Optimising call centre operations

I used discrete-event simulation and reinforcement learning to explore how call-routing policies affect customer waits and agent overtime. The capstone starts with a Markov decision process (MDP) and SimPy baselines, then tests whether assumptions about call arrivals and service times fit the historical call data. It also explores Proximal Policy Optimisation (PPO) in a Gymnasium environment.

| Notebook | Purpose |
| --- | --- |
| [Part A · MDP and SimPy](Final_Research_Project_Code_Part_A.ipynb) | Queueing assumptions, routing policies and simulation outputs. |
| [Call-log analysis](Data_Analysis.ipynb) | Interarrival times, service durations and evidence of temporal dependence. |
| [Part B · PPO experiments](PPO_Simulation%2C_real_world_data_and_old_simulation.ipynb) | Synthetic and historical-data experiments, including a saved PPO evaluation. |

## What the saved experiment shows

The synthetic comparison cell in Part B records 247.18 wait minutes and 0.77 overtime cost units for the first-come, first-served (FCFS) SimPy run. It records 88.02 wait minutes and 333.73 overtime cost units for the PPO environment averaged over ten episodes. The longest-waiting SimPy run recorded 717.20 wait minutes and 16.78 overtime cost units.

These outputs illustrate why both waiting and overtime belong in a routing evaluation. The SimPy and Gymnasium experiments use different simulation rules and reward definitions, and the FCFS result comes from a single run. A head-to-head claim requires replaying common arrivals with the same service draws, staffing, shift boundaries and policy-independent accounting.

## Score two runs on the same arrivals

Export one CSV per policy with these columns. Use identical call keys, arrival times and shift windows for both files.

```csv
scenario_id,call_id,arrival_minute,shift_end_minute,outcome,service_start_minute,service_end_minute
demo,call-1,3,40,served,4,8
demo,call-2,6,40,rejected,,
```

```sh
python evaluate_policies.py baseline.csv candidate.csv
```

The evaluator rejects mismatched workloads and reports offered, served, rejected and still-queued calls, plus mean and 95th-percentile waits among served calls. Overtime is measured as service minutes after shift end. This helps distinguish faster service for served callers from changes in the share of callers served. Use a common simulation horizon and service inputs for both runs. The tool consumes run exports and needs only Python 3.10+.

The original experiments use Python, pandas, SimPy, Gymnasium and Stable-Baselines3. Some notebook cells use Colab file paths for the bundled spreadsheets.
