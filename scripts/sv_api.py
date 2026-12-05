"""Public read-only client for the JustizOnline / JOP expert-search API (Austria).

Searches the register of court-appointed sworn experts (gerichtlich beeidete
Sachverstaendige) and interpreters/translation services as published at:
https://justizonline.gv.at/jop/web/exl-suche/sv   (experts, ~8.1k records)
https://justizonline.gv.at/jop/web/exl-suche/sprachdienst  (interpreters, ~390)

The backend HTTP API is public and read-only; no login required. Verified
December 2026 against the live service. Standard library only.

API overview
------------
* GET /service/exl/jo/v2/search/filter?expertType=SV|DO ...
    -> {"list":[...], "sortOptions", "defaultSort", "totalExperts"}
    Entry ids: 'field' (groups[].label, e.g. "73 Baugewerbe, Innenarchitektur";
               groups[].options [{value,label},...] -- flat leaf values),
               'bl'    single group; options value/label pairs, see BL map below,
               'court' single group 'Gerichte'; options {value=id-str, label=name},
               'available' (CHECKBOX flag).
* GET /service/exl/jo/v2/search/expert
      ?q=&offset=0&span=N&type=SV|DO...
      [&filter=<urlencoded SINGLE OBJECT {"id","values"}> -- repeat the param
       for each filter; this is NOT a JSON array]
      &seed=<ms>&sort=RAND|NAME_ASC|NAME_DESC|RELEVANCE
    -> {"total", "list":[{code:"W123456", displayName, court{name,id,...},
                         contacts[{street,zipCode,city,phone1,email}], job,...}]}
* GET /service/exl/jo/v2/search/expert/<CODE>   (e.g. W451831) -> full detail:
    firstName/lastName, yearOfBirth, jobs[], fieldAssignments[], cin,
    localRestrictionList (circumscriptions where appearances are restricted),
    status, additionalInformation.

BL option values (id 'bl'): 0=Wien, 1=Niederösterreich, 2=Burgenland,
3=Oberösterreich, 4=Salzburg, 5=Steiermark, 6=Kärnten, 7=Tirol, 8=Vorarlberg.

Field group values: use ALL option values of one groups[] entry to select the
whole parent category (e.g. all ~25 leaves under "73 Baugewerbe..."); the web UI
sends exactly that set. Single leaf values work too but match far fewer cases.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

BASE = "https://justizonline.gv.at/jop"

BL_NAMES = {
    "0": "Wien", "1": "Niederösterreich", "2": "Burgenland", "3": "Oberösterreich",
    "4": "Salzburg", "5": "Steiermark", "6": "Kärnten", "7": "Tirol", "8": "Vorarlberg",
}

SORTS = ("RAND", "NAME_ASC", "NAME_DESC", "RELEVANCE")


class SvrError(RuntimeError):
    """Raised for non-200 responses; has .status and .body."""

    def __init__(self, status: str | int, body: str) -> None:
        super().__init__(f"HTTP {status}: {body[:400]}")
        self.status = status
        self.body = body


def _get(path: str) -> dict[str, Any]:
    req = urllib.request.Request(BASE + path, headers={
        "User-Agent": "Mozilla/5.0 (compatible; austrian-sworn-experts)",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            pass
        raise SvrError(e.code, body or str(e)) from None


def filters_meta(expert_type: str = "SV") -> dict[str, Any]:
    """Full filter payload for the selection UI (fields, bl, court)."""
    return _get("/service/exl/jo/v2/search/filter?expertType=" + expert_type)


# Backwards-compat alias.
filters = filters_meta


def field_groups(expert_type: str = "SV") -> list[dict[str, Any]]:
    """The 'field' groups[].labels/options from the filter payload."""
    meta = filters_meta(expert_type)
    entry = next(x for x in meta["list"] if x.get("id") == "field")
    return entry.get("groups", [])


def group_values(label_prefix: str, expert_type: str = "SV") -> list[str]:
    """All leaf option values of every field group whose label matches the prefix.

    Example: group_values("73") -> all ~25 sub-IDs for '73 Baugewerbe,...'.
    Matching is substring-based and case-insensitive.
    """
    q = label_prefix.strip().lower()
    vals: list[str] = []
    for g in field_groups(expert_type):
        lab = str(g.get("label", "")).lower()
        if lab.startswith(q) or q in lab:
            vals += [str(o["value"]) for o in g.get("options", [])
                     if "value" in o]
    return sorted(set(vals), key=int)


def search(query: str | None = None, field_values=None, bl=None, court_id=
           None, filters_=None, span: int = 15, offset: int = 0,
           sort: str = "RELEVANCE", expert_type: str = "SV") -> dict[str, Any]:
    """Search experts. Returns the server payload {'total','list'}.

    Pass either convenience kwargs (field_values/bl/court_id) or raw filter
    objects via filters_=[{'id':...,'values':[...]}, ...].
    Sort values: see SORTS; default RELEVANCE.
    """
    fl = list(filters_) if filters_ else []
    for key, ids in (("field", field_values), ("bl", bl), ("court", court_id)):
        if not ids:
            continue
        vals = [str(v) for v in (ids if isinstance(ids, (list, tuple)) else [ids])]
        fl.append({"id": key, "values": vals})

    params: dict[str, str] = {
        "q": query or "", "offset": str(offset), "span": str(span),
        "type": expert_type,
    }
    if sort not in (None, ""):
        if sort not in SORTS:
            raise ValueError(f"sort must be one of {SORTS} (server list)")
        params["sort"] = sort
    qstr = urllib.parse.urlencode(params)
    for f in fl:
        qstr += "&filter=" + urllib.parse.quote(
            json.dumps(f, ensure_ascii=False), safe=""
        )
    return _get("/service/exl/jo/v2/search/expert?" + qstr)


def expert_detail(code: str) -> dict[str, Any]:
    """Full public detail record for one expert code, e.g. 'W451831'."""
    norm = code.strip().upper()
    if not (norm and len(norm) >= 6):
        raise ValueError(f"unlikely expert code: {code!r} (expected like W451831)")
    return _get("/service/exl/jo/v2/search/expert/" + norm)


def fmt(experts: list[dict[str, Any]], detail_level: str = "list") -> list[str]:
    """Human-readable lines for results.

    detail_level='compact': name, job, court, city (1 line).
    detail_level='full'  : adds street/zip/phone/email.
    """
    if detail_level == "full":
        out = []
        for e in experts:
            ct = (e.get("contacts") or [{}])[0]
            court = e.get("court") or {}
            out.append(
                f"{e.get('displayName','?')} | {e.get('job','')} "
                f"| {court.get('name','')} | {ct.get('zipCode','')} {ct.get('city','')}"
                + (f" | {ct.get('street','')}" if ct.get("street") else "")
                + (f" | T {ct.get('phone1','')}" if ct.get("phone1") else "")
                + (f" | {ct.get('email','')}" if ct.get("email") else "")
            )
        return out
    out = []
    for e in experts:
        court = e.get("court") or {}
        ct = (e.get("contacts") or [{}])[0]
        out.append(
            f"{e.get('displayName','?')} | {e.get('job','')} "
            f"| Court/District: {court.get('name','')} | {ct.get('city','')}"
        )
    return out


if __name__ == "__main__":  # smoke test (read-only) against the live service
    r = search(field_values=group_values("73"), bl="3", span=5)
    print(f"Upper Austria + construction group(73): total hits = {r.get('total')}")
    for line in fmt(r.get("list") or []):
        print("-", line)
