# Contributing

Use Python 3.11 or newer. Install from the root and run the checks below. The [GitHub Actions template](docs/ci.yml) is inactive. Maintainers can enable it by moving it to `.github/workflows/ci.yml` with workflow write permission.

```sh
python -m pip install . ruff==0.17.8
ruff check src tests
ruff format --check src tests
python -m unittest discover -s tests -v
werewolf-arena --offline --seed 42 --games 2 --quiet
```

Reinstall after source changes or set `PYTHONPATH` to `src` when testing local edits. On older Windows Python versions, editable installs under non-ASCII paths can fail when the system locale differs from UTF-8. Use a regular install in that case.

Tests use scripted seats and a loopback HTTP service. They require no paid account. Keep credentials, generated transcripts, virtual environments and build outputs out of contributions.

## Review checklist

- Describe the changed rule, prompt or metric and include a minimal reproduction.
- For a [new role](docs/adding-roles.md), include timing, legal actions, interactions and visibility tests.
- For prompt changes, supply an example TOML experiment with a baseline. Report the judge, model versions, sample size and costs if available.
- For scoring changes, explain denominators, missing values, evidence and any change to the JSON contract.
- Review diffs for leaked secrets, private events and untrusted content. Use original prose and code that you have permission to contribute under MIT.

See [the security policy](SECURITY.md) before reporting a private data leak. Use synthetic examples when sharing transcripts.
