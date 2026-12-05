# workers/

Cloudflare Workers deployed on their own, each in its own folder with its
own `wrangler.toml`; a person deploys one with
`wrangler deploy --config workers/<name>/wrangler.toml`, never `publish` or
the night.

- `follow/`: email following. The email sender (daily and Saturday runs), the
  follow database's schema, and the address and token helpers it shares with
  `functions/api/follow/`. With `functions/api/follow/`, it is the only code
  that stores, reads back or sends to a subscriber's address, and preflight
  fails if anything under `src/` or at the root names the follow database.
- `night-timer/`: starts the nightly at 08:17 UTC (since 23 October 2026,
  when GitHub's own schedule had begun starting it hours late). One secret, a
  token that can only start this repository's workflows; it stores nothing.
- `live/`: Live Now's data (approved by the person on 26 October 2026). Every
  two minutes it asks YouTube's Data API which House and Senate streams are
  live and writes the day's list to the private R2 bucket
  `graniterecord-live`, where `control.json`, written only by a person, is
  its switch. Deployed with `--env production`, the only configuration with a
  cron; its README says how, and preflight's `_live_layer` holds it.

- `bench/`: no Worker of its own. The shared bench's database schema and the
  code its Pages Functions share (approved by the person on 17 November
  2026), kept outside `functions/` as `follow/`'s is so that none of it can
  become a route; its README says what it keeps and how its database is made.
- `watch/`: the owner's dashboard's watch (approved by the person on
  5 December 2026). Every five minutes it loads the home page and
  `/build.json` and pings its own Healthchecks check; every hour it reads
  Healthchecks' checks and the nightly's runs on GitHub; every morning,
  yesterday's visits and page views and how many people follow bills --
  counts alone. It writes only to the bench's database, which is where her
  dashboard reads it. Its README lists each secret and where it comes from,
  and preflight's `_watch_worker` holds it.

Does not belong here: a page endpoint (`functions/`, which Cloudflare Pages
requires at the root), anything the build runs (`src/`).
