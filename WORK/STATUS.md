# Liber Primus Page 17 Workspace Status

- Research target: page 17.
- Source transcription: WORK/page17/inputs/krisyotam_runes.txt.
- Source protection: the audited Git blob SHA-1 is recorded in the automation runner; source is read-only.
- Automation: Gematria Primus 29-symbol primitives, deterministic experiment runner, SQLite deduplication and JSONL candidate output added under WORK/automation.
- Classical-cipher helpers: Vigenere candidate generation is lazy and bounded; columnar transposition supports ragged columns and preserves trailing whitespace.
- Existing candidate scores are heuristic triage only. No plaintext or solution is confirmed.
- Runtime verification remains pending: execute the Python unit tests and experiment runner in the local workspace.
- browser.py was requested for agent-side research. It was not present in the repository file inventory; the next agent must check the terminal environment for the actual browser.py executable and inspect its help/interface before use.
- Next research focus: validate transcription/layout, reproduce prior page-17 scores, then add independently justified key-stream and transposition experiments.
