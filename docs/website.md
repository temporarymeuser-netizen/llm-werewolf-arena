# Reproduce the browser demo

[Open the dashboard](https://temporarymeuser-netizen.github.io/llm-werewolf-arena/). The static site needs only a browser. It uses local assets and a single same-origin JSON fixture, with no analytics, tracking scripts or model requests. GitHub Pages serves the files.

## Verify the sample

Use Python 3.11+ and install the current checkout with `python -m pip install .`, or set PYTHONPATH to src. From the project root run

```sh
python tools/build_demo.py
python -m unittest discover -s tools
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open http://127.0.0.1:8000/ and switch between English and Traditional Chinese. Filter the dashboard by seed, compare each metric and use the replay controls to reveal the roles. The slider covers public night, dawn, exile ballot, exile and outcome events. Discussion is omitted because the scripts repeat a fixed message.

The generator creates three offline pairs with seeds 42–44. It never accepts an external report. Public playback includes seat numbers and selected vote events. Role answers and per-seat metrics come from the completed synthetic games. They are available in the download even before clicking Reveal. Guesses stay in memory and cannot change the game. Never replace this fixture with personal or provider transcripts.

## Publish

Only the contents of site/ belong on the gh-pages branch. Inspect the split tree before publishing. The site uses relative asset URLs so the repository path works without a build service.

```sh
git subtree split --prefix=site -b gh-pages
git ls-tree -r --name-only gh-pages
git push origin gh-pages
```

Check the Pages deployment and compare the published JSON with site/games.json after each update. Avoid force pushes. Changes to the main branch alone do not deploy the site.
