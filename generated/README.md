# generated/

What this project computes from its own record ahead of time, and git keeps
because it takes a run a person starts to make. Each is rewritten whole by
the run named beside it, never edited by hand.

- `careers.json` -- one record per person across every term they served,
  joining the General Court's employee numbers into people as the register
  of person numbers below joins them, and never on a name: a number the
  register does not hold stands alone, and the run says so. 2,157 people on
  27 November 2026, as the register and the member pages count them; a
  member who moved chamber within a term is one record, that term listing
  both numbers and both chambers. Rewritten whole by a person's run where
  `db/` is, `python3 src/parse/build_careers.py`, after the register
  changes; preflight holds the file to the register.
- `person_numbers.json` -- the register of person numbers the data API
  publishes (/data/people.json): each person's number, one of the General
  Court's own by a fixed rule (src/lib/people.py), and the General Court
  numbers it was issued for. Unlike the rest of this folder it is never
  rewritten: entries are only added, by `python3 src/ops/person_numbers.py
  --issue`, which a person runs, and a number once issued is never given to
  anyone else. The nightly reads it and never writes it (preflight holds
  that, and that it only grows). First issued 30 October 2026.
- `past_roster.json` -- who sponsored a bill in each term from 1989 to 1998,
  by chamber: one row a person, term and chamber, with the General Court's
  employee number (`gc_employee_number`, unchanged), the name its list of
  members gives, and the seat each bill printed; coverage against 400 House
  and 24 Senate seats in the file's `coverage`. Not a roster: a member who
  sponsored nothing has no row. No party. The House's call of the roll
  (`data/unh/roster/`, read by `src/parse/past_roll.py`) is a second source:
  a row carries the volumes whose roll names the same person, a name is
  placed on a number only where one of the term's sponsors fits it, and the
  names it could not place are listed in the file, attached to no one. The
  1994, 1996 and 1998 volumes' rolls are not read yet. Rewritten whole by a
  person's run,
  `python3 src/parse/build_past_roster.py --apply`, after
  `python3 src/parse/text_sponsors.py --apply` (`src/parse/past_roster.py` places each printed
  surname on a person, and only where the bill's own sponsor rows settle it).
- `manual_seats.json` -- who held each seat at the START of a term, 1989-1990
  to 1997-1998 (1999-2000 is in it for measuring only), read from the Manual
  for the General Court (`data/manuals/`, the Internet Archive's OCR text of
  the editions of 1989, 1991, 1993, 1995, 1997 and 1999): the House from the
  general election's returns (the persons elected are marked, and a district
  whose marks do not equal its seats printed is not `clean`, so nothing rests
  on it), the Senate from the returns and the page of the sitting Senate read
  side by side. Every row keeps its edition and its line in that edition's
  text, and the line as printed. An edition is printed at the start of a term,
  so a seat that changed hands by death, resignation or special election later
  is not in it (`mid_term_changes_not_shown` says so). A row the OCR leaves
  unreadable is marked, never guessed. It is the term's own official seat list
  that `src/parse/past_roster.py` (`settle`) uses to tell two numbers of one
  surname apart, and only where it settles the line with certainty.
  Rewritten whole by a person's run,
  `python3 src/parse/build_manual_seats.py --apply`, which reads all six
  editions or writes nothing; `--measure` prints its agreement with the House
  call of the roll, with `past_roster.json`'s senators and, for 1999-2000, with
  `careers.json`.
- `office_holders.json` -- who held the Governor's office, each Executive
  Council district, the two United States Senate seats and the two
  congressional districts, term by term, with party: 1989-2000 from the
  Manuals (the State Government section's sitting officers, the general
  election's summary, the delegation's page and the list of senators, read
  side by side), 2017-2026 from the Secretary of State's results
  (`collected/election_offices_<year>.json`) with `corrections/officials.json`
  as the second source of the sitting holders, and the winners of 2026 as
  pending rows. 2001-2016 are gaps, listed in the file with the editions that
  would fill them. Every row keeps its sources with the words as printed; a
  name or party the OCR leaves in doubt is empty with the reason; a change in
  mid-term is dated only where a source dates it. Read by nothing yet.
  Rewritten whole by a person's run,
  `python3 -I src/parse/build_office_holders.py --apply`, which reads all six
  editions and all six years of results or writes nothing; without `--apply`
  it prints the table and its diff against the file.
- `gr_ids.json` -- the register of Granite Record's own ids, `gr-` and a
  serial, made for a person the record names and the General Court gives no
  employee number. Kept apart from the General Court's numbers in every file
  that shows either: `gc_employee_number` holds only the General Court's,
  digits only, and `granite_id` only a `gr-` id (`src/lib/gr_ids.py`). Like
  `person_numbers.json` it is never rewritten: ids are only added, by
  `python3 src/ops/gr_register.py --issue`, which a person runs, and one is
  never renumbered, reissued or deleted. If the General Court's number for
  such a person is found later, `--found` records it; the number becomes
  their key and the `gr-` id stays as an alias. Empty when first committed
  (13 November 2026): every person the sponsor route names has a number. An
  id issued by `python3 src/ops/gr_register.py --offices`, for a holder of an office in
  `corrections/officials.json`, also names the place it was issued for
  (`issued_for`), and the model (`src/parse/build_entities.py`) puts it on
  that place's holder under the name it was issued to, and on no one else.
- `moved_addresses.json` -- every address a former member's page has moved
  from, {address: member id}, so each answers with a 301 to the page they
  have now, for good: their seat put right from the bills of their last
  term, or two of their numbers made one page. Like `person_numbers.json`
  it only grows: `python3 src/ops/record_moves.py` merges in what a build
  moved and never drops or re-points an address, a person runs it and
  commits the file, and every build reads it (build_site_v2.keep_moved),
  saying what it moved that is not recorded yet. First recorded 5 November
  2026.
- `person_links.json` -- links between an employee number and its PersonID
  that no General Court view this site reads makes, each settled by a
  person with its evidence. Written by hand only; preflight holds that no
  code writes it. One link, Joyce Fulweiler, 30 October 2026.
- `places.json` -- one list of New Hampshire's places, reconciling the five
  that count them differently (`src/towns/build_places.py`).
- `district_geometry.json` -- NH GRANIT's 2022 district boundaries and town
  outlines, simplified on shared arcs for the district map
  (`src/towns/build_district_geometry.py`, run on the laptop, where the GIS
  zips are). The night publishes it inside `/district_map.json`.
- `topic_model.json` -- the settings `src/parse/topic_model.py` runs with,
  the ones that won its scored comparison of 16 September 2026; a new
  comparison writes new ones.
- `alignment_score.json` -- the timestamp methods scored against the
  hand-timed truth, which the About page states
  (`python3 src/hearings/probe_alignment.py --truth --score-out`).

What the nightly build writes is not here. It is rebuilt on every run and
not tracked: `site/`, `data/` and the JSON beside them at the root, which
`.gitignore` names.
