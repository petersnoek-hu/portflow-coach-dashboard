# 059 – Opmaak in het AI-advies tonen

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-11-24

## Doel

Als **coach** of **gildemeester** wil ik het AI-advies en de antwoorden op mijn vervolgvragen leesbaar zien, met vette tekst, opsommingen en kopjes, zodat ik niet tussen losse tekens als `**` en `- ` hoef te lezen.

De modellen (Claude, en lokale modellen als Ministral) schrijven hun antwoorden in Markdown. Het dashboard toont die nu als platte tekst, met de opmaaktekens erin (zie het onderzoek in [spec 040](../040-ai-advies-niveau/spec.md#onderzoek-welk-model-2026-11-22)).

Bouwt voort op het blok "Advies (AI)" van [spec 040](../040-ai-advies-niveau/spec.md).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

- Geen nieuwe; zie [spec 040](../040-ai-advies-niveau/spec.md).

## Functionele eisen

- [x] **F1 – Opmaak tonen.** In het advies per vaardigheid (de uitleg, "Vergeleken met jouw oordeel" en "Nog te laten zien") en in de antwoorden op vervolgvragen wordt Markdown als opmaak getoond.
  - *Acceptatie:* gegeven een antwoord met `**vet**`, dan staat er **vet** (zonder sterretjes).
- [x] **F2 – Welke opmaak.** Ondersteund: alinea's (lege regel), regeleinden, **vet**, *cursief*, `code`, opsommingen (`-`, `*`, `•`) en genummerde lijsten (`1.`), kopjes (`#` t/m `####`, getoond als kleine tussenkop, niet groter dan de koppen van het blok) en een horizontale lijn (`---`).
  - *Acceptatie:* gegeven een antwoord met een kopje, een opsomming en een genummerde lijst, dan staan die als kopje, lijst met bolletjes en genummerde lijst op het scherm.
- [x] **F3 – Veilig.** Het model kan geen HTML, scripts of links in de pagina krijgen: alle tekst wordt eerst ge-escaped; alleen de opmaak uit F2 wordt HTML. Links (`[tekst](url)`) en afbeeldingen worden als gewone tekst getoond.
  - *Acceptatie:* gegeven een antwoord met `<script>` of `<b>`, dan staan die tekens letterlijk op het scherm en wordt er niets uitgevoerd.
- [x] **F4 – Onbekende opmaak blijft leesbaar.** Wat niet in F2 staat (tabellen, citaten met `>`, losse sterretjes) wordt als gewone tekst getoond; er verdwijnt geen tekst.
  - *Acceptatie:* gegeven `3 * 4 = 12` of een Markdown-tabel, dan staat de tekst onveranderd (met regeleinden) op het scherm.
- [x] **F5 – Bestaande adviezen.** Al opgeslagen adviezen en gesprekken worden ook met opmaak getoond; er hoeft niets opnieuw gevraagd te worden.
  - *Acceptatie:* een advies van vóór deze functie toont na het herladen van de pagina de opmaak.
- [x] **F6 – Eigen vragen met opmaak** (toegevoegd 2026-11-24, op verzoek van de gebruiker). Ook de vervolgvragen die de gebruiker zelf stuurt worden met de opmaak van F2 getoond, op dezelfde veilige manier (F3), ook terwijl het antwoord nog wordt gemaakt.
  - *Acceptatie:* gegeven een vraag met `**PL**` en een opsomming, dan staat in het gesprek **PL** en een lijst met bolletjes.

### Buiten scope

- Klikbare links, tabellen, afbeeldingen, syntaxkleuring van code.
- De prompt aanpassen zodat het model geen opmaak gebruikt.

## Schermen

Geen nieuw ontwerp: het blok "Advies (AI)" van [spec 040](../040-ai-advies-niveau/spec.md). Lijsten, kopjes en vet volgen de typografie van [design-system.md](../../docs/design-system.md#typografie) (lettergrootte 14px zoals de huidige tekst; kopjes vet, 14–15px).

## Data

- **Bron:** het opgeslagen advies en de gesprekken van spec 040; geen Portflow.
- **Privacy:** niets nieuws; de tekst blijft op de laptop.

## Technische eisen

- Geen nieuwe dependency: een kleine eigen omzetter in Python (`dashboard/markdown_text.py`), als Jinja-filter `markdown` in de templates. De releasenote (spec 020, R6) gebruikt dezelfde omzetter, zodat de opmaak op één plek staat. De opmaak wordt bij het tonen gemaakt; de opgeslagen tekst blijft ongewijzigd (F5).
- Escapen eerst (`markupsafe.escape`), daarna opmaak toevoegen; het filter geeft `Markup` terug.
- Tests in `tests/test_markdown_text.py` voor F1–F4 en F6, met onschuldige voorbeeldtekst (geen echte studentgegevens).

## Open vragen

- [x] Akkoord met deze set opmaak (F2) en dat links niet klikbaar worden (F3)? *Ja (gebruiker, 2026-11-24).*

## Logboek

- 2026-11-24 – spec aangemaakt
- 2026-11-24 – uitgewerkt na akkoord van de gebruiker en gebouwd: `markdown_text.py` (ook gebruikt door `updates.notes_html`), filter `markdown` in `routes.py`, `_ai_advice.html`, stijl `.ai-md` in `app.css`, tests in `tests/test_markdown_text.py`. Nog niet in de browser bekeken met een echt advies.
- 2026-11-24 – F6 toegevoegd op verzoek van de gebruiker: ook eigen vervolgvragen met opmaak; uit *Buiten scope* gehaald.
- 2026-12-01 – hernummerd van 043 naar 051 bij het samenvoegen met main (043 is daar Opmerkingen bij bewijsstukken)
- 2026-12-03 – hernummerd van 051 naar 053 bij het samenvoegen met main v0.20.0 (051 is daar Vinkjes in Evaluaties per week)
- 2026-12-04 – hernummerd van 053 naar 054 bij het samenvoegen met main v0.21.0 (053 is daar Instellingen ordenen)
- 2026-12-06 – hernummerd van 054 naar 059 bij het samenvoegen met main (054–058 zijn daar Student exporteren, Evaluatie invullen, Beeswarm, Werkvoorraad en Notities)
