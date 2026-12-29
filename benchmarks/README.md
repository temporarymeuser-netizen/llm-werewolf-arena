# Reproducing an experiment

## Offline control

Install the project and run the command below from the project root. It sends no requests and creates a fresh report directory. Use it to check the event recorder and aggregation before trying a paid model.

```sh
werewolf-arena --offline --games 2 --seed 42 --quiet
```

In v0.1.0 the scripted pack wins both deals. The offline model occupies all six seats, including both factions. It therefore records four winning seats out of twelve, or 33.3%. A game win and a seat win answer different questions. Judge scores are unavailable in this control.

## Paired control

Install from current source with Python 3.11+ using `python -m pip install .`. These commands require a newer checkout than the v0.1.0 wheel.

```sh
werewolf-arena --offline --pairs 3 --seed 42 --quiet
python -m unittest discover -s tests -p test_experiments.py
```

The first command runs six games. Compare the final Paired line or the `paired` object in leaderboard.json to [the reference counts](paired-control.json). The test suite checks the reference on Windows and Linux. The offline strategies choose the first or last eligible target in attack and exile ballots. Both choose the first eligible target in runoffs. Offline pairs always use these scripts, ignoring prompt names.

| Script | Winning seats | Eligible seats | Rate |
| --- | ---: | ---: | ---: |
| first | 6 | 18 | 33.3% |
| last | 6 | 18 | 33.3% |

Three deals (42, 43, 44) finish twice each. This is a deterministic software check. Neither strategy is a language model. [Report a reproduction or difficulty](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/issues/new?template=reproduction.yml) with the commit and platform. Keep raw reports private.

## Paired prompts

For a potentially billable two-game comparison run `werewolf-arena --config examples/arena.toml --pairs 1 --seed 42 --quiet`. Choose two distinct strategy names and use the same model across seats to isolate prompt changes. Review the judge and costs first. Use arena mode and choose either --games or --pairs.

Within each pair, both legs share the same seed, initial roles and model per seat. Strategies alternate across seats and swap in leg two. Model rotation and seed increments occur between pairs. Without an explicit seed each pair draws a fresh random seed. Provider sampling and changes to earlier actions can still produce different histories.

Each game records seed and pair metadata (one-based id, leg and assignment in seat order). Ordinary leaderboard rows include all completed games. Only the paired object excludes a whole pair when either leg is unfinished. A stopped run counts started pairs only. Pending judge scores do not invalidate objective outcomes. The paired rate divides winning seats by eligible seats for each strategy, including draws. Treat pairs as the sampling units. Switching every seat also changes the opponents.

## Local cost estimates

Copy [the fictional price table](../examples/prices.toml) to prices.local.toml. Replace its quoted provider:model keys and USD input and output prices per million tokens. Bare model names map to openai. Use one existing run directory.

```sh
werewolf-arena --estimate-cost reports/RUN_ID --prices prices.local.toml
```

This reads local files only. Each section (players and judge) includes every recorded attempt, even failed retries. Amounts are decimal strings. A missing rate or token count makes that direction and its total null. Unknown request counts identify gaps. Zero requests cost zero. Interrupted mixed games discard usage and are rejected. New rejudging reports count only the new judge calls. Older rejudging reports lack that marker and can include the original player costs.

Use these estimates for planning. They do not impose a spending limit or model caching discounts, tiered pricing, tools or taxes. Verify charges with the provider.

## Model experiment

Inspect [the example lineup](../examples/arena.toml) and confirm the endpoint, model access and budget before using it. The judge sees the full transcript. For a local run, adapt [the local configuration](../examples/local.toml) and explicitly set a local judge.

```sh
werewolf-arena --config examples/arena.toml --seed 42 --games 1
```

1. Start with one game to estimate calls and token consumption. Decide how many games to run before comparing outcomes.
2. Record the release, provider model snapshots, prompt text, rules, seed range and judge. Repeat the same configuration with multiple seeds. Report actual role and side allocation per strategy.
3. Use the [metric definitions](../docs/architecture.md#measurement). Report completed games, missing judgments, sample sizes by side and uncertainty at the game level. An identical seed reproduces the deal only.
4. Keep raw transcripts private. Share only reviewed aggregate counts with consent. Treat judge ratings as estimates. Seat counts in a game are correlated and a rotating lineup cannot establish causal effects.

No live-model results are claimed for this release.
