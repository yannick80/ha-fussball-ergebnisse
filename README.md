# Fußball-Ergebnisse

A small Home Assistant integration with two sensors per football team: the **last match** with its result and the **next match**, over all competitions the team plays in. Pick the team in the user interface; no YAML, no account, no key.

Made for automations and for ESPHome displays, for example the pop-up with last night's result on a child's display.

<!-- ha-marketplace:exclude-start -->
**Contents:**
[What you get](#what-you-get) ·
[Installation](#installation) ·
[Set up](#set-up) ·
[Entities](#entities) ·
[Notification](#notification-about-a-result) ·
[ESPHome displays](#esphome-displays) ·
[Troubleshooting & FAQ](#troubleshooting--faq) ·
[For developers](#for-developers)
<!-- ha-marketplace:exclude-end -->

## What you get

- **The last result**, with league, cup, European and friendly matches in one sensor: score, penalties or extra time, and won, draw or lost from your team's point of view.
- **The next match** with the kick-off as a real point in time, usable in triggers.
- **Several teams:** add the integration once per team.
- **A `display` attribute** for ESPHome: the match as one line of text, so a display never has to parse JSON.

Leagues to choose from: Bundesliga, 2. Bundesliga, Premier League, Championship, La Liga, Serie A, Ligue 1, Eredivisie, Primeira Liga, Austria, Süper Lig, and the clubs of the Champions, Europa and Conference League. National teams are under Nations League.

<!-- ha-marketplace:exclude-start -->
## Installation

Home Assistant 2025.1 or newer.

1. In HACS, open the three dots in the upper-right corner, then **Custom repositories**.
2. Enter `https://github.com/yannick80/ha-fussball-ergebnisse`, choose the type **Integration**, and select **Add**.
3. Open Fußball-Ergebnisse and select **Download**.
4. Restart Home Assistant.

Or copy `custom_components/fussball_ergebnisse` to `config/custom_components/` and restart.
<!-- ha-marketplace:exclude-end -->

## Set up

1. Go to **Settings** > **Devices & services** > **Add integration** and search for **Fußball-Ergebnisse**.
2. Choose a **league** in which the team plays. It only serves to find the team.
3. Choose the **team**.

## Entities

With a German user interface, for Manchester City:

| Entity | State |
|---|---|
| `sensor.manchester_city_letztes_spiel` | teams and score, e.g. `Manchester City – Chelsea 3:3` |
| `sensor.manchester_city_nachstes_spiel` | kick-off as a timestamp; also while the match is running |

| Attribute | Meaning |
|---|---|
| `kickoff` | kick-off in local time |
| `competition` | e.g. `Premier League`, `Champions League`, `DFB-Pokal` |
| `home`, `away` | the teams |
| `opponent`, `at_home` | the other team; `true` for a home match |
| `venue` | stadium |
| `home_goals`, `away_goals` | score (last match only) |
| `note` | `4:3 i. E.` after penalties, `n. V.` after extra time, otherwise empty (last match only) |
| `result` | `won`, `draw` or `lost` (last match only) |
| `display` | the match as one line, see [ESPHome displays](#esphome-displays) |

The data is fetched every 30 minutes.

## Notification about a result

```yaml
alias: Manchester City result
triggers:
  - trigger: state
    entity_id: sensor.manchester_city_letztes_spiel
    not_from: [unavailable, unknown]
    not_to: [unavailable, unknown]
actions:
  - action: notify.mobile_app_phone
    data:
      title: "{{ state_attr('sensor.manchester_city_letztes_spiel', 'competition') }}"
      message: "{{ states('sensor.manchester_city_letztes_spiel') }}"
```

## ESPHome displays

`display` has the fields of the match, separated by `|`. The times are local.

```text
date time|competition|home|away|goals home|goals away|note|W, D or L     last match
date time|competition|home|away                                          next match

2026-12-12 18:30|Premier League|Manchester City|Chelsea|3|3||D
2026-12-15 21:00|Carabao Cup|Manchester City|Bradford City
```

```yaml
text_sensor:
  - platform: homeassistant
    id: last_match
    entity_id: sensor.manchester_city_letztes_spiel
    attribute: display
```

## Troubleshooting & FAQ

### My team is not in the list

Only teams of the current season are listed. Try another competition the team plays in. Leagues for which ESPN has no reliable data (for example 3. Liga and Switzerland) are left out.

### The result is missing or late

The sensor shows what ESPN has published; that is usually shortly after the final whistle, plus up to 30 minutes until the next fetch. Select **Reload** on the integration to fetch at once.

### The sensors are unavailable

ESPN cannot be reached or has changed its answer. The sensors come back by themselves when it works again. If it stays that way, open an [issue](https://github.com/yannick80/ha-fussball-ergebnisse/issues) with the log lines.

## For developers

```bash
pip install -r requirements-test.txt
ruff check . && ruff format --check .
pytest
```

See [AGENTS.md](AGENTS.md) for the structure and rules, and [CHANGELOG.md](CHANGELOG.md) for what changed.

## Credits

Icon: the ball from [Material Design Icons](https://pictogrammers.com/library/mdi/) (Pictogrammers Free License).

## Disclaimer

This project is independent and not affiliated with, endorsed by, or supported by ESPN, any club, league or association. Their names are used only to say what the data is about; the integration contains no club or league logos.

The data comes from ESPN's public website interface. It is **not an official, documented interface**: ESPN can change or block it at any time, and the integration may then stop working.

## License

[MIT](LICENSE)
