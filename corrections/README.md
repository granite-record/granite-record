# corrections/

What a person corrects or adds to the record by hand. No script writes here:
`preflight.py` fails if a `build_` or `fetch_` script opens one of these files
for writing, or writes into this folder at all. Each file says inside it whose
it is, what it is for and how an entry is added.

| File | What a person put in it | Read by |
|---|---|---|
| `docket_corrections.json` | dates the docket states wrongly, and rows it files under the wrong bill, with the journal and roll call that settle each | `src/parse/narrative.py` |
| `rollcall_corrections.json` | roll calls the roll-call file files under the wrong bill, put under the bill they were on, with the Journal page, the docket rows and the roll call's own fields that settle each | `src/parse/rollcall_parser.py` (`roll_call_bill`, for `rollcalls.json`, for every ballot `build_data.py` keys and for `build_floor_index.py`) |
| `member_corrections.json` | a member's name or party a generator got wrong, with the evidence | `src/parse/build_data.py` |
| `place_corrections.json` | a polling place the Secretary of State's list states wrongly, and the second source | `src/towns/parse_clerks_csv.py` |
| `bill_notes.json` | what a recurring bill number means: HB 1 has been the budget since 1993 | `src/pages/build_site_v2.py` |
| `ballot_results.json` | the statewide vote on each constitutional amendment, from the source each row names | `src/pages/build_site_v2.py`, `learn_numbers.py`, `build_exports.py` |
| `officials.json` | the Governor, the Executive Councillors and the members of Congress, from four official sources; since October 2026 also the Secretary of State, the State Treasurer, the Attorney General, the county officers, the heads of the executive departments and the Supreme and Superior Courts' justices, each with the page it was read from, and a seat's successor with the day they take office (below) | `src/parse/build_members_elect.py`'s `read_officials`, the one reader: the Officials page, the town pages, the district map and `src/parse/officers.py` |
| `members_elect.json` | who a general election's winners are where the name alone cannot say, which races are not final, a winner held off the pages, and, under `prior`, a new winner's earlier service settled (below) | `src/parse/build_members_elect.py` |
| `town_websites.json` | the current website of a town that has moved where the directories still hold the old one, and optionally the town's select board and its contact e-mail, each with the evidence and the day (below) | `src/towns/town_websites.py`, for `town_sites.py`, `parse_town_sites.py`, `town_boards.py` and `build_town_pages.py` |
| `committee_officers.json` | the officers a presiding officer named to each committee for a term whose committee assignments are not yet made -- the House's chairs and vice chairs for 2027–2028, named by the Speaker on 7 December 2026 -- by member number, with the source; read only while the term's assignments are pending (`proceedings.ANNOUNCED`), when a committee named here shows these officers and no members | `src/pages/build_committees.py` (`named_officers`) |
| `status/status.txt` | the state of the session -- session days, deadlines, sine die -- which no published file carries | `src/pages/build_site_v2.py` |
| `vote_lines.json` | the one-line summary of a vote that names a member (a reprimand, a censure, an expulsion, a member's privileges; shown as a "Misc vote"), approved against the Journal's page; such a vote shows only the Journal's words until a line is here. Empty when it was made, 23 October 2026 | `src/parse/journal_motions.py` |
| `name_forms.json` | two forms of one person's name the owner confirmed are the same person (a request filed by "Samuel Hoehn", the member-elect "Sam Hoehn"), with her words, the day and the evidence; a form not here is never guessed | `src/pages/build_lsrs.py` (`name_forms`), matching a request's sponsor |
| `officials_links.json` | who an official is in the General Court's record, where the rule could not be sure: each holder, by the key `src/parse/build_entities.py --links` prints, linked to a member's number (or to no one), with her words, the day and the evidence, and the forms of a name she confirmed (Chris for Christopher). Begun 25 November 2026 with five she confirmed on the review bench | `src/parse/build_entities.py` (`read_owner_links`) |

## Earlier service in `members_elect.json`

A new winner the step marks "prior service not on record" is settled by
hand, under the election's day, in `prior`, keyed by race and the name as the
results print it. `"none"` makes them New; `{"none": true, "evidence": [...]}`
is the same and keeps its reason; `{"terms": [...], "seat": "...",
"evidence": [...]}` makes them Returning, and the provisional page says the
seat and the terms. A record links no member page, because there is none.
The evidence is required in every form but the bare `"none"` and is never
published, and neither is `gc_employee_number`. `_how` in the file has the
whole shape.

## A moved town website in `town_websites.json`

Under `towns`, a town's slug: `website`, the address now; `directories_say`,
what NHDOT's directory and the Secretary of State's list hold, kept beside it
so a later reader sees what changed; `evidence`; `checked_on`. For a town
named here the fetcher asks that address only, its saved pages are read for
that town alone, and the town's page links it and not the directories'. An
entry may add a `board` (`members`, each a name in the town's spelling with a
`role` where the town gives one, and its own `evidence` and `checked_on`),
used in place of NHDOT's board even where the town's own page fails the
current-and-whole rule, and an `email` (`address`, `evidence`, `checked_on`),
drawn on the town offices card in place of NHDOT's. A town not named is as it
was. `python3 src/towns/town_websites.py` says which entries the directories
have caught up with; those may be taken out.

## Legislative officers in `officials.json`

`legislative_officers.entries` names an officer of the House or the Senate the
record on disk does not name yet: the Speaker, the Deputy Speaker, the Speaker
Pro Tempore, the President of the Senate, or either chamber's Majority or
Minority Leader. Each entry is `chamber` (`H` or `S`), `title` (as
`src/parse/officers.py`'s `OFFICE` spells it), `name`, `member_id`, `from` (the
day it began, `YYYY-MM-DD`), an optional `to`, and `source`. It holds the
office until the next term begins unless `to` says otherwise. The Organization
Day officers of 2 December 2026 were entered from the owner's word that day.

## A successor in `officials.json`

Since 23 October 2026 any office or seat in `officials.json` may name who
takes it next, under `"elect"`, and every page shows them as the holder from
the day they take office, by the build's own day: nobody edits the file on
the day. Add one once the result is certified, or once the legislature has
chosen (the Secretary of State and the Treasurer, in December). The names,
numbers and day here are made up:

```json
"2": {
  "name": "Jane Roe", "party": "D", "phone": "",
  "official_url": "https://www.council.nh.gov/district-2",
  "elect": {
    "name": "John Doe", "party": "R", "phone": "(603) 555-0100",
    "official_url": "https://www.council.nh.gov/district-2",
    "source": "https://www.sos.nh.gov/...", "read": "2026-11-20",
    "takes_office": "2027-01-07"
  }
}
```

The successor has the fields a holder of that record has, a name first, the
page it was read from, and `takes_office`, the day as `YYYY-MM-DD`. Before
that day the Officials page says under the holder who takes the office and
when; from it the successor is the holder. Nothing of the holder's is carried
over -- a phone, an email, an address -- so give the successor every way to
reach them, the office's own address included where the record has one, as
the Governor's and a councillor's do. What the record says of the office
stays: `office`, `scope`, `about`, `district`, `title`, `department`. A
holder re-elected to their own seat needs no entry. A successor with no name
or no day stops the build rather than guess one, and `preflight` also asks
for the page it was read from, and for an `official_url` where the holder's
record has one.

The day is entered by hand, because nothing on this disk states it for every
office: Congress turns over on 3 January (the US Constitution's Twentieth
Amendment); the state Constitution (Part Second, Articles 42 and 60) has the
votes for Governor and Council laid before the House and Senate on the first
Wednesday after the first Tuesday of January, and names no day for the oath.

Then set `_checked` to the day of that reading. From a week after a general
election, a `_checked` dated before that week was out is a reminder in
`preflight` (`_officials_rechecked`), which on the night warns and never
holds the site.

An entry that corrects the General Court's own record is applied only while
the record still says what the entry says it says, and one that has stopped
matching is reported by the step that reads it rather than kept quietly.
