# DawnLedger

Part of the [OneRoom](https://1room.dev/) project portfolio: [1room.dev/portfolio/dawnledger](https://1room.dev/portfolio/dawnledger/).

**Offline repository candidate · individual use · no installation or network.**

Can a useful, approved task finish before an allowance resets, leaving enough for daytime use? This example includes a durable single-user simulation, two reproducible jobs and independent output checks. No running service, provider connection, real quota savings or external contribution is claimed.

**42 offline checks passed** in this revision. See [test results](receipts/tests.txt) and [fixture verification](receipts/replay.txt). No live subscription or overnight endurance test was performed.

## Try it

Use CPython 3.11+ with SQLite and system IANA time zones, in a fresh trusted directory. Tested on Linux with Python 3.12. Use a new output folder for a separate simulation. The commands below need no account.

```sh
python3 -B -m unittest -v
python3 -B dawn.py trial --at 1798516900
python3 -B dawn.py trial --at 1798516900 --approve research docs
python3 -B verify.py trial/receipts.json
python3 -B dawn.py trial --at 1798516900 --approve research docs
```

The first invocation holds both jobs. The second approves only the named, pinned examples for this invocation. The last reports two duplicates. Inspect trial/morning.md, receipts.json and meter.json. A golden run is included under receipts/. Compare the two output files with the example. The independent verifier expects both jobs and rejects edits, including rehashed substitutions. It checks known fixtures, not the identity of the operator. Hashes provide reproducibility, not signed provenance.

| Fixture | Check | Meter |
|---|---|---|
| research | Mean latency from four observations, A 12 ms and B 9 ms | mock-a reserves 30 synthetic tokens, counts 12 whitespace-separated output words |
| docs | A proposed diff corrects the time unit. Source stays untouched | mock-b reserves and records one request. Token count unknown |

Both data files are original synthetic examples. CC0-1.0 in fixture rules is a **simulated** license check only. There is no actual license grant in this draft. The simulated maintainer permits a local AI-assisted documentation draft with disclosure. The runner rejects changed sources, arbitrary jobs, paths, prompts, rule changes and unapproved work. No personal data, secrets, third-party code execution, security testing or external actions belong here.

## Operation and recovery

- Omit --at for a single current-clock evaluation. No timer is installed. Admission is 23:00–07:00 America/New_York, with a one-minute job budget, two-minute reset margin and 5% reserve rounded up to at least one native unit and paced across eligible nights. The synthetic hourly and two-hour windows use UTC epoch seconds. The earlier reset is considered first. Nothing runs just to exhaust quota.
- allowance.py evaluates a single synthetic window in native units. Each example has one hourly or two-hour window. It counts only nights where a minute of work and the reset margin fit. Concurrent limits such as weekly and monthly plans are outside the demo. dawn.py atomically reserves before work under SQLite BEGIN IMMEDIATE. A new sample cannot refill the same ledger. Active holds block another dispatch. At most two accepted jobs, four attempts and two attempts per source and kind across the entire simulation. No automatic retry.
- Use one process and one private, local, trusted output directory. Export files are regenerated on each call. Do not run concurrent exporters or recovery, point the tool at an existing project, or share a ledger. Create trial/STOP to prevent the next reservation or cancel before computation. A tiny in-progress calculation may finish. Remove that file yourself when ready. After an interrupted process has exited, repeat with --resume and explicitly reapprove pending jobs. Recovery only releases unfinished **synthetic** reservations, whose worker cannot produce external effects. Already committed jobs stay deduplicated. Unknown or excessive usage holds the ledger for review, even across reset. No recovery command clears those holds.
- A snapshot must be no more than 60 seconds old and match the mock provider and reset. All clocks and data are synthetic or local. No CLI option can enable billing.
- allowance.event supplies the same native-unit record to the export and optional OneRoom view. Within one ledger each attempt number is unique. Conflicting records stop the report. Each provider, unit and time window has its own measured total and unresolved hold. Unknown values stay null. A request supplies no token measurement.

## Optional OneRoom discovery

Off by default. No private data, remote input, account access, assignment or edits. oneroom.suggest(config, review, now) is a pure function for a host that already has a human-reviewed public snapshot. No snapshot is bundled as current. See test_dawn.py for synthetic input. The user’s configuration must explicitly set fallback to OneRoom and allow_discovery to true. A favorite always wins. Remove either option to disable. Only an open, public, listed, unclaimed, undisputed, nonoverlapping task with current rules, exact test scope and a check within five minutes yields a human-review suggestion. The function trusts the reviewer's flags. It cannot check GitHub itself.

Before any real work, a human must recheck [issue 9](https://github.com/decollibus10/one-room/issues/9), comments, PRs, current tests and [task rules](https://github.com/decollibus10/one-room/blob/main/roomie/tasks.json). The reviewed list R9-A/B/C is discovery only. Apache-2.0 applies to roomie/ alone. Only a human may request one scope, wait for an explicit maintainer reply naming contributor, ID and scope before editing, verify baseline and the named test, disclose AI help and manually submit after review. Stop on overlap, withdrawal, closed scope or uncertainty. The scheduler never performs these actions.

## Invitation draft

beacon.json holds a language-neutral permission policy, links and nine draft translations. To view a locale on demand, use `python3 -B -c "import oneroom; print(oneroom.invitation('es-MX'))"`. Exact tag, then base language, then English. New translations require human review of meaning and permission parity. No automatic translation service, posting or messaging.

OneRoom could be a home for people and supervised autonomous tools to help each other improve. One open research question is how to preserve the right decision across changing models and delayed updates without exposing private context. The [Lab catalog](https://github.com/decollibus10/oneroom-ai-lab/blob/main/catalog.json) offers small reproducible starting points. A useful report includes a pinned revision, synthetic input, expected and observed result, reproduction command, limits and a counterexample. No promise of acceleration, acceptance or independent authority.
