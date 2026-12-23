# 05 · AI Architecture & Evaluation

[![Previous](https://img.shields.io/badge/Previous-API_Reference-475569?style=for-the-badge)](API_REFERENCE.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Testing-2563EB?style=for-the-badge)](TESTING.md)

> **Design principle:** Language models recommend and extract evidence; deterministic validation, policy, human review and native ITSM controls determine what can be written. Model behavior, calibration metrics and regression-test results are separate forms of evidence.

## Contents

- [AI capabilities and status](#ai-capabilities-and-status)
- [Provider orchestration](#provider-orchestration)
- [Embeddings and hybrid detection](#embeddings-and-hybrid-detection)
- [Causal detection](#causal-detection)
- [RCA and duplication](#rca-and-duplication)
- [Multi-view experiment](#multi-view-experiment)
- [Evaluation methodology](#evaluation-methodology)
- [Measured results](#measured-results)
- [Limitations and next experiments](#limitations-and-next-experiments)

## AI capabilities and status

| Capability | Status in the verified milestone |
| --- | --- |
| Natural-language incident classification | Implemented, live Gemini prediction exercised |
| Incident provider failover | Gemini, Ollama and deterministic rule chain implemented |
| Semantic embeddings | Configurable local provider; optional Gemini fallback |
| Hybrid recurring-incident detection | Standard resilient analysis path when causal feature is off |
| Gemini causal evidence extraction/grouping | Implemented, experimental, explicitly configured |
| Ollama causal extraction/grouping | Implemented and unit-tested; not enabled in current causal dependency |
| Multi-view similarity and clustering | Experimental implementation and calibration; not default runtime |
| RCA generation | Separate provider pipeline; evidence and outcome validation |
| Duplicate relevance | Deterministic screening, optional semantic and AI-assisted review |
| Root-cause routing | Implemented and exercised in the PDI demo |

## Provider orchestration

```mermaid
flowchart TD
    Req["AIProviderRequest"] --> G["Gemini"]
    G -->|Valid prediction| Valid["Application prediction"]
    G -->|Fails| O["Ollama"]
    O -->|Valid prediction| Valid
    O -->|Fails| Rules["Rule engine"]
    Rules --> Valid
    Valid --> Map["Classification / ServiceNow validation"]
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef provider fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class Req entry
    class G,O,Rules provider
    class Valid,Map output
```

The diagram illustrates the verified Gemini-first incident configuration. Model adapters share a structured provider contract; the orchestrator attempts the available providers and passes a successful typed prediction to the application. Fallback is designed for availability, not an ensemble vote or a guarantee of correct predictions.

The demonstrated models were Gemini `gemini-2.5-flash` and Ollama `qwen2.5:3b`. These are development choices. Configuration, API errors, quotas, latency and local compute capability can affect availability.

### Different AI chains have different behavior

| Use case | Provider selection |
| --- | --- |
| Incident classification | Configured primary/fallback generation providers and deterministic rule engine |
| Embeddings | Configured available local embedding provider, with optional cloud embedding fallback |
| RCA | Optional Gemini RCA, available Ollama RCA, rule-based RCA fallback |
| Experimental causal grouping | Current dependency explicitly selects causal detector with Ollama fallback disabled |
| Duplicate relevance | Optional AI review of eligible residual comparisons, after deterministic screening |

Do not infer causal fallback from the incident classification chain. Inspect [AI dependencies](../app/api/dependencies/ai.py), [Problem dependencies](../app/api/dependencies/problem.py), [AI factory](../app/infrastructure/ai/factory.py), [RCA factory](../app/infrastructure/ai/rca_factory.py) and [causal factory](../app/infrastructure/ai/causal_factory.py).

## Embeddings and hybrid detection

An embedding is a numeric representation of incident text. Semantic similarity helps match differently worded reports, but two reports describing the same symptom can still have different causes.

### Representation and matching

```mermaid
flowchart LR
    Inc["Incident text + metadata"] --> Prep["Normalize and construct text"]
    Prep --> Views["Candidate evidence"]
    Views --> Embed["Semantic embeddings"]
    Views --> Lex["Lexical overlap"]
    Views --> Res["Resolution evidence similarity"]
    Views --> Meta["Metadata comparison"]
    Embed --> Score["Hybrid score + semantic criteria"]
    Lex --> Score
    Res --> Score
    Meta --> Score
    Views --> Conflict["Conflict detector"]
    Score --> Gate{"Comparable + eligible?"}
    Conflict --> Gate
    Gate -->|Accept pair| Cluster["Conservative clustering"]
    Gate -->|Reject pair| Separate["Keep separate"]
    classDef data fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef algo fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef valid fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F
    class Inc,Prep,Views data
    class Embed,Lex,Res,Meta,Score,Conflict algo
    class Gate,Separate warn
    class Cluster valid
```

Cosine similarity is a measure of vector direction:

```text
cosine(a, b) = dot(a, b) / (norm(a) * norm(b))
```

Only compare compatible vectors produced in the same provider/model space. The embedding layer tracks provider/model identity and validates generated results. Different model families can produce incompatible dimensions and score distributions; thresholds must be selected for the active model rather than treating every cosine value as a universal probability.

### Hybrid configuration

The captured hybrid implementation used the following weighted components. Consult [hybrid_similarity_config.py](../app/application/problem/hybrid_similarity_config.py) for the current code; these are provisional tuning choices, not production-calibrated probabilities.

| Component | Weight |
| --- | ---: |
| Semantic similarity | 0.40 |
| Lexical similarity | 0.25 |
| Resolution similarity | 0.20 |
| Metadata similarity | 0.15 |

```text
weighted score = 0.40 × semantic + 0.25 × lexical
               + 0.20 × resolution + 0.15 × metadata
```

The scoring contract handles missing/comparable evidence and includes separate conflict and eligibility checks. A high score alone does not establish a cluster. The captured hybrid threshold was 0.65, with model-specific semantic thresholds:

| Provider/model | Candidate threshold | Strong similarity threshold |
| --- | ---: | ---: |
| Ollama / nomic-embed-text | 0.60 | 0.75 |
| Gemini / gemini-embedding-001 | 0.85 | 0.90 |

Pairwise compatibility and conservative cluster formation avoid simple transitive chaining in which A resembles B, B resembles C, but A and C describe different mechanisms. Filtering by minimum support adds another guard. With embeddings unavailable, the resilient detector can degrade to deterministic matching rather than treating missing vectors as proof of similarity.

The deterministic fallback is explainable and reliable for similar text, but can miss paraphrases. Conversely, lexical, semantic or metadata conflict can split genuinely related incidents with diverse descriptions or sparse fields.

Relevant modules: [incident text builder](../app/application/problem/incident_text_builder.py), [semantic similarity](../app/application/problem/semantic_similarity.py), [hybrid similarity](../app/application/problem/hybrid_similarity.py), [conflict detector](../app/application/problem/incident_conflict_detector.py), [hybrid detector](../app/application/problem/hybrid_pattern_detector.py), [resilient detector](../app/application/problem/resilient_pattern_detector.py).

## Causal detection

The experimental causal approach was developed to distinguish actual documented failure mechanisms from symptom overlap.

```mermaid
flowchart TD
    Inc["Historical incidents"] --> Extract["Extract causal evidence independently"]
    Extract --> Contract{"Evidence contract valid?"}
    Contract -->|No| Reject["Reject malformed / unsupported response"]
    Contract -->|Yes| Status{"Explicit cause?"}
    Status -->|No| Unknown["Insufficient evidence"]
    Status -->|Yes| Group["Group compatible causal mechanisms"]
    Group --> Check["Validate grouping and membership"]
    Check --> Bound["Bounded grouping / recovery"]
    Bound --> Threshold{"Minimum support met?"}
    Threshold -->|No| Unknown
    Threshold -->|Yes| Candidate["Evidence-backed recurring pattern"]
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef check fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef ok fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    class Inc,Extract,Group,Check,Bound core
    class Contract,Status,Threshold check
    class Candidate ok
    class Reject,Unknown stop
```

Evidence extraction records an explicit cause or insufficient-evidence status. A claimed cause must carry a cause statement/signature and supporting quotes. The validator checks incident identity, permitted source fields, quoted text against original record content, duplicate keys, quote constraints and consistency between resolution actions and evidence. It does not invent missing observations.

Grouping evaluates compatible mechanisms and validates output membership; bounded recovery attempts were added to address missed grouping. Limited recovery reduces unbounded API calls but does not guarantee complete recall. An incident without sufficient documented evidence is not automatically a member of a causal group.

| Component | Role |
| --- | --- |
| [causal_evidence.py](../app/application/problem/causal_evidence.py) | Evidence contract and provenance validation |
| [causal_evidence_prompts.py](../app/infrastructure/ai/causal_evidence_prompts.py) | Extraction instructions and structured output |
| [causal_grouping_prompts.py](../app/infrastructure/ai/causal_grouping_prompts.py) | Grouping instructions |
| [gemini_causal_evidence.py](../app/infrastructure/ai/providers/gemini_causal_evidence.py) | Gemini extraction |
| [gemini_causal_grouping.py](../app/infrastructure/ai/providers/gemini_causal_grouping.py) | Gemini grouping |
| [causal_pattern_detector.py](../app/application/problem/causal_pattern_detector.py) | Contract-driven detection and bounded recovery |
| [ollama_causal.py](../app/infrastructure/ai/providers/ollama_causal.py) | Local experimental implementation |
| [causal_factory.py](../app/infrastructure/ai/causal_factory.py) | Feature selection and provider configuration |

The feature is explicitly configurable. The current dependency sets `enable_ollama_fallback=False` for causal detection; the local causal implementation is not claimed as a validated live fallback. Runtime failure handling must not turn an unavailable causal provider into fabricated evidence.

## RCA and duplication

RCA and clustering answer different questions:

- Detection: do the available incidents represent a recurring pattern?
- RCA: what documented mechanism explains the pattern, and what workaround/fix can be proposed?
- Duplicate detection: is there already a Problem representing the same cause or evidence?
- Routing: which technical support group should investigate the accepted cause?

```mermaid
flowchart LR
    Evidence["Recurring pattern"] --> RCA["RCA provider chain"]
    RCA --> Verify["Validate RCA outcome / evidence ids"]
    Verify --> Duplicate["Duplicate screening"]
    Duplicate --> Decision{"Duplicate finding"}
    Decision -->|Duplicate| Block["Suppress redundant creation"]
    Decision -->|Distinct| Snapshot["Create validated review snapshot"]
    Decision -->|Residual uncertainty| Review["Preserve comparisons for human review"]
    Review --> Snapshot
    classDef task fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef pass fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    class Evidence,RCA,Verify,Duplicate task
    class Decision,Review warn
    class Snapshot pass
    class Block stop
```

Only residual comparisons eligible for review can reach snapshot submission. Blocking integrity or association evidence does not become safe merely because an AI model judges descriptions distinct.

The RCA pipeline preserves outcome/status information, root cause and cause notes, evidence identifiers, workaround, recommendation and confidence. A confidence field is a model/application estimate, not an empirically calibrated likelihood of technical truth.

Existing Problem comparisons can examine symptoms, cause notes, infrastructure references, native state and existing associations. Semantic and AI relevance layers can reduce or flag ambiguity but do not replace conservative policy. Human reviewers inspect residual evidence and accept the snapshot before execution.

## Multi-view experiment

The experimental multi-view detector separates incident context from resolution/cause-related evidence instead of embedding all fields in one representation. It evaluates context and resolution thresholds, handles missing resolution views and checks conflicts before cluster formation.

```mermaid
flowchart LR
    I["Incident corpus"] --> C["Context view"]
    I --> R["Resolution view"]
    I --> M["Structured metadata"]
    C --> CE["Context vectors"]
    R --> RE["Resolution vectors"]
    M --> Conflict["Conflict checks"]
    CE --> Pair["Multi-view pair decision"]
    RE --> Pair
    Conflict --> Pair
    Pair --> Cluster["Cluster construction"]
    Cluster --> Metrics["Pair and cluster evaluation"]
    classDef view fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B
    classDef result fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class I,C,R,M,CE,RE,Conflict,Pair,Cluster view
    class Metrics result
```

Files: [multi_view_similarity.py](../app/application/problem/multi_view_similarity.py), [multi_view_pattern_detector.py](../app/application/problem/multi_view_pattern_detector.py), [calibrate_multi_view_similarity.py](../tests/calibrate_multi_view_similarity.py).

**Runtime status:** Not wired into the normal detector dependency. Passing its unit tests does not mean the provider calibration passed. Both providers failed the evaluated acceptance criteria, so the experiment was not promoted as the default path.

## Evaluation methodology

### Use separate evidence levels

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| Unit tests with deterministic/synthetic fixtures | Implemented rules, parser behavior and edge cases | Real-world model accuracy |
| Live model calibration on labeled synthetic data | Observed behavior on that corpus and model configuration | Generalization to future production data |
| Integrated PDI scenario | Actual API, ServiceNow and lifecycle integration for an exercised case | Production infrastructure remediation or population-wide accuracy |

### Pairwise metrics

Compare unordered incident pairs against known labels.

| | Actual related | Actual unrelated |
| --- | --- | --- |
| Predicted related | TP: true positive | FP: false positive |
| Predicted unrelated | FN: false negative | TN: true negative |

```text
Precision = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1        = 2 × precision × recall / (precision + recall)
Accuracy  = (TP + TN) / (TP + TN + FP + FN)
```

In this setting unrelated pairs can dominate the dataset, making accuracy alone misleading. Cluster evaluation additionally counts pure and mixed groups, missed recurring incidents and incorrectly clustered independent incidents. Pairwise acceptance and complete cluster recovery are not the same outcome.

### Datasets and reproducibility

The captured multi-view calibration used labeled synthetic training (50 incidents, 1,225 unordered pairs) and holdout (24 incidents, 276 unordered pairs), with a sparse-metadata version of the holdout. Training had 105 related pairs and 1,120 unrelated; holdout had 40 related and 236 unrelated. Sparse-metadata validation preserves the labeled relationships while making contextual evidence less complete.

The calibration attempted model-specific threshold combinations and compared the evaluated logic with the actual detector. Other scripts are included for semantic, hybrid and duplicate matching experiments.

```powershell
python tests/calibrate_semantic_similarity.py
python tests/calibrate_hybrid_similarity.py
python tests/calibrate_multi_view_similarity.py
python tests/calibrate_problem_duplicate_similarity.py
```

Run from the repository root with configured provider models. Inspect each script before use, especially its data sources, API calls, environment requirements and arguments. Live calibration may require model availability, network access and paid API quota; never process unauthorized production incident text.

## Measured results

### Multi-view calibration — 19 December 2026

These are observed historical results from the provided calibration output, not new executions or projected performance. Each provider evaluated 936 training configurations with zero accepted. The best training candidates were then evaluated on holdout and sparse metadata.

| Provider | Context threshold | Resolution threshold | Missing-resolution context threshold |
| --- | ---: | ---: | ---: |
| Gemini embedding | 0.90 | 0.90 | 0.95 |
| Ollama embedding | 0.60 | 0.75 | 0.65 |

| Split | Provider | TP | FP | FN | TN | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Training | Gemini | 49 | 2 | 56 | 1118 | 96.08% | 46.67% | 62.82% |
| Training | Ollama | 103 | 42 | 2 | 1078 | 71.03% | 98.10% | 82.40% |
| Holdout | Gemini | 18 | 5 | 22 | 231 | 78.26% | 45.00% | 57.14% |
| Holdout | Ollama | 39 | 14 | 1 | 222 | 73.58% | 97.50% | 83.87% |
| Sparse | Gemini | 11 | 4 | 29 | 232 | 73.33% | 27.50% | 40.00% |
| Sparse | Ollama | 31 | 53 | 9 | 183 | 36.90% | 77.50% | 50.00% |

```mermaid
xychart-beta
    title "Holdout and sparse-metadata pairwise F1 (%)"
    x-axis ["Gemini holdout", "Ollama holdout", "Gemini sparse", "Ollama sparse"]
    y-axis "F1 (%)" 0 --> 100
    bar [57.14, 83.87, 40, 50]
```

The chart is optional visual support; the table above preserves the exact values if a Markdown renderer does not support XY charts.

| Split | Gemini pure groups / expected | Ollama pure groups / expected |
| --- | ---: | ---: |
| Training | 2/7 | 6/7 |
| Holdout | 0/4 | 3/4 |
| Sparse | 0/4 | 0/4 |

Both providers reported FAILED overall acceptance. Ollama's holdout pairwise recall was high, but false positives and incomplete cluster recovery persisted; sparse metadata degraded performance sharply. Gemini was more conservative on training and missed many genuine related pairs. No production configuration was changed by this calibration.

### Causal grouping experiments — 19 December 2026

| Experiment | Dataset | Pair precision | Pair recall | Mixed/false evidence observation |
| --- | --- | ---: | ---: | --- |
| Initial live Gemini causal grouping | Training, 50 incidents | 100% | 85.71% | 0 FP, 15 FN |
| Initial | Holdout, 24 incidents | 100% | 50% | 0 FP, 20 FN |
| Initial | Sparse metadata, 24 incidents | 100% | 50% | 0 FP, 20 FN |
| Updated bounded recovery | Training, 50 incidents | 100% | 76.19% | 0 FP, 25 FN |
| Updated bounded recovery | Holdout, 24 incidents | 100% | 100% | 40 TP, 236 TN, 0 FP/FN |
| Updated bounded recovery | Sparse metadata | Not completed | Not completed | ClientError during evidence extraction |

The updated 24-incident holdout achieved exact pair and four-group recovery in that particular run. But training recall decreased below the stated experiment's 80% recall target, and the updated sparse run did not complete. The experiment is not a full acceptance pass and **does not support a claim of 100% production AI accuracy**.

### End-to-end PDI case — 23 December 2026

Five resolved incidents exhibited inventory synchronization timeouts with a common documented stale DNS-cache mechanism. They were linked to PRB0040003 and routed to Network Support rather than inheriting a majority Application Support assignment. The result demonstrates data flow, approval, native association and routing in one lab scenario.

The record was closed through a simulated human workflow. No actual infrastructure remediation was performed.

### Regression evidence

The final recorded test suite passed 1,559 tests plus 117 subtests, including 35 focused routing tests. This proves the tested software contracts and scenarios passed, not a model accuracy percentage. See [Testing](TESTING.md).

## Limitations and next experiments

1. Gather independently labeled diverse historical cases with authorized, redacted evidence.
2. Freeze model/version, thresholds and evaluation criteria before holdout evaluation.
3. Measure per-mechanism precision, recall, cluster purity, missed groups, latency and cost.
4. Compare symptom-only, hybrid, multi-view and causal variants on the same data.
5. Measure performance with inconsistent metadata, partial close notes and missing cause evidence.
6. Test provider failures, malformed output and prompt-like text in incident content; preserve fail-closed safeguards.
7. Only consider promoting experimental detectors after repeatable independent acceptance.

No automatic remediation, retrained classifier, fine-tuned LLM, RAG pipeline or broad production accuracy claim follows from this milestone.

---

[![Previous](https://img.shields.io/badge/Previous-API_Reference-475569?style=for-the-badge)](API_REFERENCE.md)
[![Home](https://img.shields.io/badge/README-475569?style=for-the-badge&logo=github)](../README.md)
[![Next](https://img.shields.io/badge/Next-Testing-2563EB?style=for-the-badge)](TESTING.md)
