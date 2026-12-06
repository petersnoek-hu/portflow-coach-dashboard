# 055 – Evaluatie invullen op de evaluatiepagina

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-06

## Doel

Als **coach** of **gildemeester** wil ik een evaluatieverzoek op de evaluatiepagina niet alleen voorbereiden, maar ook **invullen**: links lees ik de uitleg van de student en bekijk ik zijn bestanden, rechts ken ik per vaardigheid een niveau toe en schrijf ik mijn toelichting. Zo hoef ik niet heen en weer tussen het dashboard en Portflow.

Herindeling van de evaluatiepagina uit [spec 039](../039-evaluatie-voorbereiden/spec.md). De lijst met evaluaties (pagina Evaluaties, [spec 029](../029-tijdlijn-evaluaties/spec.md), [spec 030](../030-te-beoordelen/spec.md)) verandert niet.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Invullen kan alleen bij een open verzoek **aan de gebruiker** ([spec 046](../046-ingediend-bij-collega/spec.md)). Bij een verzoek aan een collega of een al beoordeeld verzoek toont het rechterdeel alleen de gegeven niveaus en toelichtingen (F11).

## Betrokken begrippen

- Evaluatieverzoek, zelfevaluatie, beoordeling: [begrippen.md](../../docs/begrippen.md)
- Vaardigheden OC … RE, wie beoordeelt: [vaardigheden-openict.md](../../docs/vaardigheden-openict.md)
- Niveaus `0` … `4`: [voortgangsregels.md](../../docs/voortgangsregels.md)
- Bestanden bekijken: [spec 038](../038-bestanden-bekijken/spec.md)

## Functionele eisen

- [x] **F1 – Twee kolommen over de hele breedte.** Direct onder de bovenbalk is de pagina verdeeld in een **linkerdeel van ongeveer 70%** en een **rechterdeel van ongeveer 30%**. De pagina gebruikt de hele breedte van het venster (geen maximale breedte) en de twee delen vullen de hoogte tot onderaan het venster; elk deel **scrolt apart** (overflow-y). Op een smal scherm staat het rechterdeel onder het linkerdeel en scrolt de pagina gewoon. *Gewijzigd 2026-12-06 op verzoek van de gebruiker.* Er staat **geen kaart met het verzoek** boven (avatar, titel, ingediend, wachttijd, vaardigheden): het kruimelpad noemt de student (met link) en de titel, de vaardigheden staan links en rechts (weggehaald 2026-12-06 op verzoek van de gebruiker, voor een rustiger scherm). Verversen haalt deze student nog steeds als eerste op (spec 039 F14, spec 041 F3).
  - *Acceptatie:* op een scherm van 2560 px breed loopt de pagina tot de rechterrand; scrollen in het linkerdeel laat het rechterdeel staan, en andersom.
- [x] **F2 – Links: tabbladen.** Bovenaan het linkerdeel staat een rij knoppen: **Uitleg**, **AI-advies**, een scheidingslijn, en daarna één knop per bewijsstuk dat de student noemt (vermelding "@naam" in de toelichting, de algemene toelichting of een zelfevaluatie), in de volgorde waarin ze voor het eerst genoemd worden. Eén knop is actief; standaard is dat Uitleg.
  - *Acceptatie:* een verzoek met "@Onderzoek.docx" en "@Poster.png" in de zelfevaluatie toont de knoppen "Uitleg", "AI-advies" | "Onderzoek.docx", "Poster.png".
- [x] **F3 – Uitleg.** Onder de knop Uitleg staan de toelichting bij het verzoek en de algemene toelichting (spec 039 F5, spec 037 F9), en per gevraagde vaardigheid de zelfevaluatie met het gevraagde niveau. Een klik op een vermelding in de tekst opent het tabblad van dat bewijsstuk.
  - *Acceptatie:* een klik op de link "@Onderzoek.docx" in de zelfevaluatie maakt het tabblad "Onderzoek.docx" actief; er gaat geen zijpaneel open.
- [x] **F4 – Bewijsstuk bekijken.** Het tabblad van een bewijsstuk toont in het linkerdeel hetzelfde als het zijpaneel nu ([spec 036](../036-bewijsstuk-lezen/spec.md), [spec 038](../038-bestanden-bekijken/spec.md)): de tekst of het bestand (pdf, afbeelding, video) met **Groot bekijken** en **Downloaden**, en de feedbackvragen erop. Het wordt pas opgehaald als je het tabblad voor het eerst opent.
  - *Acceptatie:* tabblad "Onderzoek.docx" toont het document als pdf; terug naar Uitleg en weer terug haalt het niet opnieuw op.
- [x] **F4a – AI-advies.** Het tabblad AI-advies bevat het hele blok van [spec 040](../040-ai-advies-niveau/spec.md) zoals het nu is, met zijn eigen "Jouw oordeel"; het staat los van het rechterdeel (gekozen 2026-12-06). Komt de pagina terug na een actie van het advies (adres eindigt op `#ai-advies`), dan is dat tabblad actief.
  - *Acceptatie:* na "AI-advies vragen" staat het tabblad AI-advies open met de voortgang.
- [x] **F5 – Rechts: niveau per vaardigheid.** Per gevraagde vaardigheid (OC … RE) staan de code en de naam, het niveau dat de student vraagt en de niveaus `0` … `4` **verticaal onder elkaar**. Elk niveau toont "**N · titel**" (de titel van dat niveau in LEF; bij `0` "Startniveau"). Het gekozen niveau toont daaronder ook de **omschrijving**: de LEF-tekst van dat niveau, letterlijk uit [vaardigheden-niveaus-LEF.md](../../docs/vaardigheden-niveaus-LEF.md). *Gewijzigd 2026-12-06 op verzoek van de gebruiker; eerst stonden de niveaus naast elkaar.*
  - *Acceptatie:* bij KO staan vijf regels onder elkaar, "0 · Startniveau" tot "4 · …"; je klikt op 2 → onder "2 · <titel>" staat de LEF-tekst van KO niveau 2; je klikt op 3 → die van niveau 3, en die van 2 is weg.
- [x] **F6 – Rechts: toelichting.** Per vaardigheid een tekstvak voor je toelichting. Geen algemene toelichting (weggehaald 2026-12-06 op verzoek van de gebruiker).
  - *Acceptatie:* bij een verzoek met OC en KO staan twee tekstvakken: OC en KO.
- [x] **F7 – Wie beoordeelt.** Bij elke vaardigheid staat wie hem beoordeelt (coach of gildemeester, [vaardigheden-openict.md](../../docs/vaardigheden-openict.md)). Alle gevraagde vaardigheden zijn in te vullen (gekozen 2026-12-06, de gebruiker had geen voorkeur).
  - *Acceptatie:* bij PL staat "gildemeester beoordeelt" en PL is in te vullen.
- [x] **F8 – Concept bewaren.** Wat je invult, wordt lokaal bewaard terwijl je typt ("Concept bewaard"). Kom je terug op de pagina (bijvoorbeeld via Te beoordelen), dan staat het er nog. **Alles verwijderen** ([spec 014](../014-alles-verwijderen/spec.md)) wist de concepten.
  - *Acceptatie:* je kiest niveau 2 en typt een zin, gaat naar Evaluaties en weer terug → niveau 2 en de zin staan er nog.
- [x] **F9 – Kopiëren.** Het dashboard verstuurt niets naar Portflow. Bij elke toelichting staat een knop **Kopiëren**, zodat je de tekst in Portflow kunt plakken.
  - *Acceptatie:* Kopiëren bij OC zet de tekst van OC op het klembord en toont kort "Gekopieerd".
- [x] **F10 – Weg van deze pagina.** Niet meer op de evaluatiepagina: de knoppen **Vorige / Volgende** (spec 039 F13, weggehaald 2026-12-06 op verzoek van de gebruiker), **Stand van zaken** met de weekgrafiek (spec 039 F2, F3), de tijdlijn **Bewijsstukken per vaardigheid** (F7), en per vaardigheid de lijsten bewijsstukken, eerdere evaluaties en feedbackvragen (F8, F11, F12). De LEF-tekst (F10) staat nu rechts (F5). Stand van zaken en de bewijsstukken staan op de studentpagina ([spec 032](../032-studentpagina/spec.md)), bereikbaar via de naam van de student.
  - *Acceptatie:* de evaluatiepagina bevat geen voortgangstabel, weekgrafiek of bewijsstukkentijdlijn meer.
- [x] **F11 – Alleen lezen bij een ander of na beoordelen.** Is het verzoek niet (meer) open aan de gebruiker (aan een collega, of al beoordeeld), dan is het rechterdeel niet in te vullen. Het toont per vaardigheid het gegeven niveau en de toelichting van de beoordelaar; is er nog niets gegeven, dan staat er "Nog niet beoordeeld".
  - *Acceptatie:* een beoordeeld verzoek toont rechts bij OC "niveau 2" met de tekst van de coach, zonder keuzes of tekstvakken.

### Buiten scope

- Versturen naar Portflow: het dashboard blijft alleen lezen ([architectuur.md](../../docs/architectuur.md); gekozen 2026-12-06).
- De pagina Evaluaties (lijst en Te beoordelen).
- Bewijsstukken die de student niet noemt (die staan op de studentpagina).

## Schermen

Schets (nog geen ontwerp in `design/`):

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Evaluaties › Lotte de Vries › PL & BD 2e evaluatie   (bovenbalk)                     │
├───────────────────────────────────────────────────────────┬──────────────────────────┤
│ [Uitleg] [AI-advies] │ [Onderzoek.docx] [Poster.png]      │ Jouw beoordeling         │
│ ───────────────────────────────────────────────────────── │                          │
│ Toelichting van de student                              ▲ │ PL Plannen · vraagt 2  ▲ │
│  … tekst met @Onderzoek.docx …                          █ │  ○ 0 · Startniveau     █ │
│                                                         █ │  ○ 1 · <titel>         █ │
│ PL · vraagt 2 · zelfevaluatie                           │ │  ● 2 · <titel>         │ │
│  … tekst …                                              │ │    <LEF-omschrijving>  │ │
│ BD · vraagt 1 · zelfevaluatie                           │ │  ○ 3 · <titel>         │ │
│  … tekst …                                              │ │  ○ 4 · <titel>         │ │
│                                                         │ │  ┌──────────────────┐  │ │
│                     (scrolt apart)                      │ │  │ toelichting …    │  │ │
│                                                         ▼ │  └────────[Kopiëren]┘  ▼ │
└───────────────────────────────────────────────────────────┴──────────────────────────┘
```

## Data

- **Concept:** nieuwe lokale tabel `review_drafts` (verzoek, vaardigheid, niveau, tekst, bijgewerkt), los van `ai_judgment` (spec 040). Geen nieuwe Portflow-aanroepen.
- **Bestanden:** zoals spec 038 (`preview-url`), bij het openen van de knop.
- **Privacy:** concepten blijven lokaal; "Alles verwijderen" wist ze.

## Technische eisen

- Hergebruik de bestandsweergave van spec 038, `lef.py` en `evidence.safe_html`.
- Bij het bouwen spec 039 bijwerken (F2, F3, F7, F8, F10–F12 verplaatst of vervallen).
- Tests met verzonnen namen.

## Open vragen

- [x] 1. Versturen naar Portflow? Nee, alleen lokaal (F9).
- [x] 2. Wat gaat weg? Alles behalve de uitleg; LEF-tekst rechts (F5, F10).
- [x] 3. Bestandenviewer: rij knoppen bovenaan met Uitleg + genoemde bestanden (F2–F4).
- [x] 4. Rechterdeel: niveau + toelichting per vaardigheid (de algemene toelichting is later weggehaald), LEF-tekst bij het gekozen niveau, vaardigheden van de ander grijs (F5–F7).
- [x] 5. Verzoek aan een collega of al beoordeeld: alleen de gegeven niveaus en toelichtingen tonen (F11).
- [x] 6. AI-advies: een eigen tabblad naast Uitleg, met alles van spec 040 erin; los van het rechterdeel (F2, F4a).
- [x] 7. Vaardigheden van de andere rol: allemaal invulbaar (F7).

## Logboek

- 2026-12-06 – spec aangemaakt op verzoek van de gebruiker, met een voorstel en open vragen
- 2026-12-06 – vragen 1–4 beantwoord door de gebruiker; eisen F1–F10 uitgewerkt
- 2026-12-06 – vragen 5–7 beantwoord: alleen lezen bij een ander of na beoordelen (F11), AI-advies als eigen tabblad (F4a), alle vaardigheden invulbaar (F7); status uitgewerkt
- 2026-12-06 – gebouwd: `evaluation_page.html` in twee delen (`.evaluation-work`, 7 : 3; onder 1100 px onder elkaar). Links tabbladen Uitleg, AI-advies (het blok van spec 040 ongewijzigd) en per genoemd bewijsstuk (`evaluation_page.mentions_in_order`; de inhoud is het zijpaneel-fragment van `/studenten/<id>/bewijsstuk`, opgehaald bij het eerste openen); een vermelding in de uitleg opent het tabblad in plaats van het zijpaneel, `#ai-advies` opent het AI-tabblad. Rechts per vaardigheid niveau 0–4 met de LEF-tekst van het gekozen niveau (open), toelichting met Kopiëren, en een algemene toelichting. Concept in de nieuwe tabel `review_drafts` (`review_drafts.py`), bewaard terwijl je typt (`POST /evaluaties/<id>/concept`, ook zonder JavaScript met de knop "Concept bewaren", en bij het verlaten van de pagina); alleen bij een open verzoek aan de gebruiker, anders alleen lezen met de gegeven niveaus en toelichtingen (F11, de route weigert met 409). Stand van zaken, weekgrafiek, bewijsstukkentijdlijn en de lijsten per vaardigheid zijn weg; de bewijsstukken worden nog wel op de achtergrond opgehaald voor het AI-advies (`data-silent`). Tests in `tests/test_evaluation_page.py`; volledige suite groen. In Chrome bekeken met verzonnen gegevens (breed en smal); de tabbladen, het klikken op een vermelding, het automatisch bewaren en Kopiëren zijn niet met de hand in de browser geprobeerd. Status klaar
- 2026-12-06 – gewijzigd op verzoek van de gebruiker: hele breedte met twee apart scrollende delen (F1), niveaus verticaal met titel en bij het gekozen niveau de omschrijving (F5), algemene toelichting rechts weg (F6, F11), Vorige/Volgende weg (F10). Status in bouw
- 2026-12-06 – gebouwd: `.content` zonder maximale breedte en zo hoog als het venster op deze pagina (`.content:has(> .evaluation-work)`), beide delen met `overflow-y: auto`, de tabbladenrij blijft bovenaan staan; onder 1100 px weer gewone pagina. Niveaus als lijst `.level-row` ("N · titel" uit `lef.py`, 0 = Startniveau); de omschrijving van het gekozen niveau toont CSS (`:has(input:checked)`), het JavaScript daarvoor is weg. Algemene toelichting weg uit formulier, concept (`review_drafts.from_form`) en alleen-lezenweergave; Vorige/Volgende weg uit template en `evaluation_page.build`. In Chrome bekeken op 1440 en 2560 px met verzonnen gegevens. Status klaar
- 2026-12-06 – op verzoek van de gebruiker de kaart met het verzoek boven de twee delen weggehaald (F1). Daarbij gevonden en hersteld: sinds het weghalen van de voortgangstabel gaf de pagina zijn student niet meer door aan Verversen (die zocht de rij in de tabel), zodat deze student niet meer als eerste werd opgehaald; nu staat `data-refresh-student` op `.evaluation-work` en leest `app.js` dat. Een verzoek zonder vaardigheden toont de reden (spec 041 F10) nu rechts. Gerelateerde tests groen
