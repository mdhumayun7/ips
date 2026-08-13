# Phase 0 — Conceptual Foundation

**IPS-ML / ShieldNet · Module 1 (1A – 1E)**
*Read this before writing any modelling code. Everything in Phases 1–12 assumes you can defend every claim on this page.*

---

## 1A. What is an Intrusion Prevention System? (First Principles)

### Start with the building, not the network

Imagine a corporate office building.

- A **lock on the front door** decides who may enter based on a fixed rule: *do you have a key?* It knows nothing about what you do once inside. This is a **firewall** — it filters on identity-level attributes (source IP, destination port, protocol) and applies a static allow/deny list.
- A **CCTV control room** watches everything and calls the manager when something looks wrong. It cannot stop anyone. This is an **IDS** — Intrusion Detection System.
- A **security guard standing in the doorway** watches *and* physically blocks the person. Every visitor must walk past this guard. This is an **IPS** — Intrusion Prevention System.
- A guard who has worked there twenty years and can tell "that person is walking wrong" for someone he has never seen before — that is the **ML-powered IPS** we are building. He has no photograph of this specific intruder; he recognises the *pattern* of intrusion.

The last sentence is the entire justification for this project. Hold onto it.

### Now the precise definition

A **network intrusion** is any sequence of network activity that violates the confidentiality, integrity, or availability (the CIA triad) of a system, or that violates its stated security policy.

Two things follow immediately, and both matter:

1. **Intrusion is defined relative to a policy.** The same 10,000 SYN packets per second is a DDoS attack against a small web server and normal traffic for a load-test rig. There is no universal, context-free definition of "attack" — which is exactly why a learned, data-driven decision boundary is more appropriate than a hand-written rule.
2. **Intrusion is observable in traffic.** If an attack is going to affect a remote machine, packets must cross the wire. Those packets carry statistical signatures — timing, size distributions, flag patterns, direction ratios. That observability is what makes machine learning possible at all.

An **Intrusion Prevention System** is a device or software that sits in the traffic path, examines traffic against a detection model, and takes an *enforcement action* — allow, drop, reset, quarantine, rate-limit — before the traffic reaches its destination.

### The evolution — and why each step happened

| Generation | Technology | What it decides on | What killed it |
|---|---|---|---|
| 1st (1988–) | **Packet-filter firewall** | Static 5-tuple: src IP, dst IP, src port, dst port, protocol | Attacks moved *inside* allowed ports. Port 443 is open on every network on earth; attackers simply use it. |
| 2nd (1998–) | **IDS** (Snort, 1998) | Payload signatures — byte patterns | Alert-only. By the time an analyst reads the alert, the exploit has already executed. Also: alert fatigue. |
| 3rd (2003–) | **IPS** (inline Snort, Suricata, Cisco Firepower) | Same signatures, but *inline* and blocking | Signatures only match **known** attacks. A one-byte change in the payload evades the rule. Zero-days are invisible by construction. |
| 4th (current) | **ML/AI-based IPS** — this project | Learned statistical patterns over flow features | Still open research: false positives, adversarial evasion, concept drift. |

Note the pattern: each generation was killed by attackers *changing something the detector treated as fixed*. Signatures fix the byte pattern. ML fixes the *feature distribution* — harder, but not impossible, to evade. We return to this in Module 11F (adversarial robustness). Be intellectually honest about it in your viva: **ML does not end the arms race; it raises the cost of evasion.**

### Where an IPS physically sits

```
   INLINE (IPS)                             OUT-OF-BAND / TAP (IDS)

   Internet                                 Internet
      │                                        │
      ▼                                        ▼
   [ Router ]                               [ Router ]
      │                                        │──────► [ SPAN port / TAP ]
      ▼                                        │                │
   ╔══════════╗   ← ALL traffic must          ▼                ▼
   ║   IPS    ║     pass THROUGH it        [ Switch ]      ╔═══════╗
   ╚══════════╝                                 │          ║  IDS  ║
      │                                         ▼          ╚═══════╝
      ▼                                    [ Servers ]      (copy only —
   [ Switch ]                                                cannot block)
      │
      ▼
   [ Servers ]
```

Three consequences of being inline that you must be able to state instantly:

1. **The IPS is a single point of failure.** If it crashes, the network is severed. Real deployments use fail-open hardware bypass relays.
2. **Every microsecond of inference latency is added to every packet's round-trip time.** This is why Module 11B sets a **< 1 ms per-sample** inference budget, and why we prefer XGBoost (fast tree traversal) over a deep network.
3. **A false positive is an outage.** The CCTV operator who calls the manager about an innocent visitor causes mild embarrassment. The guard who tackles the CFO causes an incident report. This asymmetry drives the entire evaluation strategy in Module 8.

### Real systems, for grounding

- **Snort** (Martin Roesch, 1998) — the reference signature engine. Rules look like `alert tcp any any -> 192.168.1.0/24 111 (content:"|00 01 86 a5|"; msg:"mountd access";)`. Human-written, exact-match, one rule per known attack.
- **Suricata** — multi-threaded modern successor; same rule language, better performance.
- **Cisco Firepower / Palo Alto** — commercial, add reputation feeds and some proprietary ML. Crucially: **black box**. You cannot ask *why* it blocked something. That opacity is the gap our XAI layer (Module 11A) targets.

---

## 1B. IDS vs IPS — the distinction that generates our research design

| Dimension | IDS | IPS |
|---|---|---|
| Position | Out-of-band (passive tap) | Inline (active) |
| Response | Alert only | Block + alert |
| Latency impact | None | Adds latency to every packet |
| Cost of a **false positive** | An analyst wastes 10 minutes | **Legitimate traffic is dropped — a self-inflicted outage** |
| Cost of a **false negative** | Attack proceeds undetected | Attack proceeds undetected |
| Failure mode | Alert fatigue | Availability loss |
| Primary use case | Monitoring, forensics | Active protection |

### What this means for the ML model — the key inference

In an **IDS**, you can afford a trigger-happy model. Precision of 0.85 is fine; a human filters the noise.

In an **IPS**, the model's output is *executed automatically*. A false positive rate of even 1% on a link carrying 10,000 flows/second means **100 legitimate connections dropped every second**. Users notice within minutes, and the operations team's response is always the same: they put the IPS into "detect-only" mode. **A false-positive-prone IPS is a disabled IPS, which protects nothing.**

So we face a genuine tension:

- **Recall (Detection Rate) must be high** — a missed attack is the failure the system exists to prevent.
- **False Alarm Rate must be very low** — or the system gets switched off and recall becomes irrelevant.

Our design decision, stated now and defended in Module 8C:

> **Maximise Recall subject to the constraint FAR < 1%**, and route low-confidence predictions to an `UNCERTAIN` class that alerts a human instead of blocking automatically.

That third option — declining to decide — is what separates a research-grade IPS from a naive `argmax` classifier. Most published IDS papers never model it. This is a real contribution, and it is cheap to implement.

---

## 1C. Attack Taxonomy — with concrete mechanics

Naming attack classes is not enough; the viva will ask *how* one works. For each class: the mechanism, a concrete example, and **the flow-level trace it leaves** (which is what our model actually sees).

### DoS / DDoS — Denial of Service
**Mechanism:** exhaust a finite resource — bandwidth, connection table entries, CPU, or worker threads.

- **SYN flood** — the attacker sends TCP SYN packets and never completes the three-way handshake. Each SYN reserves a slot in the server's half-open connection table (typically a few thousand entries). The table fills; legitimate SYNs are refused.
- **Slowloris** — the opposite strategy: open few connections, but send HTTP headers *one byte at a time, very slowly*. Each connection ties up a worker thread indefinitely. Low bandwidth, high impact — invisible to volume-threshold detectors.
- **DoS Hulk / GoldenEye** — HTTP flood with randomised URLs and headers to defeat caching.

**Flow signature:** SYN flood → huge packet count, near-zero flow duration, extreme SYN-flag count, no backward packets. Slowloris → very *long* duration, tiny packet sizes, long idle times. Note that these two are opposites in feature space — a single hand-written threshold cannot catch both. A tree ensemble catches both trivially. *This is your best one-sentence argument for ML.*

### Probe / Reconnaissance
**Mechanism:** map the target before attacking. Not damaging in itself — it is the precursor.

- **Nmap SYN scan** — SYN to port N; RST back means closed, SYN-ACK means open. Repeat over 65,535 ports.
- **Port sweep** — one port across many hosts (find every machine running SSH).
- **OS fingerprinting** — infer the OS from TCP/IP stack quirks (initial window size, TTL, options ordering).

**Flow signature:** very many short-lived flows from one source to many destination ports, high RST ratio, near-zero payload bytes.

### R2L — Remote to Local
**Mechanism:** the attacker has network access but no account, and wants one.

- SSH/FTP brute force (`SSH-Patator`, `FTP-Patator` in CICIDS2017), password spraying, phishing payload delivery.

**Flow signature:** many repeated connections to a single service port, uniform payload sizes, regular inter-arrival timing. Hard class: individually, each failed login looks like a normal login.

### U2R — User to Root
**Mechanism:** the attacker already has a local account and escalates to administrator — buffer overflow, setuid abuse, kernel exploit.

**Flow signature:** almost nothing. The escalation happens *inside* the host, not on the wire. **This is why U2R is the worst class in every published NSL-KDD result** — 52 training samples, and the network barely sees the event. Do not be embarrassed by a low U2R recall; be ready to explain *why* it is low. That explanation is worth more marks than the number itself.

### Botnet / C&C
**Mechanism:** compromised hosts phone home to a command-and-control server and await instructions.

**Flow signature:** **beaconing** — small, near-identical flows at a strikingly regular interval (e.g. every 60 s ± 2 s) to the same external endpoint. Periodicity is the tell, and it is a *temporal* pattern spanning many flows. Standard per-flow features capture it only weakly. Flag this as a limitation, and as motivation for the sequence models in your Future Work.

### Web Attacks
**Mechanism:** exploit the application, not the network.

- **SQL Injection** — `' OR '1'='1` closes the developer's query string and appends attacker logic.
- **XSS** — inject JavaScript that executes in another user's browser session.
- **CSRF** — trick an authenticated browser into issuing a state-changing request.

**Flow signature:** weak at flow level — the payload is inside HTTPS and CICFlowMeter never decrypts it. What survives is coarse: unusual request sizes, header counts, timing. In CICIDS2017 the web-attack classes have only ~2,000 samples combined and are the hardest non-trivial classes. Expect this in your results.

### Infiltration
**Mechanism:** a malicious file (e.g. a Dropbox download) is executed on an internal host, which then scans the internal network. Multi-stage.

### Zero-day — the reason this project exists
An attack with no existing signature, because nobody has seen it before. A signature engine has **provably zero** detection capability against it — not "low", *zero*, because there is no rule to match. An anomaly- or pattern-based ML model can flag it if its traffic statistics differ from the learned notion of normal.

---

## 1D. Why Machine Learning is the right tool

### The argument a security researcher would actually make

**1. Signature systems have a structural blind spot, not a tuning problem.**
Snort's detection set is the set of attacks someone has already analysed and written a rule for. Novel attacks and polymorphic variants fall outside it *by construction*. No amount of rule-writing effort closes this — it is a property of the method.

**2. Rule maintenance does not scale.** Emerging Threats ships thousands of rules; each new malware family needs analyst hours. Attackers automate variant generation. Defenders write rules by hand. That asymmetry is unwinnable.

**3. Attacks are statistically distinguishable at the flow level even when the payload is opaque.** Rising encryption (>95% of web traffic) is blinding payload inspection permanently. But *metadata* — packet sizes, timings, direction ratios, flag counts — survives encryption. ML on flow metadata is one of the few detection strategies that still works on encrypted traffic. This is a strong, current, defensible motivation and belongs in your paper's Introduction.

**4. The decision boundary is genuinely non-linear and high-dimensional.** Recall SYN flood vs Slowloris: opposite extremes on `flow_duration`, both malicious. Any single-feature threshold fails; the correct rule is a conjunction over many features. Learning such boundaries from labelled data is exactly what tree ensembles do.

### Be honest about the challenges (examiners reward this)

| Challenge | Why it bites | Where we address it |
|---|---|---|
| **Extreme class imbalance** | CICIDS2017 Benign : Heartbleed ≈ 206,645 : 1. A model predicting "Benign" always scores 99.98% accuracy and detects nothing. | Module 4G — SMOTE, class weights; Module 8 — F1-macro, never accuracy |
| **Base-rate fallacy** | Even at FAR = 0.1%, if attacks are 0.1% of traffic, ~half of all alerts are false. Axelsson (2000) proved this is the fundamental limit of intrusion detection. | Threshold tuning + `UNCERTAIN` routing |
| **Concept drift** | Networks change; a model trained in March degrades by September. | Future work — online retraining |
| **Adversarial evasion** | An attacker who knows the model can pad packets to shift features across the boundary. | Module 11F |
| **Real-time constraints** | Inline = strict latency budget. | Module 11B, < 1 ms/sample |
| **Interpretability** | An analyst will not trust "blocked, confidence 0.94" with no reason. | Module 11A — SHAP/LIME |

**Key reference:** Liao et al., *"Intrusion detection system: A comprehensive review"*, Journal of Network and Computer Applications, 2013 — the taxonomy paper to cite for the statistical/signature/state-based classification.
Also read: Sommer & Paxson, *"Outside the Closed World: On Using Machine Learning for Network Intrusion Detection"*, IEEE S&P 2010 — the most important sceptical paper in this field. It argues ML underperforms in operational IDS because of the high cost of errors, the semantic gap, and the difficulty of evaluation. **Cite it and answer it.** A dissertation that engages with its own strongest critic reads as research; one that ignores it reads as a tutorial.

---

## 1E. Threat Model — the scope contract

This section becomes **Section 2 of your paper**. Its purpose is to state precisely what the system does and does not claim, so that a limitation is a documented boundary rather than an oversight.

### Deployment assumptions

1. ShieldNet is deployed **inline at the network perimeter** (or at a segment boundary), so that all in-scope traffic traverses it.
2. Traffic is observable as **bidirectional flows**; features are extracted by **CICFlowMeter** (78 features) or an equivalent, matching the CICIDS2017 feature schema exactly.
3. The ShieldNet host itself is **trusted and uncompromised**. Model files, the fitted scaler, and logs have integrity.
4. Detection operates on **flow metadata only** — no payload decryption, no TLS interception.
5. Labelled training data representative of the deployment environment is available (in this work: CICIDS2017; NSL-KDD used for cross-dataset validation and comparability with prior literature).

### In scope — attacks ShieldNet aims to detect and prevent

- Volumetric and low-rate DoS/DDoS (Hulk, GoldenEye, Slowloris, Slowhttptest, LOIC-based DDoS)
- Port scanning and network reconnaissance
- Brute-force credential attacks against FTP and SSH
- Web application attacks, to the limited extent they are visible in flow metadata
- Botnet C&C traffic with flow-level signatures
- Infiltration attempts producing anomalous internal flows

### Out of scope — stated explicitly

- **Insider threats and U2R privilege escalation** — host-level, not visible in network flow metadata. Requires HIDS/EDR.
- **Encrypted payload content** — no TLS interception; only metadata is used.
- **Physical-layer and wireless attacks** — evil twin, jamming, rogue APs.
- **Social engineering and phishing** — the human is out of band.
- **Supply-chain compromise** — malicious code arriving through a trusted update channel.
- **Adversarial evasion by an attacker with white-box model knowledge** — analysed as a limitation (Module 11F), not defended against.
- **Concept drift over months of deployment** — no online retraining in this version.

### Adversary model

| Property | Assumption |
|---|---|
| Position | External to the protected network (plus one internal-pivot case: Infiltration) |
| Knowledge | **Black-box.** The adversary knows an ML-based IPS may be present but has no access to the model, its parameters, or the training data. |
| Capability | Can generate arbitrary network traffic; cannot compromise the IPS host; cannot poison the training set. |
| Goal | Reach a protected internal service without being blocked. |

The white-box adversary — full knowledge of model and weights — is explicitly excluded from the defended threat model and treated as a limitation. Stating this is not weakness; failing to state it is.

---

## The Research Gap

Read these three sentences until you can say them from memory. They are the answer to *"what is new in your work?"*, and they are the spine of your paper's Introduction.

> Existing ML-based intrusion detection research overwhelmingly optimises for aggregate accuracy on benchmark datasets, reporting near-saturated results (99%+) on NSL-KDD while giving little attention to the operational constraints that govern an *inline prevention* system — namely a false alarm budget, per-sample latency, and analyst trust in automated blocking decisions. Where explainability has been applied to intrusion detection, it is typically a post-hoc analysis of a trained model rather than a component in the enforcement path, and cross-dataset generalisation is rarely tested, leaving unclear whether reported performance reflects genuine detection ability or dataset-specific artefacts. **IPS-ML addresses this gap by coupling an ensemble detector to a confidence-aware action engine that routes low-confidence predictions to human review rather than blocking them, by integrating SHAP-based explanation into every enforcement decision as an auditable artefact, and by validating generalisation across NSL-KDD and CICIDS2017 under a security-first evaluation protocol that reports Recall and False Alarm Rate as primary metrics instead of accuracy.**

Three contributions, each defensible and each achievable in your timeline:

1. **Confidence-aware prevention** — a three-way ALLOW / UNCERTAIN / BLOCK action policy with a threshold tuned to a stated FAR budget, rather than plain `argmax`.
2. **Explanation-in-the-loop** — every BLOCK decision emits the SHAP top-k features that caused it, written to an audit log; explainability becomes an operational artefact, not a figure in a paper.
3. **Security-first, cross-dataset evaluation** — Recall and FAR as primary metrics, F1-macro over accuracy, and a train-on-one / test-on-the-other protocol that most published work omits.

**A caution worth internalising:** if your only claim is "we got 99.5% on NSL-KDD", the honest examiner response is that this was achieved in 2010 and the dataset is saturated. Your defensible claim is the *system design and evaluation discipline*, not the headline number.

---

## What We Are Building — the architecture, layer by layer

```
   [ Live traffic / benchmark CSVs ]
                │
                ▼
   ┌───────────────────────────────┐
   │ L1  DATA INGESTION            │  CICFlowMeter → 78 flow features
   │                               │  NSL-KDD (41) · CICIDS2017 (78)
   └───────────────┬───────────────┘
                   ▼
   ┌───────────────────────────────┐
   │ L2  PREPROCESSING             │  clean → encode → scale → select
   │                               │  → SMOTE (TRAIN ONLY)
   └───────────────┬───────────────┘
                   ▼
   ┌───────────────────────────────┐
   │ L3  ML DETECTION ENGINE       │  LR · RF · XGBoost · SVM · MLP
   │                               │  → soft-voting ensemble
   └───────────────┬───────────────┘
                   ▼
   ┌───────────────────────────────┐
   │ L4  DECISION & PREVENTION     │  confidence threshold → risk score
   │                               │  → ALLOW / UNCERTAIN / BLOCK
   └───────────────┬───────────────┘
                   ▼
   ┌───────────────────────────────┐
   │ L5  EXPLAINABILITY & AUDIT    │  SHAP · LIME · decision log
   └───────────────────────────────┘
```

**Layer 1 — Ingestion.** Converts packets into a fixed-length numeric vector. A *flow* is all packets sharing the 5-tuple (src IP, src port, dst IP, dst port, protocol) within a timeout. CICFlowMeter computes 78 statistics per flow: duration, forward/backward packet counts and byte totals, inter-arrival time statistics, TCP flag counts, and so on. The model never sees a packet — only this vector. Everything the system can possibly detect must be visible here.

**Layer 2 — Preprocessing.** The layer where research is most often silently invalidated. Two rules are absolute: **fit the scaler on training data only**, and **apply SMOTE to training data only**. Violating either inflates your results and an examiner who spots it will discount the entire results chapter.

**Layer 3 — Detection.** Logistic Regression sets the floor (if a linear model gets 97%, a 98% deep network is not a contribution). Random Forest is the strong baseline. XGBoost is the primary model. The soft-voting ensemble is the headline result.

**Layer 4 — Prevention.** What makes this an IPS rather than an IDS, and where contribution #1 lives. Not `argmax` — a confidence policy: below threshold → UNCERTAIN → alert a human; above threshold → class-dependent action (DoS → immediate block; Probe → alert + rate-limit; R2L/U2R → block + escalate).

**Layer 5 — Explainability.** SHAP gives Shapley-value attributions: *this flow was blocked because `Flow Duration` was extreme and `Bwd Packet Length Std` was near zero*. That sentence is what an analyst needs in order to trust — or overturn — an automated block.

---

## Self-Test — answer all five before Phase 1

Write your answers out in full in `research/experiment_notes.md`. Recognising the answer is not the same as being able to produce it under viva pressure.

1. A colleague says: "IDS and IPS are basically the same thing, one just has blocking turned on." Explain why that framing is dangerous, and name the specific machine-learning design decision that changes as a result.

2. Your model reaches 99.8% accuracy on CICIDS2017. Explain, using actual numbers from the dataset's class distribution, why this figure alone tells your examiner almost nothing — and state which two metrics you would report instead, and why *those two*.

3. SYN flood and Slowloris are both denial-of-service attacks. Describe how each appears in flow-level features, and use the contrast to construct a one-paragraph argument for why machine learning beats threshold rules here.

4. Why is U2R the hardest class to detect in NSL-KDD? Give two independent reasons — one about the dataset, one about the nature of the attack itself.

5. State the three contributions of IPS-ML in your own words, and for each, name the specific published limitation it responds to.

---

## Before the next session

**Read:** Tavallaee, Bagheri, Lu & Ghorbani, *"A Detailed Analysis of the KDD CUP 99 Data Set"*, IEEE CISDA 2009 — the paper that created NSL-KDD.

Read it for four things specifically:

1. What exact defect in KDD'99 motivated NSL-KDD? (Hint: it concerns duplicate records and what they do to a classifier's apparent accuracy.)
2. What percentage of KDD'99 records were duplicates, and how did that bias results toward frequent records?
3. How did the authors select the records retained in NSL-KDD?
4. Which limitations do the authors themselves acknowledge? — this goes straight into your Related Work section, and quoting a dataset's authors against their own dataset is exactly the kind of move that reads as scholarship.

**Also skim:** Sharafaldin, Lashkari & Ghorbani, *"Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization"*, ICISSP 2018 — the CICIDS2017 paper. You already have this dataset on disk; you should know how it was generated (five days of captured traffic, B-Profile-generated benign behaviour, scheduled attacks) before you train on it.

**Next session — Phase 1:** environment setup, then a *rigorous* EDA of the CICIDS2017 files you already have — full class distribution across all eight days, the whitespace-in-column-names problem, the infinity values in `Flow Bytes/s`, and why the eight files must be handled as one dataset rather than in isolation.

---

*IPS-ML / ShieldNet · Phase 0 complete · Do not proceed to modelling until the five self-test questions are answered in writing.*
