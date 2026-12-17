# 080 – Feedbackverzoeken

**Status:** in bouw <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-16

## Doel

Als **coach** of **gildemeester** wil ik in het dashboard zien welke feedbackvragen studenten aan mij hebben gesteld en die ik nog niet heb afgerond. Ik wil ze een voor een kunnen openen, lezen wat er gevraagd wordt en wat anderen al hebben geantwoord, en mijn antwoord schrijven in een tekstvak rechts, zoals bij een evaluatie.

Nu staan deze vragen alleen in Portflow (pagina Feedbackverzoeken). Daar zie ik ze pas als ik er zelf naartoe ga, en ik zie er niet tegelijk wat collega's of medestudenten al antwoordden.

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil: het gaat om vragen **aan de gebruiker**, van elke student (ook studenten die niet in het dashboard staan).

## Betrokken begrippen

- Feedbackvraag, opmerking, reactie: [begrippen.md](../../docs/begrippen.md). Een **feedbackverzoek** is in deze spec een feedbackvraag waarvoor de gebruiker is uitgenodigd. Feedbackvragen kunnen bij een **bewijsstuk** (een versie) of bij een **collectie** staan; [spec 035](../035-feedbackvragen/spec.md) kende alleen die bij bewijsstukken.
- Vaardigheden OC … RE: een student kan bij zijn vraag een of meer vaardigheden kiezen waarover hij feedback wil ([vaardigheden-openict.md](../../docs/vaardigheden-openict.md)).

## Onderzoek (2026-12-16, alleen lezend)

Volledig beschreven in [API §4.17](../../docs/portflow-API-reverse-engineer.md#417-feedbackverzoeken-aan-de-gebruiker-gevonden-2026-12-16). Kort:

- **`GET /feedback-request/invitations?completed=false`** geeft in één aanroep de open verzoeken aan de gebruiker, met student, naam van het bewijsstuk of de collectie, datum en voorgestelde datum. Bij het eigen account: 111 verzoeken, **3 niet afgerond** (96 bij een bewijsstuk, 15 bij een collectie).
- De **tekst** van de vraag, de **gevraagde vaardigheden**, **wie er nog meer is gevraagd** (`invitees`) en **wie al heeft afgerond** (`invitations[].completed`) staan bij de opmerking (API §4.10, en voor collecties `…/collections/{id}/comments`).
- **Antwoorden van anderen** zijn de reacties onder de vraag (API §4.11). Soms antwoordt een docent met een losse opmerking bij hetzelfde bewijsstuk of dezelfde collectie (gezien in de steekproef).
- **"Afgerond"** is een vinkje per ontvanger. Antwoorden zet het waarschijnlijk vanzelf aan (17 van de 20 laatst afgeronde hadden een reactie van de gebruiker); je kunt het ook aanzetten zonder te antwoorden (`PUT /feedback-request/invitations/{id}`).
- **Antwoorden via de API kan** (`POST …/feedback-requests/{id}/responses`, met een algemene tekst en een tekst per gevraagde vaardigheid), maar is **niet getest**. Er is **geen concept**: een antwoord is meteen zichtbaar voor de student.

## Voorstel

### Menu

- Nieuw menu-item **Feedback**, direct onder **Evaluaties**, met een badge met het aantal open feedbackverzoeken (zoals bij Evaluaties, [spec 030](../030-te-beoordelen/spec.md), F6, en live bijgewerkt zoals [spec 041](../041-verversen-contextueel/spec.md), F7). Bij 0 geen badge.
- Hover op de badge: "3 feedbackverzoeken wachten op jouw antwoord".

### Lijst (pagina Feedback)

```
Feedbackverzoeken                                     [Verversen]

Open (3)
Studenten vroegen jou om feedback. Je antwoord gaat pas naar Portflow als jij dat kiest.
┌───────────────────────────────────────────────────────────────────────────┐
│ ◇ Opdracht 2 opdrachtgever     Sanne de Vries   BD   10 dec · 6 dagen     │
│   bewijsstuk · alleen aan jou                                             │
│ ◇ Afstuderen 26-27             Tim Bakker            1 dec · 15 dagen     │
│   collectie · ook aan J. Jansen (beantwoord) · 1 reactie                  │
│ ◇ Retrospective sprint 4       Noor Smit        SW RE  3 nov · 6 weken    │
│   bewijsstuk · ook aan 3 medestudenten (2 beantwoord) · 2 reacties        │
└───────────────────────────────────────────────────────────────────────────┘

▸ Afgerond (laatste 30 dagen, 12)
```

- Per verzoek: naam van het bewijsstuk of de collectie, de student, de gevraagde vaardigheden als badges (in de LEF-kleur, [spec 062](../062-vaardigheidsbadges-kleur/spec.md)), de datum en hoe lang het al wacht (zelfde tekst als bij Evaluaties, `requests_to_review.waiting_text`), de voorgestelde datum als die er is.
- Tweede regel: soort, aan wie nog meer gevraagd en hoeveel daarvan al antwoordden, en het aantal reacties.
- Een student die in het dashboard staat, krijgt een link naar zijn studentpagina.
- Een klik op een rij opent het verzoek.

### Eén feedbackverzoek

Opgebouwd als de evaluatiepagina: links lezen, rechts je antwoord, met de verplaatsbare scheiding van [spec 078](../078-verdeling-evaluatiepagina/spec.md).

```
‹ Feedback  ›  Sanne de Vries  ›  Opdracht 2 opdrachtgever
┌──────────────────────────────────────────┬─┬───────────────────────────────┐
│ Feedbackvraag · 10 december              │ │ Jouw antwoord                 │
│ "Hoi, ik heb mijn product gepresenteerd. │ │ ┌───────────────────────────┐ │
│  Hoe vind je dat ik dit opgebouwd heb?"  │ │ │                           │ │
│ Vaardigheid: BD Boodschap delen          │ │ │                           │ │
│                                          │ │ └─────────────────[Kopiëren]┘ │
│ Gevraagd aan                             │ │ BD Boodschap delen            │
│  ● jij                         open      │ │ ┌───────────────────────────┐ │
│  ● J. Jansen (docent)    beantwoord 2 dec│ │ │                           │ │
│                                          │ │ └───────────────────────────┘ │
│ Antwoorden van anderen (1)               │ │ Concept bewaard · 14:32       │
│ ┌──────────────────────────────────────┐ │ │                               │
│ │ J. Jansen · docent · 2 december      │ │ │ [Versturen naar Portflow…]    │
│ │ "Mooi opgebouwd, let op …"           │ │ │ [Afronden zonder antwoord…]   │
│ └──────────────────────────────────────┘ │ │ [Open in Portflow]            │
│                                          │ │                               │
│ Bewijsstuk: Opdracht 2 opdrachtgever  V1 │ │                               │
│ [bekijken]  (zelfde als op de            │ │                               │
│  evaluatiepagina, spec 038)              │ │                               │
│                                          │ │                               │
│ Andere opmerkingen bij dit bewijsstuk (1)│ │                               │
└──────────────────────────────────────────┴─┴───────────────────────────────┘
```

- **Links:** de vraag (tekst, datum, gevraagde vaardigheden), **Gevraagd aan** met per persoon de status (open / beantwoord, met datum), **Antwoorden van anderen** als gesprek (wie, rol, datum, tekst; zoals het zijpaneel van [spec 035](../035-feedbackvragen/spec.md), F4) en het bewijsstuk of de collectie.
- **Rechts:** een tekstvak voor je antwoord dat vanzelf lokaal als concept wordt bewaard (zoals de beoordeling, [spec 055](../055-evaluatie-invullen/spec.md)), met Kopiëren; plus één tekstvak per gevraagde vaardigheid als de student er een koos (zie optie B).
- Bovenin of onderin: vorige / volgende open verzoek.

### Instellingen

Nieuwe sectie **Feedbackverzoeken** (bij Aanwezigheid en Notities), met één vinkje:

> ☑ Feedbackverzoeken gebruiken
> Uitgezet verdwijnt het menu-item en haalt het dashboard geen feedbackverzoeken meer op. Concepten blijven bewaard.

Standaard **aan**. De samenvatting in de dichtgeklapte sectie ([spec 053](../053-instellingen-ordenen/spec.md), F4): "Aan" of "Uit".

### Ophalen

- Bij elke ophaalronde (Verversen, automatisch verversen, [spec 063](../063-live-bijwerken/spec.md)) **één aanroep** voor de open verzoeken (`completed=false`): goedkoop, en genoeg voor de badge en de lijst.
- De details (vraag, gesprek, gevraagd aan) van de **open** verzoeken in dezelfde ronde (bij 3 open verzoeken een paar aanroepen extra), zodat de pagina meteen opent ([spec 070](../070-evaluatiepagina-zonder-wachten/spec.md)).
- Afgeronde verzoeken (optie E1): in dezelfde ronde één aanroep voor de afgeronde verzoeken, nieuwste eerst; het dashboard bewaart die van de laatste 30 dagen (gesteld in die periode; Portflow geeft geen datum van afronden). De details van een afgerond verzoek haalt het één keer op (als het er nog niet zijn) en opnieuw na versturen of afronden vanuit het dashboard.

## Opties

Gekozen door de gebruiker op 2026-12-16: **A1, B1, C1, D1, E1, F1, G1** (steeds de aanbeveling).

**A. Wat gebeurt er met je antwoord?**
- **A1 (aanbevolen) – Versturen vanuit het dashboard, na bevestiging.** Knop *Versturen naar Portflow…* toont eerst wat de student krijgt (algemene tekst en tekst per vaardigheid) met de waarschuwing dat het meteen zichtbaar is; daarna `POST …/responses`. Daarna haalt het dashboard het verzoek opnieuw op, zodat het onder Afgerond staat. Eerst één keer testen op een echt verzoek (met jouw toestemming).
- A2 – Alleen kopiëren en *Open in Portflow* (in de inlogbrowser die open blijft, zoals [spec 074](../074-naar-portflow/spec.md)); daar plak je en verstuur je zelf. Veilig, maar dubbel werk.
- A3 – Beide: A1 als standaard, A2 als terugvaloptie als versturen mislukt.

**B. Tekst per vaardigheid?** Portflow geeft een tekstvak per gevraagde vaardigheid (onder het algemene tekstvak).
- **B1 (aanbevolen) – Ja**, een tekstvak per gevraagde vaardigheid, met de LEF-tekst van het niveau dat de student nu heeft als hulp (inklapbaar). Geen gevraagde vaardigheid: alleen het algemene tekstvak.
- B2 – Alleen het algemene tekstvak.

**C. Afronden zonder antwoord?** (het vinkje Afgerond in Portflow, bijvoorbeeld als je mondeling feedback gaf)
- **C1 (aanbevolen) – Ja**, knop *Afronden zonder antwoord…* met bevestiging; het verzoek gaat naar Afgerond.
- C2 – Nee, dat doe je in Portflow.

**D. Wat anderen antwoordden: hoe ver?**
- **D1 (aanbevolen) – Reacties onder de vraag én losse opmerkingen bij hetzelfde bewijsstuk of dezelfde collectie** die na de vraag zijn geplaatst (in de steekproef antwoordde een docent zo). Losse opmerkingen apart gekopt: "Andere opmerkingen bij dit bewijsstuk".
- D2 – Alleen de reacties onder de vraag.
- D3 – D1, plus eerdere feedbackvragen van dezelfde student over dezelfde vaardigheden (meer context, meer aanroepen).

**E. Afgeronde verzoeken tonen?**
- **E1 (aanbevolen) – Inklapbaar blok "Afgerond (laatste 30 dagen)"**. Zo kun je je eigen antwoord en dat van anderen later teruglezen.
- E2 – Alleen open verzoeken.

**F. Met welke rol antwoord je?** Portflow stuurt een rol mee (`created_by_role`; de webapp kiest je huidige rol, bij jou `coach`). Andere docenten antwoordden als `assessor`.
- **F1 (aanbevolen) – Zoals bij indienen ([spec 074](../074-naar-portflow/spec.md), F6):** `coach` bij een coachstudent van jou, anders `assessor`.
- F2 – Altijd `coach`.

**G. AI-hulp bij het antwoord?** (zoals het AI-advies op de evaluatiepagina)
- **G1 (aanbevolen) – Nu niet**; eventueel een eigen spec later.
- G2 – Wel, met de vraag, het bewijsstuk en de gevraagde vaardigheden als invoer.

## Functionele eisen

- [x] **F1 – Instelling.** Sectie *Feedbackverzoeken* in Instellingen met het vinkje *Feedbackverzoeken gebruiken*, standaard aan. Uit: geen menu-item, geen badge, geen ophalen; `/feedback` geeft een melding met een link naar de instelling.
  - *Acceptatie:* in een nieuwe database staat het vinkje aan en is het menu-item er; vinkje uit en opslaan, dan is het menu-item weg en doet een ophaalronde geen aanroep naar `/feedback-request/invitations`.
- [x] **F2 – Ophalen.** Bij elke ophaalronde haalt het dashboard de open verzoeken aan de gebruiker op en, voor elk open verzoek, de vraag met gevraagde vaardigheden, gevraagde personen met status, de reacties en (optie D1) de losse opmerkingen bij hetzelfde bewijsstuk of dezelfde collectie. Lokaal bewaard; een verzoek dat niet meer open is, verdwijnt uit de lijst Open.
  - *Acceptatie:* met een nep-Portflow met 3 open verzoeken staan er na een ophaalronde 3 in de database, met tekst en gevraagde personen; bij een 403 op de opmerkingen staat het verzoek er wel, met de melding "Deze student deelt zijn portfolio niet meer met jou".
- [x] **F3 – Menu en badge.** Menu-item *Feedback* onder Evaluaties, met een badge met het aantal open verzoeken, live bijgewerkt.
  - *Acceptatie:* bij 3 open verzoeken staat er "3"; bij 0 geen badge.
- [x] **F4 – Lijst.** Pagina Feedback met de open verzoeken, nieuwste eerst, met per verzoek wat onder *Lijst* staat. Lege toestand: "Er staan geen feedbackverzoeken voor je open."
  - *Acceptatie:* een verzoek bij een collectie toont "collectie"; een verzoek met een tweede gevraagde persoon die al antwoordde toont "ook aan … (beantwoord)".
- [x] **F5 – Eén verzoek.** Pagina met links de vraag, Gevraagd aan, Antwoorden van anderen en het bewijsstuk of de collectie; rechts het antwoord (F6); verplaatsbare scheiding zoals spec 078.
  - *Acceptatie:* bij een verzoek met één reactie van een collega staat die reactie met naam, rol, datum en tekst onder Antwoorden van anderen.
- [x] **F6 – Antwoord schrijven (B1).** Een algemeen tekstvak en een tekstvak per gevraagde vaardigheid (met code en naam, in de volgorde OC … RE); bij elke vaardigheid staan inklapbaar de LEF-teksten van niveau 1–4 (gewijzigd bij het bouwen: "het niveau dat de student nu heeft" hangt af van de set en de voortgangsregels, en de student staat niet altijd in het dashboard). Concepten worden lokaal bewaard bij het typen; Kopiëren per tekstvak.
  - *Acceptatie:* tekst typen, pagina sluiten en weer openen: de tekst staat er nog.
- [x] **F7 – Versturen (A1, F1).** Knop *Versturen naar Portflow…* onder het antwoord. Een klik toont een bevestiging met precies wat de student krijgt (algemene tekst en de tekst per vaardigheid), de rol waarmee je antwoordt en de zin "Je antwoord is meteen zichtbaar voor de student; er is geen concept in Portflow." Pas na *Versturen* stuurt het dashboard `POST …/feedback-requests/{id}/responses` (API §4.17) met de tekst als HTML (alinea's), `created_by_role` = `coach` bij een coachstudent van de gebruiker en anders `assessor`, en een `goal_responses` per gevraagde vaardigheid (leeg als je daar niets schreef). Leeg antwoord (alle tekstvakken leeg): de knop is uitgeschakeld.
  - Gelukt (2xx): het dashboard haalt het verzoek opnieuw op; het staat dan onder Afgerond met jouw antwoord in het gesprek, het concept wordt gewist en de badge telt één minder. Melding: "Je antwoord staat in Portflow."
  - Mislukt: het concept blijft staan, met de melding wat er misging (verlopen token, geen verbinding, Portflow weigerde) en de knop *Open in Portflow*.
  - Tijdens het versturen: "Bezig…", niet nog eens te klikken.
  - *Acceptatie:* met een nep-Portflow: na bevestigen komt er één `POST` met de algemene tekst, de rol en per gevraagde vaardigheid een `requested_goal_id`; zonder bevestigen komt er geen `POST`.
- [ ] **F8 – Afronden zonder antwoord (C1).** Knop *Afronden zonder antwoord…*; na bevestiging ("Het verzoek staat dan ook in Portflow als afgerond. De student krijgt geen antwoord.") stuurt het dashboard `PUT /feedback-request/invitations/{id}` met `{"completed": true}`. Daarna zoals F7 (opnieuw ophalen, naar Afgerond); het concept blijft bewaard.
  - *Acceptatie:* met een nep-Portflow: na bevestigen één `PUT` met `completed: true`, en het verzoek staat onder Afgerond.
- [x] **F9 – Afgerond (E1).** Onder de lijst Open een inklapbaar blok **Afgerond (laatste 30 dagen)** met de afgeronde verzoeken die in de laatste 30 dagen zijn gesteld, nieuwste eerst; een klik opent het verzoek om te lezen (zonder tekstvakken en knoppen, met je eigen antwoord in het gesprek).
  - *Acceptatie:* een afgerond verzoek van 10 dagen geleden staat in het blok, een van 40 dagen geleden niet.
- [x] **F10 – Namen verbergen.** Met Namen verbergen ([spec 033](../033-namen-verbergen/spec.md)) aan gelden dezelfde regels als in spec 035, F5.
- [x] **F11 – Genoemde bewijsstukken openen.** Noemt de student in de vraag een bewijsstuk ("@naam"), of noemt iemand er een in een antwoord of opmerking, dan is die naam een link, zoals op de evaluatiepagina ([spec 039](../039-evaluatie-voorbereiden/spec.md), F6). Een klik opent het bewijsstuk in het zijpaneel, live uit Portflow: naam, soort, beschrijving, tekst, link en bestanden (zoals het bewijsstuk onder de vraag, F5). Staat de student niet in het dashboard, dan komt het bewijsstuk uit het portfolio van het verzoek en staan bij bestanden alleen de namen. Antwoorden en opmerkingen houden hun opmaak (alinea's, vet, links), net als de vraag.

### Buiten scope

- Feedback van externen (Portflow "external portal", ad-hoc-feedback) en de pagina "Verzonden feedback" van Portflow.
- Zelf een feedbackvraag stellen.
- Bijlagen of spraakopnames bij een antwoord.
- Een niveau geven bij een feedbackvraag (bestaat in Portflow alleen als proef, achter een vlag).
- Een verstuurd antwoord wijzigen (`PUT …/responses/{id}`); dat doe je in Portflow.

## Schermen

Schetsen hierboven (nog geen ontwerp in `design/`). De lijst volgt de stijl van de lijst Te beoordelen op Evaluaties ([spec 030](../030-te-beoordelen/spec.md)); de pagina van één verzoek die van de evaluatiepagina ([spec 055](../055-evaluatie-invullen/spec.md), [spec 078](../078-verdeling-evaluatiepagina/spec.md)).

## Data

- **Bron:** API §4.17 (lijst, opmerking met `feedback_request`, gevraagde vaardigheden) en §4.10/§4.11 (opmerkingen en reacties); bij optie A1/C1 ook de schrijvende aanroepen van §4.17.
- **Bewaard:** per verzoek de id's (uitnodiging, verzoek, opmerking, portfolio, bewijsstuk(versie) of collectie), student (id, naam), naam van het bewijsstuk of de collectie, datums, de tekst van de vraag, gevraagde vaardigheden, gevraagde personen met status, reacties en opmerkingen (zoals spec 035), en het eigen concept.
- **Verversen:** bij elke ophaalronde (zie *Ophalen*).
- **Privacy:** teksten en namen alleen in de lokale database; "Alles verwijderen" wist ze; reservekopieën volgen de bestaande regels. Ook namen van studenten die niet in het dashboard staan komen in de database; Namen verbergen geldt voor hen (F10).

## Technische eisen

- API-aanroepen in `portflow_api.py` (de schrijvende met bevestiging, zoals spec 073/074), met tests met een nep-Portflow.
- Een 2xx geldt als gelukt; Portflow gaf 204 zonder body (live getest 2026-12-16, API §4.17).
- Het aantal open verzoeken komt op één plek in de code (zoals `requests_to_review.open_count`).
- Begrip *feedbackverzoek* toevoegen aan `docs/begrippen.md` (ook "Begrippen in de code", voorstel: `feedback_invitation`).

## Open vragen

- [x] A – versturen vanuit het dashboard (A1).
- [x] A1 – Live test: ja, op 2026-12-16 met een antwoord dat de gebruiker zelf schreef (zie logboek). Afronden zonder antwoord (F8) is nog niet live getest.
- [x] B – ja, tekstvak per gevraagde vaardigheid.
- [x] C – ja, met bevestiging.
- [x] D – reacties en losse opmerkingen (D1).
- [x] E – ja, blok Afgerond (laatste 30 dagen).
- [x] F – `coach` bij eigen coachstudent, anders `assessor`.
- [x] G – nu niet.
- [x] Naam van het menu-item: "Feedback" (gevraagd door de gebruiker); paginatitel "Feedbackverzoeken".

## Logboek

- 2026-12-16 – spec aangemaakt op verzoek van de gebruiker; Portflow API onderzocht (alleen lezend, API §4.17); voorstel en opties A–G voorgelegd. Status idee
- 2026-12-16 – keuzes van de gebruiker: A1, B1, C1, D1, E1, F1, G1; F7–F9 uitgewerkt. Status uitgewerkt
- 2026-12-16 – gebouwd: `portflow_api` (lijst, opmerkingen bij een collectie, antwoorden, afronden), tabellen `feedback_invitations`, `feedback_messages`, `feedback_drafts`, `dashboard/feedback_requests.py` (ophalen in elke ophaalronde, lijst, pagina, concept, versturen, afronden) en `feedback_routes.py`; menu-item Feedback met badge, sectie Feedbackverzoeken bij Instellingen, Namen verbergen. Tests in `tests/test_feedback_requests.py` (22, met een nep-Portflow). In de browser met echte gegevens (kopie van de database, alleen lezend): 3 open en 4 afgeronde verzoeken, ophalen ongeveer 4 seconden; bevestigingsvenster geopend en met Terug gesloten, niets verstuurd. F7 en F8 zijn nog niet live getest (open vraag A1). Afwijking: bij een vaardigheid staan de LEF-teksten van niveau 1–4 in plaats van alleen het volgende niveau (F6). "Open in Portflow" gaat via Canvas (zoals spec 073, F9); de inlogbrowser opent de vraag nog niet zelf
- 2026-12-16 – F7 live getest op een echt verzoek, met toestemming en tekst van de gebruiker: Portflow gaf 204, de reactie stond onder de vraag (rol `assessor`) en het verzoek stond daarna vanzelf op afgerond; de badge ging van 3 naar 2. F7 afgevinkt; F8 nog niet live getest
- 2026-12-16 – F11 toegevoegd op verzoek van de gebruiker: genoemde bewijsstukken waren alleen tekst ("[Document: …]") en niet te openen
- 2026-12-16 – F11 gebouwd: genoemde bewijsstukken in vraag, antwoorden en opmerkingen zijn links naar `/feedback/<id>/bewijsstuk/<bewijsstuk-id>` (zijpaneel, live uit Portflow); antwoorden en opmerkingen tonen nu hun opmaak. Getest (4 tests) en in de browser met echte gegevens: alle 15 genoemde bewijsstukken van een collectievraag openen, ook pdf's
- 2026-12-17 – witruimte op de pagina Feedbackverzoeken verbeterd (gevraagd door de gebruiker): smalle kolom voor de vaardigheden (meestal "–") zodat titel en "ook aan …" meer ruimte krijgen, geen lege strook meer onder de laatste regel, en het blok Afgerond is dichtgeklapt compacter en over de hele balk aanklikbaar. Alleen CSS; in de browser bekeken op 1180 en 1600 pixels breed
- 2026-12-17 – aangepast door [spec 002](../002-app-schil/spec.md), F24: de uitlegzin staat in de kaart Open in plaats van erboven
