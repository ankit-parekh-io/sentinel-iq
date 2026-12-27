# SentinelIQ

**ContextCon · Challenge 3 · Remember the Attacker**

Four rule-based agents review synthetic login, device, recovery and payment events. They ask whether an account needs a step-up check, a simulated block or neither. The experiment measures how often a ranked memory search returns the evidence required for that decision.

Open **SentinelIQ.html** in a browser after downloading it. No network, secrets or installation required. Switch between the three modes while keeping the same account selected. Each numbered event exposes its reason and the earlier signals used.

[Official Meko run](https://github.com/ankit-parekh-io/sentinel-iq/actions/runs/52137110833) · [Video walkthrough](./SentinelIQ.mp4) · [Pitch](./SentinelIQ-Pitch.pdf)

## Results

120 accounts × 10 events. Seed 73. The dataset includes 24 simulated takeovers at event 10 and 96 benign accounts. The first intervention before event 10 counts as detection. The detector never receives the outcome label as an input. It continues scoring after an intervention for trace analysis.

| Configuration | Detected | Missed | Benign accounts flagged | Mean lead among detections |
|---|---:|---:|---:|---:|
| Independent agents | 3/24 | 21 | 1/96 | 3.7 events |
| Meko ranked search, live | 5/24 | 19 | 0/96 | 5.2 events |
| Meko trace + exact journal, offline replay | 21/24 | 3 | 3/96 | 4.5 events |

Ranked retrieval supplied 14 of 66 possible prior-signal references across decisions. The offline journal recovered the other 52 by retaining earlier observed signals for the same account. This is a replay result. The online journal option passed a simulated sparse-backend test and has not been measured against a live server. The replay intentionally uses the same two approved patterns verified on the recorded run. These constructed cases test policy behavior, not generalization to real customers.

## Walkthrough

1. In Meko run, select Detected and A110. Event 3 retrieves the device signal from event 1 and matches P01. Event 8 adds a third channel, so the simulated decision changes to Block.
2. Select Missed and A129. At event 5, ranked search did not supply the location signal. Switch to Journal replay and select event 5 again. Restoring event 1 triggers P02 five events before the endpoint.
3. In Journal replay choose False alarm and A150. Two recovery anomalies trigger a step-up on a benign account. This is the cost of retaining more evidence.
4. Select Isolated agents to compare the same account when each channel sees only its own earlier signals.

## Reproduce

Python 3.10+, standard library only. Run from this directory. Generated files are overwritten, so use a fresh copy to preserve the original evidence.

    python3 -m unittest
    python3 reconcile.py
    python3 dashboard.py

For a new live run, start [Meko](https://docs.mekodata.ai/quick-start/) with meko-cli on PATH. The recorded run used Linux x64 1.20261215.0. Each live command creates two uniquely named synthetic datapacks. No cloud account is needed.

    python3 sentinel.py --live
    python3 dashboard.py

To evaluate the streaming journal option separately, run python3 sentinel.py --journal. It writes online-journal.json. For an entirely offline in-memory baseline run python3 sentinel.py then python3 dashboard.py. Restore the recorded comparison using reconcile.py followed by dashboard.py.

## Architecture and boundaries

The signals datapack receives only the 107 risk flags. The patterns datapack holds two seeded, reviewer-confirmed synthetic precedents. The agents load approved patterns through Meko search before scoring. A channel queries the signals pack when the account has prior flags. The detector validates returned text against exact account, step and channel references. A ranked miss supplies no supporting evidence to the original policy. The optional journal uses a per-account in-process record after each successful write. The demo assumes ordered events within one session and a trusted isolated sandbox.

Three distinct risk channels produce a simulated block. Two consecutive risk flags matching an approved device/recovery or location/payment pattern produce a step-up. Repeated flags in one channel also trigger a step-up. Other events are allowed. Routine events do not write memory. No real credentials, accounts or transactions are processed. No enforcement is performed.

live.json contains the original compressed job output decoded into JSON. results.json adds replay traces. The one-time verification workflow was removed after completion.
