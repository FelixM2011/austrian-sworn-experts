# Austrian Sworn Experts Lookup (`austrian-sworn-experts`)

> **Created by [Felix Morocutti](https://github.com/FelixM2011)**

English-language, read-only helper for the official Austrian register of
court-appointed sworn experts (*gerichtlich beeidete Sachverständige*) and
interpreters/translation services published under
[JustizOnline](https://justizonline.gv.at/jop/web/exl-suche/sv).

The web UI is at `justizonline.gv.at/jop/web/exl-suche/sv`; this repository
talks to the underlying public JSON API directly — **no login, no tokens,
standard library only**.

## What it does

- List all available filter metadata (52 professional categories/fields, 8
  federal states, ~100 court districts) for experts (`SV`) or interpreters
  (`DO`).
- Search by combination of:
  - **Region** — federal state code `bl` (0 = Vienna … 8 = Vorarlberg),
  - **Field/branch** — one category group, all of its leaves, or single leaf values,
  - **Court/district** — numeric court id from the filter payload, plus any free-text
    query (`q`) for names or specialist keywords.
- Fetch the public detail record for one expert (`code`, e.g. `W45183`),
  including certified fields with validity periods and per-district appearance
  restrictions.

Verified against the live service in December 2026; ~8,150 experts and
~390 interpreter entries were available at that time (numbers drift over
time — always query live).

## Repository layout

```
scripts/
  sv_api.py      # stdlib-only API client + smoke test
README.md        # this file
LICENSE          # MIT, Felix Morocutti
```

`sv_api.py` is designed to be used as a library or run standalone:

```bash
python3 scripts/sv_api.py
# Upper Austria + construction group(73): total hits = 118
# - Mst. Wolfgang Aichinger | ... | LG/Bez.: LG Wels | Thalheim bei Wels
# ...
```

## Quick start (Python)

```python
import importlib.util
spec = importlib.util.spec_from_file_location("sv", "scripts/sv_api.py")
sv = importlib.util.module_from_spec(spec); spec.loader.exec_module(sv)

# All categories, to find the right number for your branch:
for g in sv.field_groups():
    print(g["label"])

# Experts in Upper Austria (bl=3), all of construction group "73":
res = sv.search(bl="3", field_values=sv.group_values("73"), span=25)

# Formatted one-liners with contact details:
for line in sv.fmt(res["list"][:10], "full"):
    print(line)

# Public detail record (fields, validity, restrictions):
det = sv.expert_detail(res["list"][0]["code"])
```

### Option reference (in short)

| Kwargs | Meaning |
| --- | --- |
| `bl="3"` | federal state code: 0=Vienna, 1=NÖ, 2=Burgenland, 3=OÖ, 4=Sbg, 5=Stmk, 6=Ktn, 7=Tirol, 8=Vbg |
| `field_values=[…]` | field category option values (see `group_values(...)`) |
| `court_id="19"` | numeric court/district id from the filter payload (also present in every result's `court.id`) |
| `q="keyword"` | free-text search across names/fields/expert codes |
| `filters_=[{"id": …, "values":[…]}]` | raw filter objects (advanced) |
| `span`, `offset` | pagination server-side (`total` in the response gives the full count) |
| `sort` | one of `RAND`, `NAME_ASC`, `NAME_DESC`, `RELEVANCE` (server list, do not invent) |
| `expert_type="SV"|"DO"` | sworn experts vs. interpreters |

Each result carries a **code** (like `W451830`) that points to the public profile:
`https://justizonline.gv.at/jop/web/expert/<code>`.

## API notes / pitfalls

- The search endpoint takes each filter as a URL-encoded **single JSON object**:
  repeat the `filter=` parameter once per filter. Sending a JSON *array* in one
  parameter returns HTTP 400 (`VALIDATION_ERROR`).
- Sort values come from the live server payload — use them verbatim, not guessed.
- Selecting by category means taking **all leaf option values of that parent group**
  (the web UI does exactly this); single leaves match far fewer experts than people
  expect for a broad branch search.
- Read-only access; no rate limits were observed in practice — keep spans small and
  paginate with `offset`/`span`.

## Data & privacy

This tool only reads the publicly accessible government publication of sworn
expert data (public register). No credentials, no tracking, no data collection.
The examples shown are from the public source.

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 Felix Morocutti.
