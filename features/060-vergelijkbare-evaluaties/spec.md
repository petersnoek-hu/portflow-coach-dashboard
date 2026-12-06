# 060 – Vergelijkbare eerdere evaluaties (embeddings)

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-06

## Doel

Als **coach** of **gildemeester** wil ik bij een evaluatieverzoek de evaluaties zien die ik eerder **zelf** heb beoordeeld en die er het meest op lijken, met het niveau en de toelichting die ik toen gaf. Zo beoordeel ik consistenter: vergelijkbaar werk krijgt een vergelijkbaar oordeel.

Het dashboard zet de teksten van eerder beoordeelde evaluaties om naar vectoren (embeddings) met een lokaal model in Ollama, en bewaart die in de lokale database. "Lijkt op" betekent: de vectoren liggen dicht bij elkaar. Dat zegt iets over het **onderwerp** van de tekst, niet over de kwaliteit; het niveau komt altijd uit het oordeel dat de gebruiker toen gaf, en de LEF-teksten blijven de maatstaf.

Bouwt voort op de evaluatiepagina ([spec 039](../039-evaluatie-voorbereiden/spec.md)) en het AI-advies ([spec 040](../040-ai-advies-niveau/spec.md)).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil: iedereen ziet alleen zijn eigen eerdere beoordelingen.

## Betrokken begrippen

- Evaluatieverzoek, zelfevaluatie, bewijsstuk, beoordeling: [begrippen.md](../../docs/begrippen.md)
- Vaardigheden en niveaus: [vaardigheden-openict.md](../../docs/vaardigheden-openict.md), [vaardigheden-niveaus-LEF.md](../../docs/vaardigheden-niveaus-LEF.md)
- Namen verbergen: [spec 033](../033-namen-verbergen/spec.md)

## Wat wordt er ge-embed (vastgesteld)

- **Alleen evaluaties die de gebruiker zelf heeft beoordeeld:** beoordelingen (`kind = 'assessed'`) waarvan de beoordelaar de Portflow-gebruiker van het dashboard is. Andermans beoordelingen en verzoeken zonder beoordeling van de gebruiker worden niet bewaard.
- **Geen eindassessments** (gebruiker, 2026-12-06). Een eindassessment is een verzoek met alle tien vaardigheden ([begrippen.md](../../docs/begrippen.md)). Het is geen vergelijkbaar werk voor één vaardigheid en wordt dus niet ge-embed, ook niet als het nog open staat. Of alle tien er zijn, telt het dashboard over alle regels van het verzoek: die van de student en van elke beoordelaar. Zo herkent ook een coach die maar een deel beoordeelt het assessment. Eerder ge-embedde eindassessments tellen niet meer mee als vergelijkbaar werk en verdwijnen bij de volgende volledige ronde. Op de pagina van een eindassessment staat geen tabblad Vergelijkbaar.
- Per beoordeelde vaardigheid: de zelfevaluatie van de student, de tekst van de bewijsstukken en de toelichting van de gebruiker, met als metadata student, vaardigheid, niveau, datum en evaluatieverzoek.
- **Bewijsstukken gaan mee**, elk met de relatie tot het evaluatieverzoek en de vaardigheid(en) waar het bij hoort (beslist 2026-11-24).
- **Terugkijken:** alle eigen beoordelingen die lokaal staan, zonder datumgrens (beslist 2026-11-24).
- Een nieuw, nog niet beoordeeld verzoek wordt **tijdelijk bewaard**, gemarkeerd als "nog niet beoordeeld" (beslist 2026-11-24, vraag 3B). Beoordeelt de gebruiker het, dan wordt het een eigen beoordeling zonder opnieuw te embedden. Beoordeelt iemand anders het, of wordt het afgewezen, dan worden de embeddings gewist. Een niet-beoordeeld verzoek telt nooit mee als vergelijkbaar werk.

## Mogelijke use cases

Gekozen door de gebruiker (2026-11-24): **eerste versie** U1, U2, U3, U6, U7 en U8; **later** U5; **vervalt** U4. De gekozen use cases staan hieronder als functionele eisen.

- **U1 – Vergelijkbare eerdere evaluaties.** Op de evaluatiepagina staan de 3–5 eerdere eigen beoordelingen van **dezelfde vaardigheid** die het meest lijken op dit verzoek, met student (verborgen als "Namen verbergen" aan staat), datum, jouw niveau, jouw toelichting en een link naar die evaluatie.
- **U2 – Niveauverdeling van de buren.** Bij U1 een korte samenvatting: "van de 5 meest vergelijkbare kreeg je er 3 niveau 2 en 2 niveau 3". Een tweede blik, geen voorstel.
- **U3 – RAG in het AI-advies.** De vergelijkbare eigen beoordelingen gaan mee naar het model van spec 040 als voorbeelden van hoe deze beoordelaar eerder oordeelde, naast de LEF-teksten.
- ~~**U4 – Consistentie bewaken.**~~ *Vervalt (gebruiker, 2026-11-24).* Een overzicht van paren eigen beoordelingen die sterk op elkaar lijken maar een verschillend niveau kregen. Dit is kalibratie voor jezelf, bijvoorbeeld als voorbereiding op een kalibratiesessie.
- **U5 – Zoeken in je eigen beoordelingen** *(later)*. Je zoekt in vrije tekst, in het Nederlands of het Engels ("CI/CD-pipeline", "stakeholder interview"), en ziet de eerdere evaluaties waarin het onderwerp speelde.
- **U6 – Eerdere feedback teruglezen.** Bij het schrijven van je toelichting zie je hoe je eerder feedback formuleerde bij vergelijkbaar werk, als inspiratie en niet om te kopiëren.
- **U7 – Ontwikkeling van één student.** Je vergelijkt het nieuwe verzoek met eerdere beoordelingen van dezelfde student: wat is nieuw, en lijkt een bewijsstuk sterk op eerder ingeleverd werk?
- **U8 – Terugkerende thema's in een groep.** Je ziet clusters in "nog te laten zien" of in je toelichtingen per vaardigheid, bijvoorbeeld waar veel studenten op PL tegenaan lopen.

## Functionele eisen (eerste versie)

Acceptatiecriteria zijn een eerste voorstel; ze worden scherper met het ontwerp.

- [x] **F1 – Eenmalig alles ophalen en embedden.** Bij de eerste keer haalt het dashboard voor álle eigen beoordelingen die lokaal staan de ontbrekende gegevens uit Portflow op (zelfevaluaties en bewijsstukken met hun bestanden) en maakt daar embeddings van. Dit loopt op de achtergrond, met voortgang ("312 van 800 bewijsstukken") en stoppen; na een onderbreking gaat het verder waar het was.
  - *Acceptatie:* gegeven 3 eigen beoordelingen met samen 7 bewijsstukken, wanneer het ophalen klaar is, dan staan er embeddings van 3 zelfevaluaties, 3 toelichtingen en alle stukken van de 7 bewijsstukken, elk met verzoek, vaardigheid, student en niveau; beoordelingen van anderen staan er niet in.
- [x] **F2 – Bijhouden.** Na elke ophaalronde worden alleen nieuwe of gewijzigde eigen beoordelingen ge-embed.
  - *Acceptatie:* een tweede ronde zonder nieuwe beoordelingen maakt geen nieuwe embeddings.
- [x] **F3 – Vergelijkbare eerdere evaluaties (U1).** Op de evaluatiepagina staan per gevraagde vaardigheid de 5 meest vergelijkbare eigen beoordelingen van die vaardigheid, met student (verborgen bij "Namen verbergen"), datum, jouw niveau, het begin van je toelichting en een link.
  - *Acceptatie:* gegeven eigen beoordelingen voor PL en BD, dan staan bij een PL-verzoek alleen PL-beoordelingen, de meest gelijkende bovenaan.
- [x] **F4 – Niveauverdeling (U2).** Boven die lijst staat hoe de niveaus verdeeld zijn ("van de 5 meest vergelijkbare: 3× niveau 2, 2× niveau 3"). Geen voorstel voor een niveau.
- [x] ~~**F5 – In het AI-advies (U3).**~~ *(vervallen door [spec 061](../061-ai-overzicht/spec.md), F8)* De vergelijkbare eigen beoordelingen gaan mee naar het model van spec 040, als voorbeelden van eerdere oordelen, met de LEF-teksten als maatstaf. Ze staan in "Wat gaat er naar het model?".
  - *Acceptatie:* het overzicht van wat er meegaat noemt het aantal vergelijkbare beoordelingen; de prompt bevat hun niveau en toelichting met vervangen namen.
- [x] ~~**F6 – Eerdere feedback teruglezen (U6).**~~ *(vervallen door [spec 061](../061-ai-overzicht/spec.md), F8: het blok "Jouw oordeel" bestaat niet meer)* Bij "Jouw oordeel" (spec 040, F24) kun je per vaardigheid je toelichtingen bij vergelijkbaar werk openklappen (ingeklapt; niveau, datum, toelichting).
  - *Acceptatie:* openklappen toont dezelfde beoordelingen als F3, met de hele toelichting; er wordt niets automatisch in je eigen toelichting gezet.
- [x] **F7 – Ontwikkeling van één student (U7).** Op de evaluatiepagina staan bij de vaardigheid de eerdere eigen beoordelingen van dezelfde student voor die vaardigheid ("Eerder bij deze student (door jou)"), op datum. Een bewijsstuk dat sterk lijkt op een eerder ingeleverd bewijsstuk krijgt een vermelding ("lijkt op … bij de evaluatie van 12-03-2026").
  - *Acceptatie:* gegeven een bewijsstuk met (vrijwel) dezelfde tekst als een eerder beoordeeld bewijsstuk van dezelfde student, dan staat die vermelding erbij; bij een ander onderwerp niet.
- [x] **F8 – Terugkerende thema's (U8).** Bij elke vaardigheid op de evaluatiepagina een ingeklapt blok met groepen (clusters) in je toelichtingen bij die vaardigheid. Elk thema heeft een korte naam, gemaakt door het lokale taalmodel (Ollama, het model van spec 040), en het aantal beoordelingen; uitklappen toont die beoordelingen. De thema's worden op de achtergrond opnieuw gemaakt na F1/F2, niet bij elk openen van de pagina.
  - *Acceptatie:* gegeven minstens 10 eigen beoordelingen van PL, dan staan bij een PL-verzoek 2 of meer thema's met naam en aantal; samen bevatten ze alle PL-beoordelingen; met minder dan 10 staat er "Nog te weinig beoordelingen voor thema's".
- [x] **F9 – Instellen (wizard).** In "AI-advies instellen" (spec 040) komt een aparte kaart **Embeddingmodel (Ollama)**, los van het taalmodel: model kiezen (`bge-m3` aangeraden), controleren of het in Ollama staat, downloaden met voortgang, en de knop "Alles ophalen en embedden" met de stand (aantallen, laatst bijgewerkt) en de voortgang van F1.
  - *Acceptatie:* zonder embeddingmodel staat er "Model downloaden"; na het downloaden "staat in Ollama"; tijdens F1 is de voortgang en een stopknop te zien.
- [x] **F10 – Nog niet beschikbaar.** Zolang er geen embeddings zijn, staat er op de evaluatiepagina op de plek van F3, F7 en F8 één regel met een link naar de kaart van F9; F5 en F6 laten dan niets zien en het advies werkt zoals in spec 040.
- [x] **F11 – Taalmodel en embeddingmodel uit elkaar.** In AI-advies instellen staan bovenaan de twee soorten model naast elkaar (taalmodel: schrijft het advies; embeddingmodel: vindt vergelijkbaar werk, schrijft niets), elk met een eigen label in de kop van zijn kaart. Bij het taalmodel (wizard stap 3, Standaardmodel in Instellingen, de keuze op de evaluatiepagina) staan alleen taalmodellen; een embeddingmodel in Ollama wordt daar apart genoemd met een verwijzing naar de kaart Embeddingmodel, en kan niet als standaardmodel worden opgeslagen. Bij Embeddingmodel staan de voorgestelde modellen en de embeddingmodellen die al in Ollama staan. Herkennen: Ollama meldt `embedding` zonder `completion`; zegt Ollama niets, dan beslissen de naam (bijvoorbeeld `embed`, `bge-`) en de modelfamilie (`bert`).
  - *Acceptatie:* met `gemma4:12b-it-qat` en `bge-m3` in Ollama staat `bge-m3` niet bij het taalmodel en niet op de evaluatiepagina, wel bij Embeddingmodel; opslaan van `bge-m3` als standaardmodel lukt niet.

### Buiten scope

- Evaluaties van andere beoordelaars embedden.
- Consistentie bewaken (U4).
- Zoeken in vrije tekst (U5): later, eigen eis of spec.
- Een niveau afleiden uit de positie in de vectorruimte; het niveau komt altijd uit een eerder oordeel van de gebruiker.
- Embeddings delen tussen laptops of gebruikers.

## Schermen

Schets in tekst: [design/schets.md](design/schets.md). Alles staat op de evaluatiepagina ([spec 039](../039-evaluatie-voorbereiden/spec.md)), bij de kaart van de vaardigheid.

| Scherm | Bestand | Opmerking |
|---|---|---|
| Kaart per vaardigheid op de evaluatiepagina | `design/schets.md` §1 | F3, F4, F7 (lijst en "lijkt op" bij bewijsstukken), F8 (ingeklapt) |
| "Jouw oordeel" in Advies (AI) | `design/schets.md` §2 | F5, F6 |
| AI-advies instellen › Embeddingmodel | `design/schets.md` §3 | F1, F9 |

## Data

- **Bron:** de lokale kopie van Portflow-gegevens (tabel `evaluations`, bewijsstukken van spec 034/036/038); geen nieuwe endpoints verwacht.
- **Verversen:** nieuwe eigen beoordelingen worden na het ophalen ge-embed, alleen wat nieuw of gewijzigd is.
- **Privacy:** alles blijft op de laptop (Ollama en SQLite). Namen worden vervangen vóór het embedden, zoals bij het AI-advies. "Alles verwijderen" ([spec 014](../014-alles-verwijderen/spec.md)) en het verwijderen van een student wissen ook de embeddings; **reservekopieën nemen de embeddings mee** (beslist 2026-11-24, vraag 5), zodat er na terugzetten niets opnieuw berekend hoeft te worden; reken op ongeveer 40–100 MB extra per kopie.

## Technische eisen

- **Opslag:** `sqlite-vec` als nieuwe dependency, akkoord van de gebruiker (2026-11-24). Wordt bij het bouwen vastgelegd in [architectuur.md](../../docs/architectuur.md#techstack). Aandachtspunt: de Python van uv en die van macOS/Windows moeten SQLite-extensies kunnen laden; controleren bij het bouwen.
- **Embeddingmodel via Ollama** (`/api/embed`): voorgesteld `bge-m3` (meertalig, ook Engels zoeken in Nederlandse tekst, lange context); `qwen3-embedding:0.6b` als alternatief om te vergelijken. Het model en de vectorgrootte worden per vector bewaard, zodat wisselen van model opnieuw embedden betekent en niet mengen.
- **Opknippen:** zelfevaluatie en toelichting als geheel; bewijsstukken in stukken van ongeveer 300–500 tokens met de bestandsnaam erbij.
- **Zoeken:** altijd eerst filteren op gebruiker en vaardigheid (in SQL), daarna op vectorafstand.
- **Thema's (F8):** clusteren op de embeddings van je toelichtingen per vaardigheid (bijvoorbeeld k-means in Python, zonder extra dependency); het taalmodel krijgt per cluster een paar toelichtingen (namen vervangen) en geeft alleen een korte naam terug.
- **Gebouwd (2026-11-24):** de vectoren staan in gewone tabellen (`emb_evaluations`, `emb_evidence`, `emb_chunks`, `emb_themes`), niet in een `vec0`-tabel: zo werken het verwijderen van een student, "Alles verwijderen" en de reservekopie vanzelf. sqlite-vec levert `vec_distance_cosine`; laadt de extensie niet, dan neemt een Python-functie met dezelfde naam het over (trager, zelfde uitkomst). Code: `dashboard/embeddings.py`, `_similar.html`, tests in `tests/test_embeddings.py`.
- **Profiel per evaluatie:** per verzoek en vaardigheid één vector, het gemiddelde van de zelfevaluatie en de bewijsstukken. Vergelijkbaar werk (F3) zijn de dichtstbijzijnde profielen van dezelfde vaardigheid.
- **Welke bewijsstukken bij een evaluatie horen:** die van de vaardigheid, toegevoegd of bijgewerkt in de semesterperiode van het verzoek, en niet toegevoegd ná de datum van de evaluatie. Van een bewijsstuk wordt de tekst gelezen (beschrijving, vrije tekst, pdf, Word, PowerPoint, Excel); afbeeldingen niet. Het gaat om de huidige versie in Portflow.
- **"Lijkt op" (F7):** cosinusgelijkenis van minstens 0,90 met een ander bewijsstuk van dezelfde student dat bij een eerdere beoordeling van de gebruiker hoorde.
- **Thema's (F8):** k-means (k = √(n/2), tussen 2 en 6) met een vaste start, zodat dezelfde beoordelingen dezelfde thema's geven; alleen opnieuw als de beoordelingen van een vaardigheid veranderden. Een naam kost met `gemma4:12b-it-qat` op een CPU ongeveer een minuut; de eerste ronde kan daardoor lang duren. Zonder taalmodel heten ze "Thema 1", "Thema 2".
- **Twee modellen in Ollama:** het embeddingmodel staat naast het taalmodel van spec 040, met een eigen instelling (`ai_embedding_model`).

## Open vragen

- [x] **1. Welke use cases?** Eerste versie U1, U2, U3, U6, U7, U8; U5 later; U4 vervalt.
- [x] **2. Bewijsstukken?** Ja, met de relatie tot de evaluatie en de vaardigheid; eerst eenmalig alles ophalen (F1).
- [x] **3. Nieuw verzoek?** B: tijdelijk bewaren, gemarkeerd als "nog niet beoordeeld".
- [x] **4. Terugkijken?** Alle eigen beoordelingen die lokaal staan.
- [x] **5. Reservekopie?** De embeddings gaan mee.
- [x] **6. Thema's?** Het lokale taalmodel geeft de naam.
- [x] **7. Ontwerp?** Op de evaluatiepagina, bij de vaardigheid; schets in `design/schets.md`.
- [x] **8. Instellen?** In de wizard, als aparte kaart "Embeddingmodel" (F9).
- [x] **9. Schets akkoord?** Ja (gebruiker, 2026-11-24).

- [ ] **10. Plek op de vernieuwde evaluatiepagina.** [Spec 055](../055-evaluatie-invullen/spec.md) (main, 2026-12-06) heeft de evaluatiepagina omgebouwd met tabbladen en toont daar geen lijst met bewijsstukken meer. Bij het samenvoegen staan F3, F4 en F8 per vaardigheid in een eigen tabblad **Vergelijkbaar**. De vermelding "lijkt op …" bij een bewijsstuk (F7) heeft geen plek meer en wordt niet getoond. Is het tabblad goed, en waar wil je F7 terug?

## Logboek

- 2026-11-24 – spec aangemaakt; sqlite-vec akkoord; alleen eigen beoordelingen embedden
- 2026-11-24 – use cases gekozen (U1–U3, U6–U8 eerste versie; U5 later; U4 vervalt), bewijsstukken mee, alle eigen beoordelingen; functionele eisen F1–F8 opgesteld; open vragen 6–8 toegevoegd
- 2026-11-24 – vragen 3, 5, 6, 7, 8 beantwoord; F6–F8 aangevuld, F9 (wizard) en F10 (nog niet beschikbaar) toegevoegd; schets `design/schets.md`
- 2026-11-24 – schets akkoord; status uitgewerkt
- 2026-11-24 – gebouwd: F1–F10 met tests (nep-embeddingmodel, nep-Portflow); sqlite-vec geladen op Windows (Python van uv); themanaam geprobeerd met het echte `gemma4:12b-it-qat`. Nog niet geprobeerd: met `bge-m3` en echte Portflow-gegevens, in de browser, en op een Mac
- 2026-11-25 – F5 en F6 vervallen door [spec 061](../061-ai-overzicht/spec.md)
- 2026-12-01 – hernummerd van 044 naar 052 bij het samenvoegen met main (044 is daar Kleurschema van de niveaulabels)
- 2026-12-03 – hernummerd van 052 naar 054 bij het samenvoegen met main v0.20.0 (052 is daar Te beoordelen door collega)
- 2026-12-04 – hernummerd van 054 naar 055 bij het samenvoegen met main v0.21.0 (053 is daar Instellingen ordenen)
- 2026-12-06 – hernummerd van 055 naar 060 bij het samenvoegen met main (054–058 zijn daar Student exporteren, Evaluatie invullen, Beeswarm, Werkvoorraad en Notities)
- 2026-12-06 – samengevoegd met spec 055 van main: F3, F4 en F8 in het tabblad Vergelijkbaar; F7 niet meer zichtbaar (vraag 10)
- 2026-12-06 – op verzoek van de gebruiker: eindassessments (alle tien vaardigheden) worden niet meer ge-embed en niet getoond als vergelijkbaar werk; test `test_no_eindassessments`
- 2026-12-06 – op verzoek van de gebruiker: F11 (taalmodel en embeddingmodel duidelijk uit elkaar in de instellingen); tests `test_an_embedding_model_is_no_advice_model` en `test_recognising_an_embedding_model`
- 2026-12-06 – eindassessments die al ge-embed waren, worden aan het begin van elke ronde verwijderd, ook bij Opnieuw indelen (spec 062), en ook uit de thema's; op de themapagina meteen verborgen; test `test_regroup_leaves_out_eindassessments`
