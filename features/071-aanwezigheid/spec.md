# 071 – Aanwezigheid

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-10

Deze functie gebruikt het veld Tribe uit [spec 072](../072-tribe/spec.md). De gebruiker heeft alle voorstellen en mockups op 2026-12-10 goedgekeurd.

## Doel

Als **coach** of **gildemeester** wil ik per bijeenkomst snel bijhouden wie er is, wie te laat is en wie ontbreekt, en over het hele semester zien hoe de aanwezigheid van mijn studenten verloopt. Nu gebeurt dat in losse Excelbestanden per tribe en per gilde.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Beide rollen zien hetzelfde; alleen de groepen waaruit ze kiezen verschillen.

## Betrokken begrippen

- Tribe, gilde, coachstudent, gildestudent, squad: [begrippen.md](../../docs/begrippen.md). De tribe wordt een standaardveld van de student: [spec 072](../072-tribe/spec.md).
- Nieuw: **bijeenkomst** (datum, begin- en eindtijd, naam en een lijst studenten) en **aanwezigheidsstatus**. Zie [begrippen.md](../../docs/begrippen.md) en [gegevensmodel.md](../../docs/gegevensmodel.md#bijeenkomsten-en-aanwezigheid).

## Wat de Excelbestanden nu bijhouden

Bekeken op 2026-12-10: het bestand van een tribe (24 studenten, woensdag en donderdag) en van het FE- en UX-gilde (59 studenten, donderdag).

| In Excel | Aantal tribe | Aantal gilde | Voorstel in de app |
|---|---|---|---|
| aanwezig | 421 | 361 | Aanwezig |
| aanwezig (online) | 24 | – | Online |
| laat, te laat | 90 | 4 | Te laat + minuten (Excel kent geen minuten) |
| afgemeld | 42 | 36 | Afgemeld |
| afgemeld (online) | 4 | – | Online, met toelichting |
| ziek, ziekgemeld | 47 | 30 | Ziekgemeld |
| ziek (online) | 5 | – | Online, met toelichting |
| kwijt | 26 | 32 | Kwijt |
| buitenlandreis (tribe); conferentie, presentatie, stageverplichting, ander gilde (gilde) | 14 | 47 | Studieactiviteit + toelichting |
| afspraak | 5 | – | Afgemeld + toelichting |
| eerder weg | – | 9 | Aanwezig + eerder weg |
| geen tribe, geen gilde, herfst- en kerstvakantie | 24 | 233 | Geen bijeenkomst: er wordt niets aangemaakt |
| gestopt | 9 | – | Geen status; staat niet meer in nieuwe bijeenkomsten (F16) |
| leeg | enkele | 8 tot 32 per bijeenkomst | Nog niet ingevuld; telt niet mee |

Wat opvalt:
- Dezelfde waarde komt in verschillende schrijfwijzen voor ("ziek(online)", "ziek (online)", "online (ziek)"), waardoor de totalen in Excel niet alles meetellen.
- "Online" komt voor bij aanwezig, afgemeld én ziek. In de app is het **één eigen status**, want online is niet hetzelfde als aanwezig: het is belangrijk dat studenten op school komen (besluit gebruiker, 2026-12-10).
- Afmeldingen staan soms al bij een bijeenkomst in de toekomst.
- In het tribebestand is per bijeenkomst "aanwezig" en "aanwezig + laat" met de hand geteld.

## Functionele eisen

### Menu en instelling

- [x] **F1 – Menu.** In het menu links staat **Aanwezigheid**, met een eigen pagina.
  - *Acceptatie:* klikken op Aanwezigheid opent de pagina, met Aanwezigheid als actief item.
- [x] **F2 – Aan of uit.** Bij Instellingen staat een schakelaar "Aanwezigheid gebruiken", voor nieuwe gebruikers **aan**. Uit: het menu-item is weg; wat is ingevuld blijft bewaard (zoals Notities, [spec 058](../058-notities/spec.md), F16 en F17; ook aan in bestaande dashboards).
  - *Acceptatie:* in een nieuwe database staat Aanwezigheid in het menu; na uitzetten niet meer; na weer aanzetten staan de bijeenkomsten er nog.

- [x] **F2a – Standaardtijden.** Bij Instellingen, onder het kopje **Aanwezigheid**, staan de standaardtijden voor nieuwe bijeenkomsten: ochtend 09:00 – 12:00 en middag 13:30 – 16:30. Ze zijn aan te passen; bestaande bijeenkomsten veranderen niet mee.
  - *Acceptatie:* na het wijzigen van de ochtend in 09:30 – 12:30 begint een nieuwe ochtendbijeenkomst met die tijden; een bijeenkomst van gisteren houdt 09:00 – 12:00.

### Pagina Aanwezigheid

- [x] **F3 – Groep kiezen.** Bovenaan staat een keuzelijst met groepen studenten: Mijn coachstudenten, Studenten van wie ik gildemeester ben, per eigen gilde Alle studenten in mijn … gilde, Alle studenten in mijn tribe ([spec 072](../072-tribe/spec.md)) en, onder het kopje **Mijn projecten**, elk eigen project. Mijn projecten zijn de projecten van je coachstudenten, zonder projecten tussen haakjes. Onderaan de gewone groepen staat **Alle studenten** (toegevoegd bij het bouwen): die toont iedereen die in minstens één getoonde bijeenkomst zit, zodat een bijeenkomst met studenten van een collega te vinden blijft. De app onthoudt de gekozen groep.
  - *Acceptatie:* na het kiezen van een groep toont de lijst precies de studenten van die groep; met twee projecten in je coachgroep staan er twee projecten in de keuzelijst.
- [x] **F3b – Welke bijeenkomsten.** Naast de groep staat een keuzelijst met Alle bijeenkomsten en de namen van de bijeenkomsten waaraan studenten van deze groep meededen. Bij je tribe en je gilde staat de eigen naam voorgekozen (F9a), bij de andere groepen Alle bijeenkomsten. Zo komt een bijeenkomst van één project of van losse studenten niet tussen de tribebijeenkomsten te staan, maar is hij wel te vinden.
- [x] **F3a – Groeperen op project.** Een vinkje **Groeperen op project** bepaalt of de studenten per project staan of in één alfabetische lijst. Standaard **aan** bij Alle studenten in mijn tribe en **uit** bij Alle studenten in mijn … gilde. Het vinkje staat ook op de pagina Bijeenkomst. Standaard aan bij Mijn coachstudenten en uit bij Studenten van wie ik gildemeester ben; de app onthoudt de keuze per groep; binnen een project ook alfabetisch; volgorde van projecten en "Zonder project" zoals in het Overzicht, [spec 001](../001-studentenoverzicht/spec.md), F16.
  - *Acceptatie:* bij de tribe staan de studenten onder de kop van hun project; bij het FE-gilde staat er één lijst van A tot Z zonder projectkoppen; na aanvinken staan ook daar projectkoppen.
- [x] **F4 – Overzicht per student.** De lijst toont per student een rij vakjes over het hele semester: elke bijeenkomst is een kolom, van oud naar nieuw, met in het vakje de kleur van de status. In een geel vakje staat het aantal minuten te laat. Tussen twee weken zit iets meer ruimte. Alleen gemaakte bijeenkomsten hebben een kolom; een vakantie kost dus geen ruimte.
  - *Acceptatie:* een student die op 10 december 17 minuten te laat was, heeft bij die bijeenkomst een geel vakje met "17".
- [x] **F4a – Kolomkoppen.** In dezelfde rij als Groeperen op project en Letters staat een keuzelijst **Kolomkoppen** met vier vormen: maand en datum in twee rijen (sep / 03), weeknummer en dagnaam in twee rijen (45 / wo), alleen de datum (01), en de datum verticaal (3-sep). Wie een kop aanwijst, ziet de hele datum. Standaard maand en datum; de app onthoudt de keuze; de kop van vandaag is donker gemarkeerd, en een klik op een kop opent de bijeenkomst.
  - *Acceptatie:* na de keuze voor week en dag staat boven de bijeenkomst van woensdag 4 november 2026 "45" met daaronder "wo"; bij aanwijzen van de kop van 10 december staat er "donderdag 10 december 2026".
- [x] **F4b – Te breed.** Past de tabel niet, dan schuift hij opzij; de namen blijven staan en de nieuwste bijeenkomsten zijn als eerste in beeld.
- [x] **F5 – Totalen.** Per student en voor de hele groep staan de totalen per status: aanwezig, te laat (met de minuten opgeteld), online, afgemeld, ziekgemeld, studieactiviteit en kwijt.
  - *Acceptatie:* een student met 2 keer te laat, 10 en 25 minuten, toont bij Te laat "2" en "35m".
- [x] **F5a – Op school.** Per student en voor de hele groep staat een percentage **Op school**: aanwezig en te laat, gedeeld door de ingevulde bijeenkomsten zonder studieactiviteit. Online telt dus niet als op school, en een studieactiviteit verlaagt het percentage niet. Zonder ingevulde bijeenkomsten staat er een streepje.
  - *Acceptatie:* 6 keer aanwezig, 1 keer te laat, 1 keer online, 2 keer studieactiviteit en 3 keer leeg geeft 7 van 8 = 88%.
- [x] **F6 – Vakje openen.** Aanwijzen toont datum, bijeenkomst, status, minuten en toelichting. Klikken opent de bijeenkomst bij die student.
- [x] **F7 – Bijeenkomsten van vandaag.** Bovenaan staan de bijeenkomsten van vandaag die nog niet zijn afgesloten en waarvan de eindtijd nog niet voorbij is, met hoeveel studenten zijn ingevuld en een knop **Verder invullen**. Is er geen, dan is dit deel weg. Een bijeenkomst die nog moet beginnen, staat er ook, met "Begint straks"; alle bijeenkomsten van vandaag staan er, welke groep ook gekozen is.
  - *Acceptatie:* een bijeenkomst van 09:00 – 12:00 staat er om 11:59 nog wel en om 12:00 niet meer, ook als hij niet is afgesloten; in de lijst eronder blijft de kolom staan.
- [x] **F8 – Status uitlichten.** Klikken op een status in de legenda dimt de andere vakjes.

### Bijeenkomst

- [x] **F9 – Nieuwe bijeenkomst.** De knop **+ Nieuwe bijeenkomst** (sinds 2026-12-17 **+ Bijeenkomst toevoegen**, [spec 002](../002-app-schil/spec.md), F24) maakt een bijeenkomst met alle studenten van de gekozen groep. De begin- en eindtijd zijn ingevuld met de standaardtijden (F2a) en per bijeenkomst aan te passen. Een zijpaneel met groep, naam, datum en tijden; met Ochtend en Middag wissel je van standaardtijden. Vóór 12:00 staat Ochtend klaar, daarna Middag.
  - *Acceptatie:* met een tribe van 24 studenten gekozen heeft de nieuwe bijeenkomst 24 studenten; na een klik op Middag staan de tijden op 13:30 en 16:30.
- [x] **F9a – Naam vooraf ingevuld.** De naam hangt af van de gekozen studenten en is aan te passen:

  | Studenten | Naam |
  |---|---|
  | Mijn coachstudenten | de naam van mijn tribe, bijvoorbeeld "Tribe David/Peter" |
  | Alle studenten in mijn tribe | idem |
  | Alle studenten in mijn … gilde | de naam van het gilde, bijvoorbeeld "Gilde Front-end" |
  | Andere keuzes (gildemeester, één project, handmatig) | "Bijeenkomst" |

  Heb je zelf een naam getypt, dan blijft die staan als je daarna andere studenten kiest. Is er geen tribe bekend, dan wordt de naam "Bijeenkomst". De gildenaam komt uit Beheer › Gildes, zonder het woord "gilde" erachter.
  - *Acceptatie:* wisselen van Mijn coachstudenten naar Alle studenten in mijn Front-end gilde verandert "Tribe David/Peter" in "Gilde Front-end".
- [x] **F9b – Eén project of losse studenten.** Bij een nieuwe bijeenkomst staan ook de eigen projecten in de keuzelijst (F3), en onderaan **Handmatig studenten selecteren…**. Die laatste opent de popup Studenten kiezen (F9c).
  - *Acceptatie:* na de keuze voor een project van zes studenten heeft de nieuwe bijeenkomst die zes studenten.
- [x] **F9c – Studenten toevoegen en loskoppelen.** Je kunt studenten aan een bijeenkomst toevoegen en weer loskoppelen. Dat gaat in de popup **Studenten kiezen**.
  - Links staan alle studenten per project, met een zoekveld en een filter op groep. Vink een student aan, of in één keer een heel project. Typ je een naam en druk je op Enter, dan wordt de eerste gevonden student toegevoegd.
  - Rechts staat wie er in de bijeenkomst zit, met een kruisje om los te koppelen. Losgekoppelde studenten blijven tot het opslaan bovenaan staan, met **Terugzetten**. Annuleren of Escape verandert niets.
  - De popup opent ook met **Aanpassen** bij elke andere groep (bijvoorbeeld een project plus één gast), en vanuit een bestaande bijeenkomst met de knop bij Studenten. Heeft een losgekoppelde student al een status, dan meldt de popup dat die vervalt.
  - Alleen deze bijeenkomst verandert; de student houdt zijn project, tribe en gilde.
  - *Acceptatie:* een student die je per ongeluk toevoegde, staat na loskoppelen en Opslaan niet meer in de bijeenkomst en telt er niet in mee; een toegevoegde student heeft nog geen status.
- [x] **F9d – Wekelijks herhalen.** Met het vinkje **Wekelijks herhalen tot het einde van het semester** maakt de knop dezelfde bijeenkomst voor elke volgende week, tot en met de einddatum van de semesterperiode bij Instellingen. Elke bijeenkomst staat daarna op zichzelf. Zo kun je een afmelding vooraf invullen. Een bijeenkomst in de toekomst krijgt pas een kolom in de lijst als er iets is ingevuld; alle geplande bijeenkomsten staan in een uitklapbare lijst **Gepland**, ook om er een te openen of te verwijderen.
  - *Acceptatie:* een bijeenkomst op 10 december, herhaald tot 29 januari, levert acht bijeenkomsten op, op 10 december tot en met 28 januari.
- [x] **F9e – Verwijderen.** Op de pagina Bijeenkomst staat **Verwijderen**, met een bevestiging die zegt hoeveel statussen meeverdwijnen. (Niet in de mockup; toegevoegd bij het bouwen, omdat een verkeerd gemaakte bijeenkomst en een herhaling in een vakantieweek anders blijven staan.)
  - *Acceptatie:* na bevestigen is de kolom weg en tellen de statussen niet meer mee; de andere bijeenkomsten van de herhaling blijven.
- [x] **F10 – Status invullen.** In een nieuwe bijeenkomst heeft niemand een status. Op de pagina van de bijeenkomst kies je per student met één klik een status. Meteen opgeslagen, zonder knop Opslaan; nogmaals klikken wist de status.
  - *Acceptatie:* na klikken op Afgemeld en het herladen van de pagina staat de student nog op Afgemeld.
- [x] **F11 – Later binnen.** Je kunt altijd terug naar een bijeenkomst om te wijzigen. Kies je Te laat, dan vult de app het aantal minuten sinds de begintijd in, op het moment van de klik. Daarna loopt het getal niet meer door; je kunt het aanpassen. Alleen tussen de begin- en eindtijd op de dag zelf. Vul je Te laat op een ander moment in, dan blijft het veld leeg, met een "?", en vul je het zelf in.
  - *Acceptatie:* gegeven een bijeenkomst van vandaag om 09:00, wanneer je om 09:17 op Te laat klikt, dan staat er 17 minuten, en om 09:30 nog steeds; je kunt dat wijzigen in 15. Klik je pas om 14:00 op Te laat, dan is het veld leeg.
- [x] **F12 – Overige in één keer.** Zolang er studenten zonder status zijn, staan er knoppen om ze allemaal op Aanwezig of op Kwijt te zetten. Een teller **Nog leeg** filtert de lijst op die studenten. De andere tellers filteren op hun status.
- [x] **F13 – Toelichting.** Naast de status een korte vrije toelichting (bijvoorbeeld welke studieactiviteit, of waarom online) en bij Aanwezig het kenmerk **eerder weg**.
- [x] **F14 – Toetsenbord.** Pijltjes voor de student, een letter per status (A, L, O, F, Z, S, K); daarna springt de app naar de volgende student.
- [x] **F15 – Afsluiten.** Op de pagina Bijeenkomst staat een knop **Afsluiten**. De bijeenkomst verdwijnt dan uit het bovenste deel van Aanwezigheid (F7), ook als de eindtijd nog niet voorbij is. Afsluiten hoeft niet. Hebben er nog studenten geen status, dan vraagt de app of die op Kwijt moeten of leeg blijven. Een afgesloten bijeenkomst blijft te wijzigen en is met **Heropenen** weer open te zetten.
  - *Acceptatie:* na Afsluiten om 10:00 staat de bijeenkomst van 09:00 – 12:00 niet meer bovenaan; via de kolomkop is hij nog te openen.

- [x] **F16 – Gestopte studenten.** Een student in een project waarvan de naam tussen haakjes staat, zoals "(Gestopt)" ([spec 001](../001-studentenoverzicht/spec.md), F16), komt niet in een nieuwe bijeenkomst, tenzij je die student handmatig kiest. Wat al is ingevuld, blijft staan; de student staat in de lijst zolang er in de getoonde bijeenkomsten een status is.
  - *Acceptatie:* zet je een student op het project (Gestopt), dan heeft de volgende bijeenkomst één student minder en blijven de eerdere vakjes van die student zichtbaar.

### Kleuren

Door de gebruiker gekozen: aanwezig groen, te laat geel, afgemeld en ziekgemeld oranje, studieactiviteit blauw, kwijt rood, online paars. Ziekgemeld krijgt een streeppatroon, zodat het van afgemeld te onderscheiden is. Voor wie kleuren slecht onderscheidt, is er een vinkje **Letters** dat in elk vakje de letter van de status zet (oranje en groen liggen dan dicht bij elkaar).

### Buiten scope

- Samen met collega's invullen of delen: één persoon vult in, in het eigen dashboard (besluit gebruiker, 2026-12-10).
- Aanwezigheid doorgeven aan Portflow, Osiris of andere systemen.
- Excelbestanden importeren of exporteren.
- Verdere kandidaten, pas na overleg: aanwezigheid op de studentpagina en in de export, signalen bij vaak afwezig.

## Schermen

Alle namen zijn verzonnen. [`design/mockup.html`](design/mockup.html) is klikbaar (status kiezen, groep wisselen, groeperen, afsluiten, nieuwe bijeenkomst). Klik op de tijd onderin om te zien wat er na de eindtijd gebeurt.

| Scherm | Bestand | Opmerking |
|---|---|---|
| Aanwezigheid | [`design/01-aanwezigheid.png`](design/01-aanwezigheid.png) | Op een rij, met de keuzelijst Kolomkoppen |
| De vier kolomkoppen | [`design/02-kolomkoppen-vergelijken.png`](design/02-kolomkoppen-vergelijken.png) | De vormen uit de keuzelijst |
| Nieuwe bijeenkomst | [`design/03-nieuwe-bijeenkomst.png`](design/03-nieuwe-bijeenkomst.png) | Zijpaneel |
| Bijeenkomst | [`design/04-bijeenkomst.png`](design/04-bijeenkomst.png) | "eerder weg" en Toelichting verschijnen bij aanwijzen |
| Instelling | [`design/05-instelling.png`](design/05-instelling.png) | Aan of uit, en de standaardtijden |
| Coachstudenten | [`design/06-coachstudenten.png`](design/06-coachstudenten.png) | Tribe en gilde door elkaar op datum; gildebijeenkomsten hebben een blauwe kop |
| Gilde | [`design/07-gilde-alfabetisch.png`](design/07-gilde-alfabetisch.png) | Alfabetisch, niet gegroepeerd |
| Afsluiten | [`design/08-afsluiten.png`](design/08-afsluiten.png) | Vraag over studenten zonder status |
| Studenten kiezen | [`design/09-studenten-kiezen.png`](design/09-studenten-kiezen.png) | Popup bij een nieuwe bijeenkomst |
| Studenten aanpassen | [`design/10-studenten-aanpassen.png`](design/10-studenten-aanpassen.png) | Dezelfde popup bij een bestaande bijeenkomst |
| Handmatig gekozen | [`design/11-handmatig-gekozen.png`](design/11-handmatig-gekozen.png) | Zijpaneel na het kiezen |

## Data

- **Bron:** het dashboard zelf, ingevuld door de gebruiker. Geen Portflow-endpoints.
- **Benodigde velden:** bijeenkomst: naam, datum, begintijd, eindtijd, afgesloten, studenten. Instellingen: aan of uit, vier standaardtijden, groeperen per groep, kolomkoppen. Per student per bijeenkomst: status (of leeg), minuten te laat, eerder weg, toelichting.
- **Privacy:** ziekmeldingen zijn gezondheidsgegevens. Alleen de status, nooit de aard van de ziekte; het veld Toelichting krijgt daarover een korte aanwijzing. De gegevens blijven in de lokale database. "Namen verbergen" ([spec 033](../033-namen-verbergen/spec.md)) en "Alles verwijderen" ([spec 014](../014-alles-verwijderen/spec.md)) gelden ook hier.

## Technische eisen

- De deelnemers worden bij het maken van de bijeenkomst vastgelegd, zodat het verleden niet verandert als een student van coach of gilde wisselt.
- Namen in de code: `meeting`, `attendance`, `attendance_status`.

## Open vragen

Beantwoord door de gebruiker op 2026-12-10:

- [x] **1. Tribe.** Wordt een standaardveld van de student, te vullen bij Beheer › Studenten: [spec 072](../072-tribe/spec.md).
- [x] **2. Indeling.** Alle bijeenkomsten op een rij, met een korte datum als kolomkop.
- [x] **3. Samen invullen.** Eén persoon vult in.
- [x] **4. Beginstand.** Iedereen leeg.
- [x] **10. Kolomkoppen.** De gebruiker kiest zelf uit vier vormen, met een keuzelijst (F4a).
- [x] **5. Percentage.** Studieactiviteit valt buiten de berekening; online telt niet als op school (F5a).
- [x] **6. Vooraf plannen.** Wekelijks herhalen tot het einde van het semester kan (F9d).
- [x] **7. Statussen.** Deze zeven. "Eerder weg" is een kenmerk bij Aanwezig; een afspraak is Afgemeld met een toelichting.
- [x] **8. Gestopt.** Niet meer in nieuwe bijeenkomsten; het verleden blijft (F16).
- [x] **9. Excel.** Importeren en exporteren zitten niet in de eerste versie.

## Logboek

- 2026-12-10 – spec aangemaakt op verzoek van de gebruiker, op basis van twee Excelbestanden en de heatmap van GitHub; mockups gemaakt
- 2026-12-10 – vragen 1 tot en met 4 beantwoord: tribe als standaardveld (spec 072), bijeenkomsten op een rij, één persoon vult in, begin leeg; online is een eigen status in plaats van een kenmerk; mockups aangepast, met vier soorten kolomkoppen
- 2026-12-10 – opmerkingen van de gebruiker verwerkt: groeperen op project met vinkje (F3a), standaardtijden (F2a, F9), bovenste deel tot de eindtijd (F7), minuten sinds de begintijd (F11) en afsluiten (F15); mockups aangepast
- 2026-12-10 – op verzoek van de gebruiker: keuzelijst Kolomkoppen (F4a, vraag 10 beantwoord), naam vooraf ingevuld (F9a), eigen projecten als groep (F3, F9b) en handmatig studenten kiezen (F9b, F9c); voorstel F3b toegevoegd; mockups aangepast
- 2026-12-10 – de gebruiker keurt alle voorstellen goed en beantwoordt vraag 5 tot en met 9; F5a, F9d, F9e en F16 uitgeschreven; begonnen met bouwen
- 2026-12-10 – gebouwd (`dashboard/attendance.py`, `dashboard/attendance_routes.py`), met tests en nagelopen in de browser met verzonnen studenten; bij het bouwen toegevoegd: groep Alle studenten (F3), lijst Gepland (F9d) en Verwijderen (F9e); de knoppen voor Overige staan naast Groeperen op project, zodat de lijst niet verspringt tijdens het invullen; wacht op de gebruiker
- 2026-12-17 – aangepast door [spec 002](../002-app-schil/spec.md), F24: de knop heet "+ Bijeenkomst toevoegen"
