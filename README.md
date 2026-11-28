# Studien-Dashboard (Prototyp)

Terminalanwendung zur Verfolgung des Studienfortschritts (Semester, Module,
Noten, ECTS, Notendurchschnitt). Der Fortschritt wird in `studiengang.json`
gespeichert. Es werden nur Module der Python-Standardbibliothek verwendet.

## Start

Voraussetzung: Python 3.10 oder neuer.

    python dashboard.py

Unter Windows ggf. `py dashboard.py`.

## Dateien

| Datei | Inhalt |
|---|---|
| `dashboard.py` | gesamtes Programm (Entitäten, Anzeige, Speicher, Programmsteuerung, Programm) |
| `studiengang.json` | Beispieldaten, werden bei Änderungen automatisch aktualisiert |

Module werden über Semester- und Modulnummer angesprochen (z. B. `1.5` =
Semester 1, Modul 5), wie im Dashboard angezeigt.
