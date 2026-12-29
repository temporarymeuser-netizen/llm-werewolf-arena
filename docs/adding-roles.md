# Add a role

Start with a role that acts once per night. For example, a scout could privately learn whether a chosen seat currently holds the badge.

1. Add `scout` and a short ability description to `RULES` in `roles/registry.py`. Append the ID to `GODS` so existing preset positions remain stable. Check edge victory and ability blocking.
2. Write a handler in `roles/abilities.py` and register it under `HANDLERS["scout"]`. Follow the existing grave or thief handler. For example, the following fragment gives a seat only the requested fact.

```python
def scout(game, i):
    choice = game.target(i, "scout", [n for n in game.live if n != i])
    if choice:
        game.note(i, checked=choice, holds_badge=game.mapped(choice) == game.sheriff)
```

3. Add the ID at its intended position in `ORDER` in `engine/night.py`. Decide whether it can act on night one. If a new role needs persistent state, add a typed field to `Seat`. Put death chains in the death resolver and victory changes in the victory module.
4. Update catalog count tests. Add a fixed-deck scenario for success, pass, invalid targets, swapped targets and blocked abilities. Inspect another seat's view to prove private information stayed private.
5. Add a reproducible example deck and explain the timing and victory implications in your PR.

Python role code is trusted. Keep model prompts and API calls out of role handlers. Use only the player interface for decisions. Do not load untrusted code from experiment files.
