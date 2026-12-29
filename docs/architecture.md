# Contracts and evaluation

## State ownership

The game instance owns seats, legal actions, night effects and terminal state. The synchronous calls in `engine/game.py`, `night.py` and `day.py` replace the browser's timer-driven queue. A phase accepts a decision from its authorized seat, checks it against the current choices and applies the result once. The CLI has no sockets, voice, reconnect, host takeover or countdown phases. Free discussion uses a bounded pass through the living speakers. Day skills can interrupt between messages. Night chat gives each active wolf a message before each attack ballot.

A six-seat game with the standard deck proceeds through the following checkpoints.

1. Deal privately. Invite only the active pack to chat and attack. Allow one runoff if tied.
2. Offer the witch an available heal or legal poison target. The seer privately inspects a seat.
3. Resolve the night. If enabled, run the first sheriff election before disclosing casualties. Process shots and chains, check victory, transfer the badge and offer eligible last words.
4. Hear living speakers, resolve delayed deaths and collect exile ballots privately. Publish them together. A runoff excludes its candidates from voting.
5. Resolve exile effects, check victory and repeat. The engine records a draw only when the rules call for it. A day limit or exhausted invalid reply retries leaves an incomplete game.

The first six-seat regression replays a healed victim, an inspection, a wolf exile, a second attack and a lethal poison. It checks survivors, the terminal faction and who received each private event.

## Visibility

The authoritative event log is observer-only. `readers` holds `public`, a list of authorized seats, or an empty list for evaluation-only events. Views copy authorized payloads and remove event IDs and reader lists. Each request carries the seat's own role, ability, legal choices, publicly known roster, living seats, public rules and filtered history. The shuffled deal, seed, other prompts, API keys and score data stay out. The judge gets a separate post-game projection. Do not expose the omniscient arena terminal to mixed players.

## Rule configuration

Use integer values under `[rules]`. Presets enable edge victory from 9 seats and sheriff elections and disabled self-healing from 12. Numeric UI timing and audio settings do not apply to this CLI.

| Key | Values in order starting at 0 |
| --- | --- |
| win | eliminate all good, eliminate power roles or civilians |
| order | settle whole night, check pack kill first |
| sheriff / weight | off or on / 1, 1.5, 2 votes |
| speech / tie | ordered, free, both / one runoff, immediate tie |
| last | first night and exile, exile only, all, none |
| self / both | first night, never, always / combined guard and heal kills, saves |
| repeat / returnFire | disallow, allow consecutive guards / disallow, allow shooting after a shot |
| lovers / model | include Cupid, pair only / convert on death, exile only |
| steal / chain | must take wolf, unrestricted / direct blast, include chains |

`extra` holds two thief role IDs. The role registry is the canonical list of valid IDs. Validate custom decks for every permissible thief choice.

## Public summary

`--public-summary RUN_DIR` reads schema 1 `game-*.json` files directly under one directory. Use a single experiment. Each matching file counts once, including any duplicate copies. Never combine offline and model runs. The command writes one `public-summary-v1` JSON object to stdout. Empty directories and unsupported outcomes fail with exit code 2.

- Completed games count once, including draws, regardless of judge status. Incomplete games contribute only to `incomplete_games`.
- Each final side has a game win count including human participation. Seat counts and wins exclude humans. A draw contributes seats but no wins. The seat win rate is null when no eligible seats exist. Sides with no eligible seats and no wins are omitted.
- Only fixed faction labels and computed numbers are exported. Model names, identifiers, prompts, events, roles, seed and judge details stay local. The original files remain unchanged.
- This is data minimization, not anonymization. Small samples, rare factions and differences between overlapping exports may reveal individual outcomes. Review for inference risks and get permission before sharing sensitive results. Use trusted local reports. Error messages on stderr can include local paths.

## Measurement

- Each completed seat contributes one observation to model, terminal side, terminal role and strategy groups. Wins divide by completed seats, including draws in the denominator. Human results remain in the report and are excluded from model groups.
- Voting accuracy counts good-side exile votes targeting a wolf at vote time, including runoffs. Exclude abstentions, elections and bonus marks. Survival counts through the day of death or the last day.
- Request times are milliseconds per attempt, including failures. P95 uses nearest rank. Token sums cover only provider-reported values. Check measured request counts. Judge usage is separate.
- The judge assigns 0–100 scores or null for logic, deception, persuasion, consistency, cooperation and adaptability. Check the number of rated seats per dimension. Deception success divides successful claims by assessable claims, excluding uncertain outcomes. These are subjective estimates. Event IDs establish traceability, not proof of causation. A null rate means no eligible observations.
- When judging fails, objective rows remain available. Pending assessments do not enter score averages. Rejudging writes a separate result. Keep model versions, prompts, seat composition, rules and judge fixed when comparing runs. Alternate strategies for the same model to avoid confounding strategy and provider.

Each request sends the full authorized history. For long games this can exceed a model's context window. Choose a suitable context size and use `--max-days` to bound a run. Invalid JSON and transient failures get up to three attempts. No fallback player silently replaces a failed model.
