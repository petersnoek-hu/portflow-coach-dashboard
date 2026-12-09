# 061 – Zijbalk inklappen

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-08

## Doel

Als **coach** of **gildemeester** wil ik de zijbalk kunnen inklappen tot alleen icoontjes, zodat tabellen meer ruimte krijgen. Het menu blijft toch snel bereikbaar. Instellingen verhuist naar het gebruikersmenu rechtsboven ([spec 060](../060-gebruikersmenu-rechtsboven/spec.md)).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

- Geen vaardigheden of niveaus. Menu-indeling: [spec 002](../002-app-schil/spec.md), F17.

## Functionele eisen

- [x] **F1 – Instellingen in het gebruikersmenu.** "Instellingen" staat niet meer in de zijbalk, maar in het menu achter de avatar rechtsboven (spec 060, F2), boven "Namen verbergen". Op de pagina Instellingen is dat item gemarkeerd.
  - *Acceptatie:* gegeven elke pagina, dan staat Instellingen niet in de zijbalk; in het gebruikersmenu leidt "Instellingen" naar `/instellingen`.
  - *Sinds 2026-12-09* is dit de standaard van een keuze: zie [spec 069](../069-plek-instellingen-kiezen/spec.md).
- [x] **F2 – Knop linksonder.** Onderin de zijbalk staat een knop **"Inklappen"** (uitgeklapt) of een knop met alleen een pijl-icoon en de titel **"Uitklappen"** (ingeklapt).
  - *Acceptatie:* een klik wisselt tussen ingeklapt en uitgeklapt.
- [x] **F3 – Ingeklapt: alleen icoontjes.** Ingeklapt is de zijbalk smal (ongeveer 72 px). Je ziet alleen de icoontjes van de menu-items en van Beheer, plus `>_` van het woordmerk. De labels en de pijl van Beheer zijn verborgen. De teller bij Evaluaties wordt een klein bolletje met het getal rechtsboven op het icoon, volledig zichtbaar (ook met twee cijfers). De content gebruikt de vrijgekomen breedte. De content heeft (ook uitgeklapt) geen maximale breedte meer: hij loopt tot de rechterrand, met links en rechts dezelfde marge.
  - *Acceptatie:* gegeven ingeklapt, dan is de zijbalk ongeveer 72 px breed, zonder tekst, en begint de content direct daarnaast.
- [x] **F4 – Ingeklapt + hover: uitklappen óver de content.** Beweegt de muis over de ingeklapte zijbalk (of krijgt een item focus met Tab), dan klapt hij uit tot de volle breedte, **over** de content heen, met een schaduw. De content schuift niet. Muis weg (of focus weg), dan klapt hij weer in. Een korte vertraging (**~200 ms**) voorkomt dat hij openschiet als je er alleen langs beweegt. Direct na een klik op "Inklappen" klapt hij pas weer uit nadat de muis de zijbalk heeft verlaten en terugkomt. Beheer werkt dan zoals uitgeklapt (open- en dichtklikken). **Geen verspringen:** in de ingeklapte stand staat alles met en zonder hover op dezelfde plek (zelfde marges; de items onder Beheer springen ingeklapt niet in; de teller blijft een bolletje op het icoon). Alleen de breedte en de labels veranderen.
  - *Acceptatie:* gegeven ingeklapt, wanneer ik over de zijbalk beweeg, dan zie ik alle labels en blijft de content op dezelfde plek.
- [x] **F5 – Handmatig uitgeklapt: deel van de breedte.** Uitgeklapt via de knop (F2) is de zijbalk zoals nu: hij neemt zijn eigen breedte in en de content staat ernaast. Hoveren verandert dan niets.
  - *Acceptatie:* gegeven uitgeklapt, dan staat de content naast de zijbalk, en hoveren verandert niets.
- [x] **F6 – Onthouden.** De keuze blijft bewaard over pagina's en na opnieuw opstarten, zonder dat de zijbalk bij het laden zichtbaar verspringt. Bij de eerste start is de zijbalk **uitgeklapt**. De keuze staat in het dashboard (geldt voor elke browser) en blijft bij "Alles verwijderen".
  - *Acceptatie:* gegeven ingeklapt, wanneer ik naar een andere pagina ga of het dashboard herstart, dan is hij nog steeds ingeklapt, ook direct bij het laden.
- [x] **F8 – Geen kopje "Werkruimte".** Het kopje "Werkruimte" boven de menu-items vervalt, ook uitgeklapt.
  - *Acceptatie:* in de zijbalk staat nergens "Werkruimte".
- [x] **F7 – Zonder JavaScript.** Het menu werkt zonder JavaScript. Inklappen werkt dan via een formulierknop.

### Buiten scope

- Een mobiele weergave (hamburgermenu).

## Schermen

Geen eigen ontwerp; zijbalk zoals in [`screenshots/kompas-dashboard-ontwerp.png`](../../screenshots/kompas-dashboard-ontwerp.png).

```
Uitgeklapt (knop)         Ingeklapt        Ingeklapt + hover (over content)
┌──────────────┐          ┌────┐           ┌──────────────┐
│ >_ portflow  │          │ >_ │           │ >_ portflow  │░ content
│ ▦ Overzicht  │          │ ▦  │           │ ▦ Overzicht  │░
│ ✓ Evaluaties3│          │ ✓³ │           │ ✓ Evaluaties3│░
│ ▤ Beheer   › │          │ ▤  │           │ ▤ Beheer   › │░
│              │          │    │           │              │░
│ « Inklappen  │          │ »  │           │ » Uitklappen │░
└──────────────┘          └────┘           └──────────────┘
```

- Een item zonder label krijgt een tooltip (`title`) met de naam.
- De overgang duurt kort (~150 ms); bij "verminderde beweging" (`prefers-reduced-motion`) zonder animatie.

## Data

- Geen Portflow-gegevens. De keuze staat in de lokale database (`settings`).

## Technische eisen

- De server zet de klasse voor ingeklapt al in de HTML (geen verspringen bij het laden, F6).
- Alleen CSS voor het uitklappen bij hover; JavaScript alleen om de knop zonder herladen te laten werken.

## Open vragen

- [x] Geen maximale breedte meer: alleen bij tabellen of overal (ook formulieren en Instellingen)? → **Overal** (gekozen 2026-12-08).
- [x] Ingeklapt of uitgeklapt bij de eerste start? → **Uitgeklapt.**
- [x] Onthouden in het dashboard of per browser? → **In het dashboard** (`settings`).
- [x] Vertraging bij hover? → **Kort (~200 ms).**

## Logboek

- 2026-12-07 – spec aangemaakt op verzoek van de gebruiker
- 2026-12-07 – vragen beantwoord (start uitgeklapt, korte vertraging, onthouden in het dashboard); status in bouw
- 2026-12-07 – gebouwd (instelling `sidebar_collapsed`, route `POST /zijbalk`, alleen CSS voor hover)
- 2026-12-07 – op melding van de gebruiker ("veel CLS"): bij hover verschoven marges, inspringing onder Beheer, teller en woordmerk; nu staat alles op dezelfde plek. Inklappen met de knop animeert de content niet meer. Bekeken met screenshots uit Chrome headless (hover nagebootst)
- 2026-12-07 – op melding van de gebruiker (nog steeds verschuivingen, GUI-schaal): ingeklapt is de zijbalk nu een vaste laag (`position: fixed`) en de content heeft een vaste marge; tekst in de zijbalk loopt niet meer door naar een volgende regel (verborgen woordmerk duwde de icoontjes 51 px omlaag). Posities gemeten met Chrome headless bij schaal 1, 1,25 en 1,5: gelijk met en zonder hover
- 2026-12-07 – op verzoek van de gebruiker: kopje "Werkruimte" weg (F8); tellerbolletje ingeklapt viel deels buiten de zijbalk, nu volledig zichtbaar (F3)
- 2026-12-07 – op melding van de gebruiker (content niet meer over de volle breedte bij ingeklapt): maximale breedte van `.content` ingeklapt 1440 + 188 px (F3)
- 2026-12-07 – op melding van de gebruiker (asymmetrie op een breed scherm): de maximale breedte van `.content` (1440 px) vervalt helemaal, ingeklapt en uitgeklapt; keuze van de gebruiker uit volle breedte of gecentreerd
- 2026-12-08 – overgenomen uit [pull request #17](https://github.com/petersnoek-hu/portflow-coach-dashboard/pull/17) van Morris (daar spec 065); hernummerd naar 061 en op main gebouwd
- 2026-12-08 – getest (1074 tests) en in de browser bekeken met een kopie van de echte database; wacht op controle door de gebruiker
- 2026-12-08 – door de gebruiker bekeken en goedgekeurd; status klaar
