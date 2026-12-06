# 052 – Te beoordelen door collega

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-02

## Doel

Als **coach** of **gildemeester** wil ik op de pagina Evaluaties niet alleen zien wat op **mijn** beoordeling wacht, maar ook welke verzoeken van mijn studenten bij een **collega** liggen, bij wie en sinds wanneer. Die staan nu alleen als paarse `?` in de tabel ([spec 046](../046-ingediend-bij-collega/spec.md), F2); in een lijst zie ik sneller wat lang blijft liggen.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil: "collega" is iedere beoordelaar behalve de gebruiker.

## Betrokken begrippen

- Evaluatieverzoek, Te beoordelen: [begrippen.md](../../docs/begrippen.md), [spec 030](../030-te-beoordelen/spec.md)
- Openstaand, eindassessment, bij mij of bij een collega: [voortgangsregels.md](../../docs/voortgangsregels.md#openstaand), [spec 046](../046-ingediend-bij-collega/spec.md) (F1, F10, F11)
- De keuze "wie" op Evaluaties: [spec 029](../029-tijdlijn-evaluaties/spec.md), F2

## Functionele eisen

- [x] **F1 – Titel van de eerste kaart.** De kaart "Te beoordelen" ([spec 030](../030-te-beoordelen/spec.md), F1) heet voortaan **"Te beoordelen door mij"**. Inhoud, volgorde, lege toestand en de teller in het menu blijven gelijk.
  - *Acceptatie:* de kop van de kaart is "Te beoordelen door mij · 12" bij 12 verzoeken; achter "Evaluaties" in de zijbalk staat nog steeds 12.
- [x] **F2 – Kaart "Te beoordelen door collega".** Direct onder "Te beoordelen door mij" staat een kaart **"Te beoordelen door collega"**, met het aantal achter de titel ("· 9"). Erin staan de openstaande verzoeken die **bij een collega** liggen (de paarse `?`, [spec 046](../046-ingediend-bij-collega/spec.md), F1 en F10), één regel per verzoek, ook als het meer vaardigheden bevat.
  - *Acceptatie:* een student met een paarse `?` bij PL en KO uit hetzelfde verzoek staat als één regel met PL en KO.
- [x] **F3 – Welke studenten.** Alleen verzoeken van de studenten in de tabel bovenaan de pagina, dus volgens de keuzelijst **"wie"** ([spec 029](../029-tijdlijn-evaluaties/spec.md), F2). Kies je een andere groep, dan verandert deze lijst mee; "Te beoordelen door mij" niet ([spec 030](../030-te-beoordelen/spec.md), F3).
  - *Acceptatie:* "Mijn coachstudenten" → alleen verzoeken van coachstudenten; "Alle studenten" → van alle studenten.
- [x] **F4 – Per verzoek.** Zoals in "Te beoordelen door mij" ([spec 030](../030-te-beoordelen/spec.md), F1, F4): de student (avatar en naam), de titel van het verzoek, de vaardigheden in de volgorde OC … RE (of "Assessment ingeleverd" bij alle tien), de datum van indienen en de wachttijd. Daarbij **bij wie** het ligt: de namen van de collega's die nog niet begonnen of nog bezig zijn ([spec 046](../046-ingediend-bij-collega/spec.md), F11), bijvoorbeeld "bij Ruben de Haan". Zijn de namen niet bekend, dan staat er "bij een collega". Met "Namen verbergen" ([spec 033](../033-namen-verbergen/spec.md)) gelden dezelfde regels als in de tip van de paarse cel.
  - *Acceptatie:* een verzoek "PL 2e evaluatie" van 5 dagen geleden, open bij de verzonnen collega Ruben de Haan, staat met PL, de datum, "5 dagen" en "bij Ruben de Haan".
- [x] **F5 – Oudste eerst.** Het verzoek dat het langst wacht, staat bovenaan (zoals [spec 030](../030-te-beoordelen/spec.md), F2).
- [x] **F6 – Klikbaar.** Een klik op een regel opent de pagina van dat verzoek ([spec 039](../039-evaluatie-voorbereiden/spec.md), F1), zoals bij een openstaande evaluatie op de studentpagina. Vorige en volgende (spec 039, F13) blijven alleen voor "Te beoordelen door mij".
- [x] **F7 – Lege toestand.** Zonder zulke verzoeken staat er "Er liggen geen evaluatieverzoeken van deze studenten bij een collega." Zijn de gegevens nog nooit opgehaald, dan staat er dat de lijst na "Verversen" verschijnt.
- [x] **F8 – Meeverversen.** De kaart wordt bijgewerkt tijdens "Verversen", zoals de andere kaarten op de pagina ([spec 041](../041-verversen-contextueel/spec.md), F7).

### Buiten scope

- Een teller in het menu voor deze lijst.
- Verzoeken die zowel bij mij als bij een collega openstaan: die staan, zoals in de tabel (blauw), alleen in "Te beoordelen door mij".
- Verzoeken van studenten die niet in het dashboard staan: daarvan is niet bekend bij wie ze liggen.
- Een collega herinneren of iets in Portflow wijzigen.

## Schermen

Geen eigen ontwerp. Dezelfde opmaak als "Te beoordelen door mij" (spec 030), met "bij …" tussen de vaardigheden en de datum.

## Data

- **Bron:** wat "Verversen" al bewaart: de openstaande evaluaties met hun `review_request_id`, status en `open_reviewers` in `evaluations` ([spec 046](../046-ingediend-bij-collega/spec.md), F10, F11). Er komt geen Portflow-aanroep bij.
- **Welke regel:** dezelfde `Pending.to_me` als de celkleur, zodat de lijst en de paarse cellen nooit verschillen.
- **Privacy:** geen nieuwe gegevens; namen van collega's staan al in de tip van de cel.

## Technische eisen

- De lijst wordt opgebouwd uit de rijen van de tabel (dezelfde `student_rows` met dezelfde "wie"), zodat F3 vanzelf klopt.
- Tests voor F1–F7 met verzonnen namen.

## Open vragen

- [x] **Per verzoek:** *gekozen 2026-12-02:* zoals "door mij", plus bij wie (F4).
- [x] **Plek en studenten:** *gekozen 2026-12-02:* direct onder "door mij", volgens de keuze "wie" (F2, F3).

## Logboek

- 2026-12-02 – spec aangemaakt op verzoek van de gebruiker; twee vragen beantwoord; status uitgewerkt
- 2026-12-02 – gebouwd: `requests_to_review.colleague_requests` (uit de tabelrijen, dus volgens "wie"; per verzoek één regel, met `Pending.submitted_to` voor "bij …"; een eindassessment uit `full_requests`), een gedeelde macro `request_line` en de tweede kaart in `evaluations.html` (`data-live="to-review-colleague"`, F8), een extra kolom in `app.css`. Tests in `tests/test_colleague_requests.py`; alle 806 tests slagen. In de browser met je gegevens bekeken: "Te beoordelen door mij · 12" en "Te beoordelen door collega · 7" (de 29 paarse cellen in de tabel), oudste eerst, met de naam van de collega; alle 7 regels openen de pagina van het verzoek. Status klaar
- 2026-12-06 – vervallen op verzoek van de gebruiker: de lijst staat niet meer op Evaluaties ([spec 057](../057-werkvoorraad/spec.md), F6); de code is weg. Wat bij een collega ligt, blijft paars in de tabellen en op de studentpagina ([spec 046](../046-ingediend-bij-collega/spec.md))
