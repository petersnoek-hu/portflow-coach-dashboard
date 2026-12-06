# 056 – Evaluaties per week als beeswarm (op Overzicht)

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-06

## Doel

Als **coach** of **gildemeester** wil ik de grafiek "Evaluaties per week" als **beeswarm** zien: één bolletje per evaluatie op de tijdas, in de kleur van de groep vaardigheden (product, sociaal, persoonsvormend), zodat ik in één oogopslag zie wanneer er geëvalueerd wordt en op welk soort vaardigheden.

Vervangt de gestapelde staven van [spec 029](../029-tijdlijn-evaluaties/spec.md) (F1, F4) en raakt de vinkjes van [spec 051](../051-weekgrafiek-vinkjes/spec.md).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

- Groepen vaardigheden (product, sociaal, persoonsvormend) en hun codes: [vaardigheden-openict.md](../../docs/vaardigheden-openict.md)
- Wat telt als evaluatie, behaald en openstaand: [voortgangsregels.md](../../docs/voortgangsregels.md); de telling van spec 029 F3, F3a blijft
- Kleuren: [design-system.md](../../docs/design-system.md)

## Functionele eisen

- [x] **F1 – Beeswarm op Overzicht.** De beeswarm staat op de pagina **Overzicht**, **onder de studententabel** (verplaatst 2026-12-06 op verzoek van de gebruiker; eerst op Evaluaties, waar hij de gestapelde staven van spec 029 F1, F4 verving). Hij gaat over dezelfde studenten als de tabel, na de filters van Overzicht (wie, semester, project, gilde, eigen keuzelijsten); zoeken in de tabel verandert de grafiek niet. Een horizontale tijdas over de semesterperiode, **per dag**, met de weken als raster (verticale lijnen op maandag, eronder "W1" en de maandag, bijvoorbeeld "6/10"). Elke evaluatie (één vaardigheid in een verzoek, spec 029 F3) is één bolletje op de dag van indienen (spec 029 F3a). Bolletjes die elkaar zouden raken, schuiven verticaal uit elkaar, om een middenlijn heen.
  - *Acceptatie:* drie evaluaties op dezelfde dag staan als drie bolletjes boven elkaar op die dag; een evaluatie van een dag later staat iets rechts daarvan.
- [x] **F2 – Kleur per groep, alles vol.** Elk bolletje is gevuld in de LEF-kleur van de groep van zijn vaardigheid ([design-system.md](../../docs/design-system.md#vaardigheidscategorieën-uit-lef)): product, sociaal of persoonsvormend. De status (behaald, ingediend bij collega, ingediend bij mij) verandert het bolletje niet (gekozen 2026-12-06). Op één dag staan de groepen bij elkaar (product, sociaal, persoonsvormend). Onder de grafiek staat een legenda met de drie groepen.
  - *Acceptatie:* een behaalde OC en een openstaande OC zien er hetzelfde uit (grijsblauw); een PL is groen.
- [x] **F3 – Vinkjes blijven.** De vinkjes van [spec 051](../051-weekgrafiek-vinkjes/spec.md) (behaald, ingediend bij collega, ingediend bij mij) blijven, als filter: een soort zonder vinkje heeft geen bolletjes. Ze hebben geen kleurvakje meer, want de kleur is nu de groep.
  - *Acceptatie:* zonder vinkje bij "behaald" staan alleen nog openstaande evaluaties in de grafiek.
- [x] **F4 – Hover en klik.** Bij hover (of focus) toont een bolletje: student, vaardigheid (code en naam), het niveau of "?", de datum van indienen, en bij behaald de datum van beoordelen en de beoordelaar, bij openstaand bij wie het is ingediend. Een klik opent de evaluatiepagina van dat verzoek ([spec 039](../039-evaluatie-voorbereiden/spec.md)); een evaluatie zonder verzoek is niet klikbaar.
  - *Acceptatie:* een klik op het bolletje van "PL & BD 2e evaluatie" opent /evaluaties/<id> van dat verzoek.
- [x] **F6 – Eén student oplichten.** Ga je in de studententabel boven de grafiek met de muis over de naam van een student (of staat de focus op die naam), dan worden alle bolletjes grijs behalve die van die student; die blijven in hun kleur en vallen extra op. Ga je eraf, dan is alles weer in kleur. *(Toegevoegd 2026-12-06 op verzoek van de gebruiker.)*
  - *Acceptatie:* hover over "Lotte de Vries" → alleen haar bolletjes zijn gekleurd, de rest is lichtgrijs; muis weg → alles weer gekleurd.
- [x] **F5 – Lege toestand.** Zoals spec 029 F5 en spec 051 F3 ("Alle soorten staan uit…"). Zonder studenten op Overzicht staat er geen grafiek (de lege staat van spec 004).

### Buiten scope

- De compacte voortgangstabel (spec 029 F7–F11).
- De weekgrafiek met blokjes op de studentpagina ([spec 032](../032-studentpagina/spec.md)); die blijft zoals hij is.

## Schermen

Geen eigen ontwerp; schets:

```
 W1 1/9   W2 8/9   W3 15/9  W4 22/9  W5 29/9
   │        │   ●    │        │  ●     │
   │  ●     │  ●●●   │   ●    │ ●●●    │
   │ ●●     │ ●●●●●  │  ●●    │●●●●●   │
 ──┴────────┴────────┴────────┴────────┴──
   ● product   ● sociaal   ● persoonsvormend
   ☑ behaald  ☑ ingediend bij collega  ☑ ingediend bij mij
```

## Data

- **Bron:** de lokale database, zoals spec 029; geen nieuwe Portflow-aanroepen.
- Geen grafiekbibliotheek: inline SVG of HTML/CSS ([architectuur.md](../../docs/architectuur.md)). De posities worden op de server berekend.

## Technische eisen

- De telling blijft op één plek (spec 029); alleen de weergave verandert.
- Tests met verzonnen namen.

## Open vragen

- [x] 1. Welke grafiek? Alleen op de pagina Evaluaties (F1).
- [x] 2. Status? Alles vol, alleen de groep telt (F2); de vinkjes blijven als filter (F3).
- [x] 3. Hover en klik? Tooltip, en een klik opent de evaluatie (F4).
- [x] 4. Tijdas? Per dag (F1).

## Logboek

- 2026-12-06 – spec aangemaakt op verzoek van de gebruiker, met een voorstel en open vragen
- 2026-12-06 – vragen beantwoord door de gebruiker; F1–F5 uitgewerkt (vinkjes blijven als filter, zelf gekozen omdat de gebruiker er niets over zei). Status in bouw
- 2026-12-06 – gebouwd: `timeline.swarm` (dezelfde evaluaties en dag van indienen als de staven, op de dag in een SVG-viewBox van 1000 breed) en `timeline._place` (beeswarm om een middenlijn, met alleen buren in de buurt; 600 bolletjes op één dag in 0,4 s). Inline SVG in `evaluations.html` met per bolletje een `<title>` (tooltip) en een link naar de evaluatiepagina; legenda met de drie groepen, vinkjes van spec 051 zonder kleurvakje (`swarm_kinds` in `_week_legend.html`). `timeline.week_counts` en `timeline.scale` zijn weg (niet meer gebruikt); de tests van de telregels van spec 029 tellen nu de bolletjes per week (`tests/test_timeline.week_totals`). Nagekeken in Chrome met de demogegevens (77 bolletjes). De tooltip is die van de browser (verschijnt na een korte vertraging). Status klaar
- 2026-12-06 – F6 toegevoegd op verzoek van de gebruiker: bij hover over een naam alleen die student in kleur. Status in bouw
- 2026-12-06 – F6 gebouwd: elk bolletje heeft `data-student`; `app.js` zet bij hover of focus op de naam in de compacte tabel `is-focus` op de grafiek en `is-on` op de bolletjes van die student (CSS maakt de rest grijs). Test in `tests/test_workload.py`. Het oplichten zelf is niet met de hand in de browser geprobeerd. Status klaar
- 2026-12-06 – op verzoek van de gebruiker verplaatst naar Overzicht, onder de tabel (F1, F5, F6). Status in bouw
- 2026-12-06 – verplaatst: `_swarm.html` (eigen kaart onder de tabel op Overzicht) met de studenten van de tabel na de filters (ontdubbeld als een student in twee groepen staat); links naar de evaluatie met `van=overview`; het oplichten werkt op de namen in `#student-table`; de vinkjes sturen zonder geldig terugadres naar Overzicht. Tests in `tests/test_timeline.py` en `tests/test_submitted_to.py` gaan nu over Overzicht. Nagekeken in Chrome met de demogegevens. Het oplichten bij hover is niet met de hand geprobeerd. Status klaar
