# Notes for contributors and coding agents

## Project structure

```text
custom_components/fussball_ergebnisse/
  api.py           ESPN client and parser, free of Home Assistant imports
  coordinator.py   one per team, every 30 minutes
  config_flow.py   league → team; the league is only used to find the team
  sensor.py        last match, next match
  const.py         leagues to choose from
  brand/           icon (Home Assistant and HACS)
tests/
  fixtures/        real ESPN answers (2026-12-13), reduced to the fields read
  test_api.py      parser, points of view, penalties, broken data
  test_integration.py  dialog, sensors, outages
```

## Rules

- **The `display` line is an interface** to ESPHome displays (kids-control-display, `kids::parse_match`). Change fields or their order only with a major version.
- **ESPN is undocumented:** check everything that is read; skip a match that looks wrong instead of guessing. No key, no scraping beyond the two requests per team every 30 minutes.
- **No club or league logos** in the repository or as entity pictures: they are protected.
- User-facing texts in sensor states are German. `strings.json` equals `translations/en.json`.
- Never push, tag or release without an explicit request.

## ESPN gotchas (checked 2026-12-13)

- `all/teams/<id>/schedule` has every finished match of the season, over all competitions. For some teams (Bayern Munich, four of 2. Bundesliga) it is empty unless `?season=<year>` is added.
- The next match comes from `nextEvent` of `all/teams/<id>`; `schedule` only has the past.
- `completed` is the only safe sign of a played match. With penalties the score stays at e.g. 2:2 and `winner` decides.
- Switzerland (`sui.1`) has gaps, 3. Liga and women's Bundesliga do not exist.

## Tests

```bash
pytest
ruff check . && ruff format --check .
```
