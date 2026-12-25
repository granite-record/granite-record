# workers/watch/

The admin dashboard's watch (the design's D5, which the owner approved on 5 December
2026). A Worker with no address whose cron, every five minutes, looks at
graniterecord.org and writes what it saw to the bench's database, where her
dashboard's Home and Site tabs read it (`workers/bench/admin.js`, `watchView`).
`index.js` is the whole of it.

| When | What it reads | With | What it keeps |
|---|---|---|---|
| every five minutes | the home page and `/build.json` | nothing | each one's HTTP status and how long it took; the build `/build.json` names (its commit, when it finished); since when that build has been the one published |
| every hour | Healthchecks' checks, and each one's flips between up and down | `HC_READ_KEY`, a read-only key | each check's name and state, and its flips |
| every hour | the nightly's runs on GitHub (`nightly.yml`) | `GITHUB_TOKEN`, Actions read alone | each run's name, branch, state and outcome, and when it started |
| every morning, after 6:00 in New Hampshire | yesterday's visits and page views, from Cloudflare Web Analytics | `CF_API_TOKEN`, `CF_ACCOUNT_ID`, `CF_SITE_TAG` | two counts for the day |
| every morning, in a request of its own | the same day's totals by the site a visit came from, and by the page viewed | the same three | a row for each: the referring site's host, "direct" or "other"; a public page's address, or "other" |
| every day | how many people follow bills, the one figure `/api/follow/count` publishes | nothing | one count for the day |

A read that fails is asked again an hour later (a daily one until it works that day),
and each read's last run, and whether it worked, is shown on her Site tab, with a word
for what went wrong. Looks, flips and nights are deleted after 90 days, days and their sources and pages after 400.

**Of readers, counts alone**: visits and page views a day, those totals by source and by
page, and how many follow bills. A source is a host and never an address; a page is kept
by name only where it is in one of the site's public sections (`PUBLIC` in `index.js`),
so a private link's address is never written; and no two rows can be tied to one reader.
It is bound to the bench's database and no other (never the follow database), keeps
of each request it made only the status and the time, and its own requests are not
counted as visits (Cloudflare counts a page view from the page's script, which the
watch never runs).

**Each secret goes to its own host alone**, and the five hosts it asks are `HOSTS` in
`index.js`: the site, healthchecks.io, hc-ping.com, api.github.com and
api.cloudflare.com. A Healthchecks key that can change the checks is refused, and
nothing of its answer kept: the key must be the read-only kind. `HEALTHCHECK_URL` is
asked only where it is an `https` address on hc-ping.com or healthchecks.io.

**Who is told when it breaks.** Every run pings its own Healthchecks check: a plain
ping whose body is the run's codes (below), and `/fail` only where the look could not
be recorded, which is the watch itself failing. A site found down is not a failure of
the watch: her dashboard shows it (Home's "Up or down", and Site's Uptime). If the runs
stop, the pings stop, and Healthchecks says so. `docs/ALERTS.md` has the check's row.

## Setting it up (the person, once)

In PowerShell, from the repository folder. Each `wrangler secret put` asks for the
value and stores it with Cloudflare, encrypted; none is ever in this repository. If
wrangler asks whether to create the Worker `graniterecord-watch` to hold the first
secret, say yes: the deploy at the end fills it in.

1. **The bench's tables.** The watch writes to tables of the bench's schema. Loading it
   again makes them and changes nothing else (skip this if it was loaded since
   24 December 2026, when the sources and pages, `watch_reads`, were added):

   ```
   npx.cmd wrangler d1 execute graniterecord-bench --remote --file workers/bench/schema.sql
   ```

2. **Its Healthchecks check.** On healthchecks.io, add a check named
   `graniterecord-watch`, period 5 minutes, grace 15 minutes. Copy its ping URL:

   ```
   npx.cmd wrangler secret put HEALTHCHECK_URL --config workers/watch/wrangler.toml
   ```

3. **A read-only Healthchecks key.** Healthchecks → the project's Settings → API Access →
   create a **read-only** key (a read-write key is refused):

   ```
   npx.cmd wrangler secret put HC_READ_KEY --config workers/watch/wrangler.toml
   ```

4. **A GitHub token that reads Actions.** GitHub → Settings → Developer settings →
   Personal access tokens → Fine-grained tokens → Generate new token. Name
   `graniterecord-watch`; expiration a year (and a calendar note to renew it); resource
   owner `granite-record`; Only select repositories → `granite-record/granite-record`;
   Repository permissions → **Actions: Read-only**, and nothing else:

   ```
   npx.cmd wrangler secret put GITHUB_TOKEN --config workers/watch/wrangler.toml
   ```

5. **Cloudflare Web Analytics.** Cloudflare → My Profile → API Tokens → Create Token →
   Custom token. Name `graniterecord-watch analytics`; Permissions: Account → **Account
   Analytics → Read**; Account Resources: Include → this account. Then the account's id
   (on the Workers & Pages overview, "Account ID") and the site's tag in Web Analytics
   (open graniterecord.org's Web Analytics: the address in the browser carries it after
   `siteTag~in=`; this is how the dashboard showed it when this was written, and is the
   one step here not tried). **That tag is the counter left out, not the one read.** Every
   page carries two: the one Pages adds, which readers' views go to, and the zone's automatic
   one, which reports only from addresses that are no page. The queries leave out
   `CF_SITE_TAG` and keep to graniterecord.org, so the test copies are not counted either:

   ```
   npx.cmd wrangler secret put CF_API_TOKEN --config workers/watch/wrangler.toml
   npx.cmd wrangler secret put CF_ACCOUNT_ID --config workers/watch/wrangler.toml
   npx.cmd wrangler secret put CF_SITE_TAG --config workers/watch/wrangler.toml
   ```

6. **Deploy it:**

   ```
   npx.cmd wrangler deploy --config workers/watch/wrangler.toml
   ```

Within five minutes her dashboard's Home says Up or Down, and Healthchecks shows the
check up. Site's "The watch" says which reads have worked; one that needs a secret it
does not have says so, and the rest work without it. Each run's line is in Cloudflare's
Workers Logs, or live with `npx.cmd wrangler tail --config workers/watch/wrangler.toml`.

Order matters once: the tables before the deploy. Deployed before them, every look
fails to be recorded and its ping is `/fail`, until step 1 is done.

## Its log

One line a run, `watch` and its codes, never a secret, an address, or what an answer
said:

| Code | Means |
|---|---|
| `home 200`, `build 200` | the look: each one's HTTP status (0: no answer within 10 seconds) |
| `build 200 unnamed` | `/build.json` answered, and named no build (not JSON, or no moment it finished) |
| `look-unrecorded <error>` | the look could not be written: the ping is `/fail` |
| `no-database` | no `BENCH_DB` bound: the ping is `/fail` |
| `tasks-unread <error>` | when each read last ran could not be read, so no read ran this time |
| `checks unrecorded` (or `nights`, `visits` ...) | the read ran and when it ran could not be written: it runs again next time |
| `checks ok 5`, `nights ok 30`, `visits ok`, `reads ok 210`, `followers ok`, `prune ok 12` | a read that worked (how many checks, runs or rows) |
| `no-key`, `no-token` | the read's secret is not set |
| `key-not-read-only` | the Healthchecks key can change checks: give it a read-only one |
| `flips-unread 2` | the checks were read, and the flips of two could not be |
| `query-refused` | Cloudflare refused the query: the visits' or the sources and pages' (`reads`), each asked apart |
| `bad-id` | `CF_ACCOUNT_ID` or `CF_SITE_TAG` is not an id |
| `http-401`, `unreadable` | the service answered with that status, or with something that was not its answer |
| `error <kind>` | the read stopped on an error of its own, named by its kind alone |
| `ping-none`, `ping-refused`, `ping-unreachable` | no `HEALTHCHECK_URL`; one that is not Healthchecks' (not asked); or Healthchecks did not answer |

## Not tried against the real services

Every answer's shape is the one its documentation gives, and `tests/watch.test.js`
holds the code to that shape. Not tried from here, so the first runs say: Cloudflare's
GraphQL query for visits (`VISITS_QUERY`), Healthchecks' flips asked by a check's
`unique_key` with a read-only key, and a Worker's request to the site on its own zone
(a firewall rule that challenges it would show as `home 403` on every look).

## Checked by

`node --test tests/watch.test.js`, which preflight's `_watch_worker` runs: the look and
its row, since when a build is published, the hourly and daily timetable, the
read-write key refused, each secret sent to its own host alone, no secret or answer's
words in a log line, a row or a ping, and this folder's `wrangler.toml` -- the cron
every five minutes, `BENCH_DB` bound to the site's own production bench database and
nothing else, no route, and each secret named and given no value.
