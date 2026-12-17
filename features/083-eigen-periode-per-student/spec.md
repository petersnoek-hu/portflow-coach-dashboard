# 083 – Eigen periode per student (afwijkende start- en einddatum)

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-17

## Doel

Als **coach** wil ik bij een student een afwijkende start- én einddatum van het semester kunnen invullen, zodat het dashboard overal de evaluaties, bewijsstukken en feedback van díe periode toont.

Aanleiding (2026-12-17): een student mag een jaar doen over één semester (2 februari 2026 tot en met 31 januari 2027). De coach vulde de eigen startdatum in, maar de studentpagina bleef de evaluaties van vóór 1 september verbergen: alleen de voortgangstabel hield rekening met de startdatum, de tijdlijn, de beoordeelde evaluaties en de andere onderdelen niet. Een eigen einddatum bestond nog niet (open vraag V13 in [spec 054](../054-student-exporteren/spec.md)).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Ze zien hetzelfde.

## Betrokken begrippen

- Semesterperiode, eigen periode: [voortgangsregels.md](../../docs/voortgangsregels.md#welke-evaluaties-tellen) (regel 3), [gegevensmodel.md](../../docs/gegevensmodel.md#student).

## Functionele eisen

- [x] **F1 – Eigen einddatum.** Student bewerken en Student toevoegen ([spec 011](../011-student-bewerken/spec.md), [spec 017](../017-student-handmatig-toevoegen/spec.md)) krijgen onder "Afwijkende semester startdatum" het veld **"Afwijkende semester einddatum"** (niet verplicht; uitleg bij hover: "Eigen einde van de semesterperiode voor deze student; niet verplicht").
  - *Acceptatie:* een student met einddatum 31-01-2027 bewaart die; na opnieuw openen staat de datum ingevuld; leegmaken haalt hem weg.
- [x] **F2 – Controle.** De einddatum moet een geldige datum zijn. Zijn start- en einddatum allebei ingevuld, dan ligt de einddatum niet vóór de startdatum: anders "De einddatum ligt voor de startdatum. Pas een van de twee aan." en blijft het formulier ingevuld.
- [x] **F3 – De eigen periode.** De periode van een student loopt van zijn eigen startdatum (of, zonder, het begin uit Instellingen) tot zijn eigen einddatum (of, zonder, het einde uit Instellingen). Ligt het begin daardoor na het einde (bijvoorbeeld een eigen einddatum vóór het begin van de semesterperiode), dan is de periode leeg: er telt niets mee en de tijdlijn is leeg. De regel staat in [voortgangsregels.md](../../docs/voortgangsregels.md#welke-evaluaties-tellen) en op één plek in de code.
  - *Acceptatie:* semesterperiode 01-09-2026 – 31-01-2027, eigen startdatum 02-02-2026: een evaluatie van 10-03-2026 telt mee; met eigen einddatum 30-11-2026 telt een evaluatie van 10-12-2026 niet mee.
- [x] **F4 – Overal per student.** Alles wat over één student gaat, gebruikt zijn eigen periode:
  - de voortgang: de cellen, "semester behaald", de signalen en de openstaande evaluaties op Overzicht, Evaluaties en Studenten;
  - de studentpagina ([spec 032](../032-studentpagina/spec.md)): de periode in de kop, de tijdlijn per week, de beoordeelde evaluaties, het zelfassessment, de bewijsstukken (ook het ophalen ervan) en de feedback, ook in de zijpanelen;
  - de evaluatiepagina ([spec 039](../039-evaluatie-voorbereiden/spec.md)): eerdere evaluaties, bewijsstukken en feedback per vaardigheid;
  - het AI-advies ([spec 040](../040-ai-advies-niveau/spec.md)), dat dezelfde gegevens gebruikt;
  - het aanvullen van coach en gildemeester uit Portflow ([spec 079](../079-aanvullen-uit-portflow/spec.md));
  - de vooraf ingevulde periode van de export ([spec 054](../054-student-exporteren/spec.md), F1).
  - *Acceptatie:* de student uit het doel toont op de studentpagina "2 februari 2026 – 31 januari 2027 (eigen periode)", een tijdlijn vanaf de week van 2 februari 2026 en de beoordeelde evaluaties van het voorjaar.
- [x] **F5 – Kop van de studentpagina.** Wijkt de periode van de student af van de semesterperiode, dan staat er "(eigen periode)" achter de datums in plaats van "(het lopende semester)".
- [x] **F6 – Export.** Het exportpaneel vult de eigen start- en einddatum in. De uitleg zegt dan "De eigen periode van deze student (afwijkende start- of einddatum)." De export gebruikt de periode zoals die in het paneel staat.

### Buiten scope

- Grafieken over een groep studenten (weekgrafiek en zwerm op Overzicht en Evaluaties, Mijn werkvoorraad): die houden de semesterperiode uit Instellingen als as. Elke student levert daarin alleen evaluaties uit zijn eigen periode; wat buiten de as valt, staat er niet in.
- Aanwezigheid ([spec 071](../071-aanwezigheid/spec.md)): bijeenkomsten horen bij een groep en een semester, niet bij één student.
- Een eigen einddatum via de Excel-import of het aanvullen uit Portflow.

## Schermen

Geen nieuw ontwerp: een extra datumveld in het bestaande formulier, zoals de startdatum.

## Data

- **Bron:** het dashboard zelf (geen Portflow).
- **Benodigde velden:** `students.end_date` (tekst, ISO-datum, leeg = geen eigen einddatum), naast `start_date`.
- **Privacy:** geen nieuwe persoonsgegevens.

## Technische eisen

- Eén functie geeft de periode van een student uit (semesterperiode, `start_date`, `end_date`); alle onderdelen uit F4 gebruiken die.
- De export maakt in zijn tijdelijke kopie van de database ook `end_date` leeg (de periode van de export zegt het al).
- Een lange periode (meer dan 26 weken) geeft de tijdlijnen op de studentpagina een label bij elke tweede (derde, …) week, zodat de labels leesbaar blijven.
- Migratie: kolom `end_date` toevoegen aan een bestaande database.

## Open vragen

Geen.

## Logboek

- 2026-12-17 – spec aangemaakt na een melding van de gebruiker (eigen startdatum niet zichtbaar op de studentpagina); op verzoek van de gebruiker meteen met een eigen einddatum. Lost V13 van spec 054 op.
- 2026-12-17 – gebouwd: `progress.own_period` (de regel, op één plek) en `overview.student_period` (voor één student); gebruikt in `progress.student_progress`, de studentpagina en de zijpanelen (`routes.py`), `evaluation_page.build` (dus ook het AI-advies), `autofill.fill` en `student_export.default_period`. Kolom `students.end_date` met migratie; veld in Student bewerken en toevoegen. Tests in `tests/test_own_period.py` en `tests/test_student_export.py`; in de browser bekeken met een kopie van de echte gegevens (student met 2-2-2026 – 31-1-2027: 32 in plaats van 9 beoordeelde evaluaties, tijdlijn vanaf W1 2/2)
