# 069 – Kiezen waar het menu-item Instellingen staat

**Status:** klaar <!-- idee | uitgewerkt | in bouw | klaar -->
**Laatst bijgewerkt:** 2026-12-09

## Doel

Als **coach** of **gildemeester** wil ik zelf kiezen waar ik het menu-item **Instellingen** vind: in de linker navigatiekolom (zoals vroeger), in het gebruikersmenu rechtsboven (zoals nu) of op beide plekken. Zo vind ik Instellingen waar ik het gewend ben.

Sinds [spec 061](../061-zijbalk-inklappen/spec.md) (F1) staat Instellingen alleen in het gebruikersmenu rechtsboven ([spec 060](../060-gebruikersmenu-rechtsboven/spec.md)); daarvoor stond het in de zijbalk, als losse regel na de groep Beheer ([spec 002](../002-app-schil/spec.md)).

## Gebruikers

- [x] Coach
- [x] Gildemeester
- Geen verschil; de keuze geldt voor de gebruiker van deze laptop.

## Betrokken begrippen

- Geen vaardigheden of niveaus.

## Functionele eisen

- [x] **F1 – Keuze in Instellingen.** In Instellingen komt in de groep **Weergave** ([spec 053](../053-instellingen-ordenen/spec.md), F5) een sectie **Menu**, als laatste van die groep. Ze bevat de keuze **"Positie van menuitem Instellingen"** met drie rondjes en een knop Opslaan:
  - **in de linker navigatiekolom**
  - **in het gebruikersmenu rechtsboven** (standaard)
  - **allebei**

  De dichte kop toont de gekozen optie als samenvatting (bijvoorbeeld "Instellingen in het gebruikersmenu rechtsboven").
  - *Acceptatie:* bij een nieuwe installatie staat Instellingen alleen in het gebruikersmenu, zoals nu.
- [x] **F2 – In de linker navigatiekolom.** Staat de keuze op links of allebei, dan staat Instellingen in de zijbalk als losse regel na de groep Beheer, met hetzelfde icoon als in het gebruikersmenu. Op de pagina Instellingen is die regel gemarkeerd. Ingeklapt (spec 061) toont de zijbalk alleen het icoon, met "Instellingen" bij hover, zoals de andere items.
- [x] **F3 – In het gebruikersmenu.** Staat de keuze op rechtsboven of allebei, dan staat Instellingen in het gebruikersmenu zoals nu (spec 061, F1). Bij alleen links staat het daar niet.
- [x] **F4 – Direct zichtbaar.** Na Opslaan staat het item meteen op de gekozen plek(ken); de pagina Instellingen opent weer met de sectie Menu open en "✓ Opgeslagen".
- [x] **F5 – Altijd bereikbaar.** Instellingen staat altijd op minstens één plek; er is geen keuze "nergens".
- [x] **F6 – Alles verwijderen.** Zet de keuze terug op de standaard (rechtsboven), zoals de andere weergave-instellingen ([spec 014](../014-alles-verwijderen/spec.md)).

### Buiten scope

- De plek van andere menu-items (Namen verbergen, Dashboard afsluiten, de pagina's van de zijbalk).

## Schermen

Geen eigen ontwerp; schets van de sectie (opengeklapt):

```
WEERGAVE
┌────────────────────────────────────────────────────────────┐
│ ▤ Menu                                                   ⌄ │
│   Positie van menuitem Instellingen                        │
│   ○ in de linker navigatiekolom                            │
│   ● in het gebruikersmenu rechtsboven                      │
│   ○ allebei                                                │
│   [Opslaan]                                                │
└────────────────────────────────────────────────────────────┘
```

## Data

- Lokale instelling in de tabel `settings` (één sleutel, waarde `links`, `rechtsboven` of `allebei`; ontbreekt of onbekend = `rechtsboven`). Geen Portflow.
- **Privacy:** geen studentgegevens.

## Technische eisen

- De keuze komt in de context van elke pagina (zoals `sidebar_collapsed`), zodat `base.html` hem bij de zijbalk en het gebruikersmenu gebruikt.
- Tests: standaard, elke keuze (waar staat het item), onbekende waarde, Alles verwijderen.

## Open vragen

- [x] Voorstel, goedgekeurd 2026-12-09: de standaard is "in het gebruikersmenu rechtsboven" (zoals nu).
- [x] Voorstel, goedgekeurd 2026-12-09: de keuze staat in een nieuwe sectie **Menu** onderaan de groep Weergave.
- [x] Voorstel, goedgekeurd 2026-12-09: in de zijbalk staat Instellingen als losse regel na Beheer (waar het vroeger stond), niet in de groep Beheer.

## Logboek

- 2026-12-09 – spec aangemaakt op verzoek van de gebruiker. Status uitgewerkt, met voorstellen ter bevestiging
- 2026-12-09 – voorstellen goedgekeurd; gebouwd: instelling `settings_menu_place` (`db.settings_place`, in de context van elke pagina), route `POST /instellingen/menu`, sectie Menu onderaan Weergave. Tests in `tests/test_settings_place.py`; de volledige suite slaagt (1157). In de browser bekeken (allebei, daarna terug op de standaard). Status in bouw tot de gebruiker het heeft bekeken
- 2026-12-09 – door de gebruiker bekeken en op klaar gezet; uitgebracht in versie 0.23.0. Status klaar
