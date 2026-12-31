# Changelog

## Unreleased

- Explore the six-game offline control in a bilingual browser dashboard with a step-by-step voting replay.

- Compare same-order and reversed-order judge variation with `--repeatability`. Report matched seats, missing ratings and standard errors across distinct deal seeds.

- Compare two judges under original and reversed role ordering with `--audit-judges`.
- Plot seat outcomes with `--chart` and run a no-install synthetic control with `python examples/demo.py`.

- Swap strategies across matched deals with `--pairs` and reproduce the offline control.
- Estimate recorded player and judge costs locally with a user-supplied price table.
- Add a Traditional Chinese six-seat guide and an experiment feedback form.

- Export game and seat counts by final faction with `--public-summary RUN_DIR`.
- Test isolation of nested vote histories and legal choices across player views.

## [0.1.0](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/releases/tag/v0.1.0) — 2026-12-29

First public release of the Python CLI for multi-agent hidden-role experiments.

- Run 6–18 seats with 28 roles, including a six-seat default and a mixed human mode.
- Use per-seat prompts and OpenAI-compatible Chat Completions with validated JSON decisions.
- Record public events and private views separately. Save the result before post-game evaluation.
- Compare outcomes by model, role, side and strategy. Retry a pending judge independently.
- Exercise the CLI without credentials using scripted players and synthetic provider tests.

The offline run checks the software. It does not measure language model performance. Remote models may differ in JSON support, cost and context limits.
