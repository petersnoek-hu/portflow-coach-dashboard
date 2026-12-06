# 061 – AI-overzicht in plaats van niveau-advies

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-07

## Doel

Als **coach** of **gildemeester** wil ik dat de AI mij een snel overzicht geeft van een evaluatieverzoek: wat de student heeft gedaan, wat de redenering van de student is en welke feedback de student heeft gekregen. Dan hoef ik minder te lezen en weet ik waar ik op moet letten. Het niveau bepaal ik zelf, en de AI geeft daar geen indicatie over.

Spec [040](../040-ai-advies-niveau/spec.md) is gebouwd om een **niveau-advies** te krijgen:
- je moet eerst zelf een oordeel geven met een niveau (F24–F26);
- de AI antwoordt per vaardigheid met een voorgesteld niveau, een onderbouwing, wat er ontbreekt en het verschil met jouw oordeel (F5, F25).

Dat botst met een eigen opdracht (F18) die juist vraagt om **geen** niveau te noemen. Deze spec haalt het eigen oordeel en het niveau eruit. De AI antwoordt dan per vaardigheid met een vrije tekst in Markdown, opgemaakt zoals in [spec 059](../059-ai-opmaak/spec.md).

Wat blijft zoals het is uit spec 040:
- wat er meegaat (F2, F7, F8);
- namen vervangen en terugzetten (F3, F23);
- het verloop tijdens het maken (F4), de duur (F20) en het bewaren (F9);
- de keuze voor een model (F14), de algemene opdracht en de aanvullingen per vaardigheid (F18, F19);
- de vervolgvragen (F21);
- de wizard en de instellingen (F12, F27–F32).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

- Evaluatieverzoek, zelfevaluatie, bewijsstuk, feedback: [begrippen.md](../../docs/begrippen.md)
- LEF-teksten: [vaardigheden-niveaus-LEF.md](../../docs/vaardigheden-niveaus-LEF.md). Ze gaan nog mee, zodat de AI LEF-omschrijvingen kan aanhalen.

## Functionele eisen

- [x] **F1 – Geen eigen oordeel meer.** Het blok "Jouw oordeel" (spec 040, F24–F26) verdwijnt. De knop om de AI te vragen is direct actief.
- [x] **F2 – Per vaardigheid een vrije tekst.** De AI antwoordt per gevraagde vaardigheid (OC … RE) met een tekst in Markdown, niet meer met een niveau, onderbouwing, ontbreekt en verschil. De opbouw binnen die tekst volgt uit de opdracht (F18). Het blok toont per vaardigheid de code, de naam, wie hem beoordeelt en de opgemaakte tekst (spec 059), met bovenaan het model, de datum en de duur.
  - *Acceptatie:* een verzoek voor OC en KO geeft twee opgemaakte teksten, een bij OC en een bij KO. Er staat nergens een voorgesteld niveau of "jouw niveau". De vraag aan de AI zegt dat het volledige overzicht in het veld `tekst` hoort; een tekst die alleen de code of naam van de vaardigheid is, telt niet als overzicht.
- [x] **F3 – Nieuwe standaardopdracht.** De standaardtekst van "Opdracht aan de AI" (spec 040, F18) wordt gebaseerd op de opdracht van de gebruiker (zie *Bijlage*), met de volgende onderdelen:
  1. een kort overzicht van wat de student heeft gedaan, met het verschil ten opzichte van eerdere evaluaties, beschreven in wat de student deed en hoe die redeneert, niet in niveaus;
  2. de redenering in de zelfevaluatie: waarom de student denkt dat een niveau bereikt is;
  3. welke feedback de student kreeg op de bewijsstukken die de student noemt (positief, neutraal of negatief).

  De volgorde geldt voor het eerste antwoord, per gevraagde vaardigheid (niet voor vervolgvragen). De tekst bevat geen persoonsnaam, geen gilde en geen "hij of zij" (overal "de student"); "verzin niets" blijft erin. Een eigen opdracht die al is opgeslagen, blijft staan.
- [x] **F4 – Namen en titels.** Het blok heet **"Overzicht (AI)"** en de knop **"Overzicht vragen"** (of "Opnieuw vragen"). De zin bij het blok zegt dat de tekst door een AI-model is gemaakt en kan kloppen of niet kloppen. Het zegt niet meer dat het een advies over het niveau is.
- [x] **F5 – Vervolgvragen.** Vervolgvragen (spec 040, F21) blijven werken, met het overzicht en het gesprek tot nu toe als voorgeschiedenis.
- [x] **F6 – Oude adviezen.** Een advies dat al is bewaard in de oude vorm, blijft zichtbaar zoals het was, totdat je "Opnieuw vragen" kiest.
- [x] **F7 – Proefvraag.** De proefvraag in de wizard (spec 040, F12, stap 4) is geslaagd als er een niet-lege tekst terugkomt die meer is dan de naam van de vaardigheid.
- [x] **F8 – Spec 060.**
  - F6 van spec 060 (eerdere toelichtingen bij "Jouw oordeel") vervalt, omdat dat blok verdwijnt. Dezelfde toelichtingen staan al bij elke vaardigheid (spec 060, F3).
  - F5 van spec 060 (vergelijkbare beoordelingen meesturen naar de AI) vervalt (vraag 3). De vergelijkbare beoordelingen blijven op de evaluatiepagina staan (spec 060, F3).
- [x] **F9 – Eerdere beoordelingen van deze student.** Die gaan mee zoals nu, met niveau, datum en tekst (vraag 3, A). De AI heeft ze nodig om het verschil met de vorige evaluatie te beschrijven; de opdracht zegt dat de AI zelf geen niveau noemt. Alleen de beoordelingen uit het **huidige semester** gaan mee (de periode van Instellingen, zoals bij bewijsstukken en feedback), nieuwste eerst, zodat de AI het verschil met de vorige evaluatie in dit semester beschrijft (gebruiker, 2026-12-06). Het hoogste behaalde niveau tot nu toe blijft over alle semesters.
  - *Acceptatie:* een PL-beoordeling van 30 dagen geleden (in het semester) gaat mee, een van 120 dagen geleden (ervoor) niet; zonder eerdere beoordeling in het semester staat er "Eerdere beoordelingen dit semester: geen."
- [x] **F10 – Algemene omschrijving van de vaardigheid.** Bij de LEF-teksten gaat per vaardigheid ook de algemene omschrijving mee (de alinea's boven niveau 1 in `docs/vaardigheden-niveaus-LEF.md`, letterlijk), onder "Over de vaardigheid". Zo kan de AI kijken naar de filosofie achter de vaardigheid, zoals de opdracht vraagt (gebruiker, 2026-12-06).
  - *Acceptatie:* bij PL staat "Over de vaardigheid:" met "Plannen begint met het bepalen van wat je wilt bereiken", vóór "Niveau 1 – Plannen van eigen werk".
- [x] **F11 – Alleen getagde bewijsstukken.** Er gaan alleen bewijsstukken mee die de student met @ noemt: in de zelfevaluatie van die vaardigheid, of in de toelichting bij het verzoek of de eigen algemene toelichting (die gelden voor elke vaardigheid). Ook als ze buiten het semester vallen of in Portflow niet aan die vaardigheid hangen. Van die bewijsstukken gaan alle feedbackvragen en opmerkingen mee, met reacties, ongeacht wanneer ze zijn geschreven. Andere bewijsstukken en hun feedback gaan niet mee (gebruiker, 2026-12-06). Op de evaluatiepagina zelf verandert niets.
  - *Acceptatie:* een PL-bewijsstuk uit het semester dat de student niet noemt, en de opmerking erbij, gaan niet mee; een opmerking van 100 dagen geleden bij een genoemd bewijsstuk wel; een genoemd bewijsstuk dat lokaal onbekend is, gaat mee met de naam uit de vermelding.
- [x] **F12 – Alle bestanden onder een bewijsstuk.** Van een bewijsstuk gaan de tekst én alle bestanden eronder mee, elk met een eigen kop; bovenaan staat hoeveel bestanden het heeft en hoe ze heten. Word, PowerPoint, Excel en pdf als tekst, afbeeldingen als afbeelding (samen hoogstens 6, spec 040, F7), andere bestanden alleen met de naam. "Wat gaat er naar het model?" zegt dit ook (gebruiker, 2026-12-06).
  - *Acceptatie:* een bewijsstuk met een tekst en twee Word-bestanden geeft "Dit bewijsstuk heeft 2 bestanden: …", de tekst en de inhoud van beide bestanden.

### Buiten scope

- Een schakelaar om terug te gaan naar het niveau-advies (vraag 1: vervangen).
- Andere wijzigingen in wat er naar de AI gaat (spec 040, F2) dan F8.

## Schermen

Geen nieuwe schets. Het blok "Advies (AI)" onderaan de evaluatiepagina wordt eenvoudiger:
- de keuzelijst met het model en de knop;
- daaronder per vaardigheid de opgemaakte tekst;
- daaronder de vervolgvragen.

## Data

- Geen nieuwe gegevens.
- Het bewaarde advies krijgt per vaardigheid de vrije tekst in plaats van niveau, onderbouwing, ontbreekt en verschil.
- Bewaarde eigen oordelen (tabel `ai_judgment`) worden niet meer gebruikt. "Alles verwijderen" wist ze nog steeds.

## Technische eisen

- Lokaal model en Claude: het vaste JSON-antwoord blijft, maar per vaardigheid alleen `code` en `tekst` (Markdown). Zo komt elke tekst zeker bij de goede vaardigheid.

## Open vragen

- [x] **1. Vervangen of kiezen?** Vervangt dit het niveau-advies voor iedereen? Of kies je in de instellingen tussen "Overzicht" en "Niveau-advies", bijvoorbeeld omdat collega's het niveau-advies wel willen? *Gekozen 2026-11-25: vervangen.*
- [x] **2. Standaardopdracht.** Wordt jouw tekst (zonder je naam) de standaard voor iedereen, ook voor collega's die het dashboard installeren? *Gekozen 2026-11-25: ja.*
- [x] **3. Niveaus in wat er meegaat.** Eerdere beoordelingen (spec 040, F2) en vergelijkbare beoordelingen (spec 060, F5) gaan nu mee met hun niveau.
  - **A:** zo laten. De AI heeft het niveau nodig om het verschil met de vorige evaluatie te beschrijven, en de opdracht zegt dat de AI geen niveau noemt.
  - **B:** het niveau weglaten en alleen de tekst meesturen.
  - **C:** de vergelijkbare beoordelingen van spec 060 helemaal niet meer meesturen.

  *Gekozen 2026-11-25: A voor eerdere beoordelingen van deze student, C voor de vergelijkbare beoordelingen.*
- [x] **4. Per vaardigheid of één tekst?** Eén tekst voor het hele verzoek, met hoofdstukken zoals je opdracht vraagt? Of per vaardigheid een eigen tekst? *Gekozen 2026-11-25: per vaardigheid.*

## Bijlage: opdracht van de gebruiker (2026-11-25)

> Geef je eerste antwoord in deze volgorde:
> 1. Een kort overzicht wat de student heeft gedaan. Soms is er een vorige evaluatie voorgaand geweest, laat mij dan het verschil weten ten opzichte van de vorige evaluatie(s).
> 2. Een vertaalslag wat de argumentatielijn/zelfevaluatie is van de student, waarom hij of zij denkt een bepaald niveau te hebben bereikt.
> 3. Wat voor feedback heeft de student ontvangen? (positief, neutraal of negatief)
>
> Je schrijfdoelgroep ben ik, een coach of backend gildemeester van de HBO-ICT-opleiding Open-ICT in Utrecht. Ik wil dat je geen niveau indicatie geeft; Ik wil juist weten wat de student heeft gedaan en hoe hen interne beeld eruit ziet. Wat was hun gedachtegoed?
>
> Schrijfstyle
> * Vermijd weasel words
> * Hak het op in hoofdstukken
> * Geen enkele mention van niveau's vanuit lef, je mag wel lef-omschrijvingen highlighten
> * Kijk verder dan alleen de letterlijke LEF omschrijving maar ook de filosofie achter de vaardigheid
> * Je rol is niet om de student te verdedigen, maar mij informatie te verstrekken, zodat ik een werkefficiëntie slag kan maken (minder lezen)
> * Soms citeer ik iets terug naar de student, je mag dus ook citeren uit hun werk naar mij. Vermeld dan ook waar het oorspronkelijk stond tussen haakjes, voorbeeld "citaat iets wat de student zelf heeft opgeschreven" (dit stond in document x of dit stond in de feedback bij x)
> * Antwoord terug in markdown

(De naam is in deze bijlage weggelaten.)

## Logboek

- 2026-11-25 – spec aangemaakt op verzoek van de gebruiker; niet de niveau-bepaling maar een snel overzicht. Status idee
- 2026-11-25 – vragen 1–4 beantwoord (vervangen; standaardopdracht voor iedereen; eerdere beoordelingen mee, vergelijkbare niet; per vaardigheid). Status in bouw
- 2026-11-25 – gebouwd: F1–F9. Tests aangepast (eigen oordeel → overzicht; oud advies blijft zichtbaar). Nog niet geprobeerd met een echt model; nog door de gebruiker te bekijken
- 2026-12-01 – hernummerd van 045 naar 053 bij het samenvoegen met main (045 is daar Browserkeuze). Samengevoegd met de voortgangsbalk, het rekenen in tokens en het logboek van main (spec 040, F33–F39; spec 042): het eigen oordeel is ook daaruit gehaald, de balk zegt "Overzicht schrijven" en toont het veld `tekst` leesbaar
- 2026-12-03 – hernummerd van 053 naar 055 bij het samenvoegen met main v0.20.0 (051 en 052 zijn daar nieuw; de eerdere 051 en 052 werden 053 en 054)
- 2026-12-03 – bug van de gebruiker: gemma4:12b-it-qat gaf na 515 s als overzicht alleen "Reflecteren". Oorzaak: het model ziet alleen de veldnaam `tekst` en de vraag zei niet wat erin hoort. Opgelost: de vraag en de proefvraag zeggen het nu; alleen de naam wordt afgekeurd (F2, F7)
- 2026-12-04 – hernummerd van 055 naar 056 bij het samenvoegen met main v0.21.0 (053 is daar Instellingen ordenen)
- 2026-12-06 – hernummerd van 056 naar 061 bij het samenvoegen met main (054–058 zijn daar Student exporteren, Evaluatie invullen, Beeswarm, Werkvoorraad en Notities). Door [spec 055](../055-evaluatie-invullen/spec.md) staat het overzicht nu in het tabblad AI-advies van de evaluatiepagina
- 2026-12-06 – op verzoek van de gebruiker: F9 alleen de eerdere beoordelingen van het huidige semester; test `test_only_earlier_assessments_of_this_semester`
- 2026-12-06 – op verzoek van de gebruiker: in de interface heet "AI-advies" nu overal "AI-overzicht" (tabblad, Instellingen, wizard "AI-overzicht instellen", meldingen); adressen en code-namen bleven gelijk
- 2026-12-06 – op verzoek van de gebruiker: F10 (algemene omschrijving van de vaardigheid gaat mee) en F11 (alleen de getagde bewijsstukken en alle feedback daarop); tests `test_general_description_of_the_skill` en `test_only_tagged_evidence_and_its_feedback`
- 2026-12-06 – vraag van de gebruiker: gaan alle bestanden onder een bewijsstuk mee? Ja, maar bij een bewijsstuk met tekst werden de bestanden overgeslagen en stond nergens hoeveel bestanden er zijn. F12 toegevoegd; "Wat gaat er naar het model?" bijgewerkt (ook voor F10, F11); test `test_every_file_under_one_evidence`
- 2026-12-07 – op verzoek van de gebruiker: standaardopdracht (F3) aangescherpt voor collega's: "in je eerste antwoord per gevraagde vaardigheid", verschil met de vorige evaluatie niet in niveaus, feedback op de genoemde bewijsstukken, "de student" in plaats van "hij of zij"
