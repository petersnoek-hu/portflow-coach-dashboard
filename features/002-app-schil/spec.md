# 002 – Basisapplicatie en schil

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-17

## Doel

Als **coach** of **gildemeester** wil ik de app met één opdracht kunnen starten en een herkenbare schil zien (zijbalk, bovenbalk, pagina's), zodat er een basis staat waarop de andere functies gebouwd worden. Met demodata kan ik de app bekijken zonder echte gegevens.

Dit is de eerste code van het project. De technische keuzes staan in [architectuur.md](../../docs/architectuur.md).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil in deze functie.

## Betrokken begrippen

- Menu-items en schermen uit [design-system.md](../../docs/design-system.md#schil-alle-schermen)
- Demodata: verzonnen studenten, squads, beroepsrollen en evaluaties ([gegevensmodel.md](../../docs/gegevensmodel.md))
- Namen in de code: [begrippen.md](../../docs/begrippen.md#begrippen-in-de-code)

## Functionele eisen

### Starten

- [x] **F1 – Eén opdracht.** Na de installatie (venv + `pip install -r requirements.txt`) start `python app.py` de app op `http://127.0.0.1:5050` en opent de browser vanzelf. Met `python app.py --port 8000` kies je een andere poort; `--no-browser` start zonder de browser te openen. (Niet 5000: die poort is op macOS bezet door de AirPlay-ontvanger.)
  - *Acceptatie:* op een schone checkout, na de installatiestappen uit de README, toont de browser binnen enkele seconden de pagina Overzicht.
- [x] **F2 – Alleen lokaal.** De app luistert alleen op `127.0.0.1`; de debugmodus staat uit.
  - *Acceptatie:* vanaf een ander apparaat in hetzelfde netwerk is de app niet bereikbaar.
- [x] **F3 – Database.** Bij de eerste start maakt de app `data/dashboard.sqlite3` aan, met tabellen volgens [gegevensmodel.md](../../docs/gegevensmodel.md) voor zover nodig voor de demodata. De map `data/` staat in `.gitignore`.
  - *Acceptatie:* na de eerste start bestaat het bestand; een tweede start gebruikt het opnieuw zonder fout of verlies van gegevens.
- [x] **F4 – Poort bezet.** Is de gekozen poort bezet, dan meldt de app dat duidelijk in de terminal.
  - *Acceptatie:* een tweede `python app.py` terwijl de eerste draait, geeft een begrijpelijke melding (met de tip `--port`) en geen lange foutmelding.

### Schil

- [x] **F5 – Zijbalk.** Donkergroen. Bovenaan het **terminal-woordmerk**: `>_ portflow` in een monospace letter, met daaronder "coach dashboard" (een knipoog naar de console-app). Daaronder het kopje "Werkruimte" en de menu-items Overzicht, Studenten, Evaluaties, Projecten, Kolommen, Beroepsrollen, Semesters en Instellingen, elk met een icoon. De browsertab heeft een `>_`-icoon. Het actieve item is gemarkeerd.
  - *Acceptatie:* een klik op Projecten opent de pagina Projecten, en dan is Projecten in de zijbalk gemarkeerd. De browsertab heet "Portflow coach dashboard".
- [x] **F17 – Menugroep Beheer.** De beheerpagina's staan in de zijbalk onder één menu-item **Beheer** dat open- en dichtklapt, in deze volgorde: Studenten, Semesters, Gildes, Gildemeesters, Coaches, Projecten, Kolommen (Beroepsrollen vervallen door [spec 018](../018-beroepsrol-in-gilde/spec.md)). De zijbalk wordt daarmee: Overzicht, Evaluaties, **Beheer ▸**, Instellingen (Studenten staat sinds 2026-11-11 onder Beheer). Bij het openen van de app en op pagina's buiten Beheer is de groep **dichtgeklapt**; op een pagina binnen Beheer is hij **opengeklapt**, met die pagina gemarkeerd. De gebruiker kan hem altijd zelf open- en dichtklikken. Werkt zonder JavaScript.
  - *Acceptatie:* op Overzicht zijn de zeven beheerpagina's niet zichtbaar; een klik op Beheer toont ze in de genoemde volgorde; op de pagina Gildes is Beheer open en Gildes gemarkeerd.
- [x] **F6 – Gebruiker onderin de zijbalk.** Zolang de eerste start (naam invullen) niet gebouwd is: een neutrale avatar met de tekst **"Gebruiker"**, zonder rollen. Geen hulpkaart ("Hulp nodig?"); die komt pas als er een handleiding is.
  - *Acceptatie:* onderin de zijbalk staat "Gebruiker"; er is geen hulpkaart.
- [x] **F7 – Bovenbalk.** De Portflow-status "Niet verbonden" (deze functie verbindt nog niet) en de avatar van de gebruiker. Geen belletje; dat komt pas als er meldingen zijn.
  - *Acceptatie:* de bovenbalk staat op elke pagina, met de status "Niet verbonden" en zonder belletje.
- [x] **F8 – Paginakop in de bovenbalk** (gewijzigd 2026-11-11). Er is geen aparte kop meer boven de inhoud, zodat er zoveel mogelijk ruimte is voor de tabellen. Links in de bovenbalk staat op elke pagina een **kruimelpad**:
  - voor de pagina's in de menugroep Beheer (F17) eerst **Beheer ›**, bijvoorbeeld **Beheer › Studenten**; de andere pagina's (Overzicht, Evaluaties, Instellingen) tonen alleen hun titel;
  - op een onderliggende pagina (bewerken, toevoegen, Excel-import) daarachter de naam van die pagina, en is de menupagina een link terug: **Beheer › Studenten › Student bewerken**;
  - er is geen uitlegzin bij de titel;
  - het **Overzicht** toont alleen "Overzicht": geen datum, geen begroeting, en boven de tabel geen subkop "Studentenoverzicht";
  - het hele kruimelpad heeft één lettergrootte en staat op één lijn; "Beheer", de scheidingstekens en een link terug zijn gedempt grijs, de huidige pagina is donker en halfvet. Geen hoofdletters;
  - de **primaire knop** van een pagina (bijvoorbeeld "+ Student toevoegen", "+ Project toevoegen") staat op de Beheer-pagina's rechts in de beheerbalk ([spec 027](../027-beheerbalk/spec.md)); op het Overzicht rechts in de werkbalk boven de tabel; anders rechtsboven de inhoud.
  - *Acceptatie:* op Semesters toont de bovenbalk "Beheer › Semesters", op Instellingen alleen "Instellingen", op Student bewerken "Beheer › Studenten › Student bewerken" met "Studenten" als link; er staat geen grote kop en geen uitleg boven de inhoud; op Overzicht staat "+ Student toevoegen" in de werkbalk, op Studenten in de beheerbalk.

- [x] **F9 – Lege pagina's.** Bovenaan de inhoud staat een korte, vriendelijke tekst over wat daar komt, bijvoorbeeld "Hier komt het studentenoverzicht."
  - *Acceptatie:* elke pagina behalve Instellingen toont zo'n tekst, en geen foutmelding.

| Pagina | Kruimelpad |
|---|---|
| Overzicht | Overzicht |
| Evaluaties | Evaluaties |
| Studenten, Semesters, Gildes, Gildemeesters, Coaches, Projecten, Kolommen, Keuzelijsten | Beheer › *titel* |
| Instellingen | Instellingen |

### Demodata

- [x] **F10 – Demodata laden.** In Instellingen staat de knop **"Demodata laden"**. Die vult de database met een vaste, verzonnen set: studenten, squads, beroepsrollen, coaches, gildemeesters en evaluaties. Alle demorecords zijn gemarkeerd (`is_demo`). Is er al demodata, dan is de knop uitgeschakeld.
  - *Acceptatie:* na een klik toont Instellingen hoeveel demorecords er per soort zijn; een tweede klik is niet mogelijk.
- [x] **F11 – Demodata verwijderen.** De knop **"Demodata verwijderen"** vraagt eerst om bevestiging ("Alle demodata verwijderen? Echte gegevens blijven staan.", met Annuleren en Verwijderen) en verwijdert daarna alle demorecords en niets anders.
  - *Acceptatie:* met één echte student en de demodata blijft na verwijderen alleen de echte student over.
- [x] **F12 – Demobanner.** Zolang er demodata is, staat op elke pagina een banner "Je bekijkt demodata", met een link naar Instellingen.
  - *Acceptatie:* na laden verschijnt de banner, na verwijderen is hij weg.
- [x] **F13 – Inhoud van de demodata.** Alle namen zijn verzonnen. De set dekt de gevallen uit spec 001, zodat die later te testen zijn:
  - studenten in semester 2 en in semester 3 tot en met 5;
  - meerdere squads, een student zonder squad en een student zonder semester;
  - evaluaties met startniveau (`0`), met meerdere niveaus (`1/2`) en zonder evaluatie;
  - openstaande verzoeken (`?`), een geweigerd verzoek en een eindassessment;
  - een evaluatie van een beoordelaar die niet in de lijst staat;
  - studenten met signalen;
  - een student zonder toegang.
  - *Acceptatie:* een test controleert dat elk genoemd geval in de demoset voorkomt.

- [x] **F18 – Demodata voor beroepsrollen, gildes en semesters.** Bij het laden voegt de demo de Open-ICT-beroepsrollen ([spec 008](../008-beroepsrollen/spec.md)), -gildes ([spec 006](../006-gildemeesters/spec.md)) en -semesters ([spec 009](../009-semesters/spec.md)) toe die nog **ontbreken**, gemarkeerd als demo. De demo-beroepsrollen krijgen een verzonnen korte beschrijving en elk een eigen kleur; het demo-gilde krijgt de kleur van zijn rol. Bestaan ze al (codes en semesternummers zijn uniek), dan gebruikt de demo de bestaande en verandert daar niets aan. Instellingen toont per soort wat de demo doet: "9" (toegevoegd als demo) of "gebruikt je bestaande 9". Verwijderen van de demodata verwijdert alleen wat de demo heeft toegevoegd.
  - *Acceptatie:* op een leeg dashboard levert "Demodata laden" 9 beroepsrollen met beschrijving, 9 gildes en 8 semesters op, en na "Demodata verwijderen" zijn ze weg; met 9 bestaande rollen toont Instellingen "Beroepsrollen: gebruikt je bestaande 9" en blijven die rollen ongewijzigd.

### Uiterlijk

- [x] **F14 – Stijl volgens het design system.** Kleuren, lettertype (DM Sans, meegeleverd) en iconen (SVG) volgens [design-system.md](../../docs/design-system.md). Geen externe bronnen: geen CDN, geen Google Fonts.
  - *Acceptatie:* de schil lijkt op de zijbalk en bovenbalk in de ontwerpen; in de netwerkverzoeken van de browser staan alleen verzoeken naar `127.0.0.1`.
- [x] **F15 – Schermbreedte.** Gebouwd voor laptop en groter (vanaf ongeveer 1280 pixels). Op smallere schermen blijft de zijbalk staan en scrolt de inhoud horizontaal.
  - *Acceptatie:* bij 1280 pixels breed past de schil zonder horizontale scrollbalk.
- [x] **F19 – Eén opmaak voor alle formuliervelden** (2026-12-17, uit de usabilitytest). Elk tekstveld, elke keuzelijst en elk tekstvak in de inhoud en in een zijpaneel heeft dezelfde opmaak: lichte rand, afgeronde hoeken (8 px), binnenruimte 8 × 10 px en de letter van de pagina. Die opmaak staat op één plek in de CSS en hangt niet af van de naam van het veld; een pagina past hoogstens de breedte of de grootte aan. Vinkjes, keuzerondjes, kleurkiezers en schuifregelaars vallen erbuiten.
  - *Acceptatie:* op geen enkele pagina heeft een veld de kale browseropmaak (grijze rand, rechte hoeken, kleinere letter), ook niet Beroepsrol bij *Gilde bewerken*, *Automatisch verversen* en de AI-velden in Instellingen en de AI-dienst op de evaluatiepagina. Velden die al goed waren, veranderen niet van maat of plaats.
- [x] **F20 – Vaste maten voor tekst en witruimte** (2026-12-17). De maten staan als variabelen in `:root` van de CSS en in [design-system.md](../../docs/design-system.md#maten) en nieuwe regels gebruiken ze:
  - **tekst:** kruimelpad 22 px, kop van een kaart (h2) 20 px, titel van een kaart in een raster, een zijpaneel of een sectie van Instellingen 18 px, subkop (h3) 16 px halfvet, gewone tekst 15 px, kleinere tekst 14, 13 en 12 px;
  - **witruimte:** 4, 8, 12, 16, 24 en 32 px; 24 px tussen kaarten, 32 px boven een nieuw onderdeel binnen een kaart; binnenmarge van een kaart 28 × 32 px.
  - *Acceptatie:* elke h3 in de inhoud is 16 px halfvet; de kop van een kaart is overal 20 px (ook "Nieuwe notitie", de lege toestand van Kolommen en de lijsten op Keuzelijsten); er zijn geen tussenmaten meer als 12,5, 13,5, 17 of 19 px.
- [x] **F21 – Detailpagina's met dezelfde binnenmarge** (2026-12-17). De kaarten op de evaluatiepagina en op een feedbackverzoek hebben dezelfde binnenmarge als alle andere kaarten (28 × 32 px; links bovenaan staan de tabbladen in die ruimte). De onderste marge van 24 px blijft, omdat de twee delen het venster vullen ([spec 055](../055-evaluatie-invullen/spec.md)).
  - *Acceptatie:* links en rechts op de evaluatiepagina begint de tekst 32 px van de rand van de kaart, net als op Overzicht.
- [x] **F22 – Rust op de studentpagina en in Instellingen** (2026-12-17).
  - Op de studentpagina staan "Evaluaties per week" en "Bewijsstukken per vaardigheid" 32 px onder het onderdeel erboven.
  - In Instellingen staan de secties 24 px uit elkaar, zoals alle kaarten, en de groepen ("Verbinding", "Weergave", …) 40 px.
  - Bij *Automatisch verversen* staat de keuzelijst op een eigen regel met het label "Hoe vaak", met de uitleg eronder; de uitleg bij een vinkje staat op een eigen regel onder het vinkje.
  - *Acceptatie:* "Evaluaties per week" raakt de regel "Assessment" niet meer; in Instellingen staat de keuzelijst "elk uur" niet meer midden in een zin.
- [x] **F23 – Kruimelpad houdt de huidige pagina leesbaar** (2026-12-17). Is er te weinig ruimte, dan worden eerst de ouders in het kruimelpad afgekapt met "…" ("Evaluati… › Luca Klo… › product evaluatie"), de huidige pagina pas als die langer is dan 70% van het pad. Op schermen tot 1400 pixels breed zijn de knoppen voor de Portflow-status en Verversen 200 in plaats van 260 pixels breed; hun onderregel wordt dan eerder afgekapt.
  - *Acceptatie:* op 1280 pixels breed staat op een evaluatiepagina "product evaluatie" volledig in de bovenbalk.
- [x] **F24 – Gelijke onderdelen gelijk** (2026-12-17).
  - **Knoppen:** op een kaart en in een tabelrij altijd de compacte knop (Bewerken, Verwijderen), ook op Gildes, Gildemeesters en Coaches; de grote knop is voor de primaire knop en voor formulieren.
  - **Toevoegknoppen** heten "+ … toevoegen": "+ Project toevoegen", "+ Kolom toevoegen" en "+ Bijeenkomst toevoegen" (was "+ Nieuw project", "+ Nieuwe kolom", "+ Nieuwe bijeenkomst"); de pagina's heten "Project toevoegen", "Kolom toevoegen" en "Bijeenkomst toevoegen".
  - **Beheerkaarten:** de projectkaart is opgebouwd als de andere beheerkaarten: het aantal studenten in een grijze regel onder de naam, daaronder de avatars, zonder scheidingslijn. Labels als "Ook coach", "Ook gildemeester", "Jij" en "Telt niet mee" staan altijd op een eigen regel onder de naam.
  - **Geen dubbele of lege onderdelen:** op een lege pagina Kolommen staat de knop alleen in de lege toestand; Studenten toevoegen toont alleen de manieren die werken (de kaarten "Binnenkort beschikbaar" vervallen); de uitlegzin van Feedbackverzoeken staat in de kaart Open in plaats van erboven.
  - Niet veranderd: het menu-item "Feedback" en de paginatitel "Feedbackverzoeken" blijven verschillend, zoals gekozen in [spec 080](../080-feedbackverzoeken/spec.md).
  - *Acceptatie:* Bewerken en Verwijderen zijn op alle beheerkaarten even groot (32 px); op Coaches staat "Ook gildemeester" bij iedereen op dezelfde hoogte; op Feedbackverzoeken begint de eerste kaart even hoog als op Evaluaties.

- [x] **F16 – Logo in de terminal.** Bij het starten toont de terminal het ASCII-logo uit de console-app, met "coach dashboard" en het adres van de app.
  - *Acceptatie:* `python app.py` toont het logo en `http://127.0.0.1:5050`.

### Buiten scope

- Inhoud van de pagina's (eigen specs, zoals 001 Studentenoverzicht)
- Eerste start (naam en gildes invullen), Portflow verbinden, studenten toevoegen
- Meldingen (belletje) en de hulpkaart met handleiding
- Een installeerbaar programma (PyInstaller of iets vergelijkbaars)

## Schermen

| Scherm | Bestand | Opmerking |
|---|---|---|
| Schil (zijbalk, bovenbalk, kop) | [`screenshots/kompas-dashboard-ontwerp.png`](../../screenshots/kompas-dashboard-ontwerp.png) en de vier `*-CRUD-*.png` | Bevatten echte namen (in `.gitignore`). "Kompas" is een werktitel; de app heet Portflow coach dashboard. Afwijkingen: terminal-woordmerk, geen hulpkaart, geen belletje |

## Data

- **Bron:** alleen de lokale SQLite-database; deze functie gebruikt Portflow nog niet.
- **Privacy:** alleen verzonnen demodata; er staan geen echte gegevens in de code of de tests.

## Technische eisen

- Opzet volgens [architectuur.md](../../docs/architectuur.md): Flask als enige dependency, server-HTML met één CSS- en één JS-bestand, SQLite, venv, code in het Engels.
- Een README-sectie "Installeren en starten" met de exacte stappen.
- Tests (unittest): elke pagina geeft status 200; demodata laden en verwijderen raakt geen echte records; F13.
- De demoset staat in de code als leesbare data (bijvoorbeeld een Python- of JSON-bestand), niet willekeurig gegenereerd.

## Open vragen

- [x] Naam en logo: "Portflow coach dashboard", met het terminal-woordmerk in de zijbalk en het ASCII-logo in de terminal.
- [x] Gebruiker: neutraal "Gebruiker" tot de eerste start gebouwd is.
- [x] Hulpkaart en belletje: weglaten tot er een handleiding en meldingen zijn.
- [x] Schermbreedte: laptop en groter.
- [x] Demodata verwijderen: eerst bevestigen.
- [x] Paginateksten: akkoord.

## Logboek

- 2026-11-09 – spec aangemaakt
- 2026-11-09 – open vragen beantwoord; status uitgewerkt
- 2026-11-09 – poort gewijzigd van 5000 naar 5050, instelbaar met `--port` (5000 is op macOS bezet door AirPlay); status in bouw
- 2026-11-09 – gebouwd en gecontroleerd: 17 tests slagen (`python -m unittest`); in de browser gecontroleerd op 1440 px breed: alle pagina's, demodata laden, bevestigen, verwijderen, alleen verzoeken naar 127.0.0.1. Extra: `--no-browser` en een favicon. Status klaar.
- Niet automatisch getest: het vanzelf openen van de browser (F1) en de onbereikbaarheid vanaf een ander apparaat (F2; volgt uit het luisteren op 127.0.0.1).
- 2026-11-09 – F17 toegevoegd op verzoek van de gebruiker: menugroep Beheer (volgorde en open/dicht door de gebruiker gekozen)
- 2026-11-09 – F17 gebouwd en getest; status klaar
- 2026-11-09 – Kolommen op verzoek van de gebruiker ook onder Beheer gezet (als laatste)
- 2026-11-09 – F18 toegevoegd op verzoek van de gebruiker: demodata voor beroepsrollen, gildes en semesters
- 2026-11-09 – F18 gebouwd en getest; status klaar
- 2026-11-10 – aangepast door [spec 018](../018-beroepsrol-in-gilde/spec.md): het menu-item Beroepsrollen vervalt (F17); de demodata voegen alleen gildes toe, met beroepsrol, beschrijving en kleur (F18)
- 2026-11-11 – op verzoek van de gebruiker: Studenten staat nu als eerste onder Beheer (F17, kopje "Beheer"), en het Overzicht heeft een compacte kop van één regel zonder uitleg (F8)
- 2026-11-11 – F8 op verzoek van de gebruiker vervangen (keuze uit drie opties: titel in de bovenbalk): de paginakop is een kruimelpad in de bovenbalk met de sectie uit het menu, uitleg bij een ⓘ-icoon en de primaire knop in de werkbalk. De begroeting op het Overzicht vervalt; de sectie van Semesters is nu Beheer, die van Evaluaties en Instellingen Werkruimte.
- 2026-11-11 – op verzoek van de gebruiker: "Werkruimte" vervalt in het kruimelpad en de uitleg bij het ⓘ-icoon vervalt helemaal; de uitlegteksten zijn uit de code gehaald (F8)
- 2026-11-11 – op verzoek van de gebruiker: op het Overzicht vervallen de datum en de subkop "Studentenoverzicht"; "Beheer" en de titel hebben dezelfde lettergrootte, met de ouder gedempt en de huidige pagina halfvet in plaats van een klein kopje in hoofdletters (F8)
- 2026-11-11 – aangepast door [spec 027](../027-beheerbalk/spec.md): op de Beheer-pagina's staat de primaire knop in de beheerbalk (F8)
- 2026-12-07 – F6 en F7: de gebruiker en zijn menu staan nu rechtsboven achter de avatar, met de Portflow-foto ([spec 060](../060-gebruikersmenu-rechtsboven/spec.md))
- 2026-12-07 – F17: Instellingen staat niet meer in de zijbalk maar in het gebruikersmenu; de zijbalk kan inklappen ([spec 061](../061-zijbalk-inklappen/spec.md))
- 2026-12-07 – F5: het kopje "Werkruimte" vervalt ([spec 061](../061-zijbalk-inklappen/spec.md), F8)
- 2026-12-07 – de content heeft geen maximale breedte meer ([spec 061](../061-zijbalk-inklappen/spec.md))
- 2026-12-17 – usabilitytest op een kopie van de productiedatabase: alle schermen bekeken op 1440 en 1280 pixels en doorgemeten op lettergrootte, witruimte en componenten. F19–F24 toegevoegd met de verbetertips die de gebruiker goedkeurde; F8: de voorbeeldknop heet nu "+ Project toevoegen"
- 2026-12-17 – F19–F24 gebouwd. F19: één regel met `:where()` (specificiteit 0) in plaats van de opmaak per veldnaam; vóór en na gemeten op 34 pagina's (1538 velden): alleen de 7 kale velden veranderden. F20: variabelen in `:root`, koppen en tussenmaten op de schaal gebracht. F23: ouders krimpen eerst, titel krimpt niet (tot 70%). Tests aangepast voor de nieuwe knopnamen en de vervallen kaarten "Binnenkort beschikbaar"; alle 1340 tests slagen. In de browser gecontroleerd op 1440 en 1280 pixels. Bestaande regels gebruiken de nieuwe maten nog niet overal; dat gebeurt bij de volgende wijziging van een onderdeel
