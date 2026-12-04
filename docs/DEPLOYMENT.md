# Single-server deployment

This packages the existing app for a Linux server with Docker Engine and Compose. FastAPI serves the compiled React UI and API from one origin. One app process and the maintenance commands share a persistent SQLite volume. Caddy is the only service with published ports.

## Target and prerequisites

Shiv chose the existing Vultr server (`45.63.11.163`) and has no domain. **The app is live at [https://45.63.11.163](https://45.63.11.163)**, deployed and verified December 4, 2026. The host runs Ubuntu 26.04 with one CPU, 1.6 GiB RAM and Docker/Compose. Source lives at `/home/shivb/pokemon-teams`; the deployed image is tagged `fbd500ee184fcc4243074f8cd0166ccff052b9e1` (merged in PR #20).

The initial build succeeded after authorized storage cleanup, leaving about 2.7 GiB free (95% used). Check disk space before subsequent builds and monitor other workloads: aim for at least 5 GB free plus their growth allowance. Further cleanup of the other project's backups was deferred by Shiv.

Allow inbound TCP 80/443 and, optionally, UDP 443 in the Vultr and host firewalls. Keep SSH available. Do not publish port 8000. The app trusts forwarded headers because only Caddy reaches it on the private Compose network.

Caddy 2.11.9 explicitly requests Let's Encrypt's `shortlived` ACME profile for IP certificates. These last approximately six days; Caddy renews them automatically using its persistent certificate volume. `default_sni` handles IP clients that omit SNI. See [Let's Encrypt's IP certificate announcement](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability) and [Caddy's issuer settings](https://caddyserver.com/docs/caddyfile/directives/tls#acme). Starting Caddy contacts Let's Encrypt and uses its ACME subscriber agreement. Certificate issuance and renewal require continued public reachability.

## First deployment

Place the reviewed source at `/home/shivb/pokemon-teams` using an authenticated checkout or an SSH transfer. Do not transfer a laptop's `.env`, private keys, dependencies, test profiles or SQLite database. Use the approved commit's short SHA as `APP_VERSION` so an older built image can be selected for rollback.

Create `.env` in that directory:

```dotenv
SITE_ADDRESS=45.63.11.163
APP_VERSION=replace-with-reviewed-commit
```

From that directory:

```sh
docker compose config --quiet
docker compose build app
docker compose run --rm --no-deps caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker compose run --rm --no-deps app python -m app.sync
docker compose up -d --wait
docker compose logs --tail 50 caddy
curl --fail https://45.63.11.163/api/health
```

Require a successful initial sync, a nonempty catalogue and all 18 type-chart rows before review. `health` proves the API/database are reachable; it does not prove the type chart is complete. Check it explicitly:

```sh
docker compose exec -T app python -c "import sqlite3; db=sqlite3.connect('/data/pokemon.db'); assert db.execute('select count(*) from typechart').fetchone()[0] == 18"
```

Verify a publicly trusted certificate without bypassing browser warnings. In a clean browser, sign in, save/reload/reorder a team, generate each difficulty, save an opponent and verify scoped alerts. Recreate the app container and confirm the saved teams persist. Record the observed public URL in the README and requirement audit only after these checks pass. Username entry continues to select shared demo profiles; hosting does not change that approved identity policy.

## Weekly sync and daily backups

Install the entries in [container-cron.example](../deploy/container-cron.example) into `shivb`'s crontab, preserving its existing entries. The example assumes the host uses UTC: weekly sync Monday at 14:00 UTC, daily backup at 04:15 UTC. Verify with `timedatectl`; adjust the entries if the timezone differs. Run each job once manually and then verify one actual scheduled run:

```sh
sh deploy/job.sh sync
sh deploy/job.sh backup
journalctl -t pokemon-sync -t pokemon-backup --since today
```

Both commands use the app image and database volume. A shared `flock` prevents overlapping scheduled maintenance; a busy lock exits nonzero. Logs go to the system journal; configure its retention at the host level. Container logs are capped at three 10 MB files per container.

Backups use SQLite's online backup API, verify the snapshot and retain the seven latest successful snapshots. A failed backup cannot prune the previous good snapshots. Only files named `pokemon-*.sqlite3` inside this app's backup volume are eligible for retention. A host disk failure also loses this volume: copy successful snapshots off the server before treating backups as complete disaster recovery. For example, from a separate machine, use SSH and `docker compose cp` to export a selected snapshot, then copy that file with SCP. Never copy a live database file as a backup.

To inspect available snapshots:

```sh
docker compose exec -T app ls -lh /backups
```

To restore, stop `app` and its scheduled maintenance, export the chosen snapshot, verify it with `PRAGMA quick_check`, and preserve the current database before replacing `/data/pokemon.db`. Keep SQLite WAL/SHM sidecars with the displaced database, then start the app and verify teams. Restoration is an explicit maintenance operation, not part of normal deployment.

## Updates, rollback and CLI demonstration

Before updating, run a backup and record the current source/image version. Deploy a reviewed commit, update `APP_VERSION`, build and run `docker compose up -d --wait`. Named volumes survive container recreation; **do not run `docker compose down --volumes` on the real server**. For an application-only rollback, restore the previous source/config and `APP_VERSION`, then run `docker compose up -d --wait --no-build`. Schema-changing releases need explicit migrations and a compatible recovery plan.

The existing maintenance demonstration stays on the command line:

```sh
docker compose exec -T app python -m app.rewind pikachu:speed=80
docker compose exec -T app python -m app.sync --pokemon pikachu
```

Use a known demo team containing Pikachu and explain the deliberate local edit. This updates the shared catalogue; no simulation endpoint is introduced.

## What CI proves

Deployment checks build the production image, validate the IP-certificate configuration without issuing certificates, load the packaged frontend asset, verify the secure session cookie, save a team, recreate the container and read the team from a verified database snapshot. Backup tests cover an active WAL, retention and failure preserving prior snapshots. Live certificate issuance, external firewall access, scheduled execution and browser review remain deployment checks on the real host.

## Observed production verification — December 4, 2026

- Public HTTPS passed normal certificate validation; HTTP redirects to HTTPS. Let's Encrypt issued the IP certificate. Automatic renewal is configured, but a renewal has not yet been observed.
- The initial real PokéAPI sync loaded 1,351 Pokémon and all 18 type rows without creating change events. Catalogue, team CRUD, all 18 size/difficulty combinations, desktop/mobile UI and opponent saving passed against the public app.
- Recreating the app container preserved both existing teams and the same login session. Docker's restart policy is configured; a full host reboot was not tested.
- The host cron daemon ran the real full sync from 15:40:01 to 15:41:13 UTC: 1,351 Pokémon and 18 type rows, no failures. The temporary probe was removed; the Monday 14:00 UTC sync and daily 04:15 UTC backup entries remain alongside the host's existing jobs.
- CLI rewind set Squirtle's Attack to 40; normal sync restored 48 and recorded the change at 15:45:13 UTC. Only affected profiles received it, dismissal persisted independently, and repeat sync recorded no event. The browser displayed `Attack 40 → 48 · Found Dec 4, 10:45:13 AM EST`.
- The first backup, `/backups/pokemon-20261204T154833.096102Z.sqlite3`, passed `PRAGMA quick_check` and contained 1,351 Pokémon, 18 type rows, four teams and one change event. After Shiv approved the transfer, a copy on his laptop passed the same checks. This is a one-time off-server copy, not automated off-server retention. Daily server backup execution is configured; the first snapshot was run manually. See the [requirement audit](VALIDATION.md) for evidence and remaining submission steps.
