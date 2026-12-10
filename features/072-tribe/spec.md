# 072 – Tribe als standaardveld

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-10

De gebruiker heeft alle voorstellen op 2026-12-10 goedgekeurd.

## Doel

Als **coach** wil ik van elke student de tribe bijhouden en alle studenten van mijn tribe in één keer kunnen kiezen, ook die van mijn medecoach. Nu kan dat alleen met een zelfgemaakte kolom, en die kent de app niet als tribe.

## Gebruikers

- [x] Coach
- [x] Gildemeester: kan het veld invullen en erop filteren. De keuze "mijn tribe" hangt af van de eigen coachstudenten (F4).

## Betrokken begrippen

- Tribe: [begrippen.md](../../docs/begrippen.md). Daar, in [gegevensmodel.md](../../docs/gegevensmodel.md#student) en bij het filter op wie staat nu dat de tribe niet wordt bijgehouden. Pas dat aan bij het bouwen.

## Functionele eisen

- [x] **F1 – Standaardveld.** Elke gebruiker heeft bij een student het veld **Tribe**, zonder zelf een kolom te maken. Een keuze uit een keuzelijst, zoals Invulling, te beheren bij Beheer › Keuzelijsten; de lijst is leeg bij de start; een student heeft hoogstens één tribe.
  - *Acceptatie:* in een nieuwe database heeft Beheer › Studenten een kolom Tribe.
- [x] **F2 – Invullen.** Tribe is in te vullen bij Beheer › Studenten (ook bij Student bewerken).
  - *Acceptatie:* kies je bij een student in de Studentenlijst een tribe, dan staat die er na herladen nog.
- [x] **F3 – Filter op wie.** De keuzelijst "wie" krijgt na Mijn coachstudenten de keuze **Alle studenten in mijn tribe**. Overal waar deze keuzelijst staat: Overzicht, Evaluaties, Beheer › Studenten en [Aanwezigheid](../071-aanwezigheid/spec.md).
  - *Acceptatie:* met 18 eigen coachstudenten en 12 studenten van een collega in dezelfde tribe toont de keuze 30 studenten.
- [x] **F4 – Wat is mijn tribe.** De app leidt dat af: de tribe van je eigen coachstudenten. Hebben die samen meer dan één tribe, dan staat er een keuze per tribe, met de naam erbij. Heeft geen van je coachstudenten een tribe, dan ontbreekt de keuze.
- [x] **F5 – Bestaande kolom Tribe overnemen.** Heeft een dashboard al een eigen keuzelijstkolom met de naam "Tribe", dan zet de app bij het bijwerken de keuzes en de ingevulde waarden één keer over naar het nieuwe veld en verdwijnt de eigen kolom. Er gaat niets verloren. Een eigen kolom van een ander type blijft staan.
  - *Acceptatie:* gegeven een eigen kolom Tribe, ingevuld bij 30 studenten, dan hebben na het bijwerken dezelfde 30 studenten die tribe in het nieuwe veld en is er één kolom Tribe.

- [x] **F6 – Kolom, filter en groeperen.** Tribe is te kiezen als kolom in de Studentenlijst, de compacte en de gedetailleerde tabel, als filter en bij Groeperen, zoals Invulling. De eigen kolom kon dat ook; zonder deze eis zou F5 mogelijkheden wegnemen. Keuzes die voor de eigen kolom waren bewaard (filter, groeperen, kolom aan of uit, volgorde), gelden na het overnemen voor het nieuwe veld.
  - *Acceptatie:* stond Overzicht gegroepeerd op de eigen kolom Tribe, dan is dat na het bijwerken nog zo. In een nieuwe database staat de kolom Tribe in de voortgangstabellen uit.

### Buiten scope

- Tribe herkennen bij de Excel-import: een kolom Tribe komt daar, zoals nu, bij de notities van de student.

- Een eigen beheerpagina voor tribes, of een tribe koppelen aan coaches of projecten.

## Schermen

Geen eigen ontwerp: het veld ziet eruit als Invulling in de Studentenlijst ([spec 022](../022-studentenlijst-inline/spec.md), [spec 024](../024-keuzelijsten/spec.md)).

## Data

- **Bron:** het dashboard zelf; niet uit Portflow.
- **Benodigde velden:** tribe van een student (verwijzing naar een keuze).

## Technische eisen

- Keuzelijst met `kind` `tribe` en `students.tribe_id`, zoals `track` en `track_id`. De filterregel op één plek: `who_options` en `apply_filters` in `dashboard/overview.py`.

## Open vragen

Beantwoord op 2026-12-10:

- [x] **1.** De app leidt "mijn tribe" af uit de eigen coachstudenten (F4).
- [x] **2.** Kolom, filter en groeperen: ja, omdat de bestaande eigen kolom dat ook kan (F6). Excel-import: niet in deze versie.

## Logboek

- 2026-12-10 – spec aangemaakt op verzoek van de gebruiker, die het veld nu zelf als eigen keuzelijstkolom had gemaakt
- 2026-12-10 – voorstellen goedgekeurd; F6 toegevoegd; begonnen met bouwen
- 2026-12-10 – gebouwd (`dashboard/tribes.py` en de velden, filters en tabellen), met tests; het overnemen van de eigen kolom gecontroleerd op een kopie van een bestaande database; wacht op de gebruiker
