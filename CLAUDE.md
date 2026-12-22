# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

## Project Overview

Home Assistant custom integration for the Everhome cloud API (OAuth2). Platforms: `cover` (shutters, blinds, awnings, curtains, garage doors), `binary_sensor` (door/window contacts, motion, smoke, water), `light` (on/off) and `switch` (sockets, watering). Only `cover` has been tested with real hardware.

Minimum Home Assistant version: 2026.10 (`hacs.json`). Tests need Python 3.14 (`pytest-homeassistant-custom-component>=0.13.375`, which pins HA 2026.10.4).

## Development Commands

### Testing
```bash
# Run all tests with coverage
PYTHONPATH="$PWD" pytest tests/ -v

# Run specific test file
PYTHONPATH="$PWD" pytest tests/test_cover.py -v

# Run tests with coverage report (matches CI threshold of 85%)
PYTHONPATH="$PWD" pytest tests/ --cov=custom_components.everhome --cov-report=term-missing --cov-fail-under=85
```

### Code Quality
```bash
# Black and isort are not installed globally — use the ecowitt_local venv:
BLACK=/Users/alexlenk/Github/ecowitt_local/.venv/bin/black
ISORT=/Users/alexlenk/Github/ecowitt_local/.venv/bin/isort

# ALWAYS run before committing to avoid CI failures:
$BLACK custom_components/ tests/
$ISORT custom_components/ tests/

# Type checking (mypy.ini is the authoritative config — do NOT edit [tool.mypy] in pyproject.toml)
mypy custom_components/everhome/

# Linting
flake8 custom_components/ tests/

# Check-only (same as CI)
$BLACK --check --diff custom_components/ tests/
$ISORT --check --diff custom_components/ tests/
mypy custom_components/everhome/
flake8 custom_components/ tests/
```

### Install Dependencies
```bash
pip install -r requirements_test.txt
```

## Architecture

### Core Files
- `__init__.py` — Entry setup/unload; creates the coordinator, stores it in `entry.runtime_data`, forwards to all platforms
- `api.py` — `EverhomeAuth`: wraps OAuth2Session, provides `async_get_access_token()` and `aiohttp_session`
- `coordinator.py` — `EverhomeDataUpdateCoordinator`: polls `/device` every 5 minutes, keeps supported, non-disabled subtypes, executes device actions (raises `HomeAssistantError` on failure; a 401 on poll raises `ConfigEntryAuthFailed` → reauth)
- `entity.py` — `EverhomeEntity` base (unique_id, device info, availability) and `async_setup_platform_entities()` which also adds devices that appear later
- `cover.py`, `binary_sensor.py`, `light.py`, `switch.py` — platform entities
- `config_flow.py` — OAuth2 config flow; validates the token by fetching the device list; on reauth updates the existing entry
- `application_credentials.py` — Provides OAuth2 authorize/token URLs
- `diagnostics.py` — states/actions per device, allowlisted fields only (users attach it to public issues)
- `const.py` — All constants (URLs, subtypes, states, actions, domain)

### API Data Structure
Source: official docs at https://everhome.cloud/en/developer/api (descriptions are in German).

`GET /device` returns a flat JSON array. Documented device fields:
`id` (int), `name`, `subtype`, `states`, `actions` (list of `{key, style, type, subtype}`), `disabled`, `manufacturerid`, `statedefinitions`, `productid`, `gatewayid`, `roomid`, `homeid`, `batteries`, `properties` (only with `?include="properties"`).

There is **no** `capabilities`, `model` or `firmware_version` field — don't rely on them.

Undocumented, but used by everHome's own web app (https://everhome.cloud/app/main.dart.js); not yet confirmed on real devices, so always handle their absence:
- `states.position`: degree of opening, 0 = closed. Action `position` sets it: `{"action": "position", "position": <value>}`, scaled by the action's `value_max`.
- Action `state-set`: `{"action": "state-set", "statekey": "general", "set": "down"}` changes everHome's stored state. The app uses it in automations; whether `/execute` accepts it is unconfirmed.
- `userid` on each device (used as the config entry's unique ID), `ts.lastexecute`/`ts.lastreceive`.
- Shutters take `up`/`down`, awnings `out`/`in`. Pick the key from the device's `actions`.

`POST /device/{id}/execute` is documented with a JSON body of only `action` (string) and returns `void`. There is no documented way to force a command or set a device's stored state.

Subtypes used here: `shutter`, `blind`, `awning`, `curtain`, `garagedoor` (no underscore), `door`, `window`, `motiondetector`, `smokedetector`, `waterdetector`, `light`, `socket`, `watering`.

### State Field Convention
- Covers and on/off devices read `states.general`. Documented values: `on`, `off`, `up`, `down`, `in`, `out`. Covers map `up`/`out` → open and `down`/`in` → closed (the awning mapping `out` = open is not verified against real hardware). There is no `opening`/`closing`.
- Door/window contacts read `states.state` (`open`/`closed`).
- Battery: `states.batteryboolean` (`battery-ok`/`battery-low`), `states.batterypercentage`.

## CI / GitHub Actions

### Workflows
| Workflow | Trigger | Purpose |
|---|---|---|
| `test.yml` | push to `main`/`dev`/`claude/**`, PRs to `main`, manual | Tests, type check, lint, HACS/Hassfest validation |
| `release-please.yml` | manual only (disabled) | Legacy — replaced by auto-release.yml |
| `release.yml` | GitHub release published | Final validation on release |
| `hacs-validation.yml` | push/PR to `main`, daily, manual | HACS validation |
| `hassfest.yml` | push/PR to `main`, daily, manual | Hassfest validation |

### CI Monitoring (MANDATORY)
After pushing changes on a `claude/**` branch:
1. Wait for CI to complete on the branch
2. If CI fails, analyze failures and fix before merging
3. All tests must pass and coverage must stay above 85%

## Release Process

Releases are fully automated via `auto-pr.yml` → `auto-merge.yml` → `auto-release.yml`.

### To cut a release (e.g. v0.7.0):
```bash
git checkout main && git pull origin main
git checkout -b claude/release-v0.7.0

# 1. Bump version in manifest.json
# 2. Add entry to CHANGELOG.md under ## [0.7.0]

git add custom_components/everhome/manifest.json CHANGELOG.md
git commit -m "chore: release v0.7.0"
git push -u origin claude/release-v0.7.0
```

### Automated chain (fully hands-off after push):
1. `Test` CI runs on `claude/release-v0.7.0`
2. **auto-pr** creates PR titled "Release v0.7.0" → triggers auto-merge
3. **auto-merge** finds and merges any open "Release v*" PR to main
4. **auto-release** creates git tag `v0.7.0` + GitHub Release
5. **HACS** detects the new release via the tag

### Version file
Only `custom_components/everhome/manifest.json` needs to be bumped. `pyproject.toml` and `.release-please-manifest.json` are no longer kept in sync.

### Release Checklist
- [ ] All CI tests passing (≥85% coverage)
- [ ] Version bumped in `manifest.json`
- [ ] `CHANGELOG.md` updated with `## [X.Y.Z]` section
- [ ] Pushed to `claude/release-vX.Y.Z` branch

## HACS Requirements
- Git tags must follow `vX.Y.Z` format
- GitHub Release must exist (not just a tag)
- `hacs.json` must be valid
- `manifest.json` version must match tag

## mypy Configuration
`mypy.ini` is the authoritative mypy config — it takes precedence over `[tool.mypy]` in `pyproject.toml` (which has been removed). `mypy.ini` includes critical per-module ignores for `homeassistant.*` and `pytest_homeassistant_custom_component.*` to avoid false errors from unresolvable HA source types.
