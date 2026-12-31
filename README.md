# LLM Werewolf Arena

**[Try the browser demo](https://temporarymeuser-netizen.github.io/llm-werewolf-arena/#replay)** · [Explore the benchmark](https://temporarymeuser-netizen.github.io/llm-werewolf-arena/#benchmark) · [Rebuild the site data](docs/website.md)

Follow public votes and guess a wolf before the roles are revealed. Explore six scripted games by seed, compare two strategies and download the sample. No login, API key or local setup required.

[繁體中文六人局教學](docs/quickstart.zh-TW.md) · [Reproduce the paired benchmark](benchmarks/README.md#paired-control)

[![Python CI](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/actions/workflows/ci.yml/badge.svg)](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/actions/workflows/ci.yml) · [Releases](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/releases) · [Roadmap](ROADMAP.md) · [Experiment protocol](benchmarks/README.md)

Run hidden-role experiments with language models from a Python terminal. Give each seat a model and a prompt strategy, watch the public debate, then compare decisions with the evidence each seat could see. The engine determines the winner. A separate model evaluates play after the game.

Python 3.11+ • MIT • 6–18 seats • 28 roles • No runtime dependencies

## Try six games without an API key

From a current source checkout, run one command with Python 3.11+. The demo uses a temporary directory, checks the results against the published fixture and prints two text charts. No installation or network access is needed after checkout.

```sh
python examples/demo.py
```

```text
first        [#######             ]  33.3%  6/18 seats
last         [#######             ]  33.3%  6/18 seats

good         [                    ]   0.0%  0/24 seats
wolves       [####################] 100.0%  12/12 seats
```

Both scripts play both factions. The wolves win every game in this control. The demo then introduces two known scoring effects so you can see how changing judges or the order of the role list affects agreement. These are synthetic checks.

[Interpret the judge comparison](docs/judge-audit.md) · [View CI runs](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/actions/workflows/ci.yml) · [Report your reproduction](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/issues/new?template=reproduction.yml)

## Quickstart

Already have a run directory? Try `werewolf-arena --offline --repeatability reports/RUN_ID` from a current source install. [Compare ordinary scoring variation with changes after reversing seat order](docs/judge-audit.md#repeatability-across-deals).

Try the [v0.1.0 wheel](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/releases/tag/v0.1.0) in a Python 3.11+ environment. From the folder containing the downloaded wheel, run

```sh
python -m pip install llm_werewolf_arena-0.1.0-py3-none-any.whl
werewolf-arena --offline --games 2 --seed 42 --quiet
```

The two scripted games give four winning seats out of twelve. See [why that differs from a game win rate](benchmarks/README.md). To use the example configs or change the code, install from source instead.

### Install from source

From the project root, install into a virtual environment. These commands use PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
werewolf-arena --offline --seed 42 --quiet
```

On macOS or Linux use `python3 -m venv .venv` and `source .venv/bin/activate`. If shell activation is unavailable, use the environment's Python executable with `-m werewolf_arena`. The offline check runs scripted seats without sending requests or inventing judge scores.

### First six-seat model game

Export the key in the current shell. The CLI reads environment variables directly. It does not load a dotenv file.

```powershell
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "OpenAI API key" -AsSecureString)).Password
werewolf-arena --mode arena --seed 42
```

For Bash use `read -rs OPENAI_API_KEY && export OPENAI_API_KEY`. Start with one game. **Each decision, speech, skill opportunity and evaluation can incur API charges.** Requests are sequential. The default player is [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini) and the default judge is [GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4). The key must have access to both. Set `--model` and `--judge-model` to accessible IDs if needed. You can explicitly reuse a player model as judge. Record that choice when discussing possible bias.

The starting deck contains two wolves, two villagers, a seer and a witch. With the six-seat defaults the pack must eliminate the good side. Equal faction sizes do not end play.

### Experiments

```sh
werewolf-arena --config examples/arena.toml --games 10 --seed 100 --quiet
werewolf-arena --mode mixed
werewolf-arena --players 12 --model openai:gpt-5.4-mini --model ollama:llama3.2 --judge-model openai:gpt-5.4
werewolf-arena --config examples/local.toml
```

- **arena** displays public speeches, private decision summaries, night actions and ballots. Summaries are short explanations supplied by the agent. They are not hidden model traces.
- **mixed** gives seat 1 to a human. Type exactly one offered action or enter a message when prompted. Only your authorized events appear during play. Open the completed game file to review all seats. Use a fresh random seed for blind games.
- **Providers** use OpenAI-compatible Chat Completions. [Gemini](https://ai.google.dev/gemini-api/docs/openai) uses `GEMINI_API_KEY`. [Ollama](https://docs.ollama.com/api/openai-compatibility) needs a running server with installed models. Edit [the multi-provider example](examples/multi.toml) for your model IDs. Use [the local example](examples/local.toml) to keep **both** players and judge local. Selecting a local player alone still uses a cloud judge by default.
- **Configuration** uses TOML. CLI model flags override the corresponding file settings. Provider entries require a trusted `base_url` and `key_env` containing a variable name. Set `json_mode = false` for endpoints without JSON mode. The same strict parser still validates each reply. Only use configurations you trust, since they select where credentials and game data go.

## Read an experiment

From a current source install, run `werewolf-arena --offline --pairs 3 --seed 42 --quiet` for a six-game control. Compare the final paired counts with the [reference JSON](benchmarks/paired-control.json). See the [experiment protocol](benchmarks/README.md) for paired prompts, local cost estimates and sharing feedback.

Each invocation creates a unique directory under `reports/` or `--out PATH`. Every completed game is saved before the judge request. The judge receives the transcript including private actions, roles, summaries and human text. Model labels and strategy names are withheld, but players may identify themselves in speech. Keep reports private unless deliberately redacted.

| File | Contents |
| --- | --- |
| `game-0001.json` | Seed, rules, seat assignments, strategy text, events, winner, usage, evidence and per-seat assessments |
| `leaderboard.json` | Cumulative model, side, role and strategy rows sorted by seat win rate within each group |

Compare like-for-like decks, prompts and judge versions. A seed reproduces the deal, not provider responses. The lineup rotates between games. An explicit seed increments each game. Without one, deals use independent random seeds. Six seats in one game are correlated observations. Report the game count and faction breakdown alongside any ranking. See [metrics and limitations](docs/architecture.md#measurement).

Exit code 2 indicates configuration, I/O or incomplete play. A failed judge leaves a pending record and returns 3 after the batch. Retry with the same provider configuration. This creates a new evaluation directory and keeps the original files unchanged.

```sh
werewolf-arena --rejudge reports/RUN_ID/game-0001.json --judge-model openai:gpt-5.4
```

### Share counts without a transcript

Install the current source with `python -m pip install .` from the repository root. The v0.1.0 wheel predates this command. Replace RUN_ID with the directory name printed by the CLI.

```sh
werewolf-arena --public-summary reports/RUN_ID
```

This reads one run locally, without a model or API key. Review the output before redirecting it to a new file outside the run directory. Share only that file. Keep stderr, game files and leaderboard private.

For the two offline games with seed 42, the wolves win both games. The same script plays both sides, so it wins 4 of 4 wolf seats and 0 of 8 good seats. The combined 4/12 measures seat outcomes across both teams. These observations come from just two games.

The [summary format and disclosure risks](docs/architecture.md#public-summary) explain why small runs can still identify outcomes.

## Architecture

```mermaid
flowchart LR
  CLI --> Engine
  Engine -->|seat-specific view| Player
  Player --> HumanPlayer
  Player --> LLMAgentPlayer
  LLMAgentPlayer --> Provider
  Player -->|validated action| Engine
  Engine -->|events| Recorder
  Recorder -->|after game| Judge
  Recorder --> Metrics
  Judge --> Metrics
  Metrics --> Reports
```

The engine owns rule state. Players receive copied, filtered views. Each provider call starts a fresh conversation. A player's words are untrusted game content. A player can bluff or voluntarily disclose information in public. The view filter prevents direct access to another seat's private state. It does not prevent inference, prompt injection or data retention by a provider.

## Contribute a role or strategy

Add a role description and faction in `roles/registry.py`, register a handler in `roles/abilities.py`, choose its timing in `engine/night.py`, and test what every affected seat sees. For a prompt experiment, add a named entry under `[prompts]` in a TOML file and include its name in `strategies`. See [the role walkthrough](docs/adding-roles.md) and [contribution checks](CONTRIBUTING.md).

```sh
python -m unittest discover -s tests -v
```

[MIT license](LICENSE). This repository contains a text-only framework. No artwork, music or voice assets are needed.
