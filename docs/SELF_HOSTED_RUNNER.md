# Workday and Helix banks from your own machine (self-hosted runner)

**Why.** Workday (MUFG, Julius Baer, FIL Fondsbank, Santander Consumer, Postbank, Debeka) answers `429 Too Many Requests` to
every request from GitHub-hosted runners, even to `robots.txt` (since 2026-11-17). The block is on the address range, not on
our request rate, so the only honest fix is to read these sources from a normal address: a runner on your machine.
Since 2026-12-04 the Helix job boards (`*.helixjobs.com`: Frankfurter Volksbank, Volksbank Koeln Bonn, Wiesbadener Volksbank,
VR Bank Dreieich-Offenbach, VR-Bank Bonn Rhein-Sieg, Volksbank Kurpfalz, Sparda-Bank West / Suedwest, PSD Bank Hessen-Thueringen,
Taunus-Sparkasse, Kreissparkasse Koeln, RSGV) time out from GitHub-hosted runners (even `robots.txt`: read timeout after 20 s),
so they are read from the same runner. In total 19 sources: 6 Workday + 12 Helix + Rentenbank (Umantis answers 403 to GitHub IPs).
Sources that need it carry `options.run_on: self-hosted` in `config/banks.yaml`.

## One-time setup (about 10 minutes)

1. **Machine.** Any computer or small server with Python 3.11 that is switched on when the job runs
   (Sunday 09:17 UTC = 10:17 winter / 11:17 summer time in Germany). A laptop is fine; if it is off, the job waits up to 24 h.
2. **Repository must be private.** Never attach a self-hosted runner to a public repository.
3. **Register the runner.** GitHub, repository `vesska25/job_search`: *Settings -> Actions -> Runners -> New self-hosted runner*,
   pick your OS and run the shown commands. When `./config.sh` asks for labels, enter `workday`
   (the job needs `self-hosted` + `workday`). Then start it: `./run.sh` (or install it as a service: `sudo ./svc.sh install && sudo ./svc.sh start`).
4. **Switch it on.** *Settings -> Secrets and variables -> Actions -> Variables -> New repository variable*:
   name `WORKDAY_RUNNER`, value `true`.
5. **Test.** *Actions -> Workday banks (self-hosted runner) -> Run workflow* with `dry_run` ticked, then read the log:
   the 19 sources should say `Found N vacancies` instead of `429`.

## What changes once `WORKDAY_RUNNER=true`
- The weekly job on GitHub (`job-monitor.yml`) **skips** the 19 sources, so their health status is written by one place only.
- `job-monitor-workday.yml` runs them every Sunday and sends new matches to the same Telegram chats.
- Without the variable nothing is queued and nothing changes: the banks keep failing visibly in the health report.

## Switch it off
Delete the variable or set it to anything but `true`. Stop the runner with `./run.sh` Ctrl+C (or `sudo ./svc.sh stop`).
