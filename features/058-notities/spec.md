# 058 – Notities

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-04

## Doel

Als **coach** of **gildemeester** wil ik snel een notitie kunnen maken over een student of een project (squad), bijvoorbeeld na een gesprek of standup. Ik wil die notities later per student of project kunnen teruglezen. Zo hoef ik dat niet los van het dashboard bij te houden.

Gevraagd door de gebruiker (2026-12-04):
- een tabblad **Notities** in het menu links, met een eigen pagina;
- bovenaan de pagina een invulvak, met rechtsboven een keuzelijst om de notitie aan een project of een student toe te voegen;
- notities krijgen automatisch een datum;
- op de pagina een keuzelijst waarmee je de notities leest.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil. Iedereen kan notities maken over alle studenten en projecten in het dashboard.

## Betrokken begrippen

- Squad (in de interface "project") en student: [begrippen.md](../../docs/begrippen.md), [gegevensmodel.md](../../docs/gegevensmodel.md#squad-project)

## Functionele eisen

- [x] **F1 – Menu.** In het menu links staat **Notities**, als eigen item en niet onder Beheer, na Evaluaties. Het opent de pagina `/notities`.
  - *Acceptatie:* het menu toont Notities na Evaluaties; klikken opent de pagina Notities, met Notities als actief item.
- [x] **F2 – Notitie maken.** Bovenaan de pagina staan:
  - een invulvak (meerdere regels);
  - rechtsboven een keuzelijst **Over** met jouw projecten en jouw studenten (F11), in twee groepen;
  - een knop **Opslaan**.

  Een notitie gaat over één student of één project (vraag 1). Opslaan zonder tekst of zonder keuze bij Over kan niet; de pagina zegt dan wat er ontbreekt en de getypte tekst blijft staan.
  - *Acceptatie:* je typt een tekst, kiest project "02 Condor" en slaat op. Dan staat de notitie bij Condor, met de datum van vandaag, en is het invulvak weer leeg.
- [x] **F3 – Automatisch gedateerd.** Een notitie krijgt bij het opslaan de datum en tijd. Die worden getoond als `4-12-2026 14:05`.
  - *Acceptatie:* een notitie die om 14:05 is opgeslagen toont `4-12-2026 14:05`. Je kunt de datum niet invullen.
- [x] **F4 – Notities lezen.** Er is één keuzelijst: **Over**, rechtsboven. Kies je daar een project of student, dan staan onder het invulvak meteen de notities erover, de nieuwste bovenaan, elk met datum en tekst. Zo zie je de eerdere notities terwijl je een nieuwe schrijft; wat je al typte blijft staan. Bij een project staan alleen de notities over dat project, niet die over de studenten erin (vraag 3). Na het opslaan blijft dezelfde keuze staan (gebruiker, 2026-12-04: geen aparte keuzelijst onderaan).
  - *Acceptatie:* gegeven twee notities over Condor en één over een student in Condor, wanneer je bij Over Condor kiest, dan zie je alleen de twee Condor-notities, de nieuwste bovenaan, en de getypte tekst blijft staan. Er is geen tweede keuzelijst.
- [x] **F5 – Leeg.** Is er nog niets gekozen, dan staat er "Kies een project of student om de notities te lezen." Zijn er geen notities over de keuze, dan staat er "Nog geen notities over …".
- [x] **F6 – Opmaak.** De tekst van een notitie wordt getoond als Markdown: kopjes, opsommingen, **vet**, *cursief* en `code`. Een enkele regelovergang blijft een regelovergang. HTML en scripts in de tekst worden niet uitgevoerd (vraag 6).
  - *Acceptatie:* een notitie met `- punt` en `**vet**` toont een opsomming en vette tekst; `<script>` staat er als gewone tekst.
- [x] **F7 – Aanpassen.** Bij elke notitie staat **Bewerken**. Dan wordt de tekst een invulvak met Opslaan en Annuleren. Een aangepaste notitie toont naast de datum "aangepast op 5-12-2026 09:10". Waarover de notitie gaat, verandert niet (vraag 2).
  - *Acceptatie:* je past een notitie van 4-12 aan op 5-12 om 09:10. Dan toont hij de nieuwe tekst, de datum 4-12-2026 en "aangepast op 5-12-2026 09:10".
- [x] **F8 – Verwijderen.** Bij elke notitie staat **Verwijderen**, met eerst een bevestiging, zoals bij projecten (vraag 2).
  - *Acceptatie:* na Verwijderen en bevestigen is de notitie weg; na Annuleren staat hij er nog.
- [x] **F9 – Mee verwijderen.** Wordt een project verwijderd, dan gaan de notities erover mee; de bevestiging noemt het aantal ("Ook de 3 notities over dit project worden verwijderd."). Hetzelfde geldt als een student verdwijnt, bijvoorbeeld de demo-studenten. "Alles verwijderen" ([spec 014](../014-alles-verwijderen/spec.md)) wist alle notities en noemt het aantal (vraag 4).
  - *Acceptatie:* een project met 3 notities verwijderen toont "Ook de 3 notities over dit project worden verwijderd." in de bevestiging; daarna zijn die notities weg, en die over andere projecten niet.
- [x] **F11 – Alleen jouw projecten en studenten.** In de keuzelijst Over staan alleen de studenten die jij als coach begeleidt, en hun projecten (gebruiker, 2026-12-04). Daar horen ook stagiairs zonder project bij.
  - "Jij" is de coach met je Portflow-naam, zoals bij "Maak mij coach" ([spec 021](../021-mezelf-toewijzen/spec.md)).
  - Een project heeft geen eigen coach: het is van jou als minstens één student erin jou als coach heeft ([begrippen.md](../../docs/begrippen.md): alle studenten in een squad hebben dezelfde coach).
  - Kies je via een link toch een ander project of een andere student, dan blijven de notities erover leesbaar.
  - Begeleid je nog niemand, dan staat er een korte uitleg bij Over.
  - *Acceptatie:* gegeven Condor met een student van jou, een stagiair van jou zonder project, en Valk met alleen een student van een andere coach. Dan staan bij Over: Condor, de student in Condor en de stagiair; niet Valk en niet de student in Valk.
- [x] **F10 – Namen verbergen.** Staat "Namen verbergen" aan ([spec 033](../033-namen-verbergen/spec.md))? Dan worden namen van studenten op deze pagina vervangen zoals op elke pagina, ook in de keuzelijsten en in de tekst van notities.

### Buiten scope

- Notities over coaches of gildemeesters (vraag 1).
- Notities delen met collega's of naar Portflow sturen.
- Notities op de student- of projectpagina tonen (vraag 5).
- "Alle notities" in één lijst en zoeken in notities (kan later).

## Schermen

Geen afbeelding; een schets in tekst. De pagina gebruikt de bestaande kaarten, knoppen, keuzelijsten en de bevestiging uit [design-system.md](../../docs/design-system.md).

```
Notities
┌───────────────────────────────────────────────┬──────────────────┐
│ Nieuwe notitie                                │ Over: [Condor ▾] │
│ ┌───────────────────────────────────────────┐ │                  │
│ │ (invulvak, Markdown mag)                  │ │                  │
│ └───────────────────────────────────────────┘ │       [Opslaan]  │
└───────────────────────────────────────────────┴──────────────────┘


┌───────────────────────────────────────────────────────────────────┐
│ 4-12-2026 14:05 · aangepast op 5-12-2026 09:10  [Bewerken] [Verw.] │
│ Standup: PO wil de demo verplaatsen naar volgende week.            │
└───────────────────────────────────────────────────────────────────┘
```

## Data

- **Bron:** het dashboard zelf. Er gaat niets naar Portflow en er komt niets uit Portflow.
- **Opslag:** een nieuwe tabel `notes`, met per notitie:
  - id en tekst;
  - het moment van aanmaken en van de laatste aanpassing;
  - óf een student, óf een squad. De database dwingt af dat het er precies één is. Verdwijnt de student of squad, dan verdwijnt de notitie mee.
- **Privacy:** notities kunnen persoonlijke informatie over studenten bevatten en blijven lokaal. Reservekopieën nemen ze mee (vraag 4). Vastgelegd in [architectuur.md](../../docs/architectuur.md#privacy).

## Technische eisen

- Code in het Engels: `note`, `notes`; `squad` en `student` zoals in [begrippen.md](../../docs/begrippen.md#begrippen-in-de-code). Code in `dashboard/notes.py`.
- Markdown met `dashboard/markdown_text.py`. Dat bestand komt ongewijzigd van `feature/ai-opmaak-en-embeddings` (spec 054), zodat beide branches later zonder conflict samengaan. Geen nieuwe dependencies.

## Open vragen

- [x] **1. Persoon = student?** *Gekozen 2026-12-04:* een notitie gaat over een student of een project (projectgroep).
- [x] **2. Aanpassen en verwijderen.** *Gekozen 2026-12-04:* ja, met "aangepast op …".
- [x] **3. De leeskeuzelijst.** *Gekozen 2026-12-04:* bij een project alleen de notities over het project. "Alle notities" is niet gevraagd en staat buiten scope.
- [x] **4. Reservekopie en verwijderen.** *Gekozen 2026-12-04:* notities gaan mee in reservekopieën, en worden mee verwijderd met hun project of student.
- [x] **5. Elders tonen.** *Gekozen 2026-12-04:* nee, alleen op de pagina Notities.
- [x] **6. Opmaak.** *Gekozen 2026-12-04:* Markdown.
- [ ] **7. Twee soorten notities?** Bij Student bewerken staat al een veld **Notities** (`students.notes`, vrije tekst waar de Excel-import onbekende kolommen in zet; [gegevensmodel.md](../../docs/gegevensmodel.md)). Dat staat los van deze notities. Laten zoals het is, dat veld een andere naam geven (bijvoorbeeld "Opmerkingen"), of het tonen op de pagina Notities? Blokkeert het bouwen niet.

## Logboek

- 2026-12-04 – spec aangemaakt op verzoek van de gebruiker, op branch `feature/notities` (vanaf main v0.21.0). Nummer 058, omdat 054–057 in gebruik zijn op `feature/ai-opmaak-en-embeddings`. Status idee
- 2026-12-04 – vragen 1–6 beantwoord; F7–F9 (aanpassen, verwijderen, mee verwijderen) en F6 (Markdown) toegevoegd. Status uitgewerkt
- 2026-12-04 – F11 toegevoegd op verzoek van de gebruiker: alleen projecten waarvan je coach bent. Open vraag 7 (het bestaande veld Notities bij een student) toegevoegd
- 2026-12-04 – F11 uitgebreid op verzoek van de gebruiker: ook alleen de studenten die je als coach begeleidt (in je projecten en stagiairs)
- 2026-12-04 – gebouwd: F1–F11 met tests (`tests/test_notes.py`); `dashboard/notes.py`, `templates/notes.html`, tabel `notes`; `markdown_text.py` overgenomen van spec 054. Een bestaande test zocht "Notities" op Student bewerken en vond nu het menu; aangepast. Nog niet in de browser bekeken
- 2026-12-04 – F4 aangepast op verzoek van de gebruiker: de keuzelijst Over bepaalt ook welke notities eronder staan; de tweede keuzelijst vervalt
