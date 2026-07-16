# Plan: Megacorp OS Improvements

## Objective
Implement and verify Docker Sandboxing (R1), Patching Improvement (R2), and Dynamic Cost/Token Optimization (R3) in `megacorp-os`.

## Phase 1: Investigation & Planning
- [ ] Spawn read-only Explorer to analyze `os/tools.py` and the surrounding modules (`os/engine.py`, `os/agents.py`, `os/api.py`, etc.).
- [ ] Receive Explorer handoff report and assess code structure, existing tests, and dependencies.
- [ ] Define global layout and architecture.
- [ ] Create `PROJECT.md` at workspace root.

## Phase 2: Dual-Track Execution
- **Track A: E2E Testing Track**
  - Spawn E2E Testing Orchestrator.
  - Define E2E Test infrastructure (`TEST_INFRA.md`).
  - Implement Tier 1-4 tests (Feature, Boundary, Cross-Feature, Application).
  - Publish `TEST_READY.md`.
- **Track B: Implementation Track**
  - Milestone 1: Docker Sandboxing (`run_cmd` update).
  - Milestone 2: Intelligent Patching (`apply_patches` update).
  - Milestone 3: Dynamic Cost Control (Budget enforcement, token throttling).
  - Milestone 4 (Final): Integration, Tier 1-4 E2E Test validation, Tier 5 Adversarial Coverage Hardening.

## Phase 3: Final Audit & Handoff
- Run final Forensic Audit.
- Compile final project report.
- Deliver results to parent/user.
