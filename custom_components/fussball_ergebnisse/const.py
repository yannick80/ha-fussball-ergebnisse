"""Constants for Fußball-Ergebnisse."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "fussball_ergebnisse"

CONF_LEAGUE = "league"
CONF_TEAM_ID = "team_id"
CONF_TEAM_NAME = "team_name"

UPDATE_INTERVAL = timedelta(minutes=30)

# Only for picking the team: its matches come from every competition.
LEAGUES = {
    "ger.1": "Bundesliga",
    "ger.2": "2. Bundesliga",
    "eng.1": "Premier League (England)",
    "eng.2": "Championship (England)",
    "esp.1": "La Liga (Spanien)",
    "ita.1": "Serie A (Italien)",
    "fra.1": "Ligue 1 (Frankreich)",
    "ned.1": "Eredivisie (Niederlande)",
    "por.1": "Primeira Liga (Portugal)",
    "aut.1": "Bundesliga (Österreich)",
    "tur.1": "Süper Lig (Türkei)",
    "uefa.champions": "Champions League",
    "uefa.europa": "Europa League",
    "uefa.europa.conf": "Conference League",
    "uefa.nations": "Nationalmannschaften (Nations League)",
}
