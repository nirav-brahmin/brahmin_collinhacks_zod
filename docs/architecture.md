# Architecture

```mermaid
flowchart LR
    CLI["python -m factory run"] --> REPO["repo.py<br/>clone + pin base commit"]
    REPO --> BASE["precheck.build_baseline<br/>3x full suite → 2649 stable tests"]
    BASE --> AN["analyze.py<br/>public API surface"]
    AN --> ID["ideate (LLM)<br/>12 candidates × 6 categories"]
    ID --> NOV["novelty gate<br/>git grep base / v4.6.7 / main"]
    NOV --> SEL["select<br/>1 per category + backups"]
    SEL --> GEN["generate (LLM)<br/>instruction + find/replace edits + vitest"]
    GEN --> PRE["pre-check (Docker, --network none)<br/>nop: features fail · oracle: all pass"]
    PRE -- "fail: errors fed back (≤3)" --> GEN
    PRE --> PKG["package.py<br/>Harbor 0.25 task folder"]
    PKG --> HB["validate.py<br/>harbor run -a nop / -a oracle"]
    HB -- "nop≠0 or oracle≠1" --> REJ["validation/rejected"]
    HB --> MUT["mutate.py<br/>broken patches must score < 1.0"]
    MUT --> REP["report.py<br/>REPORT.md + report.json"]
```

## Inside one Harbor trial

```mermaid
sequenceDiagram
    participant H as Harbor 0.25
    participant C as Container (zod @ base)
    H->>C: build environment/Dockerfile (node 24, pnpm, zod installed + built)
    alt oracle
        H->>C: /solution/solve.sh → git apply solution.patch
    else nop
        Note over C: repo untouched
    end
    H->>C: /tests/test.sh
    C->>C: copy hidden feature tests → rebuild zod → vitest (JSON)
    C->>C: grade.py: any pass_to_pass fail → 0.0 else passed/total fail_to_pass
    C-->>H: /logs/verifier/reward.txt
```
