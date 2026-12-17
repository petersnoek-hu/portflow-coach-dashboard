# Voortgangsregels

Hoe de voortgang van een student wordt bepaald en weergegeven. Dit document is de bron voor alle berekeningen en weergaven van voortgang in het dashboard. Begrippen staan in [begrippen.md](begrippen.md), de vaardigheden in [vaardigheden-openict.md](vaardigheden-openict.md).

## Wie beoordeelt wat

| Vaardigheden | Beoordeeld door |
|---|---|
| Productvaardigheden: OC, KO, JKO, KPM | Gildemeester (in het gilde) |
| Sociale vaardigheden: PL, BD, SW | Coach |
| Persoonsvormende vaardigheden: FO, PH, RE | Coach |

Een beoordeling gebeurt via een **evaluatie** per vaardigheid. Een evaluatie levert altijd een niveau op: startniveau, 1, 2, 3 of 4. Een niet-behaalde evaluatie bestaat niet; elke evaluatie telt mee.

<a id="startniveau"></a>
### Startniveau

Een evaluatie op **startniveau** betekent: de evaluatie is gedaan, maar het niveau is nog geen 1. Zo'n evaluatie wordt **wel bewaard en getoond** (als `0`), want er heeft een evaluatie plaatsgevonden:

- Ze telt mee als evaluatie voor de regel "minstens twee behaalde evaluaties".
- Voor het niveau telt het hoogste niveau. Voorbeeld: eerst startniveau, daarna niveau 2 → weergave `0/2`, hoogste niveau **2**.

<a id="welke-evaluaties-tellen"></a>
## Welke evaluaties tellen

Uit Portflow komen per vaardigheid alle *feedback items* (zie [architectuur.md](architectuur.md#portflow-api)). Een evaluatie **telt mee** en verschijnt in de cel als alle vijf de voorwaarden gelden:

1. **Beoordeeld door een ander:** het is geen zelfevaluatie van de student, er is een niveau toegekend, en het verzoek is in Portflow als geheel beoordeeld (`review_request_scored` is niet `false`; overgenomen uit de console-app). Let op: dat veld staat in de praktijk altijd op `true`, ook bij een open verzoek ([spec 046](../features/046-ingediend-bij-collega/spec.md), F10); of een verzoek nog openstaat, volgt uit de status hieronder.
2. **Niet uitgesloten beoordelaar:** elke beoordelaar telt mee, ook als hij (nog) niet op de pagina Coaches of Gildemeesters staat, **behalve** een beoordelaar die de gebruiker heeft uitgesloten: met het vinkje "Evaluaties van deze beoordelaar tellen niet mee", of door hem te verwijderen ([gegevensmodel.md](gegevensmodel.md#coaches-en-gildemeesters), [spec 019](../features/019-eenvoudige-start/spec.md), F10–F13). Dit geldt voor alle tien vaardigheden. Evaluaties van een uitgesloten beoordelaar (bijvoorbeeld een ouderejaars student die evaluaties afnam) worden **volledig verborgen** en tellen niet mee.
3. **Binnen de periode van de student:** de datum van de evaluatie valt binnen de semesterperiode uit Instellingen. Heeft de student een eigen startdatum, dan geldt die als begin; heeft hij een eigen einddatum, dan geldt die als einde ([spec 083](../features/083-eigen-periode-per-student/spec.md)). Ligt het begin daardoor na het einde, dan is de periode leeg en telt er niets mee. Een evaluatie zonder herkenbare datum telt mee. Dezelfde periode geldt voor alles wat over één student gaat (studentpagina, evaluatiepagina, AI-advies, export); grafieken over een groep houden de semesterperiode als as.
4. **Een van de tien vaardigheden:** het doel in Portflow is een van de tien vaardigheden. Beroepstaken tellen **niet** mee voor het semester (zie [HBOi-beroepstaken.md](HBOi-beroepstaken.md)).
5. **Geen zelfassessment:** de beoordeling hoort niet bij een [zelfassessment](#assessment) (een verzoek waarin de student alle tien vaardigheden indient). Het eindniveau dat de coach daar geeft, telt niet als gewone evaluatie: niet in de cellen, niet voor "semester behaald" en niet in de weekgrafiek of de tijdlijn. De studentpagina toont het zelfassessment in een eigen rij "Assessment", de export in een eigen map; samen met de beoordeling door de coach is het de basis voor het semesteroordeel ([spec 059](../features/059-zelfassessment-apart/spec.md)). Besloten door de gebruiker op 2026-12-07.

<a id="openstaand"></a>
### Openstaande evaluaties (`?`)

Heeft de student een evaluatie aangevraagd (zelfevaluatie ingediend), maar is die nog niet beoordeeld, dan staat er een `?` in de cel, na de behaalde niveaus. Of een verzoek nog openstaat, haalt "Verversen" per portfolio op ([spec 046](../features/046-ingediend-bij-collega/spec.md), F10): **open** zolang een uitnodiging nog niet is begonnen of in uitvoering is, ook bij een collega. Alleen zelfevaluaties binnen de semesterperiode tellen hiervoor. Koos de student geen niveau, of is zijn zelfevaluatie nog niet af terwijl het verzoek al bij de coach ligt, dan geeft Portflow per vaardigheid geen zelfevaluatie; de vaardigheden van een open verzoek komen dan uit het verzoek zelf en tellen als zelfevaluatie zonder niveau, met de datum van het verzoek ([spec 046](../features/046-ingediend-bij-collega/spec.md), F12). Voorbeeld: `1/?`. Een `?` telt **niet** mee voor "semester behaald". Een cel met een `?` krijgt een blauwe achtergrond, zodat openstaande verzoeken opvallen ([design-system.md](design-system.md#niveaulabels)).

**Bij mij of bij een collega** ([spec 046](../features/046-ingediend-bij-collega/spec.md)): een openstaande evaluatie is *bij mij* ingediend als het verzoek voorkomt in de verzoeken aan de gebruiker die "Verversen" ophaalt (`invitations/received`) en de gebruiker zijn deel nog niet heeft ingediend of geweigerd (status *niet begonnen* of *in uitvoering*); anders ligt hij *bij een collega*. Bij een collega wordt de cel paars in plaats van blauw. Zijn de verzoeken aan de gebruiker nog nooit opgehaald, dan geldt elke `?` als "bij mij". Dit verandert alleen de kleur, niet wat meetelt.

Geen `?` (overgenomen uit de console-app):

- als het verzoek niet meer openstaat: **afgerond** of **geweigerd**, ook door een collega ([spec 046](../features/046-ingediend-bij-collega/spec.md), F10). Lukt het ophalen van de verzoeken van een portfolio niet, dan geldt de status uit de verzoeken aan de gebruiker ([spec 005](../features/005-gegevens-ophalen/spec.md), F3);
- als er voor die vaardigheid al een beoordeling **met een niveau** is **op of na** de datum van de zelfevaluatie (het verzoek is dan beantwoord). Een beoordeling zonder niveau telt hier niet mee;
- als er voor dezelfde vaardigheid een **nieuwer** openstaand verzoek is (alleen het nieuwste telt);
- bij een **eindassessment**: een verzoek waarin de student in één keer alle tien vaardigheden indient. Dan staan er geen tien losse `?`, maar krijgt de student één markering **"Assessment ingeleverd"**.

### Geen toegang

Is het portfolio van een gevolgde student (niet meer) met de gebruiker gedeeld, dan blijft de rij staan, grijs, met `n/b` in de cellen en de uitleg "portfolio niet gedeeld".

<a id="assessment"></a>
## Assessment

Aan het eind van het semester dient de student een **zelfassessment** in: een evaluatieverzoek waarin hij alle tien vaardigheden indient (in het dashboard: *eindassessment*, zie [Openstaande evaluaties](#openstaand)). Er is geen apart portfolio voor: het verzoek staat in hetzelfde portfolio waarin de student al werkt. Bevestigd door de gebruiker op 2026-12-05. De student is ingeschreven voor een bepaald semester. De student werkt vanuit een beroepsrol, maar de eisen voor het semester (zie hieronder) zijn voor alle beroepsrollen gelijk.

- **Collecties:** een student werkt per semester in een collectie, soms in twee (een openbare en een privécollectie), met daarnaast vaak een feedbackcollectie. "Openbaar" en "privé" staan alleen in de naam; in Portflow is `is_private` bij alle collecties die de coach ziet `false`. Een evaluatieverzoek hangt niet aan een collectie: de API geeft geen collectie bij een verzoek.
- **Wat de student indient:** per vaardigheid een niveau en een toelichting, met verwijzingen naar bewijsstukken en eerder behaalde evaluaties. Vaak staan er ook **beroepstaken** in het verzoek (bij 14 van de 45 assessments in juni–juli 2026). In de algemene toelichting beantwoorden sommige studenten vaste vragen, zoals "Zit je boven de 80% aanwezigheid?" en "Logboek ingevuld?".
- **Wat de coach teruggeeft:** de coach beoordeelt het zelfassessment in Portflow. Per vaardigheid kiest hij het behaalde **eindniveau** (meestal met een korte toelichting). In de **algemene toelichting** bovenaan (API: `comment` van de review, [architectuur.md](architectuur.md#portflow-api)) zet hij de totaaluitslag van het semester, het **semesteroordeel**:

  | Code | Betekenis |
  |---|---|
  | ON | Op niveau |
  | BN | Boven niveau (de student voldoet aan de volledige eisen van het volgende semester) |
  | NN | Niet op niveau |
  | NA | Niet aanwezig |

  Het semesteroordeel is **vrije tekst**; Portflow heeft er geen veld voor. In juni–juli 2026 schreven beoordelaars het op veel manieren: "Op Niveau" als eerste regel, "semester 3 OP NIVEAU", "Je hebt het gehaald met op niveau", "Resultaat is BN (Boven Niveau)", "Dit semester is nog niet op niveau", alleen "Daarmee heb je semester 2 behaald", of helemaal niets (7 van de 42 beoordelingen). De codes zelf (ON, BN, …) gebruikte bijna niemand. Let op: `ON` komt ook voor in beroepstaakcodes zoals `SW-ON` ([HBOi-beroepstaken.md](HBOi-beroepstaken.md)), dus zoeken op de code alleen is niet betrouwbaar.
- **Wie beoordeelt:** de rol van de beoordelaar in Portflow verschilt (`coach`, `teacher`, `assessor`, en één keer `student`, [API §4.14](portflow-API-reverse-engineer.md)). Neem daarom elke beoordeling die geen zelfevaluatie is.
- **Herkansing:** na "nog niet op niveau" volgen verbeterweken en een tweede zelfassessment (bij 5 van de 40 studenten in juni–juli 2026).
- **Snapshot:** na een voldoende maakt de student in Portflow een **snapshot** en levert die in via Canvas, volgens de Portflow-handleiding van de opleiding. Wat er in een snapshot staat, is nog niet uitgezocht; de API heeft er geen bekend endpoint voor.

<a id="toetsprogramma-eisen-per-semester"></a>
## Toetsprogramma: eisen per semester

Bron: *Tabel 1: Toetsprogramma – de eisen per semester* ([`screenshots/toetsprogramma-eisen-per-semester.webp`](../screenshots/toetsprogramma-eisen-per-semester.webp)).

Het toetsprogramma en de regel *semester behaald* gelden **alleen voor Open-ICT, semester 1 tot en met 7**. Niet voor HU Duaal, de master HCAI, Software Development, afstuderen of eigen sets ([spec 076](../features/076-sets-van-vaardigheden/spec.md), besloten 2026-12-15).

| Semester | Niveau opdracht | Code | Minimum niveau toetsing (LEF) | Niveau KPM | Beheersingsniveau studenten |
|---|---|---|---|---|---|
| 1 | Taak | TICT-OV1SE1-26 | 4 van 10 op 1 | Nvt | |
| 2 | Taak | TICT-OV1SE2-26 | 8 van 10 op 1 | Minimaal KPM op 1 | hbo-i niveau T |
| 3 | Probleem | TICT-OV2SE3-26 | 4 op 2, 6 op 1 | Minimaal KPM op 1 | |
| 4 | Probleem | TICT-OV2SE4-26 | 8 op 2, 2 op 1 | Minimaal KPM op 2 | hbo-i niveau P |
| 5 | Situatie | TICT-OV3SE5-26 | 3 op 3, 7 op 2 | Minimaal KPM op 2 | |
| 6 | Situatie | TICT-OV3SE6-26 (keuze, minor) | 4 op 3, 6 op 2 | Minimaal KPM op 2 | |
| 7 | Situatie | TICT-OV4SE7-26 | 5 op 3, 5 op 2 | Minimaal KPM op 2 | |
| 8 | Situatie | TICT-AFSTUD-25 | | BOKSA | hbo-i niveau S |

Het dashboard leest deze tabel voor de knop "Open-ICT-semesters toevoegen" ([spec 009](../features/009-semesters/spec.md)); houd de vorm van de tabel daarom gelijk.

Hoe de tabel te lezen is:

- **Niveau opdracht** sluit aan bij de niveautitels in LEF: taakgericht (1), probleemgericht (2), situatiegericht (3).
- **Minimum niveau toetsing** geeft per semester **hoeveel** van de tien vaardigheden op **welk** niveau moeten zijn aangetoond. De eis ligt dus niet vast per vaardigheid; de student kiest welke vaardigheden hoger uitkomen. Uitzondering: **KPM** heeft vanaf semester 2 een eigen minimum.
- "Op 2" betekent **op 2 of hoger**: een vaardigheid op niveau 3 telt ook mee voor "op 2".
- **Semester 1 en 2:** de student hoeft nog niet alle vaardigheden te evalueren. In semester 1 zijn dat er **4**, in semester 2 **8**. Vanaf semester 3 worden alle 10 vaardigheden geëvalueerd.
- De eisen gelden voor **iedereen, ongeacht de beroepsrol**.
- **Semester 8** (afstuderen) gebruikt een andere methodiek, **BOKSA**, met 5 vermogens in plaats van 10 vaardigheden ([leeruitkomsten-afstuderen.md](leeruitkomsten-afstuderen.md)). Valt voorlopig buiten deze regels; wordt later uitgewerkt.
- Niveau 4 komt in dit toetsprogramma niet voor; het hoogste gevraagde niveau is 3.

## Semester behaald

De opleiding telt **8 semesters**. Een student heeft een semester behaald als geldt:

> Voor **alle te evalueren vaardigheden** (semester 1: 4, semester 2: 8, vanaf semester 3: alle 10) zijn **minstens twee evaluaties behaald**, waarvan **minstens één op het benodigde eindniveau**.

Dit geldt ook in semester 1 en 2: elk van de 4 (of 8) geëvalueerde vaardigheden heeft minstens twee behaalde evaluaties.

Samen met het toetsprogramma (semester 1 t/m 7):

1. Bepaal per vaardigheid of er **minstens twee behaalde evaluaties** zijn. Alleen die vaardigheden tellen mee.
2. Bepaal per vaardigheid het **hoogste behaalde niveau**. Alleen het hoogste niveau telt.
3. Controleer de verdeling uit het toetsprogramma, waarbij een hoger niveau ook meetelt voor een lager niveau. Voorbeelden:
   - Semester 2 ("8 van 10 op 1"): minstens 8 vaardigheden met een hoogste niveau van 1 of hoger.
   - Semester 4 ("8 op 2, 2 op 1"): minstens 8 vaardigheden met hoogste niveau 2 of hoger, en de overige 2 met hoogste niveau 1 of hoger.
4. Controleer het minimum voor **KPM** (hoogste niveau van KPM).

### Voorbeeld

Een student in semester 3 (eis: 4 op 2, 6 op 1, KPM minimaal 1):

| | OC | KO | JKO | KPM | PL | BD | SW | FO | PH | RE |
|---|---|---|---|---|---|---|---|---|---|---|
| Weergave | `1/2` | `2/2` | `1/1` | `1/2` | `1/1` | `2/1` | `1/1` | `1/1` | `1/1` | `1/1` |
| Hoogste | 2 | 2 | 1 | 2 | 1 | 2 | 1 | 1 | 1 | 1 |

Vier vaardigheden op 2, zes op 1, KPM op 2: **behaald**.

## Weergave per vaardigheid

In de voortgangstabel (één rij per student, één kolom per vaardigheid OC … RE) staan in elke cel **alle behaalde niveaus** van die vaardigheid, **chronologisch** (eerst behaald staat links), gescheiden door `/`:

| Situatie | Weergave | Voorbeeld |
|---|---|---|
| Nog geen evaluatie behaald, semester 3 of hoger | `-/-` | |
| Nog geen evaluatie behaald, semester 1 of 2 | grijze cel | in deze semesters hoeft niet elke vaardigheid geëvalueerd te worden |
| Nog geen evaluatie behaald, semester onbekend (student bij "Nog in te delen") | grijze cel | zoals semester 1 of 2 |
| Eén evaluatie behaald | het niveau | `0` (startniveau), `1`, `2` of `3` |
| Twee evaluaties behaald | beide niveaus | eerst niveau 1, daarna niveau 2 voor Samenwerken → `1/2`; andersom → `2/1`; eerst startniveau, daarna 1 → `0/1` |
| Drie evaluaties (uitzondering) | alle drie | `1/1/2` |
| Vier evaluaties (hoge uitzondering) | alle vier | `1/1/2/2` |

- Het startniveau wordt weergegeven als `0`.
- Een openstaande evaluatie komt achteraan als `?`, bijvoorbeeld `1/?` (zie [Openstaande evaluaties](#openstaand)).
- De **kleur** van de cel hangt af van het aantal evaluaties (0, 1, 2 of meer), niet van het niveau. De kleuren staan in [design-system.md](design-system.md#niveaulabels).
- Meer dan vier evaluaties per vaardigheid komt niet voor. Mocht het toch gebeuren, dan worden ze allemaal getoond en breekt de tabel niet.

<a id="schalen"></a>
### Andere niveauschalen

Een student kiest in Portflow bij elk evaluatieverzoek een **niveauschaal**, en alle schalen in Portflow zijn voor alle studenten te kiezen. Een evaluatie op een LEF-vaardigheid kan dus een andere schaal hebben dan `Startniveau`, `1`–`4`. Dat hoort Portflow op te lossen; het dashboard gaat er zo mee om ([spec 076](../features/076-sets-van-vaardigheden/spec.md), F13):

| Schaal in Portflow (gezien 2026-12-16, alle gedeelde portfolio's) | In de cel |
|---|---|
| `Startniveau`, `1`–`4` en `1`–`4` | het getal, zoals hierboven |
| `1`–`5` | het getal; `5` telt als niveau 5 |
| `Gestart`, `In ontwikkeling`, `Nog niet op niveau`, `Op niveau`, `Boven niveau` (ook `N/A`, `Op weg`) | de afkorting uit de meegeleverde sets (`G`, `IO`, `NON`, `ON`, `BN`), ook bij een Open-ICT-student; `N/A` zoals het is, `Op weg` als `O…` |
| `Niet voldaan`, `Voldaan` | `N…`, `V…` |
| kleuren (`🔵🔵` … `🟡🟡`) | zoals ze zijn |

- Een naam zonder bekende afkorting wordt de eerste letter met `…`; korte labels (tot drie tekens) en getallen blijven zoals ze zijn. De volledige naam staat in de tooltip en op de studentpagina.
- Een niveau met een naam telt niet mee voor [Semester behaald](#semester-behaald): de eisen gaan over LEF-niveaus (getallen).
- **Beoordelen:** het formulier biedt de niveaus van de schaal van **dat verzoek**, van laag naar hoog. Portflow geeft sommige schalen van hoog naar laag; het dashboard draait die om.

<a id="peilmomenten"></a>
### Weergave met peilmomenten (HCAI)

Kiest de gebruiker in Instellingen het kleurschema **HCAI: peilmomenten** ([spec 044](../features/044-kleurschema-niveaulabels/spec.md)), dan toont een cel per **peilmoment** één plek, elk in de kleur van dat peilmoment ([design-system.md](design-system.md#niveaulabels)):

- De peilmomenten zijn per vaardigheid de beoordelingen in de semesterperiode op volgorde van datum: de eerste is peilmoment 1, de tweede peilmoment 2, enzovoort. Een uitgesloten beoordelaar en een verzoek dat nog niet als geheel is beoordeeld tellen niet als peilmoment (zoals bij [Welke evaluaties tellen](#welke-evaluaties-tellen)); een beoordeling **zonder niveau** wel.
- Een plek toont het niveau, of `–` bij een beoordeling zonder niveau (bij HCAI: startniveau, 1 of 2, met feedback in de toelichting).
- Er zijn altijd minstens **drie** plekken; een peilmoment dat nog niet is geweest, is een lege grijze plek. Een vierde (of later) peilmoment krijgt een vierde plek.
- Een openstaande evaluatie staat op de eerstvolgende plek, als `?` in blauw (bij een collega: paars, [spec 046](../features/046-ingediend-bij-collega/spec.md)).
- Dit is alleen een **weergave**: wat meetelt voor "semester behaald", de signalen en de filters blijft zoals hierboven (een beoordeling zonder niveau telt niet mee).

<a id="afstuderen"></a>
### Weergave bij afstuderen (vijf vermogens)

Voor studenten met de set **Afstuderen Open-ICT** ([spec 076](../features/076-sets-van-vaardigheden/spec.md); vermogens, niveaus en peilmomenten in [leeruitkomsten-afstuderen.md](leeruitkomsten-afstuderen.md#portflow)) toont een cel altijd per **peilmoment** één plek, los van het kleurschema in Instellingen. Besloten 2026-12-15.

- Een plek toont het niveau **afgekort**:

  | Niveau | Afkorting |
  |---|---|
  | Gestart | `G` |
  | In ontwikkeling | `IO` |
  | Nog niet op niveau | `NON` |
  | Op niveau | `ON` |
  | Boven niveau | `BN` |

  Portflow geeft per evaluatieverzoek een eigen niveauset ([leeruitkomsten-afstuderen.md](leeruitkomsten-afstuderen.md#portflow)). Een niveau dat de set niet kent, wordt afgekort zoals bij [Andere niveauschalen](#schalen) ([spec 076](../features/076-sets-van-vaardigheden/spec.md), F12).
- Een peilmoment is één **evaluatieverzoek** (in Portflow "Peilmoment 1", "Peilmoment 2", …), niet één beoordeling: de beoordelingen van de examinator en de tweede examinator bij hetzelfde verzoek horen bij dezelfde plek. De verzoeken staan op volgorde van datum.
- Geven de examinator en de tweede examinator bij één peilmoment een **ander niveau**, dan toont de plek **beide**, op volgorde van indienen, gescheiden door `·`: `IO·ON`. Geven ze hetzelfde niveau, dan staat het er één keer (`ON`). Besloten 2026-12-15 ([spec 076](../features/076-sets-van-vaardigheden/spec.md), V15).
- Er zijn altijd minstens **drie** plekken; een peilmoment dat nog niet is geweest, is een lege grijze plek. Een openstaande evaluatie staat op de eerstvolgende plek als `?`, zoals bij HCAI.
- De zelfevaluatie van de student telt niet mee, zoals overal ([Welke evaluaties tellen](#welke-evaluaties-tellen)).
- Het toetsprogramma en *semester behaald* gelden niet voor afstuderen ([Toetsprogramma](#toetsprogramma-eisen-per-semester)).

<a id="signalen"></a>
## Signalen: lege vaardigheden

Overgenomen uit de console-app. Alleen voor studenten in **semester 3 en hoger** (in semester 1 en 2, en zonder bekend semester, blijven lege cellen grijs en zijn er geen signalen). Per student, kijkend naar vaardigheden zonder behaalde evaluatie:

Doel: de coach ziet snel welke studenten aangespoord moeten worden. Een signaal geldt voor de student als geheel. Het wordt niet als label getoond (sinds 2026-11-10), maar bepaalt het filter **"Aan te sporen"**. De cellen houden hun gewone kleur.

| Situatie | Signaal |
|---|---|
| Alle vier productvaardigheden (OC, KO, JKO, KPM) leeg | rood label **"Product nog leeg"** |
| Alle zes sociale en persoonsvormende vaardigheden (PL … RE) leeg | oranje label **"Coach nog leeg"** |
| Vier of vijf van die zes leeg | geel label **"Coach nog leeg"** |

Een `?` telt niet als gevuld. Het filter **"Aan te sporen"** toont alleen studenten met minstens één signaal.

## Open vragen

- [x] **Verdeling lezen:** een vaardigheid op niveau 3 telt mee voor "op 2".
- [x] **Welke evaluatie telt:** het hoogste behaalde niveau.
- [x] **Semester 1 en 2:** alleen 4 respectievelijk 8 vaardigheden worden geëvalueerd.
- [x] **Beroepsrol:** de eisen gelden voor iedereen, ongeacht de beroepsrol.
- [x] **Semester 1 en 2, twee evaluaties:** ja, ook dan minstens twee behaalde evaluaties per geëvalueerde vaardigheid.
- [x] **Semester 1 en 2, weergave:** grijs of leeg in plaats van `-/-`.
- [x] **Volgorde:** chronologisch.
- [x] **Meer dan twee evaluaties:** mogelijk; alle tonen. Drie is een uitzondering, vier een hoge uitzondering, meer komt niet voor.
- [ ] **Semester 8 / BOKSA:** 5 vermogens in plaats van 10 vaardigheden ([leeruitkomsten-afstuderen.md](leeruitkomsten-afstuderen.md)). Hoe het dashboard ermee omgaat: [spec 076](../features/076-sets-van-vaardigheden/spec.md).
- [x] **Grijs of leeg:** grijs.
- [x] **Niet behaald:** bestaat niet; een evaluatie levert altijd een niveau op.
- [x] **Startniveau:** evaluatie gedaan, niveau nog geen 1. Wordt bewaard, telt mee als evaluatie en wordt weergegeven als `0` (bijvoorbeeld `0/2`, hoogste niveau 2).
- [x] **Semester van de student:** komt niet uit Portflow, maar wordt in het dashboard bijgehouden (zie [gegevensmodel.md](gegevensmodel.md)).
- [x] **Bron evaluaties:** ja; per vaardigheid via de feedback items in Portflow (vaardigheid, niveau, datum, beoordelaar). Zie [architectuur.md](architectuur.md#portflow-api).
- [x] **Semesterregel uit de console-app** (met beroepstaken, en voor semester 3 "2 op 2"): vervalt. Alleen het toetsprogramma hierboven geldt.
- [x] **Periode:** alleen evaluaties binnen de semesterperiode tellen.
- [x] **Wie telt als beoordelaar:** alleen namen uit de lijst met coaches en gildemeesters; andere worden verborgen.
- [x] **Signalen in semester 1 en 2:** niet; alleen vanaf semester 3.
- [x] **Semester onbekend:** een lege cel is grijs, zoals bij semester 1 en 2, en er zijn geen signalen.
- [x] **Signalen en celkleur:** signalen zijn labels bij de naam; de celkleur blijft het aantal evaluaties tonen.
