# 070 – Evaluatiepagina opent meteen, ook als Ollama niet draait

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-09

## Doel

Als **coach** of **gildemeester** wil ik dat een evaluatie meteen opent, ook als Ollama niet draait, zodat ik zonder wachten kan lezen en beoordelen.

Nu vraagt het dashboard bij het openen van een evaluatie eerst twee keer iets aan Ollama, voor het tabblad AI-overzicht ([spec 055](../055-evaluatie-invullen/spec.md), F4a): welke modellen er zijn (de keuzelijst, [spec 040](../040-ai-advies-niveau/spec.md), F14) en hoe Ollama ervoor staat (F10). Pas daarna verschijnt de pagina.

Op Windows meldt een verbinding met een poort waar niets luistert pas na ongeveer 2 seconden dat ze geweigerd is; op macOS gebeurt dat meteen. Draait Ollama niet, dan wacht een coach op Windows dus bij elke evaluatie ongeveer **4 seconden**. Dat gebeurt ook als je het AI-overzicht niet gebruikt of alleen Claude heeft ingesteld. Gezien in de tests op de Windows-machine van GitHub: een test die de evaluatiepagina opende, duurde 4,2 s, op de Mac 0,2 s. Op een echte Windows-laptop is dit nog niet gemeten.

Dit is hetzelfde probleem dat [spec 050](../050-instellingen-ai-apart-laden/spec.md) voor Instellingen oploste; de evaluatiepagina viel daar buiten de scope. (De 2 seconden die Morris daar mat, kwamen waarschijnlijk ook door Windows, en niet door een verbinding die bleef hangen, zoals het logboek van spec 050 dacht.)

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

- Evaluatiepagina en tabblad AI-overzicht ([spec 055](../055-evaluatie-invullen/spec.md), [spec 067](../067-ai-overzicht/spec.md)); Ollama, model, keuzelijst ([spec 040](../040-ai-advies-niveau/spec.md)); logboek van het AI-advies ([spec 042](../042-ai-logboek/spec.md))

## Functionele eisen

- [x] **F1 – Evaluatie meteen.** De evaluatiepagina opent zonder op Ollama te wachten. De inhoud van het tabblad **AI-overzicht** wordt direct na de pagina op de achtergrond geladen, zodat hij er meestal al is als je het tabblad opent. Tot die er is, staat in het tabblad **"AI-overzicht laden…"** (grijze uitleg, `muted`, zoals "Ollama controleren…" in spec 050).
  - *Acceptatie:* Ollama is gestopt, Windows → de evaluatie staat er meteen, met de beoordeling en de tabbladen; het tabblad AI-overzicht toont "AI-overzicht laden…" en daarna, zoals nu, "Er is nog geen AI ingesteld (Ollama is niet gevonden op deze laptop)."
  - *Acceptatie:* Ollama draait → het tabblad toont dezelfde inhoud als nu.
- [x] **F2 – Alles in het tabblad werkt zoals voorheen.** Ook als de inhoud later is geladen, werken de keuzelijst met **"Advies vragen"**, de voortgang van een lopend overzicht met **Stoppen**, de vervolgvragen, "Wat gaat er naar het model?", het live bijwerken ([spec 063](../063-live-bijwerken/spec.md)) en de terugkeer na een actie (adres eindigt op `#ai-advies`: dat tabblad is actief, spec 055, F4a).
  - *Acceptatie:* een overzicht vragen, stoppen en een vervolgvraag stellen werken zoals nu; na een actie staat het tabblad AI-overzicht open met de geladen inhoud.
- [x] **F3 – Ollama één keer vragen.** Voor het tabblad vraagt het dashboard Ollama één keer naar de modellen, en gebruikt dat antwoord voor zowel de keuzelijst als de status. Draait Ollama niet, dan duurt het laden van het tabblad op Windows dus ongeveer 2 s in plaats van 4 s.
  - *Acceptatie:* het tabblad laden met een gestopte Ollama → één mislukte verbinding met Ollama, niet twee of meer.
- [x] **F4 – Als het niet lukt.** Kan de inhoud niet worden geladen (bijvoorbeeld omdat het dashboard net opnieuw start), dan staat er **"Het AI-overzicht kon niet worden geladen."** De rest van de pagina werkt gewoon.
  - *Acceptatie:* de route voor het tabblad geeft een fout → die zin staat in het tabblad; beoordelen en bewaren werken.
- [x] **F5 – Logboek.** De controle van Ollama komt in het logboek van spec 042 zoals nu: één keer per keer dat een evaluatie wordt geopend.
  - *Acceptatie:* een evaluatie openen met een gestopte Ollama → in het logboek één regel "Ollama" (of één regel met een hoger aantal keer), zoals nu.

### Buiten scope

- De wizard "AI-advies instellen": die kan zonder de status van Ollama niet verder (zoals in spec 050).
- Een kortere wachttijd voor Ollama zelf, bijvoorbeeld eerst snel kijken of er iets op de poort luistert (zie open vraag 2).
- Evaluaties zonder vaardigheden: die hebben geen tabblad AI-overzicht en vragen Ollama nu al niets.

## Schermen

Geen nieuw ontwerp. De evaluatiepagina ziet eruit zoals in [spec 055](../055-evaluatie-invullen/spec.md); tijdens het laden staat in het tabblad AI-overzicht alleen "AI-overzicht laden…".

Gedrag dat niet uit de afbeelding blijkt:

- Wordt het tabblad geopend terwijl de inhoud nog laadt, dan staat er "AI-overzicht laden…" tot de inhoud er is.

## Data

- **Bron:** Ollama op de eigen laptop (zoals nu); geen Portflow.
- **Privacy:** geen verandering.

## Technische eisen

- De route van de evaluatiepagina vraagt Ollama niets meer (geen `ai_routes.card_context` meer bij het opbouwen van de pagina). Het tabblad krijgt een plaatshouder met `data-load-fragment` naar de bestaande route `GET /evaluaties/<id>/advies` (`ai.advice_card`), zoals spec 050 dat doet voor Instellingen.
- Na het laden koppelt `app.js` het gedrag van de kaart opnieuw (`initAi`, net als in spec 050).
- `card_context` vraagt Ollama één keer naar de modellen en geeft dat antwoord door aan zowel de keuzelijst (`ai_advice.available`) als de status (`ai_routes.readiness`) (F3).
- Tests: `GET /evaluaties/<id>` doet geen aanroep naar Ollama; `GET /evaluaties/<id>/advies` geeft dezelfde inhoud als het tabblad nu, met één vraag aan Ollama; de bestaande tests van spec 040, 055 en 067 die het tabblad op de pagina lezen, lezen voortaan de route van het tabblad.

## Open vragen

- [x] **1. Wanneer laden?** Direct na de pagina op de achtergrond, niet pas bij de eerste klik op het tabblad (gebruiker, 2026-12-09).
- [x] **2. Ook de wachttijd zelf korter?** Niet in deze spec (gebruiker, 2026-12-09); eventueel later apart.
- [x] **3. Akkoord** met deze spec en de tekst "AI-overzicht laden…" (gebruiker, 2026-12-09).

## Logboek

- 2026-12-09 – spec aangemaakt: in de Windows-tests op GitHub bleek dat het openen van een evaluatie zonder draaiende Ollama ongeveer 4 s kost (twee geweigerde verbindingen van elk ongeveer 2 s). De tests zelf zijn al versneld (commit 980afb7); dit gaat over het dashboard voor gebruikers.
- 2026-12-09 – open vraag 1 beantwoord: direct na de pagina laden (F1 aangepast).
- 2026-12-09 – akkoord van de gebruiker, zonder kortere wachttijd voor Ollama zelf; status uitgewerkt, daarna in bouw.
- 2026-12-09 – gebouwd: de route van de evaluatiepagina vraagt Ollama niets meer; het tabblad heeft een plaatshouder met `data-load-fragment` naar `ai.advice_card` en `data-load-error` voor de melding van F4 (`app.js` leest die, standaard blijft de zin van spec 050). `ai_routes.readiness` vraagt de modellen één keer (`ollama.model_in` in plaats van een tweede `has_model`), en `card_context` geeft die door aan `ai_advice.available(..., installed=...)` (F3); dat scheelt ook Instellingen en de wizard een vraag aan Ollama. De tests van spec 040/067 die het tabblad op de pagina lazen, lezen nu de route van het tabblad (`AdviceCase.card()`); nieuwe tests in `tests/test_evaluation_page_fast.py`. Hele suite groen (1162 tests).
- 2026-12-09 – in de ontwikkelversie nagekeken op de Mac, met de database van de geïnstalleerde app en een draaiende Ollama: evaluatiepagina in 35 ms, het tabblad daarna in 31 ms met de keuzelijst (drie lokale modellen en Claude) en "Overzicht vragen"; met `#ai-advies` staat het tabblad open met de geladen kaart; een mislukte route geeft "Het AI-overzicht kon niet worden geladen." terwijl beoordelen blijft werken. Niet gedaan: een echt overzicht laten maken in de browser (wel in de tests), en meten op een Windows-laptop zonder Ollama. Door de gebruiker nog niet bekeken.
