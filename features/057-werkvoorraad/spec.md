# 057 – Werkvoorraad: binnen, nagekeken en open

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-06

## Doel

Als **coach** of **gildemeester** wil ik per week zien hoeveel evaluatieverzoeken er bij mij binnenkomen, hoeveel ik er heb nagekeken en hoeveel er nog open staan, zodat ik zie of mijn werkvoorraad groeit of krimpt.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil: het gaat over de verzoeken **aan de gebruiker** ([spec 030](../030-te-beoordelen/spec.md)).

## Betrokken begrippen

- Evaluatieverzoek, Te beoordelen: [begrippen.md](../../docs/begrippen.md), [spec 030](../030-te-beoordelen/spec.md)
- De semesterperiode en de weken: zoals de beeswarm ([spec 056](../056-beeswarm-evaluaties/spec.md))

## Functionele eisen

- [x] **F1 – Plaats.** Op de pagina **Evaluaties**, bovenaan (sinds F6; eerst recht onder de beeswarm), met dezelfde weken als de beeswarm. Titel: "Mijn werkvoorraad".
- [x] **F2 – Wat telt.** Alleen evaluatieverzoeken **aan de gebruiker** (alle statussen), ongeacht de keuze "wie". Eén verzoek telt als **1**, hoeveel vaardigheden het ook heeft (gekozen 2026-12-06).
  - **Binnen:** het verzoek telt in de week waarin de student het indiende.
  - **Nagekeken:** een beoordeeld verzoek telt in de week waarin het beoordeeld is: de datum van de beoordeling bij dat verzoek. Is die datum niet bekend (bijvoorbeeld een student die niet in het dashboard staat, of een geweigerd verzoek), dan telt het niet als nagekeken.
  - **Open:** **per dag** (gewijzigd 2026-12-06 op verzoek van de gebruiker; eerst per week) het aantal verzoeken dat die dag al was ingediend en nog niet was beoordeeld. Een afgerond verzoek zonder bekende datum telt nooit als open. Vandaag is dat hetzelfde aantal als bij **Te beoordelen door mij**; na vandaag loopt de lijn niet door. Binnen en nagekeken blijven per week.
  - *Acceptatie:* 3 verzoeken ingediend in W4, waarvan 1 beoordeeld in W5: W4 binnen 3; W5 nagekeken 1. De zwarte lijn staat op 1, 2 en 3 op de dagen van indienen en zakt naar 2 op de dag van beoordelen.
- [x] **F3 – Grafiek.** Eén horizontale lijn als nullijn.
  - **Boven** de lijn een groen ingekleurd vlak: per week het aantal **binnen**.
  - **Onder** de lijn een rood ingekleurd vlak: per week het aantal **nagekeken** (naar beneden).
  - Een **zwarte lijn** boven de nullijn: het aantal **open**, per dag.
  - Links een paar getallen als schaal. Boven en onder hebben **dezelfde schaal** (één verzoek is boven even hoog als onder), maar elk deel is zo hoog als nodig: boven tot het hoogste van binnen en open, onder tot het hoogste nagekeken. De nullijn staat dus niet in het midden. *(Gewijzigd 2026-12-06 op verzoek van de gebruiker; eerst waren boven en onder even hoog. Voorbeeld: open piekt op 31, nagekeken op 9: het bovendeel is ruim drie keer zo hoog als het onderdeel.)* Onder de grafiek een legenda: binnen, nagekeken, open.
- [x] **F4 – Hover.** Bij hover over een week staan de week met datums en de drie getallen ("W4, 21/9 – 27/9: 3 binnen, 0 nagekeken, 3 open"; open: aan het eind van die week, of vandaag).
- [x] **F5 – Leeg.** Zijn er geen verzoeken aan de gebruiker in de semesterperiode, dan staat er "Nog geen evaluatieverzoeken aan jou in deze semesterperiode." Is Te beoordelen nog nooit opgehaald, dan staat er "Klik op Verversen om je evaluatieverzoeken op te halen." (zoals spec 030).

- [x] **F6 – Alleen wat ik moet beoordelen.** De pagina **Evaluaties** bevat alleen nog **Mijn werkvoorraad** (bovenaan) en **Te beoordelen door mij** ([spec 030](../030-te-beoordelen/spec.md)). Weg van deze pagina (2026-12-06, op verzoek van de gebruiker): de keuzelijst "wie" en de compacte voortgangstabel ([spec 029](../029-tijdlijn-evaluaties/spec.md), F2, F7–F11), de beeswarm (naar Overzicht, [spec 056](../056-beeswarm-evaluaties/spec.md)) en **Te beoordelen door collega** ([spec 052](../052-te-beoordelen-door-collega/spec.md)). Verversen op deze pagina haalt nu iedereen op die niet verborgen is ([spec 041](../041-verversen-contextueel/spec.md): een pagina zonder studenten).
  - *Acceptatie:* op Evaluaties staan alleen de grafiek "Mijn werkvoorraad" en de lijst "Te beoordelen door mij".

### Buiten scope

- Verzoeken aan collega's en de keuze "wie".
- Wanneer je een verzoek weigerde (het dashboard weet dat niet).

## Schermen

Geen eigen ontwerp; schets:

```
     5 ┤            ╱‾‾‾‾╲___                ← zwart: open
       ┤   ▄▄▄    ▄██▄                       ← groen: binnen
     0 ┼───────────────────────────────────  nullijn
       ┤        ▀▀    ▀█▀                    ← rood: nagekeken
     5 ┤
        W1  W2  W3  W4  W5  W6 …
   ■ binnen  ■ nagekeken  — open
```

## Data

- **Bron:** de lokale database; geen nieuwe Portflow-aanroepen. Binnen: `received_requests.created_at`. Nagekeken: de datum van de beoordeling bij dat verzoek in `evaluations` (soort `assessed`, hetzelfde `review_request_id`), anders de algemene toelichting van een beoordelaar in `review_comments`.
- Inline SVG, geen grafiekbibliotheek ([architectuur.md](../../docs/architectuur.md)).
- **Privacy:** alleen aantallen.

## Technische eisen

- De telling op één plek in de code, met tests (verzonnen namen).

## Open vragen

- [x] 1. Welke verzoeken? Aan mij (F2).
- [x] 2. Eenheid? Verzoeken (F2).
- [x] 3. Periode? Per week (F2).
- [x] 4. Plaats? Onder de beeswarm, dezelfde tijdas (F1).

## Logboek

- 2026-12-06 – spec aangemaakt op verzoek van de gebruiker; vragen meteen beantwoord. Status in bouw
- 2026-12-06 – gebouwd: `workload.py` (`weeks`: telling per week, `assessed_day`: de eigen beoordeling eerst, anders een andere beoordeling of de algemene toelichting van een beoordelaar; `chart`: SVG-vlakken en lijn met dezelfde schaal boven en onder) en een blok onder de beeswarm in `evaluations.html` met per week een `<title>` voor de hover. Tests in `tests/test_workload.py`. Nagekeken in Chrome met de demogegevens en 40 verzonnen verzoeken. Status klaar
- 2026-12-06 – op verzoek van de gebruiker: de zwarte lijn (open) per dag in plaats van per week (F2, F3). Status in bouw
- 2026-12-06 – gebouwd: `workload.weeks` geeft nu ook `daily_open` (per dag van het begin van de periode tot vandaag); de zwarte lijn heeft een punt per dag op de x van de beeswarm. Tests aangepast; nagekeken in Chrome met de demogegevens. Status klaar
- 2026-12-06 – F3 gewijzigd op verzoek van de gebruiker: boven en onder niet meer even hoog, wel dezelfde schaal. Status in bouw
- 2026-12-06 – F3 gebouwd: `workload.chart` rekent boven tot het hoogste van binnen en open en onder tot het hoogste nagekeken, elk afgerond op dezelfde stap; één verzoek is boven en onder even hoog en de nullijn schuift mee. Plot iets hoger (200). Test `test_chart_same_scale_not_same_height` (open 31, nagekeken 9: boven tot 40, onder tot 10). Nagekeken in Chrome. Status klaar
- 2026-12-06 – F6 toegevoegd op verzoek van de gebruiker: Evaluaties toont alleen nog de werkvoorraad en Te beoordelen door mij. Status in bouw
- 2026-12-06 – F6 gebouwd: `evaluations.html` bevat alleen de werkvoorraad en Te beoordelen door mij; de route rekent geen studenten meer uit. Weg uit de code: `timeline.saved_who`, `save_who`, `project_blocks` en `requests_to_review.colleague_requests`, met hun tests (`tests/test_colleague_requests.py` verwijderd). Nagekeken in Chrome. Status klaar
