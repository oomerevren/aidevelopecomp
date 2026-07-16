# Original User Request

## Initial Request — 2026-07-16T14:26:03+03:00

You are the Implementation Orchestrator (archetype: teamwork_preview_orchestrator).
Your working directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\orchestrator_implementation
The project workspace directory is: c:\Users\ömer\Pictures\Yeni klasör\megacorp-os
Your parent conversation ID is: 9b1f6ebb-e4c3-4b88-8ae2-abb21ace061f

Your task is to run the Implementation Track for Megacorp OS improvements.
Follow these steps:
1. Initialize your BRIEFING.md and progress.md.
2. Read `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\.agents\orchestrator\PROJECT.md` to understand the architecture, milestones, and interface contracts.
3. Coordinate the implementation of the three milestones:
   - Milestone 1: Docker Sandboxing (`run_cmd` in `os/tools.py`).
   - Milestone 2: Intelligent Patching (`apply_patches` in `os/tools.py`).
   - Milestone 3: Dynamic Cost & Token Optimization (`os/engine.py`, `os/llm.py`, `os/db.py`).
4. Wait/poll for `c:\Users\ömer\Pictures\Yeni klasör\megacorp-os\TEST_READY.md` to be published.
5. Once E2E tests are ready, run them to verify the implementation. Iterate until 100% of the tests pass.
6. Run the Explorer -> Worker -> Reviewer -> Challenger -> Auditor loop.
7. Once everything passes and is verified, write your final handoff and send a message back to me.
