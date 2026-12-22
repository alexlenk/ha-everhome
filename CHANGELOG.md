# Changelog

## [0.9.0](https://github.com/alexlenk/ha-everhome/compare/v0.8.0...v0.9.0) (2026-12-22)

Some of these changes use everHome fields that aren't in its API docs, only in its own web app. They're marked "untested" because they haven't been confirmed on real devices yet.

### Improvements

* covers show the position everHome reports, and go to an exact position if the device supports it; all other covers behave as before (untested, [#36](https://github.com/alexlenk/ha-everhome/issues/36))
* opening or closing a cover that everHome already believes is open or closed first resets everHome's stored state, if the device supports that, so the command isn't skipped (untested, [#22](https://github.com/alexlenk/ha-everhome/issues/22))
* the same everHome account can't be added twice, and re-authentication rejects a different account, if everHome returns a user ID (untested, [#31](https://github.com/alexlenk/ha-everhome/issues/31))
* added diagnostics with the states and actions everHome returns for each device; debug logging shows them too ([#36](https://github.com/alexlenk/ha-everhome/issues/36))


### Bug Fixes

* covers use the open/close actions the device lists; awnings now get `out`/`in` instead of `up`/`down`
* releases now close the issues they fix ([#35](https://github.com/alexlenk/ha-everhome/issues/35))

## [0.8.0](https://github.com/alexlenk/ha-everhome/compare/v0.7.0...v0.8.0) (2026-12-22)


### Improvements

* covers accept `set_cover_position` again and turn it into a full open or close by direction (above the current position opens, below closes, 100 opens, 0 closes), so Alexa's "hoch"/"runter" via a Matter bridge (sent as a relative position change) moves the shutters; the everHome API still has no real positions

## [0.7.0](https://github.com/alexlenk/ha-everhome/compare/v0.6.4...v0.7.0) (2026-11-18)


### ⚠ Breaking Changes

* requires Home Assistant 2026.10 or newer ([#23](https://github.com/alexlenk/ha-everhome/issues/23))
* covers no longer offer set position, and lights are on/off only: the everHome API's execute call only takes an action key, so the undocumented `position`, `capabilities`, `set_position` and `set_brightness` handling was removed ([#27](https://github.com/alexlenk/ha-everhome/issues/27))
* commands everHome rejects (HTTP errors, connection errors) now raise an error in the service call / automation instead of failing silently ([#22](https://github.com/alexlenk/ha-everhome/issues/22))


### Bug Fixes

* re-authentication now completes and updates the existing entry; before, it aborted with "Unexpected error occurred" on current Home Assistant ([#24](https://github.com/alexlenk/ha-everhome/issues/24))
* a 401 while polling now starts re-authentication ([#24](https://github.com/alexlenk/ha-everhome/issues/24))
* entities become unavailable while the everHome API can't be reached instead of showing stale states ([#26](https://github.com/alexlenk/ha-everhome/issues/26))
* awnings map `out` to open and `in` to closed ([#27](https://github.com/alexlenk/ha-everhome/issues/27))
* devices marked `disabled` in everHome are skipped ([#27](https://github.com/alexlenk/ha-everhome/issues/27))
* added messages for all OAuth abort reasons ([#28](https://github.com/alexlenk/ha-everhome/issues/28))
* the auto-merge workflow only merges release PRs from this repository's `claude/release-*` branches ([#25](https://github.com/alexlenk/ha-everhome/issues/25))
* GitHub Releases now contain the CHANGELOG section instead of generic text ([#32](https://github.com/alexlenk/ha-everhome/issues/32))


### Improvements

* devices added in everHome appear on the next poll without reloading the integration ([#30](https://github.com/alexlenk/ha-everhome/issues/30))
* successful command responses are logged at debug level ([#22](https://github.com/alexlenk/ha-everhome/issues/22))
* tests run against Home Assistant 2026.10 on Python 3.14 ([#23](https://github.com/alexlenk/ha-everhome/issues/23))
* README, CLAUDE.md and docs match the documented everHome API ([#29](https://github.com/alexlenk/ha-everhome/issues/29))

## [0.6.4](https://github.com/alexlenk/ha-everhome/compare/v0.6.3...v0.6.4) (2026-03-29)


### Bug Fixes

* fix config flow 500 error: remove `_async_get_entry_with_matching_unique_id = None` that caused TypeError in newer HA versions when called during flow initialization
* fix mypy error on `domain=DOMAIN` keyword argument in ConfigFlow class definition
* fix test_config_flow.py references to old class name `EverhomeFlowHandler` (renamed to `ConfigFlow` in v0.6.3)


## [0.6.3](https://github.com/alexlenk/ha-everhome/compare/v0.6.2...v0.6.3) (2026-03-12)


### Bug Fixes

* rename config flow handler class to ConfigFlow for proper registration - fixes "Flow handler not found for entry Everhome" error


## [0.6.2](https://github.com/alexlenk/ha-everhome/compare/v0.6.1...v0.6.2) (2026-02-28)


### Bug Fixes

* correct documentation and issue_tracker URLs in manifest.json (were pointing to non-existent repo)


## [0.6.1](https://github.com/alexlenk/ha-everhome/compare/v0.6.0...v0.6.1) (2026-02-28)


### Documentation

* add brand icons locally to suppress HACS validation annotation


## [0.6.0](https://github.com/alexlenk/ha-everhome/compare/v0.5.1...v0.6.0) (2026-02-27)


### Features

* add `binary_sensor` platform for door, window, motion, smoke, and water detector devices
* add `light` platform with on/off and brightness control (ColorMode.BRIGHTNESS / ONOFF based on device capabilities)
* add `switch` platform for smart sockets (OUTLET) and irrigation valves (SWITCH)
* add automated CI workflows: auto-pr, auto-merge, auto-release (mirrored from ecowitt_local)


### Bug Fixes

* correct `garagedoor` subtype string to match Everhome API (was `garage_door` — devices were silently dropped)


### Documentation

* update README to clarify only the cover platform has been tested with real hardware


## [0.4.3](https://github.com/alexlenk/ha-everhome/compare/v0.4.2...v0.4.3) (2026-02-21)


### Features

* add comprehensive test infrastructure and CI/CD pipeline ([fcc444b](https://github.com/alexlenk/ha-everhome/commit/fcc444b27c7d0ea53f806f97c672898f2521cf79))
* add professional GitHub Actions workflows and automated release management ([700edc6](https://github.com/alexlenk/ha-everhome/commit/700edc691d74cbc15bd6602d08b28e20f94bb72d))
* expand shutter-type device support and update documentation ([0e99ff9](https://github.com/alexlenk/ha-everhome/commit/0e99ff94fa2880e38e90530c5ef7d58107b2142a))
* re-enable Release Please workflow after repository settings fix ([aaf145e](https://github.com/alexlenk/ha-everhome/commit/aaf145e7a6192aacc1bf00145e479803aaa2b020))
* update Home Assistant to more recent version (2023.12.4) ([7035434](https://github.com/alexlenk/ha-everhome/commit/7035434cd3c11537fb914134f5da900cc2a1f004))
* upgrade to newer pytest-homeassistant-custom-component framework ([e58a92e](https://github.com/alexlenk/ha-everhome/commit/e58a92e4114ae97af1b86596ae347a28ec086c04))


### Bug Fixes

* configure flake8 to use 88 character line length matching black ([a309ec6](https://github.com/alexlenk/ha-everhome/commit/a309ec6daebfad6dddcfdd3dd2c960adf6e7a5ea))
* correct OAuth2 config flow handler inheritance for proper registration ([5929c05](https://github.com/alexlenk/ha-everhome/commit/5929c05b4d29ed0a472621e5aff7ebbd07c628ff))
* disable automatic Release Please to prevent CI failures ([3007f89](https://github.com/alexlenk/ha-everhome/commit/3007f89cd99ef2a551fd1d78d1efcf3cbb668af8))
* disable labeling in Release Please to prevent permission errors ([85eb3ec](https://github.com/alexlenk/ha-everhome/commit/85eb3ec4dd3514aa62dec95a3900efb19bffcb2f))
* pin test dependencies to exact working versions ([a3daff4](https://github.com/alexlenk/ha-everhome/commit/a3daff46f7b4b7785a9c8f254bb5c046e378722b))
* remove unused imports to resolve flake8 linting errors ([563e031](https://github.com/alexlenk/ha-everhome/commit/563e03166bb1998c5473b230ae62ed0290660693))
* resolve aiohttp dependency conflict with Home Assistant ([40b96d8](https://github.com/alexlenk/ha-everhome/commit/40b96d853a69b160e0479238079f94d3dbcb614b))
* resolve aiohttp wheel build failure in GitHub Actions ([8a0da92](https://github.com/alexlenk/ha-everhome/commit/8a0da926307988d7e8ebf39e9c65a5d28f4f5a47))
* resolve all flake8 linting errors ([3cbff2f](https://github.com/alexlenk/ha-everhome/commit/3cbff2fcfde689483329f255a80121ec934b9df6))
* resolve all test failures with comprehensive HTTP mocking and API compatibility fixes ([0762c7e](https://github.com/alexlenk/ha-everhome/commit/0762c7ecdf35bb99ed00114a802caefd47997273))
* resolve black code formatting issues ([320064f](https://github.com/alexlenk/ha-everhome/commit/320064f0cede4128f58346036ae92fe8e576fa5f))
* resolve Hassfest validation issues ([9f6791a](https://github.com/alexlenk/ha-everhome/commit/9f6791a067e492081907b89f3f0941d9921ca035))
* resolve mypy error in config flow handler inheritance ([c54b6d9](https://github.com/alexlenk/ha-everhome/commit/c54b6d913774226e7e08ca8decd3da0b2a06f378))
* resolve mypy type annotation errors ([a825210](https://github.com/alexlenk/ha-everhome/commit/a8252107c9c2550765a2db82b0fab828f86a05b9))
* revert to Home Assistant 2023.1.7 required by test framework ([6f97f72](https://github.com/alexlenk/ha-everhome/commit/6f97f720bfca32e71462962e86de1194897f7fc9))
* solve async context manager mocking issues in coordinator tests ([d29a4e5](https://github.com/alexlenk/ha-everhome/commit/d29a4e5b35cd1900e11a38b2a246d2e7ad32ac31))
* update Home Assistant API compatibility and improve error handling ([e826064](https://github.com/alexlenk/ha-everhome/commit/e826064a3ef4453612d09cbaeadf812d7a8fff9d))
* update Release Please workflow configuration ([39af9fc](https://github.com/alexlenk/ha-everhome/commit/39af9fcdd07a5d3e1b4bcaafdd239c2249ef4558))


### Documentation

* add test status and codecov badges to README ([4c2fd3f](https://github.com/alexlenk/ha-everhome/commit/4c2fd3f97f6701c87dfb9ccc66ca32dac755137c))

## [0.4.2](https://github.com/alexlenk/ha-everhome/compare/v0.4.1...v0.4.2) (2026-02-19)


### Features

* add comprehensive test infrastructure and CI/CD pipeline ([fcc444b](https://github.com/alexlenk/ha-everhome/commit/fcc444b27c7d0ea53f806f97c672898f2521cf79))
* update Home Assistant to more recent version (2023.12.4) ([7035434](https://github.com/alexlenk/ha-everhome/commit/7035434cd3c11537fb914134f5da900cc2a1f004))
* upgrade to newer pytest-homeassistant-custom-component framework ([e58a92e](https://github.com/alexlenk/ha-everhome/commit/e58a92e4114ae97af1b86596ae347a28ec086c04))


### Bug Fixes

* configure flake8 to use 88 character line length matching black ([a309ec6](https://github.com/alexlenk/ha-everhome/commit/a309ec6daebfad6dddcfdd3dd2c960adf6e7a5ea))
* correct OAuth2 config flow handler inheritance for proper registration ([5929c05](https://github.com/alexlenk/ha-everhome/commit/5929c05b4d29ed0a472621e5aff7ebbd07c628ff))
* pin test dependencies to exact working versions ([a3daff4](https://github.com/alexlenk/ha-everhome/commit/a3daff46f7b4b7785a9c8f254bb5c046e378722b))
* remove unused imports to resolve flake8 linting errors ([563e031](https://github.com/alexlenk/ha-everhome/commit/563e03166bb1998c5473b230ae62ed0290660693))
* resolve aiohttp dependency conflict with Home Assistant ([40b96d8](https://github.com/alexlenk/ha-everhome/commit/40b96d853a69b160e0479238079f94d3dbcb614b))
* resolve aiohttp wheel build failure in GitHub Actions ([8a0da92](https://github.com/alexlenk/ha-everhome/commit/8a0da926307988d7e8ebf39e9c65a5d28f4f5a47))
* resolve all flake8 linting errors ([3cbff2f](https://github.com/alexlenk/ha-everhome/commit/3cbff2fcfde689483329f255a80121ec934b9df6))
* resolve all test failures with comprehensive HTTP mocking and API compatibility fixes ([0762c7e](https://github.com/alexlenk/ha-everhome/commit/0762c7ecdf35bb99ed00114a802caefd47997273))
* resolve black code formatting issues ([320064f](https://github.com/alexlenk/ha-everhome/commit/320064f0cede4128f58346036ae92fe8e576fa5f))
* resolve mypy error in config flow handler inheritance ([c54b6d9](https://github.com/alexlenk/ha-everhome/commit/c54b6d913774226e7e08ca8decd3da0b2a06f378))
* resolve mypy type annotation errors ([a825210](https://github.com/alexlenk/ha-everhome/commit/a8252107c9c2550765a2db82b0fab828f86a05b9))
* revert to Home Assistant 2023.1.7 required by test framework ([6f97f72](https://github.com/alexlenk/ha-everhome/commit/6f97f720bfca32e71462962e86de1194897f7fc9))
* solve async context manager mocking issues in coordinator tests ([d29a4e5](https://github.com/alexlenk/ha-everhome/commit/d29a4e5b35cd1900e11a38b2a246d2e7ad32ac31))
* update Home Assistant API compatibility and improve error handling ([e826064](https://github.com/alexlenk/ha-everhome/commit/e826064a3ef4453612d09cbaeadf812d7a8fff9d))


### Documentation

* add test status and codecov badges to README ([4c2fd3f](https://github.com/alexlenk/ha-everhome/commit/4c2fd3f97f6701c87dfb9ccc66ca32dac755137c))

## [0.4.1](https://github.com/alexlenk/ha-everhome/compare/v0.4.0...v0.4.1) (2025-08-02)


### Features

* add professional GitHub Actions workflows and automated release management ([700edc6](https://github.com/alexlenk/ha-everhome/commit/700edc691d74cbc15bd6602d08b28e20f94bb72d))
* expand shutter-type device support and update documentation ([0e99ff9](https://github.com/alexlenk/ha-everhome/commit/0e99ff94fa2880e38e90530c5ef7d58107b2142a))
* re-enable Release Please workflow after repository settings fix ([aaf145e](https://github.com/alexlenk/ha-everhome/commit/aaf145e7a6192aacc1bf00145e479803aaa2b020))


### Bug Fixes

* disable automatic Release Please to prevent CI failures ([3007f89](https://github.com/alexlenk/ha-everhome/commit/3007f89cd99ef2a551fd1d78d1efcf3cbb668af8))
* disable labeling in Release Please to prevent permission errors ([85eb3ec](https://github.com/alexlenk/ha-everhome/commit/85eb3ec4dd3514aa62dec95a3900efb19bffcb2f))
* resolve Hassfest validation issues ([9f6791a](https://github.com/alexlenk/ha-everhome/commit/9f6791a067e492081907b89f3f0941d9921ca035))
* update Release Please workflow configuration ([39af9fc](https://github.com/alexlenk/ha-everhome/commit/39af9fcdd07a5d3e1b4bcaafdd239c2249ef4558))
