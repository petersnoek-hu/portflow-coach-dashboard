# 067 – AI-overzicht in plaats van niveau-advies

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-10

## Doel

Als **coach** of **gildemeester** wil ik dat de AI mij helpt ontdekken wat er allemaal in een evaluatieverzoek zit: wat de student heeft gedaan, hoe de student redeneert, welke feedback de student kreeg en hoe zelfevaluatie, bewijsstukken en feedback met elkaar en met de vaardigheid samenhangen. Dan hoef ik minder te lezen en weet ik waar ik op moet letten. Het niveau bepaal ik zelf; de AI geeft daar geen indicatie over.

[Spec 040](../040-ai-advies-niveau/spec.md) is gebouwd voor een **niveau-advies**: je geeft eerst zelf een oordeel (F24–F26) en de AI antwoordt per vaardigheid met een voorgesteld niveau, een onderbouwing, wat er ontbreekt en het verschil met jouw oordeel (F5, F25). Deze spec haalt het eigen oordeel en het niveau eruit. De AI antwoordt per vaardigheid met een vrije tekst in Markdown, opgemaakt zoals in [spec 064](../064-opmaak-ai-advies/spec.md).

Uitgangspunt is spec 061 en de code van Morris in pull request #15, zonder wat bij de embeddings (zijn spec 060) en de thema's (zijn spec 062) hoort, en met een extra hoofdstuk "Samenhang" in de standaardopdracht (F3).

Wat blijft zoals het is uit spec 040:
- namen vervangen en terugzetten (F3, F23);
- het verloop tijdens het maken (F4), de duur (F20) en het bewaren (F9);
- de keuze voor een model (F14), de eigen opdracht en de aanvullingen per vaardigheid (F18, F19);
- de vervolgvragen (F21);
- de wizard en de instellingen (F12, F27–F39).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

- Evaluatieverzoek, zelfevaluatie, bewijsstuk, feedback: [begrippen.md](../../docs/begrippen.md)
- LEF-teksten: [vaardigheden-niveaus-LEF.md](../../docs/vaardigheden-niveaus-LEF.md). Ze gaan mee, zodat de AI LEF-omschrijvingen kan aanhalen.
- Semesterperiode: [voortgangsregels.md](../../docs/voortgangsregels.md) en Instellingen.

## Functionele eisen

### Wat je ziet

- [x] **F1 – Geen eigen oordeel meer.** Het blok "Jouw oordeel" (spec 040, F24–F26) verdwijnt uit het tabblad. De knop om de AI te vragen is direct actief.
  - *Acceptatie:* op een evaluatiepagina zonder eerder overzicht staan in het tabblad AI-overzicht geen niveaukeuzes en tekstvakken; de knop "Overzicht vragen" is actief.
- [x] **F2 – Per vaardigheid een vrije tekst.** De AI antwoordt per gevraagde vaardigheid (OC … RE) met een tekst in Markdown, niet meer met niveau, onderbouwing, ontbreekt en verschil. Het blok toont per vaardigheid de code, de naam, wie hem beoordeelt (coach of gildemeester) en de opgemaakte tekst (spec 064), met bovenaan de AI, het model, de datum en de duur.
  - *Acceptatie:* een verzoek voor OC en KO geeft twee opgemaakte teksten, een bij OC en een bij KO. Er staat nergens een voorgesteld niveau of "jouw niveau". Een tekst die alleen de code of de naam van de vaardigheid is ("Reflecteren", "## RE"), telt niet als overzicht.
- [x] **F3 – Nieuwe standaardopdracht.** De standaardtekst van "Opdracht aan de AI" (spec 040, F18) vraagt per gevraagde vaardigheid, in het eerste antwoord, deze hoofdstukken:
  1. een kort overzicht van wat de student heeft gedaan, met het verschil ten opzichte van eerdere evaluaties, beschreven in wat de student deed en hoe die redeneert, niet in niveaus;
  2. de redenering in de zelfevaluatie: waarom de student denkt dat een niveau bereikt is;
  3. welke feedback de student kreeg op de bewijsstukken die de student noemt (positief, neutraal of negatief);
  4. **samenhang**: welke beweringen in de zelfevaluatie door welk bewijsstuk en welke feedback worden gesteund, waar dat ontbreekt en waar zelfevaluatie, bewijsstukken en feedback elkaar tegenspreken.

  De opdracht zegt verder (zoals Morris): geen niveau-indicatie en geen LEF-niveaus noemen, wel LEF-omschrijvingen uitlichten; verder kijken dan de letterlijke LEF-tekst, ook naar de filosofie achter de vaardigheid; de student niet verdedigen maar informatie geven zodat de beoordelaar minder hoeft te lezen; mag citeren, met tussen haakjes waar het citaat stond; geen vage woorden; "verzin niets"; overal "de student" (geen persoonsnaam, gilde of "hij of zij"); in het Nederlands, in Markdown. Vervolgvragen hoeven die indeling niet te volgen. Een eigen opdracht die al is opgeslagen, blijft staan, behalve als die op de oude standaardtekst is gebaseerd (F13); "Standaardtekst terugzetten" geeft de nieuwe tekst.
  - *Acceptatie:* zonder eigen opdracht bevat de opdracht aan de AI de vier hoofdstukken, met "Samenhang" als vierde, en de zin dat de AI geen niveau noemt.
- [x] **F4 – Overal "AI-overzicht".** In de interface heet "AI-advies" voortaan **"AI-overzicht"**: het tabblad op de evaluatiepagina (spec 055, F2/F4a), de sectie in Instellingen, de wizard ("AI-overzicht instellen") en de meldingen. Het blok heet **"Overzicht (AI)"** en de knop **"Overzicht vragen"** (of "Opnieuw vragen"). De zin bij het blok zegt dat de tekst door een AI-model is gemaakt en kan kloppen of niet kloppen, en dat je bij twijfel het werk van de student zelf leest; hij zegt niet meer dat het een advies over het niveau is. Adressen en namen in de code blijven gelijk.
  - *Acceptatie:* de evaluatiepagina toont de tabbladen "Uitleg" en "AI-overzicht"; in Instellingen heet de sectie "AI-overzicht"; nergens in de interface staat nog "AI-advies".
- [x] **F5 – Vervolgvragen.** Vervolgvragen (spec 040, F21) blijven werken, met het overzicht en het gesprek tot nu toe als voorgeschiedenis. Het voorbeeld in het tekstvak vraagt niet meer naar een niveau.
- [x] **F6 – Oude adviezen.** Een advies dat al is bewaard in de oude vorm (met niveau), blijft zichtbaar zoals het was, totdat je "Opnieuw vragen" kiest.
  - *Acceptatie:* een bewaard advies met niveau 2 bij OC toont nog "advies: niveau 2" en de onderbouwing; na "Opnieuw vragen" staat er een overzicht zonder niveau.
- [x] **F7 – Proefvraag.** De proefvraag in de wizard (spec 040, F12, stap 4) is geslaagd als er een niet-lege tekst terugkomt die meer is dan de naam van de vaardigheid. De wizard noemt geen voorgesteld niveau meer.

- [x] **F13 – Oude standaardopdracht vervangen bij het bijwerken.** Begint de opgeslagen algemene opdracht met de oude standaardtekst van spec 040 (die om een niveau-advies vraagt), dan vervangt het dashboard hem bij de eerste start van de nieuwe versie door de nieuwe standaardtekst (F3). Dat gebeurt één keer, ook als er eigen aanvullingen achter de oude tekst stonden. De oude tekst gaat niet verloren: in de AI-instellingen staat onder de opdracht een uitklapbaar blok **"Je vorige opdracht"**, waaruit je je aanvullingen kunt overnemen. Een opdracht die niet met de oude standaardtekst begint, blijft staan. De aanvullingen per vaardigheid (spec 040, F19) veranderen niet.
  - Opslaan zonder de standaardtekst te wijzigen telt niet als een eigen opdracht, zodat een latere standaardtekst vanzelf meekomt.
  - *Acceptatie:* een dashboard met de oude standaardtekst plus eigen stijlregels gebruikt na het bijwerken de tekst met de vier hoofdstukken, zonder niveau; de stijlregels staan onder "Je vorige opdracht". Een opdracht "Mijn eigen opdracht." is na het bijwerken onveranderd.

### Wat er naar de AI gaat

- [x] **F8 – Eerdere beoordelingen van dit semester.** Eerdere beoordelingen van de student gaan mee met niveau, datum en tekst, zodat de AI het verschil met de vorige evaluatie kan beschrijven; de opdracht zegt dat de AI zelf geen niveau noemt. Alleen de beoordelingen uit het **huidige semester** gaan mee (de periode van Instellingen), nieuwste eerst.
  - *Acceptatie:* een PL-beoordeling van 30 dagen geleden (in het semester) gaat mee, een van 120 dagen geleden (ervoor) niet; zonder eerdere beoordeling in het semester staat er "Eerdere beoordelingen dit semester: geen."
- [x] **F9 – Algemene omschrijving van de vaardigheid.** Bij de LEF-teksten gaat per vaardigheid ook de algemene omschrijving mee (de alinea's boven niveau 1 in `docs/vaardigheden-niveaus-LEF.md`, letterlijk), onder "Over de vaardigheid".
  - *Acceptatie:* bij PL staat "Over de vaardigheid:" met de eerste zin van de algemene omschrijving van PL, vóór "Niveau 1".
- [x] **F10 – Alleen genoemde bewijsstukken, met alle feedback.** Er gaan alleen bewijsstukken mee die de student met @ noemt: in de zelfevaluatie van die vaardigheid, of in de toelichting bij het verzoek of de eigen algemene toelichting (die gelden voor elke vaardigheid). Ook als ze buiten het semester vallen of in Portflow niet aan die vaardigheid hangen. Van die bewijsstukken gaan alle feedbackvragen en opmerkingen mee, met reacties, ongeacht wanneer ze zijn geschreven. Andere bewijsstukken en hun feedback gaan niet mee. Op de evaluatiepagina zelf verandert niets.
  - *Acceptatie:* een PL-bewijsstuk uit het semester dat de student niet noemt, en de opmerking erbij, gaan niet mee; een opmerking van 100 dagen geleden bij een genoemd bewijsstuk wel; een genoemd bewijsstuk dat lokaal onbekend is, gaat mee met de naam uit de vermelding.
- [x] **F11 – Alle bestanden onder een bewijsstuk.** Van een bewijsstuk gaan de tekst én alle bestanden eronder mee, elk met een eigen kop; bovenaan staat hoeveel bestanden het heeft en hoe ze heten. Word, PowerPoint, Excel en pdf als tekst, afbeeldingen als afbeelding (samen hoogstens 6, spec 040, F7), andere bestanden alleen met de naam.
  - *Acceptatie:* een bewijsstuk met een tekst en twee Word-bestanden geeft "Dit bewijsstuk heeft 2 bestanden: …", de tekst en de inhoud van beide bestanden.
- [x] **F12 – "Wat gaat er naar het model?"** De uitleg in het tabblad noemt wat er nu meegaat: de toelichting en zelfevaluaties, de algemene LEF-omschrijving en alle niveaus, de bewijsstukken die de student met @ noemt met alle bestanden, de eerdere beoordelingen van dit semester en de feedback bij die bewijsstukken. "Jouw eigen oordeel" staat er niet meer in.

### Buiten scope

- Een schakelaar om terug te gaan naar het niveau-advies (Morris, vraag 1: vervangen).
- Vergelijkbare beoordelingen van andere studenten (embeddings, Morris' spec 060) en thema's (Morris' spec 062).
- Het rechterdeel van de evaluatiepagina ("Jouw beoordeling", spec 055) koppelen aan het overzicht.

## Schermen

Geen nieuwe schets. Het tabblad AI-overzicht van de evaluatiepagina ([spec 055](../055-evaluatie-invullen/spec.md)) wordt eenvoudiger:
- de uitleg "Wat gaat er naar het model?";
- de keuzelijst met de AI en de knop "Overzicht vragen";
- daaronder per vaardigheid de opgemaakte tekst;
- daaronder "Vragen over dit overzicht".

## Data

- Geen nieuwe gegevens uit Portflow.
- Het bewaarde overzicht (tabel `ai_advice`) krijgt per vaardigheid `code`, `name` en `text` in plaats van niveau, onderbouwing, ontbreekt en verschil. Oude rijen blijven leesbaar (F6).
- Bewaarde eigen oordelen (tabel `ai_judgment`) worden niet meer gebruikt. **Alles verwijderen** wist ze nog steeds.
- **Privacy:** ongewijzigd (spec 040, F3, F23): namen worden vervangen voordat er iets naar de AI gaat.

## Technische eisen

- Lokaal model en Claude: het vaste JSON-antwoord blijft, maar per vaardigheid alleen `code` en `tekst` (Markdown). De vraag zegt wat er in `tekst` hoort, zodat een model niet alleen de naam invult (Morris' logboek, 2026-12-03).
- Overnemen uit pull request #15: `ai_advice.py` (opdracht, schema, `check`, `saved`, `_history`, proefvraag), `evaluation_page.py` (`tagged_evidence`, `tagged_threads`, `earlier_in_period`), `lef.intros()`/`lef.intro()`, `_ai_advice.html`, de teksten in `ai_routes.py`, `ai_setup.html`, `_ai_status.html` en `settings.html`, en de tests. Niet overnemen: `embeddings.py`, `ollama.language_models` en alles wat daarbij hoort.
- Spec 040: F5 en F24–F26 vervallen door deze spec (logboekregel in 040). Spec 055: tabblad "AI-overzicht" zonder "Jouw oordeel" (F2, F4a). Spec 064: opmaak geldt ook voor de nieuwe tekst per vaardigheid.

## Open vragen

- [x] **1. Naam.** Alleen het tabblad, of overal "AI-overzicht"? *Gekozen 2026-12-08: overal, zoals Morris.*
- [x] **2. Materiaal.** Zoals Morris (alleen @-genoemde bewijsstukken met alle feedback en bestanden; eerdere beoordelingen dit semester; algemene LEF-omschrijving) of zoals nu? *Gekozen 2026-12-08: zoals Morris.*
- [x] **3. Standaardopdracht.** Precies zoals Morris, of met een extra hoofdstuk over de samenhang tussen zelfevaluatie, bewijsstukken en feedback? *Gekozen 2026-12-08: Morris plus hoofdstuk Samenhang.*
- [x] **4. Indeling.** Per vaardigheid of één tekst? *Gekozen 2026-12-08: per vaardigheid.*
- [x] **5. Jouw eigen opdracht.** Je eigen opdracht was de oude standaardtekst (niveau-advies) met aanvullingen; daardoor kwam er nog een niveau uit. *Gekozen 2026-12-08: eenmalig vervangen door de nieuwe standaardtekst met alleen jouw stijlregels en de schatting van AI-gebruik erachter (geen code; zie logboek).*
- [x] **6. Eigen opdrachten van collega's.** Melding of niets doen? *Gekozen 2026-12-08: niets doen; een eigen opdracht blijft staan (F3).* Gewijzigd op 2026-12-10, op verzoek van de gebruiker: een opdracht die op de oude standaardtekst is gebaseerd, wordt bij het bijwerken vervangen (F13).

## Logboek

- 2026-12-08 – spec aangemaakt op basis van spec 061 en de code van Morris (pull request #15), op verzoek van de gebruiker: geen niveau-advies maar een overzicht dat helpt ontdekken wat er in de evaluatie zit; het eigen oordeel vervalt. Vragen 1–4 beantwoord. Status uitgewerkt
- 2026-12-08 – gebouwd: F1–F12, op basis van de code van Morris zonder embeddings en thema's, met het hoofdstuk Samenhang in de standaardopdracht. Spec 040 F5 en F24–F26 vervallen, spec 055 F2/F4a bijgewerkt. Tests in `tests/test_ai_advice.py` (o.a. `TestOverview`, `test_fourth_chapter_is_coherence`, `test_called_ai_overview_everywhere`), `test_ai_log.py`, `test_settings_ai_section.py`. Status in bouw
- 2026-12-08 – geprobeerd met gemma4:12b-it-qat op een echt verzoek (1 vaardigheid, 2 genoemde bewijsstukken): overzicht in 36–39 s, per vaardigheid opgemaakt. Met de eigen opdracht van de gebruiker kwam er nog een niveau uit (vraag 5); na het vervangen van die opdracht in de testdatabases (de map van de worktree en de hoofdmap) gaf het model de vier hoofdstukken, met Samenhang, zonder niveau. In de geïnstalleerde app is de eigen opdracht nog niet vervangen. Opgemerkt: het model schrijft soms "hij" en herhaalt de naam van de vaardigheid als eerste kop
- 2026-12-08 – door de gebruiker bekeken en op klaar gezet. Status klaar
- 2026-12-10 – op verzoek van de gebruiker, die in de geïnstalleerde app nog de oude opdracht zag: F13 toegevoegd (oude standaardopdracht vervangen bij het bijwerken), vraag 6 aangepast. Status in bouw
- 2026-12-10 – F13 gebouwd (`ai_advice.replace_old_prompt`, aangeroepen bij het openen van de database; `save_system_prompt`), met tests; gecontroleerd op een kopie van een bestaande database; wacht op de gebruiker
