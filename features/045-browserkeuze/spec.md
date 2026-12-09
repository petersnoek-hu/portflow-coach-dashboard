# 045 – Browserkeuze voor inloggen en dashboard

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-08

## Doel

Als **coach** of **gildemeester** wil ik zelf kiezen met welke browser het dashboard inlogt bij Portflow en in welke browser het dashboard opent, zodat ik het dashboard ook kan gebruiken zonder Google Chrome en in de browser die ik gewend ben.

Nu is dat vast: inloggen gaat altijd via Chrome ([spec 003](../003-portflow-verbinden/spec.md)) en het dashboard opent in de standaardbrowser van het besturingssysteem (`webbrowser.open` in `app.py`). Wie geen Chrome heeft, kan niet installeren ([spec 020](../020-installatie/spec.md), I2.1).

**Uitgangspunt: zo stil mogelijk.** De app vraagt niets bij het starten en toont geen extra vensters. Alleen de installer vraagt één keer welke browsers je wilt gebruiken. Daarna kun je de keuze alleen nog wijzigen in **Instellingen › Browsers**. Als een gekozen browser ontbreekt, verschijnt er een melding in het dashboard; de app schakelt dan niet zonder iets te zeggen over op een andere browser.

### Aanleiding

Een collega heeft een kopie van versie 0.14.0 omgebouwd naar Firefox. Wat er in die kopie veranderd is:

- **Inloggen:** Selenium met de geïnstalleerde Firefox in plaats van Playwright met Chrome. Het token wordt opgevangen via WebDriver BiDi. Er komen twee pakketten bij (`selenium` en `websocket-client`) en Playwright verdwijnt. Selenium Manager downloadt bij het eerste gebruik `geckodriver`.
- **Dashboard openen:** het dashboard opent altijd in Firefox, zonder terugval.
- **Installatie:** de controle op Chrome is weg. Het script installeert uit de uitgepakte zip en niet meer uit de nieuwste release, zodat een update de Firefox-code niet overschrijft. Bijwerken werkt daardoor in feite niet meer.
- **Teksten:** overal staat "Firefox" in plaats van "Chrome", soms verkeerd (bijvoorbeeld "Playwright met de geïnstalleerde Google Firefox").

Deze spec vervangt die vaste keuze door een instelling, met één installer per besturingssysteem. Zo kan de collega weer de gewone releases en **Nu bijwerken** gebruiken. Aparte installers per browser zijn bewust niet gekozen: bijwerken zou dan moeten weten welke variant het moet ophalen, en elke variant moet apart getest worden.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil.

## Betrokken begrippen

Geen vaardigheden, niveaus of beroepsrollen. Wel:

- **Inlogbrowser:** de browser die de app zelf start om het Portflow-token op te vangen ([spec 003](../003-portflow-verbinden/spec.md)). De app gebruikt daarvoor een eigen, blijvend browserprofiel, los van het profiel waarin de gebruiker zelf werkt.
- **Dashboardbrowser:** de browser waarin het dashboard (`http://127.0.0.1:5050`) opent, met het gewone profiel van de gebruiker.

## Functionele eisen

### Keuzes

- [x] **F1 – Keuzes voor inloggen.** De inlogbrowser kan zijn:
  - **Automatisch** (standaard): de eerste die geïnstalleerd is, in de volgorde Chrome, Edge, Firefox. In Instellingen staat erbij welke dat nu is: "Automatisch (nu: Chrome)";
  - **Chrome**, **Edge** of **Firefox**, als die geïnstalleerd is.

  Safari kan niet: Safari laat niet toe dat een app het token uit de verzoeken opvangt.
  - *Acceptatie:* zonder keuze en met Chrome en Firefox geïnstalleerd logt de app in met Chrome; nadat Chrome is verwijderd, logt de app zonder melding in met Firefox.
- [x] **F2 – Keuzes voor het dashboard.** De dashboardbrowser kan zijn:
  - **Standaardbrowser van het besturingssysteem** (standaard);
  - **Zelfde als de inlogbrowser**: die browser, maar met het **gewone profiel** van de gebruiker en niet met het inlogprofiel van de app;
  - **een geïnstalleerde browser**: alle browsers die het besturingssysteem als webbrowser kent, in elk geval Safari (alleen macOS), Chrome, Edge en Firefox, en verder bijvoorbeeld Brave, Arc, Opera of Vivaldi als die er staan.
  - *Acceptatie:* op een Mac met Safari, Chrome en Firefox staan in de keuzelijst: Standaardbrowser, Zelfde als de inlogbrowser, Safari, Chrome en Firefox.

### Installatie: één keer kiezen

- [x] **F3 – De installer vraagt het één keer.** Bij een **eerste installatie** stelt het installatiescript ([spec 020](../020-installatie/spec.md), I2) na de controle op browsers (F11) twee vragen in de terminal, waarbij Enter het voorstel kiest:

  ```
  Met welke browser wil je inloggen bij Portflow?
    1) Chrome
    2) Firefox
  Kies 1-2 (Enter = automatisch, nu Chrome):

  In welke browser wil je het dashboard openen?
    1) Standaardbrowser van je Mac
    2) Zelfde als de inlogbrowser
    3) Safari
    4) Chrome
    5) Firefox
  Kies 1-5 (Enter = standaardbrowser):
  ```

  - De eerste vraag komt alleen als er meer dan één inlogbrowser gevonden is; met één inlogbrowser blijft het **Automatisch**.
  - De installer noemt alleen Safari (macOS), Chrome, Edge en Firefox. Andere browsers kun je kiezen in Instellingen.
  - Een ongeldig antwoord geeft de vraag opnieuw. Kan het script niets lezen (geen terminal, zoals in de tests), dan gelden de voorstellen.
  - De antwoorden komen in `install.log` (I8).
  - *Acceptatie:* een eerste installatie op een Mac met Chrome en Firefox stelt beide vragen; na "2" en Enter logt de app in met Firefox en opent het dashboard in de standaardbrowser.
- [x] **F4 – Opnieuw installeren of herstellen vraagt niets.** Is er al een database met browserkeuzes, dan stelt het script de vragen niet en blijven de keuzes zoals ze zijn.
  - *Acceptatie:* de installatieregel nog een keer uitvoeren → geen browservragen, en Instellingen › Browsers is onveranderd.
- [x] **F5 – Zonder installer.** Wie de app start zonder installer (een ontwikkelaar met `python app.py`), krijgt geen vragen: dan gelden **Automatisch** en **Standaardbrowser**.
  - *Acceptatie:* `python app.py` met een nieuwe database start zonder vraag; het dashboard opent in de standaardbrowser.

### Inloggen

- [x] **F6 – De gekozen inlogbrowser gebruiken.** Elke inlogpoging gebruikt de gekozen inlogbrowser: bij het starten, met de knop Verbinden, bij verversen en bij opnieuw inloggen na een `401` ([spec 003](../003-portflow-verbinden/spec.md), F1, F6, F7 en F10). Elke inlogbrowser heeft een **eigen blijvend profiel**. Wie van browser wisselt, logt daarom één keer opnieuw in via HU-SSO. Een wijziging geldt vanaf de volgende inlogpoging; een geldig token blijft gewoon geldig.
  - *Acceptatie:* inlogbrowser in Instellingen van Chrome naar Firefox zetten → de status blijft "Verbonden"; bij de volgende keer Verbinden opent een Firefox-venster.
- [x] **F7 – Firefox werkt zoals Chrome.** Met Firefox gelden dezelfde eisen als nu met Chrome: het token opvangen en controleren (`GET /capabilities`), het eigen portfolio-id uitlezen, het venster dat vanzelf sluit, venster dichtklikken = afbreken, de time-out van 5 minuten, onzichtbaar verversen als "Zichtbaar verversen" uit staat, en de melding als het profiel nog in gebruik is ([spec 003](../003-portflow-verbinden/spec.md), F1–F4, F7, F8 en F17). Een Firefox die de gebruiker zelf open heeft, stoort niet: de app start een aparte Firefox met het eigen profiel.
  - *Acceptatie:* met Firefox als inlogbrowser en de eigen Firefox van de gebruiker open: Verbinden → een tweede Firefox-venster opent, na het inloggen sluit het vanzelf, de bovenbalk toont "Verbonden" en de naam staat in de zijbalk. De eigen Firefox blijft open.
  - *Acceptatie (Edge):* op een Windows-laptop, liefst een beheerde HU-laptop, met Edge als inlogbrowser: Verbinden → een Edge-venster opent, na het inloggen via HU-SSO sluit het vanzelf en de bovenbalk toont "Verbonden". In het logboek van deze spec staat of Edge automatisch probeerde in te loggen met het Windows-account, en of een beleid van de beheerder het besturen van de browser tegenhield.
- [x] **F8 – Teksten noemen de browser.** Waar nu "Chrome" staat, staat de naam van de inlogbrowser die gebruikt wordt: in het verbindingspaneel ("Log in in het Firefox-venster"), in de subtekst van de status ([spec 003](../003-portflow-verbinden/spec.md), F12) en bij "Zichtbaar verversen" in Instellingen.
  - *Acceptatie:* met Edge als inlogbrowser staat tijdens het inloggen "Log in in het Edge-venster".
- [x] **F9 – Inlogbrowser ontbreekt: melding.** Is een vast gekozen inlogbrowser (dus niet Automatisch) niet te vinden, dan opent er geen andere browser. Het verbindingspaneel meldt: "Firefox is niet gevonden. Kies een andere browser in Instellingen › Browsers, of plak een token." De status gaat naar "Opnieuw inloggen nodig" of "Niet verbonden", zoals bij een mislukte poging ([spec 003](../003-portflow-verbinden/spec.md), F4). Is er bij Automatisch geen enkele inlogbrowser, dan zegt het paneel: "Geen browser gevonden waarmee het dashboard kan inloggen. Installeer Chrome, Edge of Firefox, of plak een token." Dat komt met de downloadlinks ([spec 003](../003-portflow-verbinden/spec.md), F16).
  - *Acceptatie:* Firefox gekozen en verwijderd → bij het starten met een verlopen token opent geen venster, en het paneel toont de melding met de link naar Instellingen.

### Dashboard openen

- [x] **F10 – Openen in de gekozen dashboardbrowser.** Bij het starten, en bij een klik op de snelkoppeling als het dashboard al draait ([spec 020](../020-installatie/spec.md), I4), opent het dashboard in de gekozen dashboardbrowser, zonder vraag of venster. Is die browser niet te vinden, dan opent het dashboard in de standaardbrowser van het besturingssysteem, met bovenaan de melding "Firefox is niet gevonden, daarom staat het dashboard in je standaardbrowser. Kies een andere browser in Instellingen › Browsers." Die melding blijft staan tot de keuze is aangepast of de browser er weer is. Een andere plek voor deze melding is er niet: zonder browser ziet de gebruiker niets.
  - *Acceptatie:* dashboardbrowser Firefox op een Mac met Safari als standaardbrowser → het dashboard opent in Firefox. Firefox verwijderen en opnieuw starten → het dashboard opent in Safari, met de melding.

### Instellingen

- [x] **F11 – Kaart "Browsers" in Instellingen.** Onder de kaart "Portflow-koppeling" komt een kaart **Browsers**. Dit is na de installatie de enige plek waar de keuzes te wijzigen zijn. De kaart heeft twee keuzelijsten:
  - **Inloggen bij Portflow met** (F1), met eronder "Geldt vanaf de volgende keer inloggen.";
  - **Dashboard openen in** (F2), met een knop **"Nu openen in Firefox"** (de naam van de gekozen browser), zodat de gebruiker meteen ziet dat het werkt, zonder opnieuw te starten. Bij "Standaardbrowser" heet de knop "Nu openen in de standaardbrowser".

  De app zoekt de geïnstalleerde browsers op als de pagina opent, zodat een net geïnstalleerde browser er meteen tussen staat. Staat een gekozen browser er niet meer, dan blijft hij in de keuzelijst staan met "(niet gevonden)".
  - *Acceptatie:* Brave installeren en Instellingen openen → Brave staat in de keuzelijst voor het dashboard, zonder herstart; Brave kiezen en "Nu openen in Brave" → het dashboard opent in Brave.
- [x] **F12 – Browserprofielen bij Data.** Instellingen › Data ([spec 031](../031-gegevensbestand/spec.md)) toont in plaats van "Chrome-profiel" de regel **"Browserprofielen"**, met het pad van elk profiel dat er al is en de browser erbij.
  - *Acceptatie:* na inloggen met Chrome en met Firefox staan beide profielen in Instellingen › Data.

### Installatie: browsers en processen

- [x] **F13 – Installatiescripts accepteren elke inlogbrowser.** Stap I2.1 van [spec 020](../020-installatie/spec.md) controleert niet meer op Chrome alleen, maar op **minstens één van Chrome, Edge en Firefox**. Ontbreken ze alle drie, dan stopt het script met de melding "Het dashboard heeft Chrome, Edge of Firefox nodig om in te loggen bij Portflow." en de downloadlinks van die drie browsers. `install.log` vermeldt welke browsers gevonden zijn.
  - *Acceptatie:* een Mac met alleen Firefox installeert zonder melding en zonder inlogvraag; een Mac met alleen Safari stopt met de melding en zonder halve installatie.
- [x] **F14 – Processen en vergrendelingen van alle inlogbrowsers.** Bij installeren, verwijderen en bijwerken (`update_swap.py`) stoppen de scripts ook Edge en Firefox als die met een profiel uit de installatie zijn gestart. De eigen browsers van de gebruiker blijven ongemoeid. Het opruimen van achtergebleven vergrendelingen in het profiel geldt ook voor het Firefox-profiel.
  - *Acceptatie:* tijdens een open Firefox-inlogvenster `--verwijderen` uitvoeren → de programmamap is weg, en de eigen Firefox van de gebruiker draait nog.
- [x] **F15 – Uitleg bijgewerkt.** De README, `install/release-installatie.md` en de foutmeldingen zeggen "Chrome, Edge of Firefox" in plaats van "Google Chrome".
  - *Acceptatie:* nergens in de installatie-uitleg staat nog dat Chrome verplicht is.

### Buiten scope

- Vragen of vensters bij het starten van de app; de keuze wijzigen kan alleen in Instellingen.
- Aparte installers per browser.
- **Safari als inlogbrowser:** Safari laat een app de verzoeken niet aflezen, dus het token is niet op te vangen.
- Inloggen met het eigen profiel van de gebruiker (bijvoorbeeld de eigen Chrome met de bestaande HU-login): de app gebruikt altijd een eigen profiel.
- Opdrachtregelopties zoals `--browser` of `--inlogbrowser`.
- De installatie uit een lokale zip zoals in de kopie van de collega. Installeren en bijwerken blijven gaan via de GitHub-releases.
- Browsers automatisch installeren.

## Flows

Voorbeeld: een Mac met Safari als standaardbrowser, plus Chrome en Firefox.

| Situatie | Wat er gebeurt |
|---|---|
| Eerste installatie | De installer stelt de twee vragen (F3) en start de app. Het inlogvenster opent in de gekozen inlogbrowser en het dashboard in de gekozen dashboardbrowser. |
| Eerste installatie, alleen Firefox | Alleen de vraag over het dashboard; inloggen gaat automatisch met Firefox. |
| Opnieuw installeren of herstellen | Geen vragen; de keuzes blijven (F4). |
| Gewone start | Geen vraag. Het dashboard opent, en als het token verlopen is, opent het inlogvenster. |
| Nieuwe browser geïnstalleerd | Er gebeurt niets. De browser staat in Instellingen als je die pagina opent (F11). |
| Inlogbrowser verwijderd | Bij Automatisch: de volgende in de rij, zonder melding. Bij een vaste keuze: geen venster, wel een melding in het verbindingspaneel (F9). |
| Dashboardbrowser verwijderd | Openen in de standaardbrowser, met de melding bovenaan (F10). |
| Tweede klik op de snelkoppeling | Opent in de dashboardbrowser, zoals bij het starten (F10). |
| Wisselen in Instellingen | De inlogbrowser geldt bij de volgende inlog (één keer HU-login in het nieuwe profiel). De dashboardbrowser kun je meteen proberen met "Nu openen in …". |
| Verversen tijdens gebruik | Het inlogvenster opent in de inlogbrowser. |
| Herstart na bijwerken | Geen vragen en geen nieuw tabblad (`--no-browser`); de open pagina laadt opnieuw. |
| Ontwikkelaar: `python app.py` | Geen vragen; Automatisch en Standaardbrowser, tot je iets anders kiest in Instellingen (F5). |

## Schermen

Er is geen afbeelding.

- **Installer:** de vragen in de terminal staan in F3.
- **Instellingen › Browsers:** een gewone kaart in de stijl van de andere kaarten ([design-system.md](../../docs/design-system.md)), met twee keuzelijsten, de uitlegregels en de knop "Nu openen in …" (F11).
- **Melding bij een ontbrekende dashboardbrowser:** dezelfde soort melding bovenaan de pagina als de updatebalk ([spec 020](../020-installatie/spec.md), U2), met een link naar Instellingen › Browsers.
- **Melding bij een ontbrekende inlogbrowser:** in het bestaande verbindingspaneel ([spec 003](../003-portflow-verbinden/spec.md)).

## Data

- **Bron:** geen Portflow-gegevens. Wel de browsers die op de laptop gevonden zijn.
- **Opslag:** in de tabel `settings`: `login_browser` (`auto`, `chrome`, `edge` of `firefox`) en `dashboard_browser` (`os-default`, `same-as-login` of een browser-id). Zijn ze er niet, dan gelden `auto` en `os-default`.
- **Van installer naar app:** bij een eerste installatie schrijft de installer de antwoorden naar `<gegevens>/browserkeuze.json`. De app neemt dat bestand bij het starten over in `settings`, alleen als daar nog geen keuze staat, en verwijdert het daarna.
- **Profielen:** naast de database, zoals nu ([architectuur.md](../../docs/architectuur.md#installatie)): `browser-profile/` blijft het Chrome-profiel (geen verhuizing), en er komen `browser-profile-edge/` en `browser-profile-firefox/` bij. Ze staan niet in git en niet in reservekopieën. Bij "Alles verwijderen" ([spec 014](../014-alles-verwijderen/spec.md)) worden alle profielen behandeld zoals nu het Chrome-profiel.
- **Privacy:** de profielen bevatten de HU-login, net als nu het Chrome-profiel. Er gaat niets nieuws van de laptop af.

## Technische eisen

- **Chrome en Edge** blijven via Playwright lopen, met de geïnstalleerde browser (`channel="chrome"` en `channel="msedge"`). Er wordt geen browser gedownload.
- **Firefox rechtstreeks via WebDriver BiDi, zonder Selenium en zonder geckodriver** (gekozen door de gebruiker). De app start Firefox met `--remote-debugging-port=<vrije poort>`, `--profile <map>` en `--no-remote` (en `--headless` bij onzichtbaar verversen), en maakt verbinding met `ws://127.0.0.1:<poort>/session`. Daarna `session.new`, `session.subscribe` op `network.beforeRequestSent`, en `browsingContext.navigate` naar de Portflow-tool in Canvas. Het portfolio-id komt via `browsingContext.getTree` en `script.callFunction` in de frames van `drieam.app`, en het venster sluit met `browser.close`. Stel bij het bouwen vast welke Firefox-versie minimaal nodig is, en noem die in de melding als Firefox te oud is.
- **Nieuwe dependency: `websocket-client`** (zuiver Python, klein), alleen voor Firefox. Leg dit vast in de techstacktabel en bij de beslissingen in [architectuur.md](../../docs/architectuur.md). Selenium komt er niet bij.
- `portflow_login.py` krijgt één ingang, `capture_token(browser, …)`, met dezelfde `LoginError`-soorten voor alle browsers. Het vinden en openen van browsers komt in een eigen module (bijvoorbeeld `dashboard/browsers.py`), apart van het inloggen:
  - **vinden op macOS:** de programma's die `https`-adressen openen (`NSWorkspace`, via `osascript`), met de bekende paden als terugval. Op macOS mag elk programma zich daarvoor aanmelden (iTerm doet dat ook), dus alleen bekende browsers tellen mee: een lijst met bundle-id's in `browsers.py` (Safari, Chrome, Edge, Firefox, Brave, Arc, Opera, Vivaldi, Chromium, Orion, DuckDuckGo, Zen, Tor). Een browser die daar niet in staat, verschijnt niet;
  - **vinden op Windows:** de geregistreerde browsers in `HKLM` en `HKCU\SOFTWARE\Clients\StartMenuInternet`, met de bekende paden als terugval;
  - **vinden op Linux:** de programma's op `PATH` (`google-chrome`, `microsoft-edge`, `firefox`) en op de gebruikelijke installatiepaden, plus de webbrowsers uit de `.desktop`-bestanden in de XDG-mappen (alleen echte webbrowsers);
  - **openen:** op macOS `open -a <programma> <url>`; op Windows en Linux het programma met de url; de standaardbrowser met `webbrowser.open`.
- De macOS- en Windows-installers zoeken Safari, Chrome, Edge en Firefox op bekende paden. De Linux-installer zoekt Chrome, Edge en Firefox op `PATH` en de gebruikelijke Linux-paden (spec 020). De installers lezen de antwoorden van de terminal zoals de bestaande vraag over het overnemen van gegevens.
- De beslisregels (welke inlogbrowser bij Automatisch, wanneer een melding, terugval bij het openen) staan op één plek als zuivere functie, met tests. De tests starten geen echte browser: vinden, openen en de BiDi-verbinding worden vervangen door nepfuncties (een nep-websocket met opgenomen BiDi-berichten voor Firefox). De installertests controleren de vragen in een droge run, ook zonder terminal.
- Bij het bouwen ook bijwerken: [spec 003](../003-portflow-verbinden/spec.md) (Chrome → inlogbrowser), [spec 020](../020-installatie/spec.md) (I2, I8, U3), [spec 031](../031-gegevensbestand/spec.md) (profielen), [architectuur.md](../../docs/architectuur.md#inloggen), de README en de tests die "Chrome-venster" verwachten.

## Open vragen

Geen van deze vragen houdt het bouwen tegen.

- [x] **Edge als inlogbrowser:** ja, gekozen door de gebruiker (2026-11-30). Playwright bestuurt Edge met dezelfde code als Chrome, en op Windows 10 en 11 staat Edge altijd. Daardoor heeft elke Windows-laptop een inlogbrowser.
- [x] **Testen met de collega:** kan de collega de bouw testen op een laptop met alleen Firefox, ook een beheerde HU-laptop? *Gevraagd op 2026-11-30, zie Logboek. Firefox is getest door Martijn Bellaard (gemeld door de gebruiker, 2026-12-08).*

## Logboek

- 2026-11-30 – spec aangemaakt naar aanleiding van de Firefox-kopie van een collega (gebaseerd op v0.14.0: Selenium met Firefox voor het inloggen, Firefox voor het dashboard, installatie zonder releases). Firefox via directe BiDi in plaats van Selenium, gekozen door de gebruiker. Eerste versie had een startvenster met aftellen
- 2026-11-30 – na het doorlopen van de flows gekozen door de gebruiker: geen startvenster en geen aparte installers per browser, maar zo stil mogelijk. De installer vraagt het één keer; daarna kun je alleen in Instellingen wijzigen. Automatisch als standaard voor inloggen, en de knop "Nu openen in …". Status uitgewerkt
- 2026-11-30 – Edge als inlogbrowser bevestigd door de gebruiker; acceptatietest voor Edge op een (HU-)Windows-laptop toegevoegd bij F7
- 2026-11-30 – gebouwd: `dashboard/browsers.py` (vinden, beslisregels, openen), `dashboard/firefox_login.py` (Firefox via WebDriver BiDi met `websocket-client`), Edge via Playwright (`channel="msedge"`), kaart Instellingen › Browsers met "Nu openen in …", melding bij een ontbrekende dashboardbrowser, "Browserprofielen" onder Data, en de vragen en browsercontrole in beide installers. 33 nieuwe tests; alle 716 slagen. Echt getest op de Mac van de gebruiker (Firefox 161, Edge en Chrome geïnstalleerd): inloggen met Firefox en met Edge lukte (verbonden, naam en portfolio-id opgehaald, venster sluit vanzelf, eigen profiel per browser); wisselen in Instellingen laat het geldige token staan; het dashboard openen in Firefox werkt. De vragen van de macOS-installer zijn in een nep-terminal geprobeerd (ongeldig antwoord, keuze, Enter). Afwijking: op macOS meldt ook iTerm zich als programma voor webadressen, dus alleen bekende browsers tellen mee (zie Technische eisen). Nog niet getest: F14 (processen stoppen bij installeren, verwijderen en bijwerken), de vragen van de Windows-installer (alleen syntaxis gecontroleerd), Edge op een (beheerde HU-)Windows-laptop en Edge met automatisch inloggen via het Windows-account. Bekend randgeval: staat het Firefox-inlogvenster open terwijl het dashboard in Firefox opent, dan kan macOS het tabblad in dat inlogvenster openen
- 2026-11-30 – testers gevraagd: om 16:42 via Teams indiener Martijn Bellaard om release 0.17 te testen (daarin zit de keuze uit meerdere browsers); om 20:38 via Teams collega Asjer van Asten om dit te testen; en via Discord het hele team van Open-ICT, wie het wil uitproberen. Wachten op de uitkomst; daarna F14 en de Windows-tests bijwerken
- 2026-12-03 – `dashboard/browsers.py` vindt en opent ook op Linux: de bekende programma's op `PATH` en de gebruikelijke installatiepaden, en andere webbrowsers uit `.desktop`-bestanden. De Linux-installer wordt toegevoegd aan spec 020. Browserdownloadlinks blijven staan in de installer- en ontbrekende-browsermeldingen.
- 2026-12-08 – op klaar gezet door de gebruiker. F14 zit in de installatiescripts (stoppen van processen met een profiel uit de installatie, opruimen van vergrendelingen, ook `parent.lock` van Firefox); F14 en Windows zijn niet echt getest. Status klaar
- 2026-12-08 – de gebruiker meldt: Firefox is getest op Windows door Martijn Bellaard
