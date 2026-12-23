# records/

Official lists and documents, kept as they were published. Nothing here is
edited by hand or rewritten by a build; a correction goes in `corrections/`.

- `rollcalls/` -- the roll calls of every past session year since 1999,
  `RollCallSummary_<year>.txt` and `RollCallHistory_<year>.txt`, in the shape
  of the General Court's download. The General Court publishes only the
  current session's file, so a past year is here and nowhere else:
  `src/fetch/gc_db/fetch_rollcalls_db.py` read it out of the General Court's
  database, or `src/lib/freeze_term.py` kept it when the term ended. Read by
  `src/parse/build_data.py`, `src/parse/rollcall_parser.py` and
  `src/hearings/build_floor_index.py`.
- `districts/` -- the congressional, Executive Council, Senate and House
  districts and the towns and wards in each, which the town lookup stands on.
  `src/towns/parse_districts.py` reads them every night;
  `src/towns/parse_sos_districts.py` holds them against the Secretary of
  State's published table.
- `sources/` -- documents saved byte for byte: the Secretary of State's clerk
  and polling-place list, county roster and district table, and NHDOT's
  directory of municipal officials. The readers in `src/towns/` turn them
  into the files in `collected/`. The Secretary of State's general election
  results, `<year>-ge-house-<county>*.xls(x)` and
  `<year>-ge-state-senate-district-1-24*.xls`, under the names it gave them,
  are read by `src/parse/parse_sos_results.py` into
  `collected/election_<year>.json`. NH GRANIT's shapefiles go in `sources/gis/`
  and are not tracked. Also the Senate's Public Guidance for Committee
  Meetings of September 7, 2021, which `src/pages/guides.py` cites for how
  the Senate takes sign-ins, written testimony and requests to speak.
- `sources/printouts/` -- the person's printouts of the official pages the
  How-To guides and Learn pages rest on (most nh.gov agencies refuse this
  project's machines, so a person prints the page and the guide's claims
  record what it says). `INDEX.csv` is tracked: each printout's file name,
  the page's title and address, the day it was printed, the guides and Learn
  pages citing that address, and the file's sha256. The PDFs themselves are
  not tracked (about 75 MB; the person's decision of 26 October 2026) and
  live on the person's computer; `python3 src/ops/file_printouts.py
  <download folder>` copies them in under their indexed names, and
  `--check` says which are missing.
- `sources/constitution/` -- the state Constitution as nh.gov publishes it:
  the portal's list of its pages (`index.txt`) and one file a page, Part First
  and Part Second's eleven divisions. The host refuses a script, so each page was
  read in a browser on 17 October 2026 and is saved as the page's own data
  held it -- not byte for byte -- under a comment giving the address, the day
  and the sha256 of what follows. Read by `src/parse/parse_constitution.py`
  into `collected/constitution.json`; saved again by a person when an
  amendment is ratified.
- `sources/chamber_rules/` -- the rules of the House and of the Senate, each
  the PDF the chamber publishes, byte for byte as a person saved it on 23
  December 2026: the House's of 2025-2026, as of December 17, 2025, and the
  Senate's of 2027-2028, dated 12/02/2026. `INDEX.json` gives each one's
  address, the day it was saved and its sha256. Read by
  `src/parse/parse_chamber_rules.py` into `collected/chamber_rules.json`.
- `docket_abbrev.json` -- the General Court's own key to its docket's
  abbreviations, copied verbatim; read by `src/parse/referrals.py`.

The current session's files from the General Court -- `Docket.txt`,
`RollCallSummary.txt`, `GeneralCodes.txt` and the rest -- are at the root,
where the night installs all fourteen every day.
