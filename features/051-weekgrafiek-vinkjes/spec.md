# 051 – Vinkjes in Evaluaties per week

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-02

## Doel

Als **coach** of **gildemeester** wil ik in de grafiek "Evaluaties per week" zelf kiezen welke soorten ik zie (behaald, ingediend bij collega, ingediend bij mij), zodat ik bijvoorbeeld alleen naar wat bij mij ligt kan kijken. Mijn keuze blijft bewaard, ook na het afsluiten van het dashboard.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

- Behaald, openstaand (`?`), ingediend bij mij of bij een collega: [voortgangsregels.md](../../docs/voortgangsregels.md#openstaand), [spec 046](../046-ingediend-bij-collega/spec.md) (F1)
- De grafieken "Evaluaties per week": op Evaluaties ([spec 029](../029-tijdlijn-evaluaties/spec.md), F1; [spec 046](../046-ingediend-bij-collega/spec.md), F6) en op de studentpagina en de pagina van één evaluatie ([spec 032](../032-studentpagina/spec.md), F3; [spec 039](../039-evaluatie-voorbereiden/spec.md), F3; [spec 046](../046-ingediend-bij-collega/spec.md), F7)

## Functionele eisen

- [x] **F1 – Vinkjes in de legenda.** In de legenda onder elke grafiek "Evaluaties per week" krijgt elk van de drie soorten een klein vinkje, standaard aan: **behaald**, **ingediend bij collega (?)** en **ingediend bij mij (?)**. Op de studentpagina en de pagina van één evaluatie hoort het vinkje "behaald" bij de drie categoriekleuren samen (product, sociaal, persoonsvormend); die staan achter dat ene vinkje.
  - *Acceptatie:* op Evaluaties en op de studentpagina staan precies drie vinkjes onder de grafiek, alle drie aan bij de eerste keer.
- [x] **F2 – Uitgezet is weg.** Staat een vinkje uit, dan verdwijnt die soort uit de grafiek: geen staafdeel of blokjes, niet in het getal boven de staaf of de kolom, niet in de hover. De verticale schaal past zich aan wat overblijft. Het swatchje in de legenda blijft staan, zodat het vinkje weer aan te zetten is.
  - *Acceptatie:* Evaluaties, week 13 met 13 behaald, 16 bij collega en 7 bij mij: "ingediend bij collega" uit → de staaf toont 13 groen en 7 blauw, erboven "20", en de hover noemt alleen behaald en bij mij. Op de studentpagina met "behaald" uit staan alleen de `?`-blokjes.
- [x] **F3 – Alles uit.** Staan alle drie de vinkjes uit, dan toont de grafiek geen staven, maar de tekst "Alle soorten staan uit. Zet een vinkje aan om evaluaties te zien." met de legenda eronder. Zijn er in de semesterperiode helemaal geen evaluaties, dan blijft de bestaande tekst "Nog geen evaluaties in deze semesterperiode." (zonder legenda).
  - *Acceptatie:* drie vinkjes uit → de tekst en drie lege vinkjes; één vinkje aan → de grafiek is terug.
- [x] **F4 – Eén keuze, bewaard.** De keuze geldt voor alle grafieken "Evaluaties per week" samen: wat je op Evaluaties uitzet, staat ook op de studentpagina uit, en andersom. Ze wordt in de lokale database bewaard (per installatie, zoals de vinkjes boven de tabel, [spec 001](../001-studentenoverzicht/spec.md), F23) en blijft dus na het afsluiten en opnieuw starten van het dashboard staan.
  - *Acceptatie:* "behaald" uit op Evaluaties → op de studentpagina is "behaald" ook uit; na het herstarten van de app nog steeds.
- [x] **F5 – Zonder JavaScript.** Een klik op een vinkje slaat meteen op en ververst de grafiek. Zonder JavaScript staat er een knop "Toepassen", zoals bij F23 van spec 001. Na het opslaan blijft de gebruiker op dezelfde pagina, met dezelfde keuze bij "wie".

### Buiten scope

- De vinkjes boven de tabellen ([spec 001](../001-studentenoverzicht/spec.md), F23): die gaan over de kleuren van de cellen en blijven apart.
- Per categorie (product, sociaal, persoonsvormend) apart aan- en uitzetten.
- De tijdlijn van bewijsstukken ([spec 034](../034-bewijsstukken-tijdlijn/spec.md)).

## Schermen

Geen eigen ontwerp. De legenda blijft zoals hij is (swatch en tekst), met een klein vinkje vóór elk item, in de stijl van de legenda boven de tabel. Op de studentpagina:

`☑ behaald: ■ product ■ sociaal ■ persoonsvormend   ☑ ■ ingediend bij collega (?)   ☑ ■ ingediend bij mij (?)`

## Data

- **Bron:** alleen de eigen opslag; er wordt niets extra uit Portflow opgehaald.
- **Bewaard:** de uitgezette soorten, als instelling in de lokale database.
- **Privacy:** geen nieuwe gegevens.

## Technische eisen

- Het weglaten gebeurt bij het opbouwen van de weken (`timeline.week_counts`, `timeline.student_weeks`), zodat totaal, schaal en hoogte vanzelf kloppen.
- Eén instelling voor alle grafieken; één route om op te slaan, die terugkeert naar `next` (alleen lokale paden).
- Tests voor F2 (totaal en schaal), F3, F4 (gedeeld en na herstart).

## Open vragen

- [x] **Wat doet een uitgezet vinkje?** *Gekozen 2026-12-02:* het deel verdwijnt (ook uit het totaal en de schaal), niet alleen de kleur (F2).
- [x] **Ook op de studentpagina?** *Gekozen 2026-12-02:* ja, met één keuze voor alle grafieken (F1, F4).

## Logboek

- 2026-12-02 – spec aangemaakt op verzoek van de gebruiker; twee vragen beantwoord; status uitgewerkt
- 2026-12-02 – gebouwd: `timeline.WEEK_KINDS`, `hidden_kinds` en `save_shown_kinds` (instelling `week_chart_hidden`); `week_counts` en `student_weeks` laten uitgezette soorten weg en tellen in `all` alles, voor F3. Legenda met vinkjes in `_week_legend.html`, gebruikt op Evaluaties, de studentpagina en de pagina van één evaluatie; route `POST /evaluaties/grafiek`; app.js slaat bij een klik meteen op (gedelegeerd, zodat het na een live-update blijft werken), zonder JavaScript de knop "Toepassen". Tests in `tests/test_submitted_to.py` (`TestWeekKinds`); alle 800 tests slagen. In de browser met je gegevens bekeken: "ingediend bij collega" uit op Evaluaties → W13 toont 13 groen en 7 blauw met erboven 20. Status klaar
- 2026-12-06 – op Evaluaties zijn de vinkjes nu een filter op de beeswarm, zonder kleurvakje ([spec 056](../056-beeswarm-evaluaties/spec.md), F3)
