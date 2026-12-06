# Schets – spec 060

Globale schets in tekst; geen pixelontwerp. Kleuren, labels en componenten volgen [design-system.md](../../../docs/design-system.md). Alle namen zijn verzonnen.

## 1. Evaluatiepagina: kaart per gevraagde vaardigheid (spec 039)

Bestaande onderdelen ongewijzigd; nieuw zijn de blokken met ★.

```
┌─ PL  Plannen ───────────────────────────────────────────────────────────┐
│ Zelfevaluatie · 03-11-2026                     (bestaand)               │
│ LEF                                            (bestaand)               │
│ Eerdere evaluaties · 2                         (bestaand)               │
│                                                                         │
│ ★ Vergelijkbaar werk dat jij eerder beoordeelde · 5           [F3, F4]  │
│   Van de 5 meest vergelijkbare: 3× niveau 2 · 2× niveau 3               │
│   ┌──────────────────────────────────────────────────────────────────┐  │
│   │ Sem de Wit · 14-03-2026        [niveau 2]                    →   │  │
│   │ "Planning per sprint is zichtbaar, de afstemming met de PO …"    │  │
│   ├──────────────────────────────────────────────────────────────────┤  │
│   │ Noor Hof · 02-06-2026          [niveau 3]                    →   │  │
│   │ "Stuurt bij op basis van de burndown en legt keuzes uit …"       │  │
│   ├──────────────────────────────────────────────────────────────────┤  │
│   │ … (nog 3)                                                        │  │
│   └──────────────────────────────────────────────────────────────────┘  │
│   Gelijkenis gaat over het onderwerp, niet over de kwaliteit.           │
│                                                                         │
│ ★ Eerder bij deze student (door jou) · 2                          [F7]  │
│   12-03-2026  [niveau 1]  "Begint met een sprintplanning, …"        →   │
│   20-06-2026  [niveau 2]  "Plant zelfstandig, nog weinig bijsturen" →   │
│                                                                         │
│ Bewijsstukken · 6 in deze semesterperiode      (bestaand)               │
│   Sprintplanning-S3.pdf                                                 │
│   Retro-sprint4.docx   ★ lijkt op "Retro-sprint2.docx" (12-03-2026) [F7]│
│                                                                         │
│ Feedbackvragen · 1                             (bestaand)               │
│                                                                         │
│ ▸ ★ Thema's in jouw toelichtingen bij PL · 4                      [F8]  │
│     (ingeklapt; open:)                                                  │
│     • Afstemming met de opdrachtgever ontbreekt   · 9 beoordelingen  ▸  │
│     • Sprintdoelen te groot                       · 6 beoordelingen  ▸  │
│     • Bijsturen op basis van retro                · 5 beoordelingen  ▸  │
│     • Plannen zonder schattingen                  · 3 beoordelingen  ▸  │
│     Namen van de thema's gemaakt door het lokale taalmodel.             │
└─────────────────────────────────────────────────────────────────────────┘
```

- Met "Namen verbergen" aan (spec 033) staan er initialen in plaats van namen.
- `→` opent die eerdere evaluatie (de evaluatiepagina van dat verzoek).
- Een thema uitklappen toont de beoordelingen in dat thema, in dezelfde vorm als de lijst van F3.
- Nog geen embeddings? Dan staat er op de plek van de ★-blokken één regel: "Nog niet beschikbaar: haal eerst je eerdere beoordelingen op in AI-advies instellen › Embeddingmodel."

## 2. Blok "Advies (AI)", Jouw oordeel (spec 040, F24)

```
┌─ Jouw oordeel ──────────────────────────────────────────────────────────┐
│ PL Plannen (coach)   [Niveau… ▾]   [ Waarom dit niveau?             ]   │
│   ▸ ★ Jouw toelichtingen bij vergelijkbaar werk (3)               [F6]  │
│       niveau 2 · 14-03-2026 · "Planning per sprint is zichtbaar, …"     │
│       niveau 3 · 02-06-2026 · "Stuurt bij op basis van de burndown …"   │
└─────────────────────────────────────────────────────────────────────────┘
```

En onder "Wat gaat er naar het model?" komt een regel bij (F5): "5 vergelijkbare beoordelingen van jou per vaardigheid, met niveau en toelichting."

## 3. Instellingen › AI-advies instellen: nieuwe kaart (F9)

Tussen "Lokaal model (Ollama)" en "Claude (via internet)".

```
┌─ Embeddingmodel (Ollama) ───────────────────────────────────────────────┐
│ Om vergelijkbaar werk te vinden zet het dashboard teksten om naar       │
│ getallen (embeddings). Daarvoor is een apart, klein model nodig.        │
│                                                                         │
│ Model  [bge-m3 (aangeraden) ▾]          ✓ staat in Ollama               │
│        [Model downloaden]  (als het nog ontbreekt; met voortgang)       │
│                                                                         │
│ Jouw beoordelingen                                                      │
│   412 beoordelingen · 1.180 bewijsstukken · 9.340 stukken tekst         │
│   Laatst bijgewerkt 24-11-2026 14:02                                    │
│   [Alles ophalen en embedden]   (eerste keer; daarna vanzelf)           │
│                                                                         │
│   ⟳ Bezig: bewijsstukken ophalen 312 van 1.180 …     [Stoppen]          │
└─────────────────────────────────────────────────────────────────────────┘
```
