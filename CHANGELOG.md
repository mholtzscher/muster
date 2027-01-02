# Changelog

## [0.11.0](https://github.com/mholtzscher/muster/compare/v0.10.0...v0.11.0) (2027-01-01)


### ⚠ BREAKING CHANGES

* Per-filter and per-hook MUSTER_* environment variables are removed (use CLI flags or config.toml), and --force-update no longer prints an upfront reset preview list before resetting repositories.

### Features

* **cli:** add color/XDG/completions/dry-run/json, strict config checks, and help sections ([#49](https://github.com/mholtzscher/muster/issues/49)) ([6fdfb47](https://github.com/mholtzscher/muster/commit/6fdfb47668edc1e35af57bcb19cced81e448f9c7))


### Code Refactoring

* simplify git updates, config precedence, and terminal UI ([#51](https://github.com/mholtzscher/muster/issues/51)) ([7df61ad](https://github.com/mholtzscher/muster/commit/7df61adc119278f63511a0b5eda88a1641592865))

## [0.10.0](https://github.com/mholtzscher/muster/compare/v0.9.2...v0.10.0) (2026-12-30)


### Features

* **cli:** align repository output and show a spinner during sync ([#42](https://github.com/mholtzscher/muster/issues/42)) ([8ee367a](https://github.com/mholtzscher/muster/commit/8ee367a4f5bbdbbda445fd9b91044d7579893421))

## [0.9.2](https://github.com/mholtzscher/muster/compare/v0.9.1...v0.9.2) (2026-12-29)


### Bug Fixes

* **cli:** put blank lines between sync reports instead of below headers ([#40](https://github.com/mholtzscher/muster/issues/40)) ([c61150e](https://github.com/mholtzscher/muster/commit/c61150ea9442180b942b84a92b63810394c8a185))

## [0.9.1](https://github.com/mholtzscher/muster/compare/v0.9.0...v0.9.1) (2026-12-29)


### Bug Fixes

* **github:** discover private repositories shared by other users ([#38](https://github.com/mholtzscher/muster/issues/38)) ([eed3c44](https://github.com/mholtzscher/muster/commit/eed3c440b1a623ee362ba7dfcfb6880c09e29249))

## [0.9.0](https://github.com/mholtzscher/muster/compare/v0.8.0...v0.9.0) (2026-12-29)


### Features

* **cli:** sync configured users and accept verbosity flags on the root command ([#36](https://github.com/mholtzscher/muster/issues/36)) ([1aca398](https://github.com/mholtzscher/muster/commit/1aca3986c1c94f2fa768fe7aabb8a698db4b03ce))

## [0.8.0](https://github.com/mholtzscher/muster/compare/v0.7.0...v0.8.0) (2026-12-29)


### Features

* **cli:** show and initialize the Muster config file ([#35](https://github.com/mholtzscher/muster/issues/35)) ([ce4edc2](https://github.com/mholtzscher/muster/commit/ce4edc218c16a17b8569532c62060573eed2efba))
* **cli:** sync configured organizations when muster runs without arguments ([#34](https://github.com/mholtzscher/muster/issues/34)) ([3002c92](https://github.com/mholtzscher/muster/commit/3002c923e3b89642df2e4957e52f34b6044d2e23))
* **config:** expand tilde in TOML dir ([#32](https://github.com/mholtzscher/muster/issues/32)) ([d0dc851](https://github.com/mholtzscher/muster/commit/d0dc851e477b98b6c247d306230fd521f3459a4a))

## [0.7.0](https://github.com/mholtzscher/muster/compare/v0.6.0...v0.7.0) (2026-12-29)


### Features

* **filter:** support repository filtering with per-target config ([#26](https://github.com/mholtzscher/muster/issues/26)) ([3a3ccbe](https://github.com/mholtzscher/muster/commit/3a3ccbe120412ccabc3902e830e25df39ae17fa8))
* **hooks:** add post-clone and post-update shell hooks ([#24](https://github.com/mholtzscher/muster/issues/24)) ([6c82f78](https://github.com/mholtzscher/muster/commit/6c82f78158d55127baa370d032d032a786e230f3))
* **progress:** show elapsed timer starting at three seconds ([#30](https://github.com/mholtzscher/muster/issues/30)) ([1b8f689](https://github.com/mholtzscher/muster/commit/1b8f6894a4a08f0dc9b641aa6bab2665e74b68f5))
* **sync:** allow primary checkouts with linked worktrees ([#31](https://github.com/mholtzscher/muster/issues/31)) ([b18b0b8](https://github.com/mholtzscher/muster/commit/b18b0b817dd79a36f6e4b5063dac6319b8b5b68a))


### Performance Improvements

* **sync:** speed up forced resets ([#29](https://github.com/mholtzscher/muster/issues/29)) ([6f5c032](https://github.com/mholtzscher/muster/commit/6f5c032c77f5f7dc4c1d614cde9d4dd59f8f505a))

## [0.6.0](https://github.com/mholtzscher/muster/compare/v0.5.1...v0.6.0) (2026-12-28)


### Features

* **cli:** rename jobs to workers and default to eight ([#22](https://github.com/mholtzscher/muster/issues/22)) ([7a4da6c](https://github.com/mholtzscher/muster/commit/7a4da6c52536bb360277a886844adabd72884abe))

## [0.5.1](https://github.com/mholtzscher/muster/compare/v0.5.0...v0.5.1) (2026-12-27)


### Bug Fixes

* **git:** allow safe updates on case-insensitive checkouts ([#20](https://github.com/mholtzscher/muster/issues/20)) ([160d351](https://github.com/mholtzscher/muster/commit/160d351f9b8f77e68ec25934ed7eb7bf0511f029))

## [0.5.0](https://github.com/mholtzscher/muster/compare/v0.4.0...v0.5.0) (2026-12-24)


### Features

* **cli:** load sync preferences from environment variables and TOML ([#15](https://github.com/mholtzscher/muster/issues/15)) ([95affa1](https://github.com/mholtzscher/muster/commit/95affa12e16fc8827d75b39af9db22136a6546af))
* **clix:** derive CLI arguments and configuration from one schema ([#16](https://github.com/mholtzscher/muster/issues/16)) ([9873f71](https://github.com/mholtzscher/muster/commit/9873f71546e7238def31209c96b606f70aef1ab5))
* **update:** explain why file safety checks block updates ([#13](https://github.com/mholtzscher/muster/issues/13)) ([18e1d61](https://github.com/mholtzscher/muster/commit/18e1d61d2b48563c28114bfa3c0c228650234765))

## [0.4.0](https://github.com/mholtzscher/muster/compare/v0.3.0...v0.4.0) (2026-12-23)


### Features

* **cli:** print the package version with --version or -V ([#12](https://github.com/mholtzscher/muster/issues/12)) ([d95431c](https://github.com/mholtzscher/muster/commit/d95431ccb4f003743a0956b2b27dce18ba0f249d))
* **cli:** show progress while discovering repositories ([#9](https://github.com/mholtzscher/muster/issues/9)) ([392f6fb](https://github.com/mholtzscher/muster/commit/392f6fb70e310bce133a5009709f10e0ac4ac4ef))


### Bug Fixes

* **report:** show that Muster skipped archived repositories ([#11](https://github.com/mholtzscher/muster/issues/11)) ([c980707](https://github.com/mholtzscher/muster/commit/c98070779b13cbffb223108d3e124eb097a0eebf))

## [0.3.0](https://github.com/mholtzscher/muster/compare/v0.2.0...v0.3.0) (2026-12-23)


### ⚠ BREAKING CHANGES

* **cli:** Use muster instead of reposync in scripts and release downloads. Commands and flags are unchanged.

### Code Refactoring

* **cli:** rename reposync to muster ([#6](https://github.com/mholtzscher/muster/issues/6)) ([702e73f](https://github.com/mholtzscher/muster/commit/702e73f650381a7b4c3c514f3e2fc8c91d5d6959))

## [0.2.0](https://github.com/mholtzscher/reposync/compare/v0.1.0...v0.2.0) (2026-12-23)


### Features

* **cli:** show active repositories and elapsed time during sync ([#4](https://github.com/mholtzscher/reposync/issues/4)) ([4c578fd](https://github.com/mholtzscher/reposync/commit/4c578fd3299a455d7a3d853e8df580ea35c979db))

## 0.1.0 (2026-12-23)


### Features

* clone and sync GitHub owner repositories with RepoSync ([d88968f](https://github.com/mholtzscher/reposync/commit/d88968f764207825a478c292404400bb9a6015a0))
* clone and sync GitHub repositories by owner ([78fa5c1](https://github.com/mholtzscher/reposync/commit/78fa5c17dd123de78afa8a205c8faa4464189a55))
* clone into exclusively reserved directories without custom FFI ([a4441c7](https://github.com/mholtzscher/reposync/commit/a4441c7dc8c37c046f1a53add5e4cf4f5cefb6a3))
