# 05 · AI Architecture & Evaluation

<p align="center">
  <a href="API_REFERENCE.md"><img src="https://img.shields.io/badge/Previous%3A%20API%20Reference-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: API Reference"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="TESTING.md"><img src="https://img.shields.io/badge/Next%3A%20Testing-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Testing"></a>
</p>

This chapter explains how the platform uses AI to classify incidents, identify
recurring failure mechanisms, generate evidence-driven RCA and recommend operational
routing. It also records the experiments that were not accepted for baseline
runtime use.

> [!IMPORTANT]
> **Design principle:** Language models recommend and extract evidence.
> Deterministic validation, policy, human review and native ITSM controls
> determine what can be written. Model behavior, calibration metrics,
> regression-test results and native workflow demonstrations are separate forms
> of evidence. None of the measured results establishes production AI accuracy.

## Contents

<p align="left">
  <a href="#ai-capabilities-and-status"><img src="https://img.shields.io/badge/AI%20capabilities%20and%20status-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xMiAybDIuNSA3LjVMMjIgMTJsLTcuNSAyLjVMMTIgMjJsLTIuNS03LjVMMiAxMmw3LjUtMi41eiIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="AI capabilities and status"></a>
  &nbsp;
  <a href="#provider-orchestration"><img src="https://img.shields.io/badge/Provider%20orchestration-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjgiIHk9IjIiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMiIgeT0iMTYiIHdpZHRoPSI4IiBoZWlnaHQ9IjYiIHJ4PSIxIi8%2BPHJlY3QgeD0iMTQiIHk9IjE2IiB3aWR0aD0iOCIgaGVpZ2h0PSI2IiByeD0iMSIvPjxwYXRoIGQ9Ik0xMiA4djRINnY0IE0xMiAxMmg2djQiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Provider orchestration"></a>
  &nbsp;
  <a href="#embeddings-and-hybrid-detection"><img src="https://img.shields.io/badge/Embeddings%20and%20hybrid%20detection-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDUtMTAgNUwyIDh6IE0yIDEybDEwIDUgMTAtNSBNMiAxNmwxMCA1IDEwLTUiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Embeddings and hybrid detection"></a>
</p>

<p align="left">
  <a href="#causal-detection"><img src="https://img.shields.io/badge/Causal%20detection-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxjaXJjbGUgY3g9IjEwIiBjeT0iMTAiIHI9IjYiLz48cGF0aCBkPSJtMTUgMTUgNSA1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Causal detection"></a>
  &nbsp;
  <a href="#rca-and-duplication"><img src="https://img.shields.io/badge/RCA%20and%20duplication-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjMiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgcng9IjIiLz48cGF0aCBkPSJNOCA4aDggTTggMTJoNSBNOCAxNmwyIDIgNC00Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="RCA and duplication"></a>
  &nbsp;
  <a href="#multi-view-experiment"><img src="https://img.shields.io/badge/Multi-view%20experiment-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik05IDNoNiBNMTAgM3Y3bC02IDlhMSAxIDAgMCAwIDEgMmgxNGExIDEgMCAwIDAgMS0ybC02LTlWMyBNNyAxNWgxMCIvPjwvc3ZnPg%3D%3D&amp;logoColor=white" height="24" alt="Multi-view experiment"></a>
</p>

<p align="left">
  <a href="#evaluation-methodology"><img src="https://img.shields.io/badge/Evaluation%20methodology-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjQiIHk9IjQiIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgcng9IjIiLz48cGF0aCBkPSJNOCA5aDggTTggMTNoOCBNOCAxN2g1Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="24" alt="Evaluation methodology"></a>
  &nbsp;
  <a href="#measured-results"><img src="https://img.shields.io/badge/Measured%20results-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDN2MTdoMTcgTTggMTZ2LTUgTTEzIDE2VjcgTTE4IDE2VjQiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Measured results"></a>
  &nbsp;
  <a href="#limitations-and-next-experiments"><img src="https://img.shields.io/badge/Limitations%20and%20next%20experiments-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0xMiAzIDEwIDE4SDJ6IE0xMiAxMHY0IE0xMiAxN2guMDEiLz48L3N2Zz4%3D&amp;logoColor=white" height="24" alt="Limitations and next experiments"></a>
</p>

---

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

### Runtime selection and experimental boundary

```mermaid
flowchart TD
    A["Historical incident analysis"] --> Flag{"Causal detection enabled?"}
    Flag -->|"No (template default)"| E{"Embeddings enabled / usable?"}
    E -->|"Yes"| Hybrid["Resilient hybrid detection"]
    E -->|"No"| Det["Deterministic matching"]
    Hybrid -->|"Unavailable / failure"| Det
    Flag -->|"Yes"| Causal["Gemini causal detector"]
    Causal --> V["Evidence validation"]
    Hybrid --> V
    Det --> V
    V --> Out["Recurring pattern / RCA candidate"]

    Multi["Multi-view detector"] -. separate calibration .-> Gate["Independent acceptance gate"]
    Local["Ollama causal implementation"] -. separate evaluation .-> Gate

    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef model fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef policy fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef result fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class A entry
    class Hybrid,Det,Causal,Multi,Local model
    class Flag,E,Gate policy
    class V,Out result
```

The output represents a potential pattern or candidate; insufficient evidence can
prevent RCA or candidate progression. The separate experimental branches are not
automatically executed by the normal problem-analysis dependency.

---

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
    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef provider fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef output fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class Req entry
    class G,O,Rules provider
    class Valid,Map output
```

The diagram illustrates the verified Gemini-first incident configuration. Model adapters share a structured provider contract; the orchestrator attempts the available providers and passes a successful typed prediction to the application. Fallback is designed for availability, not an ensemble vote or a guarantee of correct predictions.

The demonstrated generation model choices were Gemini `gemini-2.5-flash` and
Ollama `qwen2.5:3b`. These are development choices, not a claim about the
latest supported model versions. Configuration, API errors, quotas, latency and
local compute capability can affect availability.

| Model in the captured project configuration or calibration | Use |
| --- | --- |
| Gemini `gemini-2.5-flash` | Generation; incident prediction and causal experiments |
| Ollama `qwen2.5:3b` | Local generation provider |
| Ollama `nomic-embed-text` | Local semantic embedding |
| Gemini `gemini-embedding-001` | Optional cloud embedding; used in the captured calibration |
| Deterministic rule engine | Structured rule-based fallback, not a learned model |

Generation models produce typed recommendations or extracted evidence. Embedding
models produce vectors for similarity comparisons. A high similarity score is
not a prediction of operational correctness.

### Different AI chains have different behavior

| Use case | Provider selection |
| --- | --- |
| Incident classification | Configured primary/fallback generation providers and deterministic rule engine |
| Embeddings | Available configured embedding providers; optional Gemini cloud embeddings, with order determined by factory/configuration |
| RCA | Optional Gemini RCA, available Ollama RCA, rule-based RCA fallback |
| Experimental causal grouping | Current dependency explicitly selects causal detector with Ollama fallback disabled |
| Duplicate relevance | Optional AI review of eligible residual comparisons, after deterministic screening |

Do not infer causal fallback from the incident classification chain. Inspect
[AI dependencies](../app/api/dependencies/ai.py),
[Problem dependencies](../app/api/dependencies/problem.py),
[AI factory](../app/infrastructure/ai/factory.py),
[embedding factory](../app/infrastructure/ai/embedding_factory.py),
[RCA factory](../app/infrastructure/ai/rca_factory.py) and
[causal factory](../app/infrastructure/ai/causal_factory.py).

### Configuration and data-processing boundary

| Configuration | Role |
| --- | --- |
| `DEFAULT_AI_PROVIDER` | Configured incident generation provider |
| `GEMINI_MODEL`, `OLLAMA_MODEL` | Generation model names |
| `EMBEDDING_ENABLED` | Enables the semantic/hybrid analysis path when selected |
| `OLLAMA_EMBEDDING_MODEL` | Configured local embedding model |
| `GEMINI_EMBEDDING_ENABLED`, `GEMINI_EMBEDDING_MODEL` | Explicit optional cloud embedding configuration |
| `GEMINI_RCA_ENABLED` | Optional Gemini RCA configuration |
| `PROBLEM_CAUSAL_DETECTION_ENABLED` | Explicit selection of the experimental causal detector |

The current dependency selects Gemini causal detection with Ollama causal fallback
disabled when the causal feature is enabled, independently of incident provider
failover. Enabling a cloud provider may send relevant incident text to that
provider; only process authorized information and keep credentials outside the
repository. See [Setup Guide](SETUP_GUIDE.md) and
[environment template](../.env.example) for configuration.

---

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
    classDef data fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef algo fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef valid fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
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

The scoring contract handles missing/comparable evidence and includes separate
conflict and eligibility checks. It is not a probability of shared root cause.
A high score alone does not establish a cluster. The captured hybrid threshold
was 0.65, with model-specific semantic thresholds:

| Provider/model | Candidate threshold | Strong similarity threshold |
| --- | ---: | ---: |
| Ollama / nomic-embed-text | 0.60 | 0.75 |
| Gemini / gemini-embedding-001 | 0.85 | 0.90 |

Pairwise compatibility and conservative cluster formation avoid simple transitive chaining in which A resembles B, B resembles C, but A and C describe different mechanisms. Filtering by minimum support adds another guard. With embeddings unavailable, the resilient detector can degrade to deterministic matching rather than treating missing vectors as proof of similarity.

The deterministic fallback is explainable for matching text, but can miss
paraphrases. Conversely, lexical, semantic or metadata conflict can split genuinely
related incidents with diverse descriptions or sparse fields.

### Why pair acceptance is not cluster acceptance

```mermaid
flowchart LR
    A["Incident A"] ---|"Comparable"| B["Incident B"]
    B ---|"Comparable"| C["Incident C"]
    A -.-|"Incompatible or weak evidence"| C

    classDef node fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    class A,B,C node
```

This illustrative case shows why accepting A–B and B–C does not prove A–C.
Conservative clustering checks pair compatibility and minimum support rather
than blindly merging connected pairs. The trade-off is that a single incompatible
or missing link can also contribute to fragmented genuine groups.

Relevant modules: [incident text builder](../app/application/problem/incident_text_builder.py), [semantic similarity](../app/application/problem/semantic_similarity.py), [hybrid similarity](../app/application/problem/hybrid_similarity.py), [conflict detector](../app/application/problem/incident_conflict_detector.py), [hybrid detector](../app/application/problem/hybrid_pattern_detector.py), [resilient detector](../app/application/problem/resilient_pattern_detector.py).

---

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
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef check fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef ok fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Inc,Extract,Group,Check,Bound core
    class Contract,Status,Threshold check
    class Candidate ok
    class Reject,Unknown stop
```

Evidence extraction records an explicit cause or insufficient-evidence status.
A claimed cause must carry a cause statement/signature and supporting quotes.
The validator checks incident identity, permitted source fields, quoted text
against original record content, duplicate keys, quote constraints and consistency
between resolution actions and evidence. It does not invent missing observations.

| Evidence type | Role in causal analysis |
| --- | --- |
| Symptom | Describes the observed failure, but alone may not identify the cause |
| Documented mechanism | Specifies what historical notes say caused the failure |
| Resolution action | Describes mitigation or intervention; not automatically a root cause |
| Supporting quote | Binds the claim to a permitted original incident field |
| Insufficient evidence | Keeps unsupported causal claims out of confident grouping |

For example, two inventory timeouts may originate from stale DNS caching or
database connection exhaustion. Similar wording does not justify treating them
as a single causal mechanism. Causal grouping attempts to distinguish those
cases using the available documented evidence.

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

---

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
    classDef task fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef warn fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef pass fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    class Evidence,RCA,Verify,Duplicate task
    class Decision,Review warn
    class Snapshot pass
    class Block stop
```

Only residual comparisons eligible for review can reach snapshot submission.
Blocking integrity or association evidence does not become safe merely because
an AI model judges descriptions distinct.

| Pipeline output | Operational responsibility |
| --- | --- |
| Detected group | A proposed set of recurring incident evidence |
| RCA result | Documents supported cause / outcome, evidence, workaround and recommended fix |
| Duplicate decision | Screens conflicts and possible existing Problems |
| Reviewed snapshot | Exact validated candidate approved by a distinct authorized reviewer |
| Routing result | Verified group/severity recommendation and eligible assignment |
| Native technical resolution | Human-managed ServiceNow process, outside the model's authority |

The RCA pipeline preserves outcome/status information, root cause and cause notes, evidence identifiers, workaround, recommendation and confidence. A confidence field is a model/application estimate, not an empirically calibrated likelihood of technical truth.

Existing Problem comparisons can examine symptoms, cause notes, infrastructure
references, native state and existing associations. Semantic and AI relevance
layers can reduce or flag ambiguity but do not replace conservative policy.
Human reviewers inspect residual evidence and accept the snapshot before
execution.

Relevant modules: [RCA orchestrator](../app/application/problem/rca_orchestrator.py),
[RCA evidence](../app/application/problem/rca_evidence.py),
[duplicate detector](../app/application/problem/duplicate_detector.py),
[duplicate relevance](../app/application/problem/duplicate_relevance.py),
[creation contract](../app/application/problem/creation_contract.py),
[routing service](../app/application/problem/routing_service.py). See
[Workflows](WORKFLOWS.md) for review, execution and routing semantics.

---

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
    classDef view fill:#E0E7FF,stroke:#4F46E5,color:#1E1B4B,stroke-width:2px
    classDef result fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class I,C,R,M,CE,RE,Conflict,Pair,Cluster view
    class Metrics result
```

Files: [multi_view_similarity.py](../app/application/problem/multi_view_similarity.py), [multi_view_pattern_detector.py](../app/application/problem/multi_view_pattern_detector.py), [calibrate_multi_view_similarity.py](../tests/calibrate_multi_view_similarity.py).

> [!WARNING]
> **Runtime status:** Not wired into the normal detector dependency. Passing
> its unit tests does not mean the provider calibration passed. Both providers
> failed the evaluated acceptance criteria, so the experiment was not promoted
> as the default path.

Separating the views is a useful architectural hypothesis, but the observed
results show that this change alone did not resolve the false-positive and
cluster-recovery trade-offs. See the measured results below.

---

## Evaluation methodology

### Use separate evidence levels

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| Unit tests with deterministic/synthetic fixtures | Implemented rules, parser behavior and edge cases | Real-world model accuracy |
| Live model calibration on labeled synthetic data | Observed behavior on that corpus and model configuration | Generalization to future production data |
| Integrated PDI scenario | Actual API, ServiceNow and lifecycle integration for an exercised case | Production infrastructure remediation or population-wide accuracy |

### Evaluation pipeline

```mermaid
flowchart TD
    D["Labeled synthetic incident corpus"] --> T["Training split"]
    D --> H["Separate holdout split"]
    H --> S["Sparse-metadata stress test"]
    T --> Grid["Search model-specific thresholds"]
    Grid --> Freeze["Select training configuration"]
    Freeze --> P["Evaluate pair decisions"]
    H --> P
    S --> P
    P --> G["Evaluate recovered clusters"]
    G --> Gate{"Acceptance criteria met?"}
    Gate -->|"No"| Keep["Keep experimental and document failures"]
    Gate -->|"Yes"| Next["Candidate for further independent validation"]

    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#172554,stroke-width:2px
    classDef model fill:#F3E8FF,stroke:#9333EA,color:#581C87,stroke-width:2px
    classDef policy fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef blocked fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
    classDef good fill:#D1FAE5,stroke:#059669,color:#064E3B,stroke-width:2px
    class D,T,H,S entry
    class Grid,Freeze,P,G model
    class Gate policy
    class Keep blocked
    class Next good
```

The training split informs threshold selection. The holdout and its sparse
variant diagnose generalization to separately labeled synthetic mechanisms,
not independent real-world production performance. Even a successful acceptance
gate would require additional evaluation before deployment.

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

In this setting unrelated pairs dominate the dataset, making accuracy alone
misleading. Predicting every pair as unrelated would achieve 91.43% training
accuracy (1,120/1,225 pairs) and 85.51% holdout accuracy (236/276 pairs), yet
would detect none of the related pairs. Positive-class recall and meaningful
cluster recovery are therefore important.

Cluster evaluation additionally counts pure and mixed groups, missed recurring
incidents and incorrectly clustered independent incidents. A pure cluster
contains incidents from the same labeled group; it need not contain every
incident belonging to that group. Pairwise acceptance, group purity and complete
cluster recovery are not the same outcome.

### Datasets and reproducibility

The captured multi-view calibration used labeled synthetic training and holdout
datasets, with a sparse-metadata version of the holdout.

| Split | Incidents | Related pairs | Unrelated pairs | Total pairs | Expected groups |
| --- | ---: | ---: | ---: | ---: | ---: |
| Training | 50 | 105 | 1,120 | 1,225 | 7 |
| Holdout | 24 | 40 | 236 | 276 | 4 |
| Sparse metadata | 24 | 40 | 236 | 276 | 4 |

For n incidents the total unordered pairs are n(n−1)/2. Sparse-metadata
validation preserves labeled relationships while making contextual evidence less
complete. It is a stress-test version of the holdout, not an additional independent
sample.

The calibration attempted model-specific threshold combinations and compared the evaluated logic with the actual detector. Other scripts are included for semantic, hybrid and duplicate matching experiments.

```powershell
python tests/calibrate_semantic_similarity.py
python tests/calibrate_hybrid_similarity.py
python tests/calibrate_multi_view_similarity.py
python tests/calibrate_problem_duplicate_similarity.py
```

Run from the repository root with configured provider models. Inspect each
script before use, especially its data sources, API calls, environment
requirements and arguments. Live calibration may require model availability,
network access and paid API quota; never process unauthorized production
incident text.

The scripts are [semantic calibration](../tests/calibrate_semantic_similarity.py),
[hybrid calibration](../tests/calibrate_hybrid_similarity.py),
[multi-view calibration](../tests/calibrate_multi_view_similarity.py) and
[duplicate similarity calibration](../tests/calibrate_problem_duplicate_similarity.py).

Record the model identifier, provider settings, thresholds, split identity,
acceptance criteria, counts of failed/incomplete calls and exact results for
each rerun. A provider failure must remain an incomplete experiment, not a
fabricated score.

---

## Measured results

### Multi-view calibration — 19 December 2026

These are observed historical results from the supplied December 19 calibration
output, not new executions or projected performance. The two embedding providers
were evaluated separately. Each evaluated 936 training configurations with zero
accepted, then evaluated its selected training configuration on holdout and
sparse metadata.

| Provider/model | Training configurations evaluated | Accepted | Overall acceptance |
| --- | ---: | ---: | --- |
| Gemini / `gemini-embedding-001` | 936 | 0 | FAILED |
| Ollama / `nomic-embed-text` | 936 | 0 | FAILED |

Across the two providers, 1,872 threshold configurations were tested; no
configuration passed training acceptance. The selected configurations below are
diagnostic, not recommended production thresholds.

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

### Cluster recovery

| Split | Gemini pure groups / expected | Gemini missed recurring incidents | Ollama pure groups / expected | Ollama missed recurring incidents |
| --- | ---: | ---: | ---: | ---: |
| Training | 2/7 | 32 | 6/7 | 6 |
| Holdout | 0/4 | 20 | 3/4 | 5 |
| Sparse | 0/4 | 20 | 0/4 | 20 |

Both providers' captured cluster results had zero mixed clusters and zero
incorrectly clustered independent incidents for the selected evaluations.
A zero mixed-cluster count does not mean the approach succeeded: it can also
occur when no groups are formed.

```mermaid
xychart-beta
    title "Pure groups recovered on holdout (out of 4)"
    x-axis ["Gemini holdout", "Ollama holdout", "Gemini sparse", "Ollama sparse"]
    y-axis "Groups" 0 --> 4
    bar [0, 3, 0, 0]
```

### Interpretation

| Observation | Engineering implication |
| --- | --- |
| Gemini training precision 96.08%, recall 46.67% | Conservative pair decisions missed much of the positive evidence |
| Ollama holdout recall 97.50%, 14 false positives | High recall did not eliminate erroneous pair matches |
| Gemini holdout F1 57.14% → sparse F1 40.00% | Decline of 17.14 percentage points |
| Ollama holdout F1 83.87% → sparse F1 50.00% | Decline of 33.87 percentage points |
| No pure groups on either sparse evaluation | Metadata degradation is an unresolved cluster-recovery problem |

Both providers reported FAILED overall acceptance. The logs also reported
actual detector equivalence as verified for the selected evaluations, meaning
the calibration logic was compared with the detector—not that the detector
met acceptance criteria. No production configuration was changed and no
ServiceNow records were read or modified by this calibration.

### Causal grouping experiments — 19 December 2026

The captured causal benchmark required precision of at least 95%, recall of at
least 80%, zero mixed clusters and zero incorrectly clustered independent
incidents. The logs identify `gemini-2.5-flash` as the configured causal
evidence model. Initial and updated runs were separate live observations, not
a controlled repeated-run ablation.

| Run | Split | TP | FP | FN | TN | Precision | Recall | F1 | Benchmark |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Initial | Training | 90 | 0 | 15 | 1,120 | 100% | 85.71% | 92.31% | PASS |
| Initial | Holdout | 20 | 0 | 20 | 236 | 100% | 50.00% | 66.67% | FAIL |
| Initial | Sparse | 20 | 0 | 20 | 236 | 100% | 50.00% | 66.67% | FAIL |
| Bounded recovery | Training | 80 | 0 | 25 | 1,120 | 100% | 76.19% | 86.49% | FAIL |
| Bounded recovery | Holdout | 40 | 0 | 0 | 236 | 100% | 100% | 100% | PASS |
| Bounded recovery | Sparse | — | — | — | — | — | — | — | INCOMPLETE |

| Run | Training pure groups / expected | Holdout pure groups / expected | Sparse pure groups / expected |
| --- | ---: | ---: | ---: |
| Initial | 7/7 | 2/4 | 2/4 |
| Bounded recovery | 6/7 | 4/4 | Not completed |

All completed causal evaluations recorded zero mixed clusters and zero
incorrectly clustered independent incidents. The initial training run still
missed three recurring incidents despite detecting all seven pure groups.
The updated training run missed eight recurring incidents.

The updated 24-incident holdout achieved exact pair and four-group recovery in
that particular run. Training recall fell below the 80% target, however, and
the updated sparse run stopped during evidence extraction with a recorded
HTTP 429 quota/resource-exhaustion error. No sparse score is available for
that run, so it must not be represented as zero or as a successful evaluation.

> [!IMPORTANT]
> The updated holdout result is a promising observation on **24 synthetic
> incidents**, not a complete acceptance pass, proof that the recovery changes
> caused the improvement, or 100% production AI accuracy.

### End-to-end PDI case — 23 December 2026

Five resolved incidents exhibited inventory synchronization timeouts with a common documented stale DNS-cache mechanism. They were linked to PRB0040003 and routed to Network Support rather than inheriting a majority Application Support assignment. The result demonstrates data flow, approval, native association and routing in one lab scenario.

The record was closed through a simulated human workflow. No actual
infrastructure remediation was performed.

| Demonstrated integration behavior | Evidence |
| --- | --- |
| Recurring evidence | Five eligible incidents, common documented stale DNS cache |
| Native Problem | `PRB0040003` |
| Native associations | Five verified supporting incident links |
| Cause-directed routing | Network Support instead of majority Application Support ownership |
| Closure | Human-managed, explicitly simulated lifecycle |

See [Workflows](WORKFLOWS.md) for the associated native ServiceNow evidence.
The scenario evaluates a single documented mechanism and integration path, not
population-wide causal accuracy.

### Regression evidence

The 25 December 2026 recorded test suite passed 1,619 tests and 147 subtests, including
35 focused routing tests and 12 approval decision email tests (included in the main count). This validates the
exercised software contracts and scenarios, not an AI accuracy percentage.

| Relevant regression scope | Source |
| --- | --- |
| Evidence contract and causal grouping | [test_causal_evidence.py](../tests/test_causal_evidence.py), [test_causal_pattern_detector.py](../tests/test_causal_pattern_detector.py) |
| Cloud/local causal providers | [test_gemini_causal_providers.py](../tests/test_gemini_causal_providers.py), [test_ollama_causal_provider.py](../tests/test_ollama_causal_provider.py) |
| Experimental multi-view behavior | [test_multi_view_similarity.py](../tests/test_multi_view_similarity.py), [test_multi_view_pattern_detector.py](../tests/test_multi_view_pattern_detector.py) |
| Hybrid matching and resilience | [test_hybrid_pattern_detector.py](../tests/test_hybrid_pattern_detector.py), [test_resilient_pattern_detector.py](../tests/test_resilient_pattern_detector.py) |
| Native cause-based routing | [test_problem_routing_service.py](../tests/test_problem_routing_service.py) |

See [Testing](TESTING.md) for the complete regression snapshot and the
distinction between unit tests, provider calibration and PDI validation.

---

## Limitations and next experiments

1. Gather independently labeled diverse historical cases with authorized, redacted evidence.
2. Freeze model/version, thresholds and evaluation criteria before holdout evaluation.
3. Measure per-mechanism precision, recall, cluster purity, missed groups, latency and cost.
4. Compare symptom-only, hybrid, multi-view and causal variants on the same data.
5. Measure performance with inconsistent metadata, partial close notes and missing cause evidence.
6. Test provider failures, malformed output and prompt-like text in incident content; preserve fail-closed safeguards.
7. Only consider promoting experimental detectors after repeatable independent acceptance.

### Promotion criteria for future work

Before replacing the standard runtime detector, require independently labeled,
authorized data; a fixed acceptance policy; reproducible repeated runs; passing
holdout and sparse-metadata evaluations; acceptable latency and cost; and
regression coverage for negative cases. Preserve conservative review and native
write safeguards even when a model achieves strong benchmark results.

No automatic remediation, retrained classifier, fine-tuned LLM, RAG pipeline
or broad production accuracy claim follows from this milestone.

Continue to [Testing](TESTING.md) for software verification and failure-recovery
coverage; consult [Design Decisions](DESIGN_DECISIONS.md) for architectural
trade-offs and known limitations.

---

<p align="center">
  <a href="API_REFERENCE.md"><img src="https://img.shields.io/badge/Previous%3A%20API%20Reference-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0yMCAxMkg1IE0xMSA2bC02IDYgNiA2Ii8%2BPC9zdmc%2B&amp;logoColor=white" height="28" alt="Previous: API Reference"></a>
  &nbsp;
  <a href="../README.md"><img src="https://img.shields.io/badge/Home-475569?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Im0zIDEwIDktNyA5IDcgTTUgOXYxMmgxNFY5IE0xMCAyMXYtN2g0djciLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Home"></a>
  &nbsp;
  <a href="TESTING.md"><img src="https://img.shields.io/badge/Next%3A%20Testing-2563EB?style=flat&amp;logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik00IDEyaDE1IE0xMyA2bDYgNi02IDYiLz48L3N2Zz4%3D&amp;logoColor=white" height="28" alt="Next: Testing"></a>
</p>
