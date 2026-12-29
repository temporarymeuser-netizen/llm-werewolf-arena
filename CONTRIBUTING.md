# Contributing

Read the [code of conduct](CODE_OF_CONDUCT.md) and browse [the roadmap](ROADMAP.md). Pick a [first issue](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/issues?q=is%3Aopen+label%3A%22good+first+issue%22) or [propose a change](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/issues/new/choose). Fork the repository, create a topic branch and open a pull request against main. Link the issue and include the tests you ran.

Use Python 3.11 or newer. Install from the root and run the checks below. [GitHub Actions](.github/workflows/ci.yml) runs them on Ubuntu and Windows with Python 3.11 and 3.13 for pushes and pull requests.

```sh
python -m pip install . ruff==0.17.8
ruff check src tests examples/demo.py
ruff format --check src tests examples/demo.py
python examples/demo.py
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
