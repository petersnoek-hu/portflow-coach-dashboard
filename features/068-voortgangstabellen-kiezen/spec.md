# 068 – Compacte en gedetailleerde voortgangstabel kiezen, met eigen kolommen

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-09

## Doel

Als **coach** of **gildemeester** wil ik op Overzicht én op Evaluaties kiezen welke voortgangstabel ik zie: de **compacte** (veel studenten op één scherm) of de **gedetailleerde** (met filters, groepering en zoeken), of allebei. En ik wil per tabel zelf bepalen welke kolommen erin staan en in welke volgorde, zodat de tabel laat zien wat ík nodig heb.

Vervolg op [spec 065](../065-evaluaties-indelen/spec.md) (Evaluaties indelen) en [spec 066](../066-overzicht-indelen/spec.md) (Overzicht indelen).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil; de keuzes gelden voor de gebruiker van deze laptop.

## Betrokken begrippen

- De twee tabellen:
  - **compact**: de voortgangstabel van [spec 029](../029-tijdlijn-evaluaties/spec.md) F7–F11 (studenten per project in blokken, alleen lezen); ook op de studentpagina ([spec 032](../032-studentpagina/spec.md), F2);
  - **gedetailleerd**: de studententabel van [spec 001](../001-studentenoverzicht/spec.md) met filters, groepering, zoeken, sorteren, legenda, notitie en verbergen.
- Extra kolommen en eigen kolommen: spec 001 F3, [spec 019](../019-eenvoudige-start/spec.md) F9, [spec 024](../024-keuzelijsten/spec.md).
- Filters onthouden: [spec 023](../023-filters-onthouden/spec.md); filters inklappen: [spec 028](../028-filters-inklappen/spec.md).

## Functionele eisen

### Welke tabel

- [x] **F1 – Overzicht.** In Instellingen › Overzicht vervangen twee vinkjes het vinkje "Tabel met behaalde niveaus" (spec 066, F2):

  | Blok | Standaard |
  |---|---|
  | **Voortgang (compacte tabel met voortgang per student)** | uit |
  | **Voortgang (gedetailleerde tabel met voortgang per student, filters en groepering)** | aan |
  | Evaluaties per dag (beeswarm) | uit |
  | Evaluaties per week | aan |

  Wie "Tabel met behaalde niveaus" had aan- of uitgezet, houdt die keuze voor de gedetailleerde tabel. De volgorde op de pagina is die van de tabel (spec 066, F3, aangevuld).
- [x] **F2 – Evaluaties.** In Instellingen › Evaluaties wordt "Voortgang (tabel met de voortgang per student)" (spec 065, F2) twee vinkjes:

  | Onderdeel | Standaard |
  |---|---|
  | **Voortgang (compacte tabel met voortgang per student)** | uit (de keuze van vroeger blijft) |
  | **Voortgang (gedetailleerde tabel met voortgang per student, filters en groepering)** | uit |
  | Evaluaties per week, Werkvoorraad, Te beoordelen door mij, Te beoordelen door collega | ongewijzigd |

  Volgorde op de pagina: compact, gedetailleerd, daarna de rest zoals in spec 065 F3. Beide tabellen gebruiken de keuzelijst "wie" (spec 065, F4). De compacte tabel heet op de pagina "Voortgang", de gedetailleerde "Voortgang (gedetailleerd)".
- [x] **F3 – Allebei mag.** Beide tabellen mogen tegelijk aan staan, op beide pagina's.

### Filters

- [x] **F4 – Compact op Overzicht.** De compacte tabel op Overzicht toont de studenten na de filters van Overzicht (wie, semester, invulling, project, gilde, eigen keuzelijsten), in projectblokken zoals op Evaluaties (spec 029, F10). Zoeken en groeperen horen bij de gedetailleerde tabel.
- [x] **F5 – Filterbalk op Overzicht.** Staat de gedetailleerde tabel aan en de compacte uit, dan blijft alles zoals nu. Staat de compacte tabel aan, dan staat de filterbalk (zonder zoeken) bovenaan de pagina, boven alle blokken, zoals nu al zonder tabel (spec 066, F4); de gedetailleerde tabel houdt dan alleen zoeken, kolommen en legenda.
  - *Acceptatie:* compact en gedetailleerd aan, filter Project = X → beide tabellen tonen alleen de studenten van project X.
- [x] **F6 – Gedetailleerd op Evaluaties.** De keuzelijst "wie" bovenaan Evaluaties geldt ook voor de gedetailleerde tabel. De tabel krijgt verder de overige filters (semester, invulling, project, gilde, eigen keuzelijsten), groeperen en zoeken, maar geen eigen keuzelijst "wie". Deze filters en het in- of uitklappen ervan worden op Evaluaties apart onthouden (spec 023 en spec 028, per pagina). Notitie, verbergen, sorteren, legenda en het invullen van eigen kolommen werken zoals op Overzicht.
  - *Acceptatie:* op Evaluaties "Mijn coachstudenten" en Groeperen: Gilde → de tabel toont mijn coachstudenten per gilde; op Overzicht blijven de filters zoals ze waren.

### Kolommen

- [x] **F7 – Eén instelling per tabelsoort.** Welke kolommen aan staan en hun volgorde is één instelling voor de compacte tabel en één voor de gedetailleerde, op elke pagina waar die tabel staat (Overzicht, Evaluaties en, voor compact, de studentpagina).
- [x] **F8 – Kolommen kiezen.** Per tabel staat een lijst met de kolommen, elk met een vinkje (aan/uit) en knoppen ↑ ↓ om de kolom een plek naar voren of naar achteren te zetten, en een knop Opslaan. De lijst staat in Instellingen › Overzicht én in Instellingen › Evaluaties; het is dezelfde instelling (zoals de beeswarm in spec 066, F6). Hij werkt zonder JavaScript.
- [x] **F9 – Vaste kolommen.** **Student** staat altijd vooraan en staat niet in de lijst. **Behaalde niveaus** (de tien kolommen OC … RE, met hun vraagtekens) is één regel in de lijst: verplaatsbaar, maar altijd aan. In de gedetailleerde tabel staan het potlood (notitie) en het oog (verbergen) altijd achteraan.
- [x] **F10 – Kolommen van de compacte tabel.** Behaalde niveaus, Gilde, Project, Semester, Rol, Coach, Coach (volledig), Gildemeester, Gildemeester (volledig), Invulling en de eigen kolommen (alleen lezen). Standaard aan en in deze volgorde, zoals nu: Behaalde niveaus, Gilde, Project, Semester, Rol, Coach, Gildemeester; de rest staat uit.
- [x] **F11 – Kolommen van de gedetailleerde tabel.** Behaalde niveaus, de eigen kolommen, Gilde, Coach, Coach (volledig), Gildemeester, Gildemeester (volledig), Invulling. Standaard de huidige volgorde en de huidige aan/uit-regels (spec 001 F3, spec 019 F9: eigen kolommen aan; Gilde en Gildemeester aan als ze ergens zijn ingevuld).
- [x] **F12 – Knop Kolommen.** De knop "Kolommen" boven de gedetailleerde tabel blijft (snel aan/uit) en schrijft dezelfde instelling als Instellingen. Verplaatsen kan alleen in Instellingen; de knop heeft een link "Volgorde aanpassen" naar Instellingen › Overzicht.
- [x] **F13 – Nieuwe eigen kolom.** Een nieuwe eigen kolom komt in beide tabellen achteraan; in de gedetailleerde staat hij aan, in de compacte uit. De volgorde in Beheer › Kolommen (spec 024, K4) bepaalt voortaan alleen de Studentenlijst en de volgorde van eigen kolommen die je nog niet zelf hebt verplaatst; de uitleg op die pagina gaat daarover.
- [x] **F14 – Studentpagina.** De compacte tabel op de studentpagina volgt de instelling van de compacte tabel; de regel met het zelfassessment (spec 059) blijft onder de behaalde niveaus staan.
- [x] **F15 – Samenvatting.** De dichte kop van de secties Overzicht en Evaluaties noemt "compacte tabel" en/of "gedetailleerde tabel" in plaats van "tabel" / "voortgang".
- [x] **F16 – Alles verwijderen.** Zet deze keuzes terug op de standaard, zoals de andere weergave-instellingen (spec 014).

### Buiten scope

- Kolommen breder of smaller maken; slepen om te verplaatsen.
- Project, Semester en Rol als kolom in de gedetailleerde tabel (daar zijn ze groepering en ondertitel).
- Elke pagina een eigen kolominstelling (gekozen 2026-12-09: per tabelsoort).

## Schermen

Geen eigen ontwerp; schets van de sectie Overzicht (opengeklapt). De sectie Evaluaties krijgt dezelfde twee kolomlijsten.

```
│ ▣ Overzicht                                              ⌄ │
│   Kies wat je ziet op de pagina Overzicht.                 │
│   ☐ Voortgang (compacte tabel met voortgang per student)   │
│   ☑ Voortgang (gedetailleerde tabel met voortgang per      │
│     student, filters en groepering)                        │
│   ☐ Evaluaties per dag (beeswarm)                          │
│   ☑ Evaluaties per week                                    │
│   [Opslaan]                                                │
│                                                            │
│   Kolommen van de compacte tabel                           │
│   Student staat altijd vooraan.                            │
│   ☑ Behaalde niveaus (OC … RE)        [↑][↓]               │
│   ☑ Gilde                             [↑][↓]               │
│   ☑ Project                           [↑][↓]               │
│   ☐ Invulling                         [↑][↓]               │
│   …                                                        │
│   [Opslaan]                                                │
│                                                            │
│   Kolommen van de gedetailleerde tabel                     │
│   …                                                        │
```

## Data

- Lokale instellingen in de tabel `settings`: per tabelsoort de kolommen die aan staan en hun volgorde. De bestaande keuze `overview_visible_columns` wordt die van de gedetailleerde tabel. Geen Portflow.
- **Privacy:** geen studentgegevens.

## Technische eisen

- Eén plek in de code die de kolommen per tabelsoort, hun standaard en volgorde kent; beide templates, Instellingen en de knop Kolommen gebruiken die.
- `evaluations_layout.py` kent de nieuwe blokken; oude opgeslagen waarden (`table`, `progress`) worden goed gelezen.
- Tests met verzonnen namen: standaard, oude keuze overnemen (F1, F2), kolommen aan/uit en verplaatsen (F8–F11), nieuwe eigen kolom (F13), filters op Overzicht met beide tabellen (F5), gedetailleerd op Evaluaties met "wie" (F6).

## Open vragen

- [x] Kolominstelling per pagina of per tabelsoort? Per tabelsoort (gekozen 2026-12-09).
- [x] Waar instellen? In Instellingen › Overzicht en › Evaluaties; de knop Kolommen bij de gedetailleerde tabel blijft (gekozen 2026-12-09).
- [x] Filters van de gedetailleerde tabel op Evaluaties? De "wie" bovenaan geldt; de tabel krijgt de overige filters en groeperen (gekozen 2026-12-09).
- [x] Kolommen van de compacte tabel? Dezelfde keuze als gedetailleerd, plus Project, Semester en Rol (gekozen 2026-12-09).
- [x] Voorstellen F3, F5, F9, F13 en F14: door de gebruiker goedgekeurd (2026-12-09).

## Logboek

- 2026-12-09 – spec aangemaakt op verzoek van de gebruiker; vier keuzes met de gebruiker gemaakt. Status uitgewerkt, met voorstellen ter bevestiging
- 2026-12-09 – voorstellen goedgekeurd; gebouwd. Nieuw: `table_columns.py` kent de kolommen per tabelsoort (compact: aan/uit en volgorde in `compact_table_columns`; gedetailleerd: aan/uit blijft in `overview_visible_columns`, volgorde in `detailed_table_order`). `evaluations_layout.py` kent `compact` (Overzicht) en `progress_detailed` (Evaluaties); de oude sleutels `table` en `progress` houden hun betekenis. `_table_context(who=…)` geeft de gedetailleerde tabel op Evaluaties de keuze "wie" van bovenaan en eigen onthouden filters. Instellingen › Overzicht en › Evaluaties tonen beide kolomlijsten (route `/instellingen/kolommen/<kind>`, werkt zonder JavaScript). Tests in `tests/test_table_columns.py`; de volledige suite slaagt (1148). In de browser met de eigen database bekeken. Status in bouw tot de gebruiker het heeft bekeken
- 2026-12-09 – door de gebruiker bekeken en op klaar gezet; uitgebracht in versie 0.23.0. Status klaar
