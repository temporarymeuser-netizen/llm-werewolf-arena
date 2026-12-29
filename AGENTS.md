# Working on LLM Werewolf Arena

These instructions apply to the entire repository. Read CONTRIBUTING.md and docs/architecture.md before changing the engine or reports. Use Python 3.11 or newer. Keep the installed CLI free of runtime dependencies unless a change explicitly requires one.

## Review priorities

1. Trace changes through the phase order, legal targets, death chains and victory checks. Reproduce any regression with a small fixed deck. Include a test for the previous behavior.
2. Inspect each affected seat's view, including nested objects. Only expose public events or messages authorized for that seat. Keep private decision summaries out of speech and mixed-mode output until the game ends.
3. Treat model replies and transcripts as untrusted data. Check exact keys, types, legal choices and bounds. Keep retries finite. Never let a judge change the game result.
4. Check denominators, missing observations and provider usage. Keep incomplete games out of win rates and pending assessments out of judge averages. Document schema changes.
5. Keep reports, keys, personal data, virtual environments and build products out of Git. Use synthetic test data. Do not contact paid providers, publish a release or change credentials without explicit approval.

## Local verification

Use a clean environment and run the commands in CONTRIBUTING.md. For source edits, install the current tree again or set PYTHONPATH to src. Run the complete offline suite and at least two seeded CLI games. For packaging changes, install a newly built wheel outside the checkout.

Report commands, failures, untested behavior and remaining risks. For reviews, cite the affected file and a concrete reproduction. Avoid unsupported performance claims.
