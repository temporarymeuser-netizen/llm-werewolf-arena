# How sensitive are the scores to the judge and the seat list?

Start with `python examples/demo.py` from the checkout. It runs the six-game [paired control](../benchmarks/README.md#paired-control) and applies synthetic scoring to its first game. No network or installation is required. The script checks the paired counts before displaying them.

## Read the control

The first judge is A and the second is B. Pass 1 uses the original role list and pass 2 reverses that list. The transcript stays chronological. Each score is matched by the original seat ID.

| Comparison | Dimension | Rated pairs | Exact agreement | Mean change | Mean absolute change |
| --- | --- | ---: | ---: | ---: | ---: |
| A1 vs B1 | Logic | 6 | 0% | +10 | 10 |
| A1 vs A2 | Persuasion | 6 | 66.7% | 0 | 1.667 |
| A1 vs B1 | Cooperation | 5 | 100% | 0 | 0 |
| A1 vs B1 | Deception | 0 | n/a | n/a | n/a |

B adds ten logic points to every seat. Both judges give a five-point persuasion bonus to the first listed seat. Reversing the order moves the bonus from seat 1 to seat 6. One score rises and one falls, so the mean change is zero even though two scores changed. B skips cooperation for seat 1. Both omit deception. These injected effects test the arithmetic only.

## Run locally against a saved game

Install from current source. Replace RUN_ID with the directory created by the first command.

```sh
werewolf-arena --offline --seed 42 --games 2 --quiet
werewolf-arena --chart reports/RUN_ID
werewolf-arena --audit-judges reports/RUN_ID/game-0001.json --offline
```

The faction chart uses the [public summary](architecture.md#public-summary) and shows exact seat counts beside rounded bars. It excludes humans and incomplete games. The audit reads one completed schema 1 report. It saves a separate private audit.json under a new output directory. Keep it with the original game so that event citations remain traceable. The source report and its original judge result remain unchanged.

## Optional live experiment

Only proceed with permission to send the complete event history, including private messages and human text, to both providers. Review costs and endpoints. Use two distinct provider:model IDs you can access in place of the placeholders.

```sh
werewolf-arena --audit-judges reports/RUN_ID/game-0001.json --judges provider:model-a provider:model-b --config experiment.local.toml
```

This requests four fresh evaluations, each with up to three attempts. The existing cost command reads game reports only. Budget for audits separately using the call records in each audit run. A pending run causes exit 3 and its scores count as missing. Preserve private outputs for review and avoid blindly retrying all four requests.

## Protocol and limitations

1. Select games and dimensions before examining results. Keep the same prompt, roles, rules, winner, event IDs and event order in every pass. Only the role list order changes within a judge. Seat IDs in the transcript stay visible.
2. Compare A1 with B1 and A2 with B2 for judge effects. Compare A1 with A2 and B1 with B2 for presentation effects. The audit uses the same evidence validation as normal judging.
3. For each dimension, n counts seats with two non-null scores. Exact agreement is the fraction of equal scores among those seats. Delta is right minus left on the 0–100 scale. Mean absolute delta ignores direction. Missing left and right each include seats missing on both sides. JSON also reports missing_both. All three statistics are null at n = 0.
4. The private judge-audit-v1 artifact records the synthetic flag, completion status, per-pass provider IDs, seat orders, calls, assessments, evidence and comparisons. The terminal omits free text from assessments. Do not post the output path or raw files.
5. One pass per condition cannot distinguish sampling noise from a systematic effect. Repeat unchanged-order runs as a baseline, vary deals, pin model versions and estimate uncertainty across games. Agreement alone cannot establish accuracy or fairness. The comparison never changes game results.

[Submit sanitized reproduction feedback](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/issues/new?template=reproduction.yml) or [propose an experiment](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/issues/new?template=benchmark_request.yml).
