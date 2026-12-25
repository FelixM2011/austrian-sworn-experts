---
name: sv-expert-search
description: Find Austrian sworn experts (SV) via JustizOnline JOP API.
version: 1.0
author: Felix Morocutti <https://github.com/FelixM2011>
license: MIT
metadata:
  hermes:
    tags: [austria, legal, experts, search, justizonline]
---

# Gerichtlich beeidete Sachverständige suchen (JustizOnline, read-only)

Sucht über die öffentliche Webanwendung `https://justizonline.gv.at/jop/web/exl-suche/sv` nach gerichtlich beeideten Sachverständigen (~8.150) und Dolmetschern (~390). Das Backend-API ist ohne Login per GET erreichbar; vollständige Dokumentation im Modul [scripts/sv_api.py](scripts/sv_api.py).

## Workflow (in dieser Reihenfolge)

1. **Klären, was gesucht wird** – Region? Fachgebiet (welche Tiefe)? Gericht? Freitext?
   - Bundesland-Optionen: `0`=Wien, `1`=NÖ, `2`=Burgenland, `3`=OÖ, `4`=Sbg, `5`=Stmk, `6`=Ktn, `7`=Tirol, `8`=Vbg.
   - 52 Fachgruppen (Nummer = Label-Start): volle Liste via `field_groups()` im Modul printen lassen, dann die passende Nummer/Bezeichnung heraussuchen.

2. **Gruppenwert standard wählen** – alle Blätter einer Gruppe (`group_values("73")` ≈ 22–25 Teilbereiche), nicht nur ein einzelnes Blatt: einzelnes Fachgebiet filtert oft zu stark.

3. Suchen (Modul `scripts/sv_api.py`, stdlib-only):

```python
import importlib.util, sys
spec = importlib.util.spec_from_file_location("sv", "/path/to/scripts/sv_api.py")
sv = importlib.util.module_from_spec(spec); spec.loader.exec_module(sv)

res   = sv.search(bl="3", field_values=sv.group_values("73"), span=25)
det   = sv.expert_detail(res["list"][0]["code"])     # z. B. "W451831"
for L in sv.fmt(res["list"][:10], "full"): print(L)
```

   - `search(q="Mauerwerk", ...)` → Freitextsuche (Name/Sachgebiet/Expertennummer).
   - `filters_=[{"id":..., "values":[...]}]` → Rohfilter bei Bedarf.
   - Detail liefert: `job`, `fieldAssignments[]` (Fachbereich + Gültigkeitszeiträume), `cin`, `localRestrictionList` (in welchen Gerichtsbezirken nur dort vorstellig!), `contacts`, `court`.

4. **Antwort auf Deutsch**, kompakt – erst Namen/Region/Anzahl, dann die Top-5 bis 10 in der Liste von `sv.fmt(list[:N], "full")`. Bei Bedarf Detailabfrage für einen einzelnen Experten via `expert_detail(code)`.

## Pitfalls

- **API-Rate-Limits:** JustizOnline drosselt bei zu vielen parallelen Requests — max. 1 Request/Sekunde, sonst HTTP 429.
- **Fachgebiete sind nicht immer eindeutig:** "Ingenieur" kann Bauingenieur, Maschinenbau, Elektrotechnik usw. bedeuten → beim Nutzer nachfragen oder mehrere Varianten probieren.
- **Adressänderungen:** SVs ziehen um oder ändern Kanzleisitz → API-Daten können veraltet sein; bei wichtigen Terminen Kontakt vorab per Telefon/E-Mail bestätigen.
- **Keine Vollständigkeitsgarantie:** Die Liste erhebt keinen Anspruch auf Vollständigkeit aller registrierten SVs — nur auf die im JOP-Verzeichnis gelisteten.

## Datenquelle

JustizOnline Portal des Bundesministeriums für Justiz: https://www.justizonline.gv.at  
API-Dokumentation: https://www.ris.bka.gv.at (Rechtsinformationssystem)

**Hinweis:** Der Skill nutzt die öffentliche JOP-Suche; keine Anmeldung oder API-Key erforderlich.