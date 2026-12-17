# Features

Elke functie van het dashboard heeft hier een eigen map met een beschrijving van wat hij moet doen. **Eerst de spec, dan de code.**

## Structuur

```
features/
  _sjabloon/              ← kopieer deze map voor een nieuwe functie
    spec.md
  001-studentenoverzicht/
    spec.md               ← functionele en technische eisen
    design/               ← screenshots, schetsen, Figma-exports van déze functie
      overzicht.png
  002-…/
```

- Mapnaam: `NNN-korte-naam`, met een oplopend nummer van drie cijfers en kleine letters met streepjes.
- Code staat hier níét; die komt in de codemap van het project (zie [`docs/architectuur.md`](../docs/architectuur.md)).
- Ontwerpen die meerdere functies beslaan staan in [`screenshots/`](../screenshots/). Een spec verwijst daarnaar en beschrijft welk deel van dat ontwerp bij de functie hoort.

## Gedeelde bronnen

Een spec herhaalt deze informatie niet, maar verwijst ernaar:

| Bestand | Inhoud |
|---|---|
| [`docs/begrippen.md`](../docs/begrippen.md) | Domeintaal: squad, tribe, gilde, coach, gildemeester, … |
| [`docs/vaardigheden-openict.md`](../docs/vaardigheden-openict.md) | De tien vaardigheden: codes, volgorde, categorieën |
| [`docs/vaardigheden-niveaus-LEF.md`](../docs/vaardigheden-niveaus-LEF.md) | Volledige LEF-tekst per vaardigheid en niveau 1–4 |
| [`docs/leeruitkomsten-afstuderen.md`](../docs/leeruitkomsten-afstuderen.md) | Afstuderen: de vijf vermogens (LU1–LU5), indicatoren en bewijslast per afstudeerrichting |
| [`docs/sets-van-vaardigheden.md`](../docs/sets-van-vaardigheden.md) | De meegeleverde sets van vaardigheden, met templates en doelnamen |
| [`docs/voortgangsregels.md`](../docs/voortgangsregels.md) | Evaluaties, toetsprogramma per semester, semester behaald, weergave van niveaus (`-/-`, `1/2`) |
| [`docs/beroepsrollen.md`](../docs/beroepsrollen.md) | De negen beroepsrollen en hun codes |
| [`docs/HBOi-beroepstaken.md`](../docs/HBOi-beroepstaken.md) | De 25 HBO-i-beroepstaken (laag × activiteit) |
| [`docs/gegevensmodel.md`](../docs/gegevensmodel.md) | Bron van de gegevens, velden van een student, studenten toevoegen, kolommen, gebruiker |
| [`docs/design-system.md`](../docs/design-system.md) | Beschrijving van de ontwerpschermen (met afwijkingen), kleuren, niveaulabels, componenten, toon |
| [`docs/architectuur.md`](../docs/architectuur.md) | Techstack, Portflow-gebruik (inloggen, endpoints, verversen), privacy, beslissingen |
| [`docs/portflow-API-reverse-engineer.md`](../docs/portflow-API-reverse-engineer.md) | Volledige beschrijving van de onofficiële Portflow API |
| [`docs/portflow-console-app.py`](../docs/portflow-console-app.py) | Bestaande console-app (referentie) |
| [`screenshots/kompas-dashboard-ontwerp.png`](../screenshots/kompas-dashboard-ontwerp.png) | Ontwerp van het Overzicht ("Kompas" is een werktitel) |
| [`screenshots/projecten-CRUD-met-studenten.png`](../screenshots/projecten-CRUD-met-studenten.png), [`semesters-…`](../screenshots/semesters-CRUD-met-studenten.png), [`beroepsrollen-…`](../screenshots/beroepsrollen-CRUD-met-studenten.png), [`leerdoelen-…`](../screenshots/leerdoelen-CRUD.png) | Ontwerpen van de beheerschermen |
| [`screenshots/vaardigheden-niveaus-LEF.png`](../screenshots/vaardigheden-niveaus-LEF.png) | Weergave van de vaardigheden op lef.hu.nl |

## Werkwijze per functie

1. **Idee:** kopieer `_sjabloon/` naar `NNN-korte-naam/` en vul het doel in. Status `idee`.
2. **Uitwerken:** vul eisen, schermen, data en technische eisen in. Een spec is klaar om te bouwen (status `uitgewerkt`) als:
   - elke functionele eis een toetsbaar acceptatiecriterium heeft;
   - duidelijk is voor welke gebruiker de functie is (coach, gildemeester of beide);
   - termen, vaardigheidscodes en niveaus overeenkomen met de gedeelde bronnen;
   - er een ontwerp is (eigen `design/` of een verwijzing naar `screenshots/`);
   - bekend is welke gegevens uit Portflow nodig zijn;
   - er geen open vragen meer zijn die het bouwen blokkeren.
3. **Bouwen:** status `in bouw`. Vink eisen af zodra ze gebouwd én gecontroleerd zijn.
4. **Afronden:** status `klaar`, regel in het logboek en de tabel hieronder bijwerken.

Wijkt de bouw af van de spec? Dan wordt eerst de spec aangepast.

## Status

| Status | Betekenis |
|---|---|
| `idee` | Alleen het doel is beschreven |
| `uitgewerkt` | Eisen en schermen zijn compleet genoeg om te bouwen |
| `in bouw` | Wordt gebouwd; checklist wordt bijgewerkt |
| `klaar` | Alle eisen gebouwd en gecontroleerd |

## Overzicht

| Nr | Functie | Status |
|---|---|---|
| 001 | [Studentenoverzicht](001-studentenoverzicht/spec.md) | `klaar` |
| 002 | [Basisapplicatie en schil](002-app-schil/spec.md) | `klaar` (F19–F24 uit de usabilitytest van 2026-12-17: formuliervelden, maten, knoppen, witruimte, kruimelpad) |
| 003 | [Portflow verbinden](003-portflow-verbinden/spec.md) | `klaar` (F17 niet getest) |
| 004 | [Studenten toevoegen](004-studenten-toevoegen/spec.md) | `klaar` (dekt nu alleen de lege staat, het keuzescherm en "Uit Portflow kiezen"; niet echt getest met Portflow) |
| 005 | [Gegevens ophalen en verversen](005-gegevens-ophalen/spec.md) | `klaar` |
| 006 | [Gildemeesters en gildes](006-gildemeesters/spec.md) | `klaar` |
| 007 | [Coaches](007-coaches/spec.md) | `klaar` (werkt als 006) |
| 008 | [Beroepsrollen](008-beroepsrollen/spec.md) | `klaar` (vervangen door 018) |
| 009 | [Semesters](009-semesters/spec.md) | `klaar` |
| 010 | [Studentenlijst](010-studentenlijst/spec.md) | `klaar` |
| 011 | [Student bewerken](011-student-bewerken/spec.md) | `klaar` |
| 012 | [Projecten](012-projecten/spec.md) | `klaar` |
| 013 | [Studenten importeren uit Excel](013-excel-importeren/spec.md) | `klaar` |
| 014 | [Alles verwijderen](014-alles-verwijderen/spec.md) | `klaar` (nog niet in de browser bekeken) |
| 015 | [Koppelen aan Portflow](015-koppelen-aan-portflow/spec.md) | `klaar` |
| 016 | [Gildes van een student](016-gildes-van-een-student/spec.md) | `klaar` |
| 017 | [Student handmatig toevoegen](017-student-handmatig-toevoegen/spec.md) | `klaar` |
| 018 | [Beroepsrol als onderdeel van het gilde](018-beroepsrol-in-gilde/spec.md) | `klaar` |
| 019 | [Eenvoudige start: alle gedeelde studenten](019-eenvoudige-start/spec.md) | `klaar` (eerste ronde alleen met nep-Portflow getest; één keuze ter controle) |
| 020 | [Installatie, releases en bijwerken](020-installatie/spec.md) | `klaar` (U1/U2 elk uur controleren en de balk live tonen, 2026-12-16; U9 handmatig bijwerken gebouwd 2026-12-07; U8 op Windows faalde door de codering van de uitvoer, hersteld 2026-12-07; een echte beta-installatie nog niet geprobeerd) |
| 021 | [Mezelf als coach of gildemeester instellen](021-mezelf-toewijzen/spec.md) | `klaar` |
| 022 | [Studentenlijst: inline wijzigen en naar beheer](022-studentenlijst-inline/spec.md) | `klaar` |
| 023 | [Filters onthouden](023-filters-onthouden/spec.md) | `klaar` |
| 024 | [Kolommen en keuzelijsten](024-keuzelijsten/spec.md) | `klaar` (aanmaken en invullen van een keuzelijstkolom alleen met tests gecontroleerd) |
| 025 | [Invulling bij semester, en (Stage) als project](025-invulling-en-stage/spec.md) | `klaar` |
| 026 | [Eigen kolommen in Student bewerken](026-eigen-kolommen-bewerken/spec.md) | `klaar` |
| 027 | [Beheerbalk met aantallen](027-beheerbalk/spec.md) | `klaar` |
| 028 | [Filters inklappen](028-filters-inklappen/spec.md) | `klaar` |
| 029 | [Tijdlijn van evaluaties en compacte voortgangstabel](029-tijdlijn-evaluaties/spec.md) | `klaar` |
| 030 | [Te beoordelen](030-te-beoordelen/spec.md) | `klaar` |
| 031 | [Gegevensbestand tonen en kiezen](031-gegevensbestand/spec.md) | `klaar` |
| 032 | [Overzicht van één student](032-studentpagina/spec.md) | `klaar` |
| 033 | [Namen verbergen](033-namen-verbergen/spec.md) | `klaar` |
| 034 | [Tijdlijn van bewijsstukken](034-bewijsstukken-tijdlijn/spec.md) | `klaar` |
| 035 | [Feedbackvragen en reacties](035-feedbackvragen/spec.md) | `klaar` |
| 036 | [Bewijsstuk lezen](036-bewijsstuk-lezen/spec.md) | `klaar` |
| 037 | [Evaluaties lezen in een zijpaneel](037-evaluaties-lezen/spec.md) | `klaar` |
| 038 | [Bestanden bekijken](038-bestanden-bekijken/spec.md) | `klaar` |
| 039 | [Evaluatie voorbereiden](039-evaluatie-voorbereiden/spec.md) | `klaar` |
| 040 | [AI-advies bij een evaluatie](040-ai-advies-niveau/spec.md) | `klaar` (Microsoft 365 Copilot vervallen; Claude niet met de echte API nagekeken) |
| 041 | [Verversen haalt alleen de studenten van het scherm op](041-verversen-contextueel/spec.md) | `klaar` |
| 042 | [Logboek van het AI-advies](042-ai-logboek/spec.md) | `klaar` |
| 043 | [Opmerkingen bij bewijsstukken](043-opmerkingen-bewijsstukken/spec.md) | `klaar` |
| 044 | [Kleurschema van de niveaulabels](044-kleurschema-niveaulabels/spec.md) | `klaar` |
| 045 | [Browserkeuze voor inloggen en dashboard](045-browserkeuze/spec.md) | `klaar` (F14 en Windows niet echt getest) |
| 046 | [Ingediend bij mij of bij een collega](046-ingediend-bij-collega/spec.md) | `klaar` |
| 047 | [Sneller verversen: alleen ophalen wat veranderd is](047-sneller-verversen/spec.md) | `klaar` (op basis van pull request #2 van Morris) |
| 048 | [Gildekleuren van LEF en gildebadges](048-gildekleuren-lef/spec.md) | `klaar` (op basis van pull request #2 van Morris) |
| 049 | [Duaal als invulling](049-invulling-duaal/spec.md) | `klaar` (issue 8) |
| 050 | [Instellingen opent meteen, ook als Ollama niet draait](050-instellingen-ai-apart-laden/spec.md) | `klaar` (op basis van pull request #2 van Morris) |
| 051 | [Vinkjes in Evaluaties per week](051-weekgrafiek-vinkjes/spec.md) | `klaar` |
| 052 | [Te beoordelen door collega](052-te-beoordelen-door-collega/spec.md) | `klaar` |
| 053 | [Instellingen ordenen: inklapbare secties](053-instellingen-ordenen/spec.md) | `klaar` |
| 054 | [Volledige stand van één student exporteren](054-student-exporteren/spec.md) | `klaar` |
| 055 | [Evaluatie invullen op de evaluatiepagina](055-evaluatie-invullen/spec.md) | `klaar` (op basis van pull request #15 van Morris) |
| 056 | [Evaluaties als beeswarm op Overzicht](056-beeswarm-evaluaties/spec.md) | `klaar` (op basis van pull request #15 van Morris) |
| 057 | [Werkvoorraad: binnen, nagekeken en open](057-werkvoorraad/spec.md) | `klaar` (op basis van pull request #15 van Morris) |
| 058 | [Notities](058-notities/spec.md) | `klaar` |
| 059 | [Zelfassessment apart van de evaluaties](059-zelfassessment-apart/spec.md) | `klaar` (nog niet met echte Portflow-gegevens bekeken) |
| 060 | [Gebruikersmenu rechtsboven met Portflow-foto](060-gebruikersmenu-rechtsboven/spec.md) | `klaar` (op basis van pull request #17 van Morris) |
| 061 | [Zijbalk inklappen](061-zijbalk-inklappen/spec.md) | `klaar` (op basis van pull request #17 van Morris) |
| 062 | [Vaardigheidsbadges in de LEF-kleur](062-vaardigheidsbadges-kleur/spec.md) | `klaar` (op basis van pull request #17 van Morris) |
| 063 | [Live bijwerken en automatisch verversen](063-live-bijwerken/spec.md) | `klaar` (op basis van pull request #16 van Morris) |
| 064 | [Opmaak in het AI-advies tonen](064-opmaak-ai-advies/spec.md) | `klaar` (op basis van pull request #15 van Morris, daar 059) |
| 065 | [Zelf kiezen wat er op Evaluaties staat](065-evaluaties-indelen/spec.md) | `klaar` |
| 066 | [Zelf kiezen wat er op Overzicht staat](066-overzicht-indelen/spec.md) | `klaar` |
| 067 | [AI-overzicht in plaats van niveau-advies](067-ai-overzicht/spec.md) | `in bouw` (op basis van pull request #15 van Morris, daar 061) |
| 068 | [Compacte en gedetailleerde voortgangstabel kiezen, met eigen kolommen](068-voortgangstabellen-kiezen/spec.md) | `klaar` |
| 069 | [Kiezen waar het menu-item Instellingen staat](069-plek-instellingen-kiezen/spec.md) | `klaar` |
| 070 | [Evaluatiepagina opent meteen, ook als Ollama niet draait](070-evaluatiepagina-zonder-wachten/spec.md) | `in bouw` |
| 071 | [Aanwezigheid](071-aanwezigheid/spec.md) | `in bouw` |
| 072 | [Tribe als standaardveld](072-tribe/spec.md) | `in bouw` |
| 073 | [Beoordeling als concept naar Portflow sturen](073-concept-naar-portflow/spec.md) | `in bouw` |
| 074 | [Naar Portflow: controleren en dan als concept versturen, bewerken of indienen](074-naar-portflow/spec.md) | `in bouw` |
| 075 | [Eerdere evaluaties mee naar de AI, met eerder gebruikt bewijs](075-eerdere-evaluaties-naar-ai/spec.md) | `in bouw` (issue #22) |
| 076 | [Verschillende sets van vaardigheden](076-sets-van-vaardigheden/spec.md) | `in bouw` (code op branch `feature/076-sets-van-vaardigheden`) |
| 077 | [Alles ophalen na een nieuwe versie](077-ophalen-na-nieuwe-versie/spec.md) | `in bouw` |
| 078 | [Verplaatsbare scheiding op de evaluatiepagina](078-verdeling-evaluatiepagina/spec.md) | `klaar` |
| 079 | [Lege velden aanvullen uit Portflow](079-aanvullen-uit-portflow/spec.md) | `in bouw` (F1, F2 op branch `feature/076-sets-van-vaardigheden`) |
| 080 | [Feedbackverzoeken](080-feedbackverzoeken/spec.md) | `in bouw` |
| 081 | [Herkennen per doel](081-herkennen-per-doel/spec.md) | `uitgewerkt` (bouwen op branch `feature/076-sets-van-vaardigheden`) |
| 082 | [Volgorde van de onderdelen kiezen, en één rijtje kolommen](082-onderdelen-volgorde-en-een-kolomrij/spec.md) | `klaar` |
| 083 | [Eigen periode per student (afwijkende start- en einddatum)](083-eigen-periode-per-student/spec.md) | `in bouw` (gebouwd, nog te bekijken door de gebruiker) |

## Kandidaten

Deze onderdelen volgen uit de ontwerpen en de docs. Ze zijn nog géén spec; ze kunnen er een worden:

- **Eerste start en instellingen:** gildes van de gebruiker (de naam komt uit Portflow), rollen bij de naam ("Coach · Gildemeester"), semesterperiode, drempel "zonder recente update" ([gegevensmodel](../docs/gegevensmodel.md#gebruiker))
- **Studenten toevoegen (vervolg):** namen plakken, CSV/cellen plakken, ([gegevensmodel](../docs/gegevensmodel.md#studenten-toevoegen)); "uit Portflow kiezen" staat al in [spec 004](004-studenten-toevoegen/spec.md)
- **Studenten beheren:** het bewerken van één student staat in [spec 011](011-student-bewerken/spec.md); nog open: meerdere studenten tegelijk, de Portflow-koppeling wijzigen
- **Semesterstatus:** voldoet een student aan het toetsprogramma van zijn semester, en wat ontbreekt nog? (Volgt uit [voortgangsregels](../docs/voortgangsregels.md).)
- **Kolommen:** het beheerscherm staat nu in [spec 024](024-keuzelijsten/spec.md) (Projecten: [spec 012](012-projecten/spec.md), Gildes: [spec 018](018-beroepsrol-in-gilde/spec.md), Semesters: [spec 009](009-semesters/spec.md))
- **Signaalkaarten:** evaluaties te beoordelen, studenten zonder recente update, actieve coachstudenten
