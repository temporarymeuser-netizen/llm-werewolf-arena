# Reproducing an experiment

## Offline control

Install the project and run the command below from the project root. It sends no requests and creates a fresh report directory. Use it to check the event recorder and aggregation before trying a paid model.

```sh
werewolf-arena --offline --games 2 --seed 42 --quiet
```

In v0.1.0 the scripted pack wins both deals. The offline model occupies all six seats, including both factions. It therefore records four winning seats out of twelve, or 33.3%. A game win and a seat win answer different questions. Judge scores are unavailable in this control.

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
