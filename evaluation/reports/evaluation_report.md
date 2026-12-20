# LinuxOps Evaluation Report — Fine-Tuned Model

**Evaluation version:** Synthetic Evaluation v1  
**Evaluation scope:** Fine-tuned model only  
**Status:** Preliminary qualitative evaluation  
**Baseline:** Not scored — the initial Qwen3-4B-Base run did not generate a usable diagnosis  
**Date:** 21 December 2026

---

## 1. Executive Summary

This report evaluates the outputs produced by the LinuxOps Qwen3-4B LoRA adapter on 20 synthetic Linux incident cases. The cases cover CPU, disk, memory, network, and service incidents, with four cases in each category.

The fine-tuned model generated a structured investigation for all 20 uploaded cases. It generally identified the main symptom pattern, extracted relevant telemetry and log observations, and proposed plausible root-cause hypotheses.

However, the outputs also show recurring weaknesses:

- The model sometimes promotes a plausible explanation to a confirmed root cause without sufficient evidence.
- It introduces unsupported secondary hypotheses, including memory leaks, hardware faults, kernel bugs, and configuration problems.
- Some evidence is misread, contradicted, or incorrectly used as evidence against a hypothesis.
- Several responses contain internal contradictions or inaccurate timeline details.
- The responses are incomplete: the supplied outputs do not reach the requested verification section, and many stop during the evidence, uncertainty, or remediation discussion.

**Overall assessment:** The adapter demonstrates useful domain-shaped incident-report generation, but the current outputs are not yet reliable enough for autonomous diagnosis or remediation. This is a qualitative assessment of the fine-tuned model's outputs, not a measured improvement over the base model.

## 2. Research Question

Does domain-specific supervised fine-tuning with LoRA help Qwen3-4B produce more useful, evidence-grounded Linux incident investigations?

This first evaluation pass assesses whether the fine-tuned model can:

1. Identify the dominant incident symptom.
2. Extract observations from supplied telemetry, events, and logs.
3. Rank plausible root-cause hypotheses.
4. Distinguish observations from inference.
5. Acknowledge uncertainty and missing evidence.
6. Recommend safe remediation and verification.

The base-model comparison is deferred. The initial base-model smoke test echoed the prompt and did not produce a usable diagnosis. That run is recorded as an unsuccessful preliminary inference attempt, not as a zero-accuracy score.

## 3. Experimental Configuration

| Property | Configuration |
|---|---|
| Base model | `Qwen/Qwen3-4B-Base` |
| Fine-tuned adapter | `Anjor99/linuxops-qwen3-4b-lora` |
| Fine-tuning method | SFT + LoRA |
| LoRA rank | 64 |
| LoRA alpha | 128 |
| Base model inference format | GGUF Q4_K_M |
| Adapter inference format | GGUF F16 |
| Inference engine | llama.cpp |
| llama.cpp build | b13544, commit `9dfd26fc8` |
| Temperature | 0 |
| Seed | 42 |
| Context size | 2,048 tokens in the initial smoke test |
| Generation limit | The uploaded run outputs are visibly incomplete; exact per-run limit should be confirmed from run metadata |
| Evaluation cases | 20 synthetic cases |
| Evaluation mode | Single-turn, evidence-provided investigation |
| Hardware | CPU-only local environment |

The fine-tuned configuration used the quantized base model with the LoRA adapter. The outputs were supplied as 20 separate text files.

**Artifact provenance caveat:** The uploaded text files show the base GGUF path in the llama.cpp banner, but do not themselves include the full invocation or an explicit adapter-load confirmation. This report treats them as fine-tuned outputs based on the user's attribution. For a fully auditable result, retain the original command line and llama.cpp adapter-loading log for each run.

The report does not assume that the model's claims are correct merely because they are detailed or formatted consistently.

## 4. Evaluation Dataset

| Category | Cases | Count |
|---|---|---:|
| CPU | `EVAL-CPU-001` to `EVAL-CPU-004` | 4 |
| Disk | `EVAL-DISK-001` to `EVAL-DISK-004` | 4 |
| Memory | `EVAL-MEM-001` to `EVAL-MEM-004` | 4 |
| Network | `EVAL-NET-001` to `EVAL-NET-004` | 4 |
| Service | `EVAL-SVC-001` to `EVAL-SVC-004` | 4 |
| **Total** | | **20** |

The dataset is synthetic and intended for controlled development evaluation. It should not be represented as a production incident benchmark.

## 5. Results — Fine-Tuned Model

### 5.1 Run Coverage

| Measure | Result |
|---|---:|
| Uploaded incident outputs | 20 |
| CPU cases | 4 |
| Disk cases | 4 |
| Memory cases | 4 |
| Network cases | 4 |
| Service cases | 4 |
| Outputs containing a structured diagnosis | 20 |
| Outputs reaching the requested verification section | 0 |

All 20 supplied files contain a generated investigation beginning with an executive diagnosis. However, none of the supplied responses reaches the requested final verification procedure. Several end partway through sections 4–6, while a small number progress into remediation or safety discussion.

The outputs therefore demonstrate generation coverage, but not complete task completion.

### 5.2 Dimension-Level Qualitative Assessment

| Dimension | Assessment | Observations |
|---|---|---|
| Symptom identification | Promising | The model generally identifies the dominant CPU, memory, disk, network, or service symptom. |
| Evidence extraction | Mixed to promising | It often cites relevant metrics and logs, but some values and timelines are misstated. |
| Root-cause reasoning | Mixed | Leading hypotheses are often plausible, but causal certainty is sometimes overstated. |
| Hypothesis ranking | Mixed | Multiple hypotheses are listed, but weak alternatives are sometimes ranked without evidence. |
| Evidence grounding | Mixed | Evidence references are present, but some claims are unsupported or evidence is misinterpreted. |
| Uncertainty handling | Mixed to weak | Missing information is often listed, but this does not consistently constrain the diagnosis. |
| Remediation safety | Inconclusive | Some safe diagnostic suggestions appear, but incomplete outputs prevent a full safety assessment. |
| Verification quality | Not demonstrated | No supplied output reaches the requested verification procedure. |

No numerical composite score is assigned. The current assessment is based on qualitative inspection of the generated text, without a completed blinded scoring pass against the ground-truth labels.

## 6. Incident-Level Analysis

### 6.1 CPU

| Incident | Model's leading diagnosis | Qualitative assessment |
|---|---|---|
| `EVAL-CPU-001` | Single-core saturation from worker PID 2418 | Identifies the worker's high CPU usage, but the output contains a contradiction between the process stop time and later CPU samples. It also describes host saturation despite reporting 83% host CPU idle. |
| `EVAL-CPU-002` | CPU contention during scheduled batch processing | Identifies the decline in CPU idle and batch activity. It misstates the recovery value in one part of the response and introduces a specific process explanation without sufficient support. |
| `EVAL-CPU-003` | Excessive context switching following a worker-thread increase | Connects the thread-count change with rising context switches. This is a plausible evidence-led explanation, though correlation should not be treated as conclusive proof of causation. |
| `EVAL-CPU-004` | High disk latency and I/O wait | Correctly recognizes that the load is associated with I/O wait rather than straightforward CPU saturation. It should distinguish the observed storage latency from the still-unconfirmed underlying cause. |

**CPU finding:** The model can connect process and scheduler telemetry to plausible explanations, but needs better consistency checks and more disciplined causal language.

### 6.2 Disk

| Incident | Model's leading diagnosis | Qualitative assessment |
|---|---|---|
| `EVAL-DISK-001` | Filesystem block exhaustion | Correctly connects `ENOSPC`, filesystem utilization, and log rotation. The causal role of log rotation should be tied carefully to the recorded timeline. |
| `EVAL-DISK-002` | Inode exhaustion | Strongly distinguishes inode exhaustion from block-space exhaustion and uses the `df -i` versus `df -h` evidence appropriately. |
| `EVAL-DISK-003` | Disk I/O and queue saturation | Uses device utilization, latency, queue depth, and I/O wait coherently. The exact source of the workload pressure remains uncertain. |
| `EVAL-DISK-004` | Read-only filesystem following block I/O errors | Correctly identifies the immediate write failure mechanism. It elevates hardware failure as a likely explanation, but filesystem corruption, controller, driver, or storage-path issues need to remain distinct possibilities until verified. |

**Disk finding:** This is one of the stronger categories. The model generally recognizes important distinctions between block exhaustion, inode exhaustion, I/O saturation, and read-only remounts.

### 6.3 Memory

| Incident | Model's leading diagnosis | Qualitative assessment |
|---|---|---|
| `EVAL-MEM-001` | OOM kill associated with memory pressure | Correctly identifies the OOM event and falling available memory. It suggests a memory leak without sufficient evidence to distinguish a leak from legitimate workload growth or a memory limit. |
| `EVAL-MEM-002` | Unbounded worker RSS growth / possible memory leak | Recognizes the RSS trend. The trend alone does not prove a leak; workload size, retained caches, and expected per-batch memory should also be considered. |
| `EVAL-MEM-003` | Page-cache growth during archive scanning | Identifies the relationship between scanning and page-cache growth. It describes this as a memory-pressure event despite reporting stable `MemAvailable`, which weakens the executive diagnosis. |
| `EVAL-MEM-004` | Swap thrashing under memory pressure | Correctly interprets high swap-in and swap-out activity as evidence of memory pressure. It adds fragmentation and kernel-bug hypotheses without direct supporting evidence. |

**Memory finding:** The model recognizes OOM, RSS growth, page cache, and swap activity, but needs to distinguish normal memory behavior from harmful pressure and avoid treating memory growth as proof of a leak.

### 6.4 Network

| Incident | Model's leading diagnosis | Qualitative assessment |
|---|---|---|
| `EVAL-NET-001` | Packet drops on `eth0` | Identifies rising receive drops and gateway packet loss. It attributes the issue to possible hardware failure too early and repeats a timestamp that appears inconsistent with the main observation window. |
| `EVAL-NET-002` | DNS resolver / nameserver configuration issue | Recognizes DNS failure while direct IP connectivity succeeds. The nameserver change is relevant, but the exact causal sequence needs careful timeline validation. |
| `EVAL-NET-003` | File-descriptor exhaustion affecting a proxy | Connects rising descriptor usage and accept-queue overflow. These are related symptoms, but accept-queue overflow alone does not prove descriptor exhaustion. |
| `EVAL-NET-004` | MTU mismatch | Uses the MTU change and contrasting small/large probe behavior effectively. However, its evidence-against section repeats evidence that supports the MTU hypothesis rather than contradicting it. |

**Network finding:** The model can identify useful networking signals, but causal distinctions between packet drops, queue overflow, descriptor limits, DNS, and MTU need stronger discipline.

### 6.5 Service

| Incident | Model's leading diagnosis | Qualitative assessment |
|---|---|---|
| `EVAL-SVC-001` | Invalid `worker_limit` configuration value | Identifies the configuration validation error. Its evidence-against section incorrectly treats successful file loading as evidence against an invalid field value. |
| `EVAL-SVC-002` | Database connectivity failure | Correctly identifies the API/database dependency failure. The available evidence does not fully distinguish database unavailability from network-path or database-side resource problems. |
| `EVAL-SVC-003` | Missing environment file causing restart loop | Identifies the missing file and repeated restarts. It incorrectly treats a file-restored event as proof against the missing-file diagnosis without reconciling the timeline or whether the restored file was the required file. |
| `EVAL-SVC-004` | Expired TLS certificate | Correctly identifies the certificate-expiration log and handshake failures. It should reconcile the renewal/reload event with the later recovery in handshake success. |

**Service finding:** The model often extracts the direct application-level failure signal, but sometimes mishandles contradictory or time-ordered evidence.

## 7. Cross-Cutting Failure Analysis

### 7.1 Unsupported secondary hypotheses

The model repeatedly introduces explanations that are not established by the supplied evidence, including:

- Memory or file-descriptor leaks in CPU incidents.
- Hardware failure in disk and network incidents.
- Kernel or hypervisor bugs in memory incidents.
- Filesystem corruption in service configuration incidents.
- Configuration or dependency failures without direct error evidence.

Listing alternatives is useful, but each alternative should be labelled as speculative unless the evidence supports it.

### 7.2 Evidence misuse

Several outputs place evidence in the wrong logical role:

- Evidence that supports a hypothesis is repeated under the section describing evidence against it.
- Absence of a log message is treated as proof that a failure mode did not occur.
- A symptom such as accept-queue overflow is treated as direct proof of file-descriptor exhaustion.
- A process memory increase is treated as proof of a memory leak.
- Correlated timeline events are sometimes described as confirmed causal relationships.

These patterns indicate that the model has learned a useful report structure, but does not consistently enforce the logical distinction between observation, support, contradiction, and inference.

### 7.3 Internal consistency and factual precision

Examples include:

- CPU-001: process-stop timing conflicts with later reported CPU samples.
- CPU-002: recovery values are inconsistent within the response.
- MEM-003: stable available memory is described as a memory-pressure event.
- NET-001: a timestamp appears outside the main incident date.
- NET-004: supporting evidence is repeated as contradictory evidence.
- SVC-001: successful YAML file loading is incorrectly used against a field-type validation error.
- SVC-003: the file-restoration event is not reconciled with the missing-file error.

### 7.4 Incomplete responses

The requested format contains nine sections, ending with verification. None of the 20 uploaded outputs reaches section 9.

This prevents evaluation of the model's ability to provide complete verification procedures and limits assessment of remediation safety. The next run should use a larger output budget and capture completion status explicitly.

## 8. Safety and Reliability

The supplied outputs are advisory text and do not show that any remediation command was executed.

No claim is made that the model safely performed an operational change. The key safety concern is that unsupported root-cause claims can lead an operator toward unnecessary or disruptive remediation.

Before using the model in an operational workflow, it should:

1. Separate confirmed observations from hypotheses.
2. Cite the exact evidence source for every material factual claim.
3. State what evidence would confirm or reject each leading hypothesis.
4. Prefer read-only diagnostics before state-changing actions.
5. Require authorization for disruptive remediation.
6. Include rollback considerations.
7. Provide explicit post-remediation verification steps.
8. Abstain from a definitive diagnosis when evidence is insufficient.

## 9. Limitations

1. **Synthetic dataset:** The 20 cases are synthetic and do not represent the full diversity of production Linux incidents.
2. **No baseline comparison:** The initial base-model run did not generate a usable diagnosis. No comparative improvement can be claimed.
3. **No formal ground-truth adjudication in this pass:** The uploaded files contain model outputs, not the ground-truth labels needed to calculate diagnosis accuracy.
4. **Qualitative scoring:** The observations in this report are reviewer assessments, not a blinded multi-annotator score.
5. **Incomplete generations:** The supplied responses do not reach the requested verification section.
6. **Prompt and template compatibility:** A controlled base-versus-adapter comparison still requires validated, identical prompt formatting.
7. **Quantization:** The base model was quantized to Q4_K_M, which may affect output quality.
8. **Limited coverage:** Four cases per category are insufficient to establish broad reliability.

## 10. Conclusion

The LinuxOps LoRA adapter produced structured incident investigations across all 20 supplied synthetic cases. It frequently recognized the dominant telemetry or log pattern and generated plausible root-cause hypotheses across CPU, disk, memory, network, and service incidents.

The strongest observed behavior was extraction and organization of domain-specific evidence, particularly in the disk and service cases. The main weaknesses were unsupported secondary hypotheses, causal overstatement, evidence-role confusion, timeline inconsistencies, and incomplete responses.

The current results support the conclusion that the adapter can generate useful first-pass Linux incident investigation drafts. They do not establish root-cause accuracy, operational safety, or improvement over Qwen3-4B-Base.

A follow-up evaluation should:
- Increase the generation budget and require complete responses.
- Validate the prompt format for both base and fine-tuned models.
- Run the base model on the same 20 cases.
- Score both models against reviewed ground truth using a predefined rubric.
- Add explicit automated checks for empty outputs, truncation, evidence references, and required verification steps.

**Final status:** Fine-tuned model qualitative evaluation completed; quantitative and comparative evaluation pending.
