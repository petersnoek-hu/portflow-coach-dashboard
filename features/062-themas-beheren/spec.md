# 062 – Thema's beheren

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-11-25

## Doel

Als **coach** of **gildemeester** wil ik de thema's per vaardigheid zelf kunnen bewerken, toevoegen en verwijderen. Daarna wil ik het dashboard opnieuw laten zoeken welke van mijn toelichtingen onder elk thema vallen. Zo worden de thema's mijn eigen indeling van terugkerende onderwerpen, in plaats van groepen die de computer heeft bedacht.

Nu ([spec 060](../060-vergelijkbare-evaluaties/spec.md), F8) maakt het dashboard de thema's zelf:
- het deelt je toelichtingen per vaardigheid in 2 tot 6 groepen in (k-means);
- het taalmodel geeft elke groep een naam;
- elke toelichting valt in precies één groep;
- je kunt er niets aan veranderen.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil. Iedereen beheert zijn eigen thema's, over zijn eigen beoordelingen.

## Betrokken begrippen

- Vaardigheden OC … RE: [vaardigheden-openict.md](../../docs/vaardigheden-openict.md)
- Embeddings, eigen beoordelingen: [spec 060](../060-vergelijkbare-evaluaties/spec.md)

## Functionele eisen

- [x] **F1 – Een eigen pagina.** Een pagina **"Thema's"** met per vaardigheid (OC … RE) de thema's. Bij elk thema staan de naam, de omschrijving en het aantal toelichtingen dat eronder valt. Er zijn twee links naar deze pagina:
  - **"Thema's beheren"** in het themablok op de evaluatiepagina (spec 060, F8), naar de plek van die vaardigheid;
  - een link in Instellingen, sectie AI-advies.

  Wat er wordt ingedeeld, zijn **jouw toelichtingen** bij je eigen beoordelingen (vraag 2).
- [x] **F2 – Bewerken.** Je kunt de **naam** en een **omschrijving** van een thema wijzigen. De omschrijving zegt in een paar zinnen waar het thema over gaat, en is wat het dashboard gebruikt om te zoeken (F5).
- [x] **F3 – Toevoegen.** Per vaardigheid een knop **"Thema toevoegen"** met een naam en een omschrijving.
- [x] **F4 – Verwijderen.** Bij elk thema een knop **"Verwijderen"**, met een bevestiging. De stukken zelf blijven bestaan.
- [x] **F5 – Opnieuw indelen.** Een knop **"Opnieuw indelen"** zoekt met de embeddings bij elk thema de toelichtingen die erop lijken:
  - de naam en de omschrijving van het thema worden een vector;
  - elke toelichting die daar dicht genoeg bij ligt, valt onder het thema. De grens is **ruim** (vraag 5).

  Een toelichting mag onder **meerdere thema's** vallen, of onder geen enkel. Het indelen loopt op de achtergrond en toont de voortgang, net als het embedden (spec 060, F9). Een thema dat je hebt gewijzigd maar nog niet opnieuw hebt ingedeeld, krijgt de vermelding "Nog niet opnieuw ingedeeld".
  - *Acceptatie:* een thema "Afstemming met de opdrachtgever" bij PL. Na "Opnieuw indelen" vallen de toelichtingen over afstemming eronder. Een toelichting die over afstemming en over schattingen gaat, valt onder dit thema en onder een thema "Schattingen".
- [x] **F8 – Ranglijst, top 5.** De toelichtingen onder een thema staan op volgorde van gelijkenis met het thema, de meest gelijkende eerst, met het percentage gelijkenis. Je ziet de **top 5**; de rest staat onder **"Toon alle (n)"**. Zo maakt de ruime grens niet uit: wat bovenaan staat, past het best. Dit geldt op de pagina Thema's en op de evaluatiepagina.
- [x] **F6 – Eerste voorstel, daarna van jou.** De automatische thema's van spec 060 zijn het eerste voorstel (vraag 4, A). Zodra je bij een vaardigheid een thema bewerkt, toevoegt of verwijdert, maakt het dashboard bij die vaardigheid geen automatische thema's meer. Dat geldt ook als je alle thema's van die vaardigheid verwijdert. Op de pagina staat bij elke vaardigheid of de thema's nog een automatisch voorstel zijn of van jou.
- [x] **F9 – Na verversen.** Komen er na Verversen nieuwe eigen beoordelingen bij, dan worden die aan het eind van de ronde vanzelf ingedeeld bij jouw thema's (vraag 7).
- [x] **F7 – Op de evaluatiepagina.** Het blok met thema's (spec 060, F8) toont jouw thema's met de indeling van F5. Een stuk dat onder twee thema's valt, staat bij allebei.

### Buiten scope

- Thema's delen met collega's.
- Thema's over meerdere vaardigheden tegelijk (vraag 3).
- Zelf een toelichting aan een thema toevoegen of eruit halen (vraag 6). De ranglijst van F8 maakt dat overbodig.
- Bewijsstukken en zelfevaluaties indelen (vraag 2).
- Een knop "Thema's voorstellen" (vraag 4, C).

## Schermen

Geen schets; de pagina volgt de beheerpagina's van het dashboard (zoals Keuzelijsten, spec 024):

- bovenaan een kaart met **"Opnieuw indelen"**, de voortgang en de stopknop;
- daaronder per vaardigheid een kaart met:
  - de code en naam van de vaardigheid;
  - "automatisch voorstel" of "jouw thema's";
  - per thema de naam, de omschrijving, het aantal toelichtingen, de top 5 met "Toon alle (n)", en de knoppen **Bewerken** en **Verwijderen**;
  - onderaan **"Thema toevoegen"**.
- Bewerken en toevoegen gaan in een formulier op de plek van het thema. Verwijderen vraagt om bevestiging, met een kaart bovenaan zoals bij Keuzelijsten.

## Data

- Geen nieuwe gegevens uit Portflow.
- De tabel `emb_themes` krijgt per thema een omschrijving, een vector en het model van die vector. De leden worden een lijst van (evaluatieverzoek, gelijkenis). Per vaardigheid onthoudt een instelling dat de thema's van de gebruiker zijn (F6).
- Reservekopieën en "Alles verwijderen" werken zoals bij spec 060.

## Technische eisen

- Het zoeken gebruikt hetzelfde embeddingmodel als spec 060 (`bge-m3`).
- Er komt geen nieuwe dependency bij.
- Gelijkenis van een toelichting met een thema: de hoogste cosinusgelijkenis van de stukken (chunks) van die toelichting met de vector van het thema.
- De ruime grens ligt in één constante in de code. De beginwaarde is 0,40; die wordt bijgesteld na een proef met echte gegevens.

## Open vragen

- [x] **1. Waar?**
  - **A:** een eigen pagina "Thema's", te bereiken vanuit Instellingen en vanuit het blok op de evaluatiepagina.
  - **B:** direct bewerken in het blok op de evaluatiepagina.

  *Gekozen 2026-11-25: A, een eigen pagina.*
- [x] **2. Wat wordt er ingedeeld?** Nu vallen alleen jouw **toelichtingen** (de tekst die je bij een beoordeling schreef) onder een thema. Je noemt ook "statement/bewijsstuk". Wat mag onder een thema vallen?
  - **A:** jouw toelichtingen, zoals nu;
  - **B:** ook de bewijsstukken van de studenten;
  - **C:** ook de zelfevaluaties van de studenten.

  *Gekozen 2026-11-25: A, alleen jouw toelichtingen ("bewijsstuk" was een verspreking).*
- [x] **3. Per vaardigheid?** Horen thema's bij één vaardigheid, zoals nu? Of kan een thema bij meerdere vaardigheden horen, bijvoorbeeld "Feedback vragen" bij KO en RE? *Gekozen 2026-11-25: per vaardigheid.*
- [x] **4. De automatische thema's.**
  - **A:** de huidige automatische thema's worden een eerste voorstel dat je daarna zelf aanpast. Na je eerste wijziging maakt het dashboard bij die vaardigheid geen nieuwe thema's meer.
  - **B:** geen automatische thema's meer; je begint leeg.
  - **C:** een knop "Thema's voorstellen" die op verzoek nieuwe voorstellen toevoegt, naast je eigen thema's.

  *Gekozen 2026-11-25: A.*
- [x] **5. Hoe streng?** Hoe dicht moet een stuk bij het thema liggen om eronder te vallen?
  - **A:** een vaste grens die ik kies na een proef met je echte gegevens;
  - **B:** per thema een schuifje "streng ↔ ruim", waarbij je direct ziet hoeveel stukken eronder vallen.

  *Gekozen 2026-11-25: een ruime grens, en dan een ranglijst met de top 5 (F8).*
- [x] **6. Handmatig bijsturen.** Wil je ook zelf een stuk aan een thema toevoegen of eruit halen, en moet dat blijven staan na "Opnieuw indelen"? *Gekozen 2026-11-25: nee, de ranglijst van F8 is genoeg.*
- [x] **7. Indelen na verversen.** Komen er nieuwe beoordelingen bij na Verversen, moeten die dan vanzelf ingedeeld worden? Of alleen als je op "Opnieuw indelen" klikt? *Gekozen 2026-11-25: ja, vanzelf (F9).*

## Logboek

- 2026-11-25 – spec aangemaakt op verzoek van de gebruiker. Status idee
- 2026-11-25 – vragen 1–7 beantwoord; F8 (ranglijst, top 5) en F9 (na verversen) toegevoegd. Status in bouw
- 2026-11-25 – gebouwd: F1–F9, pagina `/themas`, link in Instellingen en in het themablok. Getest met een nepmodel; de grens van 0,40 moet nog worden geprobeerd met bge-m3 en echte toelichtingen
- 2026-12-01 – hernummerd van 046 naar 054 bij het samenvoegen met main (046 is daar Ingediend bij een collega). De link in Instellingen staat nu in het apart geladen deel (`_ai_status.html`, spec 050)
- 2026-12-03 – hernummerd van 054 naar 056 bij het samenvoegen met main v0.20.0 (051 en 052 zijn daar nieuw; de eerdere 051 en 052 werden 053 en 054)
- 2026-12-04 – hernummerd van 056 naar 057 bij het samenvoegen met main v0.21.0 (053 is daar Instellingen ordenen)
- 2026-12-06 – hernummerd van 057 naar 062 bij het samenvoegen met main (054–058 zijn daar Student exporteren, Evaluatie invullen, Beeswarm, Werkvoorraad en Notities)
