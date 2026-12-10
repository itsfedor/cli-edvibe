<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
  <img alt="cli-edvibe — lessons, homework and school data from your terminal" src="assets/banner-light.png" width="100%">
</picture>

<p align="center"><sub><b>Fedor Molodtsov</b> — AI automation engineer · <a href="https://github.com/itsfedor">github.com/itsfedor</a></sub></p>

# cli-edvibe

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://github.com/itsfedor/cli-edvibe/actions/workflows/ci.yml/badge.svg)](https://github.com/itsfedor/cli-edvibe/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-64748B)](LICENSE)

**A command-line interface for building lessons and working with homework, students, and school data in Edvibe.** It turns a JSON lesson specification into platform exercises and gives scripts and AI agents a repeatable interface to everyday teaching workflows.

> **Unofficial and unaffiliated.** This project uses a reverse-engineered private API, which can change without notice. Use your own account, protect student data, and check the platform's terms for your use case.

![A terminal demo of a lesson plan](assets/use-cases/03-lesson-build.gif)

<sub>Recorded CLI output replayed as a terminal animation; the lesson build shown is a dry run.</sub>

## Why it exists

A lesson often starts outside the platform: a handout, a list of exercises, a JSON draft, or an agent's work. Rebuilding each item by hand is repetitive. `cli-edvibe` makes the structure explicit, lets you inspect a plan before a write, and can retrieve existing content for review or backup.

| Workflow | Start here | What happens |
|---|---|---|
| Plan a lesson | `lesson build --dry-run` | Validate a local JSON spec without creating a lesson |
| Browse materials | `materials list` / `materials folders --books` | Find books and library folders |
| Back up a lesson | `lesson dump` | Export sections and exercises, including hidden teacher notes |
| Give and review homework | `homework give` / `homework answers` | Attach exercises or inspect responses |
| Explore school data | `school overview` / `school classes` | Inspect rosters and course analytics |
| Manage the teacher site | `site show` / `site edit` | Read site blocks or apply a patch |

## Installation

Requires Python **3.9+**, an Edvibe account and network access. The base install uses `click`, `requests` and `websocket-client`.

```bash
pipx install git+https://github.com/itsfedor/cli-edvibe.git
cli-edvibe --help
```

Then, in your own terminal, sign in and check the connection:

```bash
cli-edvibe login
cli-edvibe doctor
```

The password prompt is hidden. A successful login caches a session token and user data in `~/.edvibe/session.json` with restrictive permissions; treat that file as a credential. For automation, `EDVIBE_EMAIL` and `EDVIBE_PASSWORD` may be supplied in the environment. Avoid putting passwords in shell history or passing them as command-line arguments.

For a separate school account, `--account school` selects the `EDVIBE_SCHOOL_EMAIL` and `EDVIBE_SCHOOL_PASSWORD` environment variables and a separate `~/.edvibe/session_school.json` cache. Set global options before the command, for example `cli-edvibe --account school doctor`.

The optional `branding` extra adds Pillow for cover and icon operations; `render` adds Pillow and Playwright for generated icon grids. `audio transcribe` also requires a Deepgram API key and sends audio to that service.

## Try it without changing your account

Clone the repository to get the included example, then run its local planner:

```bash
git clone https://github.com/itsfedor/cli-edvibe.git
cd cli-edvibe
cli-edvibe lesson build --file examples/lesson-small-talk.json --dry-run
```

The dry run validates and prints the lesson plan; it does not need an Edvibe connection or create anything. To build for real, select a material with `materials list`, inspect the destination, and pass its ID using `--material`. Real builds create content in your account.

```bash
cli-edvibe materials list
cli-edvibe lesson build --file examples/lesson-small-talk.json --material YOUR_MATERIAL_ID
```

Replace `YOUR_MATERIAL_ID` with the numeric ID of a material you own. Back up existing lessons before modifying them.

## Everyday commands

```bash
# Session and library
cli-edvibe doctor
cli-edvibe --json materials folders --books

# Read-only lesson snapshot; may contain private teacher notes
cli-edvibe lesson dump --lesson LESSON_ID --out lesson-backup.json

# Inspect a student's homework and school roster
cli-edvibe homework answers --student "Student name"
cli-edvibe school overview

# See every option for a command
cli-edvibe homework give --help
```

Replace the example IDs and student name before running. Put global options such as `--json` **before** the command. Running `cli-edvibe` without a command opens a REPL. The legacy `cli-anything-edvibe` executable remains available as an alias.

<details>
<summary><b>Explore command groups</b></summary>

| Group | Selected commands |
|---|---|
| Session | `login`, `logout`, `whoami`, `doctor` |
| Materials and lessons | `materials list`, `materials folders`, `materials move`, `lesson show`, `lesson build`, `lesson dump` |
| Exercises and media | `content show`, `content add-note`, `content upload-image`, `content upload-audio` |
| Homework | `homework give`, `homework show`, `homework answers`, `homework download` |
| Students and school | `students list`, `classroom show`, `school overview`, `school course`, `school retention` |
| Artwork | `book cover`, `book section-icon`, `book lesson-icon`, `book gen-icons` |
| Teacher site | `site show`, `site backup`, `site edit`, `site requests` |
| Import and audio | `import`, `test-english import`, `audio transcribe` |

Use `cli-edvibe GROUP --help` and `cli-edvibe GROUP COMMAND --help` for the full, current options. The protocol and model are documented in [EDVIBE.md](EDVIBE.md).
</details>

## For agents

The included [`cli-edvibe` skill](skills/cli-edvibe/SKILL.md) describes the command surface and safer workflows for agents that support `SKILL.md`.

```bash
npx skills add itsfedor/cli-edvibe -g -y --copy -a hermes-agent
```

The CLI is a tool, not an authorization layer: an agent using your account can perform real writes. Review its plan and destination, limit access to sensitive information, and inspect results after changes.

## Safety and troubleshooting

- **Back up and inspect.** `lesson dump` reads a lesson into JSON. Backups and downloaded answers can contain private student data and teacher notes; store them securely.
- **Dry runs are command-specific.** Check `--help` before assuming a command supports one. A dry run is not proof that the real operation will succeed.
- **A timeout is not a rejection.** When no matching reply arrives, the CLI preserves the cached session and does not retry that timed-out RPC. For a write, its outcome may be unknown: read the target before retrying to avoid duplicates. Other transport failures can behave differently.
- **Don't reset credentials on a silent connection.** `doctor` reports the failed check; a successful connection test does not guarantee every command or platform service will work.
- **Writes have different semantics.** Some commands append, some edit or publish. `test-english import --replace-sections` deletes every exercise in matching sections, including content it did not create. Review the exact target and back up first; not every change is automatically reversible.
- **Third-party services.** Audio transcription sends the recording to Deepgram. Use it only when appropriate consent and authorization are in place.
- **Rate limits.** The client applies per-process pacing and a default cap of 150 RPCs per hour. This is not a platform quota or a guarantee that a given request will succeed.

## Testing

Run offline tests from a checkout, with test and optional image dependencies installed:

```bash
python -m pip install -e '.[branding]' pytest
python -m pytest cli_edvibe/tests -q
```

The live end-to-end tests are skipped unless credentials are supplied. They can create real objects in the connected account; read [the test notes](cli_edvibe/tests/TEST.md) before opting in. A passing offline suite does not establish that Edvibe's private API is currently reachable.

## License

[MIT](LICENSE)
