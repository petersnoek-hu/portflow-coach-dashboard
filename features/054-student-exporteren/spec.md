# 054 – Volledige stand van één student exporteren

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-06

## Doel

Als **coach** of **gildemeester** wil ik met één knop alles wat er in de semesterperiode in Portflow over één student staat, vastleggen in één zipbestand. Zo heb ik een **momentopname** die ik veilig kan bewaren en kan inleveren, ook als het portfolio later verandert of niet meer gedeeld is.

Het gaat om het **toetsdossier** van één semester: welke vaardigheden op welk niveau zijn geëvalueerd, door wie, met welke zelfevaluatie, welke bewijsstukken en welke feedback, en hoe het zelfassessment is beoordeeld. Daar rust een niveau op: "voor iedere vaardigheid bewijs verzameld en feedback opgehaald en gebruikt", in gesprek met coach of gildemeester ([LEF-leeswijzer](../../docs/2026-09-01%20LEF/05-zo-gebruik-je-lef.md)). Wie de zip opent, moet zonder dashboard en zonder Portflow kunnen nagaan hoe het semesteroordeel tot stand kwam.

**Verhouding tot de snapshot van Portflow.** Na een voldoende maakt de student zelf een snapshot in Portflow en levert die in via Canvas ([voortgangsregels.md](../../docs/voortgangsregels.md#assessment)). Wat daarin staat, is nog niet uitgezocht (V15). Deze export is van de coach, kan op elk moment, en bevat in elk geval de evaluaties met de beoordelingen en het semesteroordeel.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil: beiden zien wat de student met hen deelt. Een gildemeester ziet mogelijk minder dan de coach (V11).

## Betrokken begrippen

- Evaluatie, zelfevaluatie, evaluatieverzoek, zelfassessment (eindassessment), semesteroordeel (ON, BN, NN, NA), snapshot, bewijsstuk, collectie, feedbackvraag, opmerking, doel: [begrippen.md](../../docs/begrippen.md)
- Hoe het assessment in Portflow gaat, en hoe coaches het semesteroordeel opschrijven: [voortgangsregels.md](../../docs/voortgangsregels.md#assessment)
- Welke evaluaties tellen, semester behaald, toetsprogramma, weergave van niveaus: [voortgangsregels.md](../../docs/voortgangsregels.md)
- De tien vaardigheden in de vaste volgorde OC … RE: [vaardigheden-openict.md](../../docs/vaardigheden-openict.md); beroepstaken: [HBOi-beroepstaken.md](../../docs/HBOi-beroepstaken.md)

## Opbouw van de zip

Gekozen door de gebruiker (V4, variant B):

```
Anna van Appel - 1234567 - export 2026-12-05.zip
└─ Anna van Appel - 1234567 - export 2026-12-05/
   ├─ index.html                              ← startpagina: stand van zaken (zoals de studentpagina)
   ├─ assessment/
   │   └─ 2026-06-15 Assessment semester 2.html  ← zelfassessment + beoordeling (één per zelfassessment)
   ├─ doelen/
   │   ├─ 00 Niet gekoppeld aan een doel.html
   │   ├─ 01 OC Overzicht creëren.html
   │   ├─ …
   │   ├─ 10 RE Reflecteren.html
   │   └─ 11 SW-RE Software Realiseren.html    ← andere doelen met iets in de periode
   ├─ evaluaties/
   │   └─ 2026-10-03 OC & KO 1ste evaluatie.html
   ├─ bewijsstukken/
   │   └─ 2026-09-28 Semesterroadmap.html      ← beschrijving, collecties, doelen, feedback
   ├─ bestanden/
   │   └─ 2026-09-28 Semesterroadmap.pdf       ← het werk zelf, elk bestand één keer
   ├─ gegevens.json                            ← alle gegevens, machineleesbaar
   └─ inhoud.csv                               ← elk bestand met grootte en SHA-256
```

- **Elk bestand één keer** (V4): doelen, evaluaties en assessment linken naar het bewijsstuk. Daardoor bevat een map per doel of evaluatie alleen nog één pagina; het worden dus losse `.html`-bestanden in `doelen/` en `evaluaties/`.
- **Bewijsstukken en bestanden apart** (V4): `bewijsstukken/` bevat per bewijsstuk een pagina met de beschrijving en de feedback, `bestanden/` het werk zelf. Pagina en bestand hebben dezelfde naam (datum en naam van het bewijsstuk), zodat ze bij elkaar te vinden zijn en `bestanden/` het werk van het semester op volgorde van datum laat zien.
- **"doelen" in plaats van "collectie":** in Portflow is een collectie een map die de student zelf indeelt (per semester, soms openbaar en privé). De indeling hier is per doel. De collectie van elk bewijsstuk staat op zijn pagina.
- **Per vaardigheid één dossier:** zelfevaluaties, beoordelingen, bewijsstukken en feedback van één vaardigheid staan op één pagina.
- **Controleerbaar:** `inhoud.csv` met een SHA-256 per bestand en `gegevens.json`. Wie de zip inlevert, kan de SHA-256 van de hele zip noemen.

## Functionele eisen

Eisen met *(V…)* hangen af van een open vraag.

### Starten en opslaan

- [x] **F1 – Knop.** Op de studentpagina ([spec 032](../032-studentpagina/spec.md)) staat **"Exporteren"** naast "Bewerken" in de kop van de kaart Voortgang. Een klik opent het zijpaneel **Exporteren** (`design/02-bevestigen.png`) met:
  - de **periode** van de export: begin- en einddatum, vooraf ingevuld met de semesterperiode uit Instellingen of de eigen periode van de student (eigen start- en einddatum, [spec 083](../083-eigen-periode-per-student/spec.md)), en voor deze export aan te passen;
  - het studentnummer, als dat ontbreekt (F5);
  - "Het dashboard haalt alles van deze student in deze periode opnieuw op uit Portflow, met alle bestanden. Dat kan enkele minuten duren.";
  - "De zip bevat persoonsgegevens van de student. Bewaar en deel hem alleen zoals de HU dat voorschrijft." Staat **Namen verbergen** aan ([spec 033](../033-namen-verbergen/spec.md)), dan ook: "De export bevat de echte namen."
  - *Acceptatie:* na bevestigen start de export met de gekozen periode; na annuleren gebeurt er niets.
- [x] **F2 – Vers uit Portflow.** De export gebruikt niet de lokaal bewaarde gegevens, maar haalt alles van deze student opnieuw op (zie *Data*). Zo is de zip de stand van Portflow op het moment van exporteren. Zonder geldige Portflow-verbinding kan exporteren niet; de knop zegt dan "Eerst verbinden met Portflow".
  - *Acceptatie:* een feedbackvraag die vandaag in Portflow is toegevoegd en nog niet met Verversen is opgehaald, staat in de zip.
- [x] **F3 – Voortgang en stoppen.** Tijdens het exporteren toont het paneel de stappen (evaluaties en zelfassessment, bewijsstukken en feedback, bestanden ophalen, pagina's en zip maken) met een voortgangsbalk, en de knop op de pagina de voortgang ("Exporteren · 14 van 40"). Met **"Stoppen"** houdt de export op; er blijft geen half bestand achter (`design/03-bezig.png`).
- [x] **F4 – Opslaan.** Is de zip klaar, dan downloadt de browser hem zoals elk ander bestand. Het paneel toont de naam, de aantallen en de ontbrekende bestanden met reden (F6), met **"Opnieuw downloaden"** zolang het paneel open is (`design/04-klaar.png`). Het dashboard bewaart zelf geen kopie: het tijdelijke bestand in de gegevensmap verdwijnt als het paneel sluit, en anders bij de volgende start.
- [x] **F5 – Naam van de zip.** `Voornaam tussenvoegsels Achternaam - studentnummer - export JJJJ-MM-DD.zip`, met de volledige naam zoals in het dashboard (een tussenvoegsel hoort bij de achternaam, [gegevensmodel.md](../../docs/gegevensmodel.md)). In de zip staat één map met dezelfde naam. Tekens die Windows of macOS niet toestaan, worden `-`. Portflow levert geen studentnummer; ontbreekt het, dan vraagt de bevestiging (F1) erom en bewaart het bij de student ([spec 011](../011-student-bewerken/spec.md)). *(V6)*
  - *Acceptatie:* een export van "Anna van Appel", studentnummer 1234567, op 5 december 2026 heet `Anna van Appel - 1234567 - export 2026-12-05.zip`.
- [x] **F6 – Mislukte onderdelen.** Lukt één bestand niet (verlopen link, verwijderd bestand), dan gaat de export door. Op de pagina van dat bewijsstuk staat "Bestand kon niet worden opgehaald" met de reden, en de startpagina noemt het aantal ("2 bestanden ontbreken"). Een fout bij de doelen, evaluaties of reviews stopt de export, met een melding: een zip zonder evaluaties is geen momentopname.

### Wat er in de periode valt

- [x] **F7 – Periode.** De export bevat alleen wat in de gekozen periode valt (F1):
  - **evaluatieverzoeken** die in de periode zijn ingediend, met **alle** zelfevaluaties en beoordelingen daarvan, ook als de beoordeling na de einddatum kwam (een zelfassessment aan het eind van de periode wordt vaak later beoordeeld); daarnaast evaluaties met een eigen datum in de periode ([voortgangsregels.md](../../docs/voortgangsregels.md#welke-evaluaties-tellen));
  - **bewijsstukken** die in de periode zijn toegevoegd of een nieuwe versie kregen, die in de periode een feedbackvraag, opmerking of reactie kregen, of die genoemd worden in een evaluatie uit de periode (anders werkt een link niet). Van zo'n bewijsstuk gaan het hele gesprek en de laatste versie mee;
  - **doelen:** de tien vaardigheden altijd; een ander doel alleen als er in de periode iets aan hangt.
  - De startpagina noemt de periode en hoe die gekozen is ("semesterperiode", "eigen periode" of "aangepast bij exporteren").
  - *Acceptatie:* een bewijsstuk uit het vorige semester zonder nieuwe versie of feedback, dat in geen enkele evaluatie van deze periode genoemd wordt, staat niet in de zip; een bewijsstuk uit het vorige semester dat in het zelfassessment genoemd wordt, wel.
- [x] **F8 – Wat niet meetelt.** Ook wat het dashboard verbergt of niet meetelt, gaat mee: beoordelingen zonder niveau, beroepstaken en beoordelingen van een **uitgesloten beoordelaar**. Ze krijgen een label met de reden ("telt niet mee: uitgesloten beoordelaar", …), zodat de momentopname compleet is en toch te zien is wat meetelde.

### Startpagina: stand van zaken (`index.html`)

- [x] **F9 – Kop.** De volledige naam, het studentnummer, het semester (nummer en naam), de periode (F7), coach, gilde(s) en gildemeester(s), project, de datum en tijd van exporteren, wie exporteerde (de naam van de gebruiker uit Portflow) en de versie van het dashboard.
- [x] **F10 – Semesteroordeel.** Direct onder de kop een blok **"Assessment"**: de titel en datum van het zelfassessment, wie het beoordeelde, en de **algemene toelichting van de beoordelaar letterlijk** (daarin staat het semesteroordeel). Met een link naar de assessmentpagina. Zonder zelfassessment: "Nog geen zelfassessment ingediend in deze periode." Bij een herkansing staan beide, het nieuwste eerst. Het dashboard leidt het oordeel **niet** af uit de tekst (V12).
- [x] **F11 – Alles van de studentpagina.** Daaronder alles wat de studentpagina toont: de voortgangstabel met de behaalde niveaus ([voortgangsregels.md](../../docs/voortgangsregels.md#weergave-per-vaardigheid)), de evaluaties per week, de tijdlijn van bewijsstukken met feedbackvragen en reacties, de openstaande en de beoordeelde evaluaties. Wat in het dashboard bij aanwijzen verschijnt, staat in de export uitgeschreven. Elke vaardigheid, evaluatie en elk bewijsstuk linkt naar zijn pagina in de zip.
  - *Acceptatie:* wie de studentpagina (met dezelfde periode) en `index.html` naast elkaar legt, vindt dezelfde niveaus, weken, verzoeken en bewijsstukken.
- [x] **F12 – Toetsprogramma.** Een blok **"Toetsprogramma semester N"** met de eis uit [voortgangsregels.md](../../docs/voortgangsregels.md#toetsprogramma-eisen-per-semester) en per vaardigheid het aantal evaluaties dat meetelt, het hoogste niveau en of de eis is gehaald, inclusief het KPM-minimum. Uit dezelfde code als het dashboard (`progress.py`). Eronder: "Berekend door het dashboard volgens het toetsprogramma. Het semesteroordeel staat bij Assessment." *(V8)*

### Doelen (`doelen/`)

- [x] **F13 – Bestanden.** Eén pagina per doel (F7): **"00 Niet gekoppeld aan een doel"**, dan `01 OC Overzicht creëren` … `10 RE Reflecteren` (vaste volgorde en namen uit [vaardigheden-openict.md](../../docs/vaardigheden-openict.md), niet de spelling van Portflow), daarna de andere doelen vanaf 11 in de volgorde van Portflow. Een vaardigheid zonder iets in de periode krijgt "Nog niets bij deze vaardigheid in deze periode".
- [x] **F14 – Pagina per vaardigheid.** In deze volgorde:
  1. de weergave uit de voortgangstabel (bijvoorbeeld `1/2`) en het hoogste niveau;
  2. **zelfevaluaties**: datum, gekozen niveau (`0` … `4`, of "geen niveau gekozen"), titel van het verzoek en de tekst van de student;
  3. **ontvangen evaluaties**: datum, naam van de beoordelaar, gegeven niveau, titel van het verzoek, de tekst bij deze vaardigheid en of hij meetelt (F8);
  4. het **eindniveau uit het zelfassessment** (wat de student koos en wat de beoordelaar gaf, met toelichting), als er een zelfassessment is;
  5. de **bewijsstukken** van deze vaardigheid, met een link naar hun pagina en het aantal feedbackvragen en opmerkingen.

  Zelfevaluaties en beoordelingen op datum, oudste eerst, met een link naar de evaluatie of het assessment.
  - *Acceptatie:* een student met voor PL een zelfevaluatie op niveau 2 (3-10) en een beoordeling op niveau 1 door de coach (10-10) heeft in `doelen/05 PL Plannen.html` beide, met naam, niveau en datum, en een link naar het bewijsstuk dat hij bij PL koppelde.
- [x] **F15 – Andere doelen.** Een doel dat geen vaardigheid is (zoals een beroepstaak), krijgt dezelfde pagina zonder de weergave uit de voortgangstabel.

### Evaluaties (`evaluaties/`)

- [x] **F16 – Pagina per evaluatieverzoek.** Eén pagina per evaluatieverzoek uit de periode, ook een open of geweigerd verzoek, behalve het zelfassessment (dat staat in `assessment/`): `JJJJ-MM-DD titel.html` (datum van indienen, naam hooguit 60 tekens). De pagina toont, zoals de evaluatiepagina ([spec 039](../039-evaluatie-voorbereiden/spec.md)): titel, status, datum van indienen, de toelichting bij het verzoek, de algemene toelichting bij de zelfevaluatie en bij elke beoordeling ([spec 037](../037-evaluaties-lezen/spec.md), F7), en per gevraagd doel de zelfevaluatie (niveau, tekst) en elke beoordeling (beoordelaar, rol, niveau, tekst, datum).
- [x] **F17 – Genoemde bewijsstukken.** Elk "@bestand" in een tekst ([API §6](../../docs/portflow-API-reverse-engineer.md)) wordt een link naar de pagina van dat bewijsstuk, en onder elke tekst staat de lijst.

### Assessment (`assessment/`)

- [x] **F18 – Welk verzoek.** Een zelfassessment is een verzoek uit de periode waarin de student alle tien vaardigheden indient (zoals het dashboard een eindassessment herkent, `full_assessment`). Elk zelfassessment krijgt een eigen pagina `JJJJ-MM-DD titel.html`; bij een herkansing zijn het er twee.
- [x] **F19 – Bovenaan: de uitslag.** Bovenaan de pagina staat de **beoordeling**: per beoordelaar de naam, de datum en de **algemene toelichting letterlijk** (met het semesteroordeel). Een beoordeling zonder algemene toelichting toont "Geen algemene toelichting." Elke beoordeling die geen zelfevaluatie is, telt als beoordeling, welke rol de beoordelaar in Portflow ook heeft ([voortgangsregels.md](../../docs/voortgangsregels.md#assessment)). Nog niet beoordeeld: "Nog niet beoordeeld", met bij wie het verzoek ligt.
- [x] **F20 – Per doel.** Daaronder een tabel met een rij per doel in het verzoek: eerst de tien vaardigheden (OC … RE), dan de beroepstaken en andere doelen. Per doel: het niveau dat de student koos, het **eindniveau** van de beoordelaar (verschil gemarkeerd), en daaronder de toelichting van de student (met links naar de genoemde bewijsstukken) en die van de beoordelaar. Ook staat er een link naar de pagina van het doel, met de evaluaties waarop het eindniveau rust.
  - *Acceptatie:* een zelfassessment met tien vaardigheden en vier beroepstaken, waarvan de coach bij PL niveau 1 gaf waar de student 2 koos, toont veertien rijen; de rij van PL is gemarkeerd.
- [x] **F21 – Toelichting van de student.** Onder de tabel de algemene toelichting van de student en de toelichting bij het verzoek, letterlijk (bijvoorbeeld de antwoorden op "Zit je boven de 80% aanwezigheid?").

### Bewijsstukken (`bewijsstukken/`) en bestanden (`bestanden/`)

- [x] **F22 – Pagina per bewijsstuk.** `bewijsstukken/JJJJ-MM-DD naam.html` (datum van toevoegen) met de naam, de beschrijving, de soort, de datums, het aantal versies, de collectie(s), de gekoppelde doelen (links), de evaluaties en assessments die het noemen (links), links naar de bestanden, en alle **feedbackvragen** en **opmerkingen** met hun reacties: wie, rol, datum, "bij V…" en de tekst ([spec 035](../035-feedbackvragen/spec.md), [spec 043](../043-opmerkingen-bewijsstukken/spec.md)). Bij een **tekst**-bewijsstuk staat de tekst in de pagina; bij een **link** de link.
- [x] **F23 – Bestanden.** Elk bestand komt één keer in `bestanden/`, als origineel (`download_url`, [API §4.7](../../docs/portflow-API-reverse-engineer.md)), niet het pdf-voorbeeld. Naam: `JJJJ-MM-DD naam bewijsstuk.ext`, dezelfde naam als de pagina, zodat ze in een map naast elkaar sorteren. Heeft een bewijsstuk meer bestanden: `JJJJ-MM-DD naam bewijsstuk - oorspronkelijke naam.ext`. Afbeeldingen in een tekst-bewijsstuk: `… - afbeelding 1.png`. De oorspronkelijke bestandsnaam staat op de pagina.
  - *Acceptatie:* een pdf die aan OC en KO gekoppeld is en in één evaluatie genoemd wordt, staat één keer in `bestanden/`; de pagina's van OC, KO, die evaluatie en het bewijsstuk linken ernaar.
- [x] **F24 – Versies.** Van een bewijsstuk met meer versies gaat de **laatste** versie mee; de pagina noemt het aantal versies. *(V5)*
- [x] **F25 – Video.** Video's gaan ook mee. *(V7)*

### Controle (`inhoud.csv`, `gegevens.json`)

- [x] **F26 – Inhoudslijst.** `inhoud.csv` (puntkomma, UTF-8, Excel opent hem goed) bevat elk bestand in de zip met pad, grootte en SHA-256, behalve zichzelf.
- [x] **F27 – Gegevens.** `gegevens.json` bevat alle opgehaalde gegevens van de periode als JSON, met de Portflow-ids. Het Portflow-token en tijdelijke downloadlinks (S3) staan er niet in.
  - *Acceptatie:* zoeken naar "Bearer", "X-Amz-Signature" en het token in de zip levert niets op.
- [x] **F28 – Zonder dashboard te lezen.** Alle pagina's werken offline in een gewone browser na uitpakken: geen externe bronnen, geen JavaScript nodig, opmaak in de pagina zelf, goed af te drukken (ook als pdf). Elke pagina heeft bovenaan een link naar `index.html`.

### Buiten scope

- Meerdere studenten tegelijk exporteren (kan later).
- Een versleutelde zip: de standaardbibliotheek van Python kan die niet maken. De gebruiker bewaart de zip waar de HU dat voorschrijft.
- Eerdere versies van bewijsstukken (V5).
- Het semesteroordeel uit de tekst afleiden of als veld bewaren (V12).
- De zip opnieuw inlezen in het dashboard.
- Semester 8 (BOKSA).

## Schermen

Ontwerp in `design/`, gemaakt op 2026-12-05 met de demodata van het dashboard (alle namen verzonnen). De dashboardschermen zijn de echte studentpagina met de knop en het paneel erbij; de pagina's in de zip zijn HTML-schetsen (`zip-*.html` met `zip-stijl.css`) die als voorbeeld dienen voor de templates.

| Scherm | Bestand | Opmerking |
|---|---|---|
| Knop op de studentpagina | `design/01-knop.png` | **"Exporteren"** naast "Bewerken" in de kop van de kaart Voortgang |
| Bevestigen | `design/02-bevestigen.png` | in het **zijpaneel** (zoals bij feedback en evaluaties, [spec 037](../037-evaluaties-lezen/spec.md)): periode, studentnummer, naam van de zip, meldingen; "Exporteren" pas actief met een studentnummer |
| Bezig | `design/03-bezig.png` | stappen met vinkjes, voortgangsbalk, "Stoppen"; de knop op de pagina toont "Exporteren · 14 van 40" |
| Klaar | `design/04-klaar.png` | samenvatting, ontbrekende bestanden met reden, "Opnieuw downloaden" |
| `index.html` in de zip | `design/05-zip-startpagina.png`, `zip-start.html` | kop, Assessment, Toetsprogramma, "In deze zip"; daaronder de onderdelen van de studentpagina ([spec 032](../032-studentpagina/spec.md)) |
| Pagina per vaardigheid | `design/06-zip-vaardigheid.png`, `zip-vaardigheid.html` | kerngetallen, zelfevaluaties, ontvangen evaluaties met "telt mee"/"telt niet mee", bewijsstukken |
| Assessmentpagina | `design/07-zip-assessment.png`, `zip-assessment.html` | uitslag bovenaan (paars, zoals "Assessment ingeleverd"), tabel per doel met verschil rood omrand, toelichting van de student |
| Evaluatie- en bewijsstukpagina | geen eigen ontwerp | volgen de evaluatiepagina ([spec 039](../039-evaluatie-voorbereiden/spec.md)) en het zijpaneel van een bewijsstuk ([spec 037](../037-evaluaties-lezen/spec.md), [spec 043](../043-opmerkingen-bewijsstukken/spec.md)), in de stijl van `zip-stijl.css` |

Gedrag dat niet uit de afbeeldingen blijkt:

- Het paneel blijft open tijdens het exporteren; de gebruiker kan het sluiten en verder werken. De knop op de pagina toont dan de voortgang, en een klik erop opent het paneel weer.
- Zonder Portflow-verbinding is de knop uitgeschakeld met de uitleg "Eerst verbinden met Portflow" (F2).
- Elke zip-pagina heeft bovenaan een donkergroene balk met "← Stand van zaken" en rechts naam, studentnummer en exportdatum, en onderaan wie hem wanneer maakte, met welke versie van het dashboard.
- De zip-pagina's gebruiken de kleuren, niveaulabels en vaardigheidskleuren van het dashboard ([design-system.md](../../docs/design-system.md#niveaulabels)), met een systeemlettertype. Een los niveau (`3`) staat in een neutraal kader, zoals bij Beoordeelde evaluaties ([spec 032](../032-studentpagina/spec.md), F7); alleen de weergave uit de voortgangstabel (`2/3`) heeft de kleur voor het aantal evaluaties.

## Data

- **Bron:** Portflow API, alleen `GET`, live bij het exporteren, alleen voor deze student:
  - doelen en feedback items: `GET /portfolios/{id}/goals`, `…/goals/{goal_id}/feedback-items` ([API §4.4–4.5](../../docs/portflow-API-reverse-engineer.md));
  - verzoeken, ontvangers en doelen per verzoek: `…/progress-review/requests`, `…/requests/{id}/results` ([API §4.12, §4.14](../../docs/portflow-API-reverse-engineer.md));
  - reviews met algemene toelichting, niveau en tekst per doel: `…/progress-review/reviews`, `…/progress-review/reviews/{id}` ([API §4.15](../../docs/portflow-API-reverse-engineer.md)). *Live nagekeken 2026-12-05 bij 45 zelfassessments: de algemene toelichting staat in `comment`, het eindniveau per doel in `criterion_evaluations[].level` met de `level_set` van het doel, de toelichting per doel in `criterion_evaluations[].comment`. Niet elke `level_set` gebruikt dezelfde ids.*
  - collecties, bewijsstukken, feedbackvragen, opmerkingen en reacties: `…/collections`, `…/collections/{id}/evidence`, `…/evidence/{id}`, `…/evidence/{id}/comments`, `…/comments/{id}/children` ([API §4.7–4.11](../../docs/portflow-API-reverse-engineer.md));
  - bestanden: `…/evidence-version-files/{id}/preview-url`, dan `download_url` (S3, zonder token, 30 minuten geldig: vlak voor het downloaden opvragen).
- **Uit het dashboard:** naam, studentnummer, semester, semesterperiode en eigen periode, coach, gildes, gildemeesters, project, uitgesloten beoordelaars.
- **Bij het bouwen (2026-12-06):** het niveau en de tekst per doel (ook het eindniveau van het zelfassessment) komen uit de feedback items van elk doel (§4.5), net als in de rest van het dashboard; `…/reviews/{id}` is daarom niet nodig. De algemene toelichting komt uit `…/progress-review/reviews`.
- **Verversen:** eenmalig bij het exporteren; de lokale gegevens blijven zoals ze waren. *(V9)*
- **Privacy:** de zip bevat alle gegevens en bestanden van één student uit de periode, met namen van beoordelaars en medestudenten die reageerden. Na het opslaan staat hij buiten het dashboard; de bevestiging (F1) zegt dat. Het token gaat alleen naar `portfolio.drieam.app` en staat niet in de zip (F27). Komt bij het bouwen in [architectuur.md](../../docs/architectuur.md#privacy).

## Technische eisen

- Zip maken met `zipfile` (standaardbibliotheek); geen nieuwe dependency. Al gecomprimeerde bestanden (pdf, jpg, png, mp4, docx, zip) met `ZIP_STORED`, de rest met `ZIP_DEFLATED`. ZIP64 voor grote zips regelt `zipfile` zelf.
- De zip wordt op de achtergrond in een tijdelijk bestand in de gegevensmap gemaakt, niet in het geheugen; bestanden gaan direct de zip in.
- Alle Portflow-aanroepen in `portflow_api.py`. Bestanden ophalen hooguit 4 tegelijk.
- Paden kort houden (Windows: hooguit 260 tekens voor het hele pad na uitpakken): namen in `evaluaties/`, `assessment/`, `bewijsstukken/` en `bestanden/` hooguit 60 tekens plus extensie; dubbele namen krijgen ` (2)`.
- HTML via Jinja-templates met automatische escaping, waar het kan met dezelfde macro's als het dashboard. HTML uit Portflow door dezelfde opschoning als in het dashboard ([spec 036](../036-bewijsstuk-lezen/spec.md)).
- Het zelfassessment herkennen met dezelfde code als het dashboard (`full_assessment`); niveaus via de `level_set` van elk doel, niet via vaste ids.
- Het oude script [`docs/export_single_student.py`](../../docs/export_single_student.py) is referentie voor het ophalen van mentions; de downloadmethode daarin klopt niet meer ([API §4.7](../../docs/portflow-API-reverse-engineer.md)).
- Tests met verzonnen gegevens en een nep-Portflow: opbouw van de zip, de periode (F7, ook een beoordeling na de einddatum), namen (verboden tekens, lange titels, dubbele namen), één kopie per bestand, links tussen pagina's, een zelfassessment met beroepstaken en een herkansing, `inhoud.csv` klopt, geen token in de zip, een mislukt bestand (F6).

## Bij het bouwen

Keuzes die niet in de eisen stonden (2026-12-06):

- **Code:** `dashboard/student_export.py` (ophalen, achtergrondtaak, zip), `dashboard/export_pages.py` (pagina's, namen, `gegevens.json`), `dashboard/export_routes.py` (paneel en download), `templates/_export_panel.html` en `templates/export/`. De regels "telt (niet) mee, en waarom" (F8) en de berekening van het toetsprogramma (F12) staan in `progress.py` (`not_counted_reason`, `semester_check`), op één plek met de rest van de voortgangsregels.
- **Telt mee:** een beoordeling van het zelfassessment die na de einddatum kwam, gaat mee (F7) maar telt volgens de dashboardregels niet mee voor de weergave; ze krijgt "telt niet mee: buiten de periode". Het eindniveau staat wel bij Assessment en in het toetsprogramma-blok.
- **Toetsprogramma (F12):** alleen vaardigheden met minstens twee evaluaties die meetellen, doen mee ([voortgangsregels.md](../../docs/voortgangsregels.md#semester-behaald), stap 1); voor KPM geldt dat ook. Zonder leesbare eis (geen semester, semester 8) zegt de zip dat het dashboard het niet kan berekenen.
- **Afbeeldingen in een tekst-bewijsstuk (F23):** de vorm van `images` in de API is niet bekend. Het dashboard probeert een ondertekende link of een versiebestand-id; lukt dat niet, dan staat de afbeelding als ontbrekend op de pagina, met de reden. In de export met echte gegevens (41 tekst-bewijsstukken) kwam geen enkele afbeelding voor; dit blijft dus onbevestigd.
- **Paneel:** de periode met een datumkiezer; "Exporteren" werkt pas met een studentnummer (het veld is verplicht). Een export die klaar is terwijl het paneel dicht is, wordt toch gedownload; het tijdelijke bestand verdwijnt dan bij de volgende export of de volgende start.
- **Eén export tegelijk** in het hele dashboard; een tweede start zegt bij welke student de lopende export hoort.
- **Na de test met echte gegevens:**
  - een bestand waarvan de download afbreekt of waarvan de link verlopen is, wordt één keer opnieuw geprobeerd met een verse link (F6, F23);
  - heeft de titel van het bewijsstuk al de extensie ("Plan.docx"), dan krijgt het bestand die niet nog een keer;
  - een geweigerd verzoek heet in de zip "geweigerd", niet "nog niet beoordeeld";
  - het toetsprogramma-blok gebruikt het huidige semester van de student en de eisen uit de instellingen. Is voor dat semester geen eis ingevuld, dan zegt de zip dat het dashboard het niet kan berekenen.

## Open vragen

Beantwoord:

- [x] **V1 – Oordeel van de coach:** de coach beoordeelt het zelfassessment; in de algemene toelichting bovenaan staat de totaaluitslag van het semester, en per vaardigheid het eindniveau. Live nagekeken bij 45 zelfassessments uit juni–juli 2026; zie [voortgangsregels.md](../../docs/voortgangsregels.md#assessment).
- [x] **V2 – Assessmentportfolio:** bestaat niet als apart portfolio. Het zelfassessment is een evaluatieverzoek in hetzelfde portfolio, "in een van zijn semestercollecties" (een student werkt soms in een openbare en een privécollectie). Het verzoek hangt in de API niet aan een collectie.
- [x] **V3 – Periode:** alleen de semesterperiode, rekening houdend met een afwijkende start- of einddatum van de student (F1, F7).
- [x] **V4 – Indeling van de bewijsstukken:** elk bestand één keer, met links; **variant B** (`bewijsstukken/` en `bestanden/` apart), gekozen door de gebruiker op 2026-12-05. De afweging:

  | | A: map per bewijsstuk | B: `bewijsstukken/` en `bestanden/` apart |
  |---|---|---|
  | Opbouw | `bewijsstukken/2026-09-28 Semesterroadmap/` met `index.html` en de bestanden | `bewijsstukken/2026-09-28 Semesterroadmap.html` en `bestanden/2026-09-28 Semesterroadmap.pdf` |
  | Doorbladeren in Verkenner/Finder | per bewijsstuk een map openen | alle bestanden van het semester in één map, op datum |
  | Meer bestanden bij één bewijsstuk | vanzelf bij elkaar in de map | naast elkaar door dezelfde naam aan het begin |
  | Tekst-bewijsstuk (geen bestand) | map met alleen een pagina | alleen een pagina, niets in `bestanden/` |
  | Padlengte (Windows) | één niveau dieper | korter |
  | Bij elkaar houden | bestand en feedback in één map | via de naam en de links |

  Reden voor B: wie een snapshot nakijkt, wil vooral het werk zelf zien; dat staat dan in één map, op volgorde. Feedback en koppelingen staan op de pagina met dezelfde naam.

Nog open (geen van deze blokkeert het bouwen; bij elke vraag staat een voorstel in de eisen):

- [ ] **V5 – Versies:** alleen de laatste versie (F24), of ook de versie die gold bij een evaluatie? Oudere versies via de API is nog niet uitgezocht.
- [ ] **V6 – Studentnummer verplicht?** Of mag een export zonder (dan "zonder studentnummer" in de naam)?
- [ ] **V7 – Video's:** altijd mee, of een vinkje "zonder video's"?
- [ ] **V8 – Toetsprogramma in de zip (F12):** wel of niet? Het helpt de lezer, maar het is een berekening van het dashboard, geen oordeel. Let op: coaches noemen in het assessment ook eisen voor **beroepstaken** ("één HBO-i-beroepstaak op niveau 3", uit de studiewijzer), terwijl [voortgangsregels.md](../../docs/voortgangsregels.md) beroepstaken niet laat meetellen. Klopt het toetsprogramma in de docs nog?
- [ ] **V9 – Lokale gegevens bijwerken** na de export, zodat de studentpagina gelijk loopt met de zip?
- [ ] **V10 – Voor wie is de zip?** Bewaart de coach hem zelf, levert hij hem in (bij wie?), of krijgt de student hem?
- [ ] **V11 – Gildemeester:** is een export door een gildemeester ook een geldige momentopname, of is exporteren alleen voor de coach?
- [ ] **V12 – Semesteroordeel herkennen:** voorstel is het niet te doen (F10). Coaches schrijven het op veel manieren, of niet, en `ON` komt ook voor in beroepstaakcodes zoals `GI-ON`. Alternatief: bij het exporteren vraagt het dashboard de gebruiker het oordeel te kiezen (ON, BN, NN, NA of "nog geen oordeel") en zet het op de startpagina, met de tekst van de coach eronder.
- [x] **V13 – Eigen einddatum bewaren:** het dashboard kent per student een eigen startdatum, geen eigen einddatum. Voorstel: in deze spec alleen aanpassen bij het exporteren (F1). Moet er een eigen einddatum per student bij (dan geldt die ook voor Overzicht en de voortgang; aparte spec)? *Antwoord 2026-12-17: ja, in [spec 083](../083-eigen-periode-per-student/spec.md); het exportpaneel vult de eigen periode in.*
- [ ] **V14 – Privécollectie:** "privé" staat alleen in de naam; de coach ziet die collecties. Mag alles wat de coach ziet mee in de zip, ook een collectie die de student "privé" noemt?
- [ ] **V15 – Snapshot van Portflow:** de student maakt na het assessment zelf een snapshot en levert die in via Canvas. Wat staat erin (ook de evaluaties en beoordelingen?) en in welke vorm? Als de snapshot alles al bevat, is deze export vooral een eigen archief van de coach; als hij alleen bewijsstukken bevat, vult de export hem aan.

## Logboek

- 2026-12-05 – spec aangemaakt op basis van het idee van de gebruiker, met een voorstel voor de opbouw en open vragen.
- 2026-12-05 – V1–V3 beantwoord door de gebruiker. Zelfassessments van juni–juli 2026 live nagekeken (45 assessments, 40 studenten, alleen lezen) en de bevindingen vastgelegd in voortgangsregels.md en begrippen.md. Periode toegevoegd (F1, F7), assessment uitgewerkt (F10, F18–F21), bestanden één keer met links; varianten voor V4 uitgewerkt; nieuwe vragen V12–V15.
- 2026-12-05 – V4: variant B gekozen (`bewijsstukken/` en `bestanden/` apart). Wat nog ontbreekt voor `uitgewerkt`: een ontwerp van de knop met bevestiging, de pagina per vaardigheid en de assessmentpagina.
- 2026-12-05 – Ontwerp gemaakt (`design/01`–`07`, met demodata): knop naast Bewerken, bevestigen in het zijpaneel, voortgang en klaar, en de startpagina, vaardigheidspagina en assessmentpagina van de zip. F1, F3 en F4 aangescherpt naar het ontwerp. Status `uitgewerkt`.
- 2026-12-06 – Gebouwd: knop en zijpaneel op de studentpagina, vers ophalen in een tijdelijke kopie van de database zonder token, de zip met startpagina, doelen, evaluaties, assessment, bewijsstukken, bestanden, `inhoud.csv` en `gegevens.json`. 29 tests met een nep-Portflow en verzonnen gegevens; nagekeken in de browser met dezelfde nep-Portflow. F1–F28 afgevinkt. Status blijft `in bouw` tot een export met echte Portflow-gegevens is nagekeken (onder meer afbeeldingen in tekst-bewijsstukken, zie *Bij het bouwen*).
- 2026-12-06 – Nagekeken met echte gegevens: één student, periode februari–augustus 2026, alleen lezen, op een kopie van de database. De export duurde 59 seconden, met 151 bewijsstukken, 27 evaluaties, 2 zelfassessments en 138 bestanden (110 MB), en zonder geheimen in de zip. Drie dingen hersteld: een tweede poging voor een afgebroken download, geen dubbele extensie en de tekst bij een geweigerd assessment. 32 tests. Status `klaar`.
- 2026-12-17 – V13 beantwoord door [spec 083](../083-eigen-periode-per-student/spec.md): het exportpaneel vult de eigen start- en einddatum in (bron "eigen periode")
