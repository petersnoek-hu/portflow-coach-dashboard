# Gegevensmodel

Welke gegevens het dashboard bijhoudt, waar ze vandaan komen en wie ze invult. Begrippen staan in [begrippen.md](begrippen.md). Hoe de gegevens worden opgeslagen, staat in [architectuur.md](architectuur.md).

## Uitgangspunt: wie is de bron?

| Gegevens | Bron |
|---|---|
| Evaluaties (vaardigheid, niveau, datum, beoordelaar), openstaande evaluatieverzoeken, lijst met gedeelde portfolio's | **Portflow** (alleen lezen; lokaal bewaard als kopie, zie [architectuur.md](architectuur.md#verversen)) |
| Studenten, hun indeling (semester, squad, invulling, beroepsrol), coach en gildemeester | **Het dashboard zelf**: de gebruiker voegt ze toe en beheert ze |
| Squads (in de interface: projecten), gildes (met hun beroepsrol), eigen kolommen, coaches en gildemeesters | **Het dashboard zelf** |
| Gebruiker (naam, gildes) | **Het dashboard zelf**, ingevuld bij de eerste start |

Elke coach heeft **eigen gegevens**: er is geen gedeelde database tussen coaches.

## Gebruiker

Bij de **eerste start** vult de gebruiker in:

| Veld | Toelichting |
|---|---|
| Naam | Komt uit Portflow na het verbinden ([spec 003](../features/003-portflow-verbinden/spec.md)). Wordt vergeleken met de velden *coach* en *gildemeester* van elke student |
| Gildes | De gildes waarvan de gebruiker gildemeester is; mag leeg zijn (niet elke gebruiker is gildemeester) |

In **Instellingen** beheert de gebruiker daarnaast:

| Instelling | Toelichting |
|---|---|
| **Semesterperiode** | Begin- en einddatum van het huidige semester, bijvoorbeeld 01-09-2026 t/m 31-01-2027. Alleen evaluaties in deze periode tellen. Zolang de gebruiker niets heeft opgeslagen, geldt het lopende semester: 1 september t/m 31 januari, of 1 februari t/m 31 augustus ([spec 001](../features/001-studentenoverzicht/spec.md), F22) |
| **Drempel "zonder recente update"** | Aantal dagen, standaard 14 |
| **Portflow-koppeling** | Verbinden, opnieuw verbinden en verbreken; het Canvas-adres van de Portflow-tool; "Zichtbaar verversen" (standaard aan). Zie [spec 003](../features/003-portflow-verbinden/spec.md) |

<a id="coaches-en-gildemeesters"></a>
### Coaches en gildemeesters

De **lijst met coaches en gildemeesters** heeft twee eigen pagina's in het menu: **Coaches** en **Gildemeesters** ([spec 007](../features/007-coaches/spec.md), [spec 006](../features/006-gildemeesters/spec.md)).

| Veld | Toelichting |
|---|---|
| Voornaam, achternaam | Een tussenvoegsel hoort bij de achternaam. Voornaam + spatie + achternaam is de volledige naam, precies zoals in Portflow, want daarop herkent de app de beoordelaar. Tabellen tonen standaard de voornaam ([spec 006](../features/006-gildemeesters/spec.md), F20–F21) |
| Rollen | Coach, gildemeester of beide. Een persoon staat één keer opgeslagen; verwijderen op een van de twee pagina's haalt alleen die rol weg |
| Gildes | Alleen bij een gildemeester: nul of meer gildes ([Gilde](#gilde)) |
| Telt niet mee | Vinkje "Evaluaties van deze beoordelaar tellen niet mee" ([spec 019](../features/019-eenvoudige-start/spec.md), F12) |

- Alleen personen met de rol coach zijn te kiezen in het veld *coach* van een student; alleen gildemeesters in het veld *gildemeester*.
- **Beoordelaars automatisch toevoegen** ([spec 019](../features/019-eenvoudige-start/spec.md), F11): bij elke ophaalronde komt iedere beoordelaar uit de opgehaalde evaluaties die nog niet in de lijst staat erbij. Wie een productvaardigheid (OC, KO, JKO, KPM) beoordeelde, wordt gildemeester én coach (zonder gilde); wie alleen andere vaardigheden beoordeelde, wordt coach.
- Alle beoordelaars tellen mee, behalve een **uitgesloten** beoordelaar ([voortgangsregels.md](voortgangsregels.md#welke-evaluaties-tellen)). Wie de gebruiker helemaal verwijdert, blijft uitgesloten en wordt niet opnieuw toegevoegd; wie de gebruiker zelf weer toevoegt (namen typen of uit Portflow kiezen), telt weer mee. De gebruiker zelf wordt bij verwijderen niet uitgesloten.
- De naam van de gebruiker staat automatisch op **Coaches**, niet op Gildemeesters. Verwijdert de gebruiker zichzelf, dan wordt hij niet opnieuw toegevoegd.
- De gildes van een gildemeester staan los van de **gildes van de gebruiker** hierboven; die stelt de gebruiker apart in.

Daarmee bepaalt de app de filters:

- **Alle studenten die ik niet heb verborgen** (standaard): alle studenten in het dashboard, behalve de [verborgen](begrippen.md) studenten ([spec 019](../features/019-eenvoudige-start/spec.md), F6).
- **Mijn coachstudenten:** studenten bij wie het veld *coach* gelijk is aan de naam van de gebruiker, of ze nu verborgen zijn of niet.
- **Studenten van wie ik gildemeester ben** (voorheen "Mijn gildestudenten"): studenten bij wie het veld *gildemeester* bij één van hun gildes gelijk is aan de naam van de gebruiker ([spec 016](../features/016-gildes-van-een-student/spec.md)), of ze nu verborgen zijn of niet.
- **Alle studenten in mijn … gilde** (één keuze per gilde): alle studenten met dat gilde, of ze nu verborgen zijn of niet. De gildes van de gebruiker zijn de gildes bij zijn eigen naam in de lijst Gildemeesters ([spec 019](../features/019-eenvoudige-start/spec.md), F6).
- **Alle studenten van wie ik het portfolio kan zien:** alle studenten in het dashboard, ook de verborgen (gedimd). Voorheen "Alle gevolgde studenten".

Nieuwe studenten krijgen **niet** automatisch de naam van de gebruiker als coach of gildemeester. **Uitzondering:** bij "Uit Portflow kiezen" staat het vinkje "Ik ben hun coach" standaard aan ([spec 004](../features/004-studenten-toevoegen/spec.md), F11). Voor de andere manieren bepaalt hun eigen spec dit.

## Student

| Veld | Verplicht | Toelichting |
|---|---|---|
| Naam | ja | |
| Studentnummer | nee | Het **OV-nummer** (onderwijsovereenkomstnummer) |
| Semester | ja, maar mag tijdelijk ontbreken | Precies één semester (1–8) per student |
| Squad | nee | In de interface "project"; zonder squad valt de student onder "Zonder project". Een student met invulling Stage en zonder project toont bij Project "(Stage)" en staat bij groeperen in een eigen groep "(Stage)" ([spec 025](../features/025-invulling-en-stage/spec.md)). Een project waarvan de naam tussen haakjes staat, zoals "(Gestopt)", komt bij groeperen na de gewone projecten ([spec 001](../features/001-studentenoverzicht/spec.md), F16) |
| Invulling | nee | Een keuze uit de keuzelijst Invulling ([spec 024](../features/024-keuzelijsten/spec.md)). Open-ICT-standaard: Open projecten, Open innovatieproject, Stage, Minor, Afstuderen of Duaal, met de omschrijving "Open Projecten (jaar 2)", "Open Innovatieproject (semester 5, 6 of 7)", "Stage (semester 5, 6 of 7)", "Minor (semester 6)", "Afstuderen (semester 8)", "Duaal". Bestaande dashboards krijgen Duaal één keer achteraan erbij ([spec 049](../features/049-invulling-duaal/spec.md)). De gebruiker kan de lijst wijzigen. **Uit het semester:** is de invulling leeg en kiest de gebruiker semester 3 of 4, dan wordt het Open projecten; bij semester 8 Afstuderen. Een ingevulde invulling verandert niet ([spec 025](../features/025-invulling-en-stage/spec.md)) |
| Tribe | nee | Een keuze uit de keuzelijst Tribe, die leeg begint ([spec 072](../features/072-tribe/spec.md)). Een eigen keuzelijstkolom met de naam "Tribe" wordt één keer automatisch overgenomen |
| Rol in de squad | nee | Een keuze uit de keuzelijst Rol in de squad ([spec 024](../features/024-keuzelijsten/spec.md)). Open-ICT-standaard: PO, SM, 2ePO of 2eSM (product owner, scrum master, tweede product owner, tweede scrum master) |
| Startdatum | nee | Eigen begin van de semesterperiode voor deze student (bijvoorbeeld bij een latere instroom); anders geldt het begin uit Instellingen |
| Einddatum | nee | Eigen einde van de semesterperiode voor deze student (bijvoorbeeld een student die een jaar over een semester doet); anders geldt het einde uit Instellingen. Niet voor de startdatum ([spec 083](../features/083-eigen-periode-per-student/spec.md)) |
| Gildes | ja, maar mag tijdelijk ontbreken | Nul of meer gildes (en daarmee beroepsrollen), elk met een eigen **gildemeester** (keuze uit de gildemeesters, niet verplicht); geen volgorde of "primair" ([spec 016](../features/016-gildes-van-een-student/spec.md)) |
| Coach | nee | Keuze uit de beheerde lijst met coaches en gildemeesters |
| Portflow-koppeling | nee | De Portflow-gebruiker (id en naam) en zijn portfolio-id's; een student kan meer dan één portfolio hebben. Zonder koppeling komen er geen evaluaties binnen |
| Waarden eigen kolommen | nee | Per eigen kolom een percentage of tekst, ingevuld door de gebruiker in de tabel |
| Verborgen | nee | Ja of nee (standaard nee). Een verborgen student staat niet in het standaardfilter van Overzicht, maar is **niet verwijderd** ([spec 019](../features/019-eenvoudige-start/spec.md), F4, F5) |
| Notities | nee | Vrije tekst, te zien en te bewerken bij Student bewerken; de Excel-import zet onbekende kolommen hierin als regels "Kolomnaam: waarde" ([spec 013](../features/013-excel-importeren/spec.md)) |

- Een student blijft bestaan als zijn squad wordt verwijderd; hij komt dan onder "Zonder project".
- Een student zonder semester of zonder gilde (bijvoorbeeld na toevoegen op naam, of nadat zijn laatste gilde is verwijderd) komt in de groep **Nog in te delen**, tot de gegevens zijn ingevuld. Bij groeperen staat hij alleen daar als hij de waarde van de gekozen groepering mist; heeft hij bijvoorbeeld wel een project, dan staat hij bij Groeperen: Project in dat project ([spec 001](../features/001-studentenoverzicht/spec.md), F16).

<a id="aanvullen-uit-portflow"></a>
### Aanvullen uit Portflow

Na elke ophaalronde vult het dashboard **lege** velden van de studenten in die ronde aan met wat uit Portflow volgt ([spec 079](../features/079-aanvullen-uit-portflow/spec.md)). Een ingevuld veld verandert nooit, en elk veld van een student wordt hoogstens één keer aangevuld: maakt de gebruiker het leeg, dan blijft het leeg. In Student bewerken staat onder zo'n veld "Ingevuld uit Portflow op ⟨datum⟩", zolang het nog die waarde heeft.

- **Semester uit de template.** Alleen templates die de student in de huidige semesterperiode importeerde (vanaf twee weken vóór het begin) tellen, en ze moeten hetzelfde semester geven:
  - Open-ICT: het **nummer vooraan** in de templatenaam is het semester (`3. Semester 1 Open Projecten` → 3; `7. Semester 3 Open Innovatie` → 7). Het woord "Semester X" erna telt binnen de fase en wordt niet gebruikt.
  - Afstuderen (`Afstuderen 25-26`, `Afstuderen - 4e jaar IICT`, elke template die met "Afstuderen" begint) → 8.
  - Andere templates geven geen semester.
  Het semester komt zo nodig bij Beheer › Semesters, en de invulling volgt de regel hierboven (semester 3 of 4 → Open projecten, 8 → Afstuderen).
- **Coach:** wie in de semesterperiode de meeste beoordeelde evaluaties gaf op de vaardigheden die de coach beoordeelt ([vaardigheden-openict.md](vaardigheden-openict.md#wie-beoordeelt-wat)); bij gelijke aantallen de laatste. Is er nog niets beoordeeld, dan telt wie de student in een open verzoek om een beoordeling op die vaardigheden vroeg. Uitgesloten beoordelaars tellen niet mee; de persoon moet bij Coaches of Gildemeesters staan.
- **Gildemeester:** zo ook, met de vaardigheden die de gildemeester beoordeelt. Een student met één gilde zonder gildemeester krijgt hem daar; met meer gildes bij het gilde dat de gildemeester zelf heeft; zonder gilde krijgt de student het gilde van de gildemeester, als die precies één gilde heeft. Anders blijft het leeg.

## Studenten toevoegen

Bij de eerste start zijn er **0 studenten**. **Automatisch** ([spec 019](../features/019-eenvoudige-start/spec.md), F1–F3): bij elke ophaalronde, ook de eerste die direct na het allereerste verbinden vanzelf start, voegt de app alle studenten toe die hun portfolio met de gebruiker hebben gedeeld en nog niet in het dashboard staan (zonder coach, semester of gilde). Een naam die nog niet te koppelen is omdat meer gedeelde studenten zo heten, wordt niet toegevoegd. Daarnaast kan de gebruiker studenten op vijf manieren toevoegen (de vijfde, **handmatig invoeren** van één student met een formulier, staat in [spec 017](../features/017-student-handmatig-toevoegen/spec.md)):

1. **Uit Portflow kiezen:** inloggen bij Portflow, en in de lijst met alle studentportfolio's die met de gebruiker **gedeeld** zijn de studenten aanvinken die de gebruiker wil volgen.
2. **Excelbestand uploaden** ([spec 013](../features/013-excel-importeren/spec.md)): de app leest het bestand (.xlsx), herkent de kolommen op naam (in elke volgorde; kolomkoppen ongevoelig voor hoofdletters, spaties, `-` en `_`; de kopregel hoeft niet op rij 1 te staan), vraagt de gebruiker om kolommen te koppelen die hij niet herkent, en toont een voorbeeld: nieuwe studenten om aan te vinken, met "selecteer alles" en "selecteer niets", en bestaande studenten die worden aangevuld. Onbekende kolommen komen als notitie bij de student. De console-app kende deze drie bestandsvormen:

   | Bestand | Kolommen | Bijzonderheden |
   |---|---|---|
   | Studentenlijst | Nummer, Naam, Email, Semester, Project, Coach, Gilde voorkeur | *Project* levert de squad (bijvoorbeeld "(08) Commerciële economie - …"); *Gilde voorkeur* kan meerdere gildes bevatten, gescheiden door `/` |
   | Aanwezigheidsbestand gilde | Student, Coach, Semester, Gildemeester | Gilde soms af te leiden uit kolommen als *Frontend* en *UX-UI* |
   | Coachstudenten (één coach) | Nummer, Naam, Project, Gilde, Sem | Geen kolom coach; de app vraagt welke coach |

3. **Namen typen of plakken:** een tekstveld met één studentnaam per regel.
4. **CSV of Excel-cellen plakken:** een tekstveld waarin de gebruiker CSV of uit Excel gekopieerde cellen plakt. De app zoekt naar bruikbare velden: naam, studentnummer, semester, squad (projectgroep), invulling, gilde, coach en gildemeester.

### Koppelen aan Portflow

Kiest de gebruiker bij manier 1 een portfolio van iemand die al als ongekoppelde student met dezelfde naam bestaat, dan koppelt de app die bestaande student in plaats van een nieuwe aan te maken ([spec 004](../features/004-studenten-toevoegen/spec.md), F10).

Studenten die niet via Portflow zijn toegevoegd (manier 2 tot en met 4), koppelt de app **automatisch** aan een portfolio uit de lijst met gedeelde portfolio's: **op naam** (ongevoelig voor hoofdletters, extra spaties en accenten), als er precies één gedeelde student met die naam is. Dat gebeurt bij elke Verversen-ronde en direct na een Excel-import. Portflow levert voor zover bekend geen studentnummer. Studenten die niet gekoppeld kunnen worden, meldt de Verversen-knop; de gebruiker koppelt ze zelf bij Student bewerken ([spec 015](../features/015-koppelen-aan-portflow/spec.md)).

## Squad (project)

| Veld | Toelichting |
|---|---|
| Nummer | Niet verplicht; twee cijfers, uniek, bijvoorbeeld "02" |
| Naam | Verplicht, bijvoorbeeld "Gamified Learning" |
| Opdrachtgever | Niet verplicht, bijvoorbeeld "Condor Arnhem OT" |
| Weergavenaam | Vrij veld, bijvoorbeeld "Condor - Gamified learning (02)": de ingekorte opdrachtgever en projectnaam met het nummer tussen haakjes. Wordt in de overzichten getoond in plaats van de projectnaam ([spec 012](../features/012-projecten/spec.md), F10–F12) |

- Een project heeft geen kleur; de **initialen** volgen uit de naam.
- De **volledige naam** is nummer en naam samen, bijvoorbeeld "02 Gamified Learning"; zonder nummer alleen de naam.
- Het dashboard start **zonder projecten**. De Open-ICT-projecten van september 2026 ([openict-projecten.md](openict-projecten.md)) zijn met één knop toe te voegen. De gebruiker kan projecten toevoegen, bewerken en verwijderen ([spec 012](../features/012-projecten/spec.md)).

## Beroepsrol

Elke beroepsrol heeft precies één gilde. De beroepsrol is daarom **geen eigen lijst**, maar een veld van het [gilde](#gilde) ([spec 018](../features/018-beroepsrol-in-gilde/spec.md)).

<a id="semester"></a>
## Semester

De semesters van de opleiding, met de eisen uit het toetsprogramma als vrije tekst ([spec 009](../features/009-semesters/spec.md)):

| Veld | Toelichting |
|---|---|
| Nummer | 1 tot en met 8, uniek |
| Osiris-code | Niet verplicht, bijvoorbeeld TICT-OV1SE1-26 |
| Minimum niveau toetsing (LEF) | Vrije tekst, bijvoorbeeld "4 van 10 op 1" |
| Niveau KPM | Vrije tekst, bijvoorbeeld "Minimaal KPM op 1" |
| Beheersingsniveau | Vrije tekst: Taakgericht, Probleemgericht of Situatiegericht (uit *Niveau opdracht*) |

- Het dashboard start **zonder semesters**; de 8 semesters uit het [toetsprogramma](voortgangsregels.md#toetsprogramma-eisen-per-semester) zijn met één knop toe te voegen.
- Fase en kleur volgen uit het nummer (zie [begrippen.md](begrippen.md)).
- Het semester van een student blijft een nummer. Wordt een semester verwijderd, dan komen de studenten ervan bij **Nog in te delen**; wordt het nummer gewijzigd, dan verhuizen ze mee.
- De rekenregels voor "semester behaald" staan alleen in [voortgangsregels.md](voortgangsregels.md#semester-behaald), niet in deze velden.

<a id="gilde"></a>
## Gilde

| Veld | Toelichting |
|---|---|
| Code | 2 of 3 hoofdletters, uniek, bijvoorbeeld BIT of TI |
| Naam | Bijvoorbeeld "Front-end gilde" |
| Beroepsrol | Verplicht, bijvoorbeeld "Front-end developer"; elke beroepsrol heeft precies één gilde |
| Beschrijving | Van de beroepsrol, niet verplicht |
| Kleur | Gekozen door de gebruiker |

- Een student heeft **nul of meer gildes**, elk met een eigen gildemeester ([spec 016](../features/016-gildes-van-een-student/spec.md), [spec 018](../features/018-beroepsrol-in-gilde/spec.md)).
- Het dashboard start **zonder gildes**. De negen gildes van Open-ICT ([gildes-openict.md](gildes-openict.md)) zijn met één knop toe te voegen. De gebruiker kan gildes toevoegen, bewerken en verwijderen ([spec 006](../features/006-gildemeesters/spec.md), F12–F19).
- Wordt een gilde verwijderd, dan verdwijnt het bij de studenten (wie daarna geen gilde meer heeft, komt bij **Nog in te delen**); de gildemeesters blijven gildemeester, zonder dat gilde.

## Kolommen

De kolommen van het studentenoverzicht:

- De **vaardigheden** komen uit de **set van vaardigheden** van de student (zie hieronder): bij Open-ICT de tien LEF-vaardigheden (OC … RE) in de vaste volgorde, met letterlijk de LEF-tekst als beschrijving ([vaardigheden-niveaus-LEF.md](vaardigheden-niveaus-LEF.md)). Ze zijn geen eigen kolommen en staan niet op de pagina Kolommen. De waarde komt uit de evaluaties in Portflow.
- **Eigen kolommen** kan de gebruiker toevoegen, bewerken, verplaatsen en verwijderen (pagina Kolommen, [spec 024](../features/024-keuzelijsten/spec.md)). Velden: code, naam, beschrijving, type (**percentage**, **vrije tekst** of **keuzelijst**). Het type ligt vast zodra de kolom bestaat. De gebruiker vult de waarde per student in de tabel in; bij een keuzelijst is dat één keuze uit de eigen lijst van de kolom.
- Er zijn twee **voortgangstabellen**: de **compacte** (Evaluaties, Overzicht, studentpagina) en de **gedetailleerde** (Overzicht, Evaluaties; met filters en groepering). Beide tabellen hebben dezelfde kolommen: de gebruiker kiest één keer welke kolommen aan staan en in welke volgorde; de tien vaardigheden zijn daarin één kolom "Behaalde niveaus", altijd aan, en Student staat altijd vooraan ([spec 068](../features/068-voortgangstabellen-kiezen/spec.md), [spec 082](../features/082-onderdelen-volgorde-en-een-kolomrij/spec.md)). De volgorde op de pagina Kolommen geldt voor de Studentenlijst.

## Sets van vaardigheden

Een **set van vaardigheden** ([begrippen.md](begrippen.md)) bepaalt welke vaardigheden het dashboard bij een student laat zien, hoe Portflow ze noemt, welke niveaus er zijn en of het toetsprogramma van Open-ICT geldt. De meegeleverde sets staan in [sets-van-vaardigheden.md](sets-van-vaardigheden.md); daarna zijn het de sets van de gebruiker, op Beheer › Sets ([spec 076](../features/076-sets-van-vaardigheden/spec.md)). Elke student heeft één set: de set die bij hem is ingesteld, anders die van de template van zijn nieuwste collectie in Portflow, anders de standaardset. Het overzicht toont een tabelblok per set.

## Keuzelijsten

Een keuzelijst is een geordende lijst keuzes, elk met een **code** (staat in de tabellen) en een **omschrijving** (staat in keuzelijstjes en filters). Er zijn vier soorten: **Invulling**, **Tribe**, **Rol in de squad**, en de lijst van elke **keuzelijstkolom**. De gebruiker beheert ze op de pagina Keuzelijsten ([spec 024](../features/024-keuzelijsten/spec.md)). De volgorde van de keuzes is de volgorde in keuzelijstjes, filters en bij groeperen. Een student verwijst naar een keuze, dus een gewijzigde code of omschrijving werkt overal door; wordt een keuze verwijderd, dan is de waarde van die studenten leeg.

## Bijeenkomsten en aanwezigheid

De gebruiker vult dit zelf in; er komt niets uit Portflow en er gaat niets heen ([spec 071](../features/071-aanwezigheid/spec.md)).

- **Bijeenkomst** (`meetings`): naam, datum, begin- en eindtijd, de groep waarvoor hij is gemaakt, en of hij is afgesloten.
- **Aanwezigheid** (`attendance`): per bijeenkomst en student de status (of leeg), de minuten te laat, eerder weg en een toelichting.
- Wie meedoet, ligt vast bij het maken. Wisselt een student later van coach, tribe of gilde, dan verandert het verleden niet.
- Verwijder je een student of een bijeenkomst, dan verdwijnt de aanwezigheid die erbij hoort.

## Open vragen

- [x] Keuzelijst coach en gildemeester: een beheerde lijst in Instellingen.
- [x] Student zonder semester of gilde: mag tijdelijk, in de groep "Nog in te delen".
- [x] De naam van de gebruiker staat automatisch in de lijst met coaches en gildemeesters.
- [x] Excelbestand: in elk geval de drie vormen uit de console-app (zie hierboven).
- [x] Wat Portflow levert: zie [architectuur.md](architectuur.md#portflow-api).
- [x] Koppelen gaat op naam; Portflow levert voor zover bekend geen studentnummer.
- [ ] Herkent de app bij manier 2 ook andere Excelbestanden, net als bij manier 4?
