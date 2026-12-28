# Changelog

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
