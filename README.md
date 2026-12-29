# blood-tutor

Native terminal Socratic tutor written in [Anomaly Co's Blood](https://github.com/anomalyco/blood) language. Version 2.3.0 adds a **Convex learning track** to the original Blood cards (v2.2.0: 10 core Blood cards plus 3 optional Trinkey LED exercises).

- Blood cards are real Blood exercises: you edit code inline and press `t` to run `blood test`.
- Convex cards are Socratic notes pages: you do small hands-on steps in a scratch Convex project (`npx convex dev`), write your answer in the notes, press `t` to record it, and use `a` / `h` to talk it through with the tutor.
- The tutor pane streams replies from the `claude` CLI (Claude Code). It asks questions and gives hints instead of handing over answers.

## 1. Clone

The repo is private, so the Mac needs GitHub access (for example `gh auth login`, or an SSH key on your GitHub account).

```sh
mkdir -p ~/Code && cd ~/Code
gh repo clone Benanna2019/blood-tutor
# or: git clone https://github.com/Benanna2019/blood-tutor.git
cd blood-tutor
```

## 2. Install

```sh
./install.sh
```

`install.sh` is safe to re-run. It:

1. Checks the platform (macOS 15+ on Apple Silicon, or Linux x86_64/arm64) and that the Xcode Command Line Tools are installed on macOS (Blood uses them to link programs).
2. Installs **Blood 0.0.19** with the official installer (`https://github.com/anomalyco/blood/raw/v0.0.19/tools/install/install.sh --version 0.0.19`) if `~/.blood/toolchains/v0.0.19/blood` is missing. If you already use another Blood version as your default, it installs 0.0.19 side by side (`--no-default`) and leaves your default alone.
3. Builds blood-tutor with Blood 0.0.19.
4. Installs the binary to `~/.local/bin/blood-tutor`.
5. Prints PATH hints if `~/.local/bin` is not on your PATH (it never edits your shell config).
6. Runs `blood-tutor --version`.

If the hint appears, add this once:

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

## 3. Launch

| Goal | Command |
|---|---|
| Blood cards (default) | `blood-tutor` |
| **Convex track** | `blood-tutor --topic convex` (or `blood-tutor --convex`) |
| One Convex card | `blood-tutor --card convex-05-indexes` |
| List Convex cards | `blood-tutor --list-cards --topic convex` |
| List Blood cards | `blood-tutor --list-cards` |
| Trinkey Exercise 1 | `blood-tutor --trinkey` |
| Version | `blood-tutor --version` |
| Help | `blood-tutor --help` |

### Keys

Normal mode: `e`/`i` edit inline, `t` test (Convex: check your answer), `a` ask the tutor, `h` hint, `n`/`p` next/previous card, `j`/`k` scroll, `Tab` switch pane, `r` reset card, `E` open in `$EDITOR`, `q` quit.

Edit mode: `Ctrl-S` save, `Ctrl-R` save and test, `Esc` save and return, `Tab` inserts 4 spaces.

Ask mode: type your question, `Enter` sends, `Ctrl-J` newline, `Esc` cancels.

## 4. Convex track

Launch with `blood-tutor --topic convex`. The 11 cards, in order:

1. `convex-01-setup`: Setup and the Big Picture
2. `convex-02-schema`: Schema and Tables
3. `convex-03-mutations`: Mutations Write Data
4. `convex-04-queries`: Queries Read Data
5. `convex-05-indexes`: Indexes
6. `convex-06-reactivity`: Reactivity and Live Updates
7. `convex-07-actions`: Actions and the Outside World
8. `convex-08-auth`: Auth and Access Checks
9. `convex-09-scheduling`: Scheduling and Cron Jobs
10. `convex-10-components`: Components
11. `convex-11-capstone`: Capstone, a Small Live App

How a Convex card works:

1. Read the exercise and the tutor's opening question.
2. Do the hands-on steps in a second terminal, in a scratch project:

   ```sh
   mkdir -p ~/convex-scratch && cd ~/convex-scratch
   npm init -y
   npm install convex
   npx convex dev
   ```

   `npx convex dev` asks you to log in to Convex the first time (free account). Leave it running while you work; it pushes your functions and reports errors. Node.js 18+ is required.
3. Back in blood-tutor, press `e`, write your answer in your own words after `ANSWER:`, and press `Esc`.
4. Press `t`. The ANSWER CHECK passes once you wrote at least a sentence. This records that you answered; it does not grade correctness. The understanding check happens in dialogue.
5. Press `a` to explain your answer to the tutor, or `h` for a Socratic hint. The tutor asks questions instead of giving the answer.

Convex card notes are saved in `~/.blood-tutor/cards/<card-id>/src/<pkg>.blood` (plain text notes, despite the extension). Progress for both tracks lives in `~/.blood-tutor/progress.json`.

For a guided session with Claude Code as the tutor, see [TUTOR_PROMPT.md](TUTOR_PROMPT.md).

## 5. Startup command for Claude Code

```sh
cd ~/Code/blood-tutor && ./install.sh && claude "$(cat TUTOR_PROMPT.md)"
```

## 6. Trinkey (optional)

Cards 11 to 13 of the Blood deck are LED exercises for the Adafruit NeoPixel Trinkey M0. They work without the stick: the TUI shows a terminal preview of the LED frames. With the stick plugged in, the LEDs spin blue while tests run, glow Blood red on pass, and settle on steady blue when not passing yet.

- Needs `python3` (standard library only). The bridge script is embedded in the binary and written to `~/.blood-tutor/trinkey_bridge.py`; `bridge/trinkey_bridge.py` is the readable copy.
- `BLOOD_TUTOR_TRINKEY_PORT` overrides the serial port (default `/dev/cu.usbmodem101`, else the first `/dev/cu.usbmodem*`).
- `BLOOD_TUTOR_TRINKEY=off` disables hardware I/O.
- `blood-tutor --trinkey-send R G B` lights all 4 LEDs once.

## 7. Environment

| Variable | Meaning |
|---|---|
| `BLOOD_TUTOR_HOME` | Card and progress folder (default `~/.blood-tutor`) |
| `BLOOD_TUTOR_CONVEX_URL` | Optional HTTP endpoint that receives progress JSON via `curl` after each test |
| `EDITOR` | External editor for `E` |
| `BLOOD_TUTOR_TRINKEY`, `BLOOD_TUTOR_TRINKEY_PORT` | Trinkey options above |

## 8. Development

```sh
~/.blood/toolchains/v0.0.19/blood test
~/.blood/toolchains/v0.0.19/blood check
~/.blood/toolchains/v0.0.19/blood lint
```

Source layout: `src/cards.blood` (Blood deck), `src/convex_cards.blood` (Convex track and answer check), `src/blood_tutor.blood` (TUI, CLI), `src/runner.blood` (workspace and `blood test`), `src/socratic.blood` (tutor prompts and streaming), `src/trinkey.blood` (LED bridge).

## 9. Troubleshooting

- **`blood-tutor: command not found`**: `~/.local/bin` is not on PATH. Run `~/.local/bin/blood-tutor --version`, or add the PATH line from step 2.
- **`install.sh` says Xcode Command Line Tools are missing**: run `xcode-select --install`, finish the dialog, then re-run `./install.sh`.
- **Build fails fetching packages**: the first build downloads Blood packages listed in `package.lock` from GitHub. Check your network or proxy and re-run.
- **Ask (`a`) says the tutor is unavailable**: install Claude Code and log in (`claude` then `/login`), or make sure `~/.local/bin/claude` exists.
- **`npx convex dev` fails**: install Node.js 18 or newer (`node --version`), and run it inside `~/convex-scratch`.
- **A Convex card shows old notes**: press `r` to reset it to the starter notes.
- **Garbled screen**: use a terminal with UTF-8 and at least 100x30 cells; press `q` to quit cleanly.
