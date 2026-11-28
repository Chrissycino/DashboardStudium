"""Studien-Dashboard: "Angewandte Künstliche Intelligenz" - Bachelor Studiengang

Start:  python dashboard.py

Aufbau dieser Datei (von den fachlichen zu den technischen Klassen):
  1. Fachliche Klassen: KursStatus, Pruefungsleistung, Modul, Semester, Studiengang
  2. Anzeige:            Textausgabe des Dashboards
  3. Speicher:           Laden und Speichern als JSON-Datei (studiengang.json)
  4. Programmsteuerung:  Menue, Eingaben, Delegation an die fachlichen Klassen
  5. Programm:           Programmeinstieg, erzeugt und verbindet die Objekte

Es werden nur Module der Python-Standardbibliothek verwendet.
"""

import json
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import Enum
from pathlib import Path

# Pfad der Datendatei (liegt neben dieser Datei)
DATEIPFAD = Path(__file__).resolve().parent / "studiengang.json"


# ======================================================================
# 1. Fachliche Klassen
# ======================================================================


class KursStatus(Enum):
    """Bearbeitungsstand eines Moduls."""

    OFFEN = "offen"
    IN_BEARBEITUNG = "in Bearbeitung"
    BESTANDEN = "bestanden"


class Pruefungsleistung:
    """Prüfungsleistung eines Moduls mit Status sowie optionaler Note und Datum.

    Note und Datum sind optional ([0..1]): Solange das Modul nicht bestanden
    ist, haben beide den Wert None. Von außen sind alle Werte nur lesbar,
    verändert werden sie ausschließlich über status_setzen() und
    note_eintragen().
    """

    BESTE_NOTE = Decimal("1.0")
    SCHLECHTESTE_BESTANDENE_NOTE = Decimal("4.0")

    def __init__(self):
        """Erzeugt eine Prüfungsleistung im Status OFFEN ohne Note und Datum."""
        self._status = KursStatus.OFFEN
        self._note = None
        self._datum = None

    @property
    def status(self) -> KursStatus:
        """Aktueller Status (nur lesbar)."""
        return self._status

    @property
    def note(self):
        """Note als Decimal oder None, wenn noch keine Note vorliegt (nur lesbar)."""
        return self._note

    @property
    def datum(self):
        """Prüfungsdatum oder None, wenn noch keine Prüfung abgelegt wurde (nur lesbar)."""
        return self._datum

    def status_setzen(self, neuer_status: KursStatus) -> None:
        """Setzt den Status auf OFFEN oder IN_BEARBEITUNG.

        BESTANDEN lässt sich nur über note_eintragen() setzen, damit Status,
        Note und Datum nie im Widerspruch stehen.

        Raises:
            ValueError: bei ungültigem Status oder bereits bestandenem Modul.
        """
        if not isinstance(neuer_status, KursStatus):
            raise ValueError("Ungültiger Status.")
        if neuer_status == KursStatus.BESTANDEN:
            raise ValueError("Der Status BESTANDEN wird nur durch das Eintragen einer Note gesetzt.")
        if self._status == KursStatus.BESTANDEN:
            raise ValueError("Ein bestandenes Modul kann nicht zurückgesetzt werden.")
        self._status = neuer_status

    def note_eintragen(self, note, datum: date) -> None:
        """Trägt Note und Prüfungsdatum ein und setzt den Status auf BESTANDEN.

        Raises:
            ValueError: wenn die Note keine Zahl zwischen 1,0 und 4,0 ist
                oder das Datum kein Datum ist.
        """
        try:
            note = Decimal(str(note))
        except InvalidOperation:
            raise ValueError("Die Note muss eine Zahl sein.") from None
        if not note.is_finite() or not self.BESTE_NOTE <= note <= self.SCHLECHTESTE_BESTANDENE_NOTE:
            raise ValueError("Eine bestandene Note liegt zwischen 1,0 und 4,0.")
        if not isinstance(datum, date):
            raise ValueError("Das Prüfungsdatum muss ein Datum sein.")
        self._note = note
        self._datum = datum
        self._status = KursStatus.BESTANDEN


class Modul:
    """Ein Modul des Studiengangs mit genau einer Prüfungsleistung.

    Modul gibt Status, Note und Datum an seine Prüfungsleistung weiter, damit
    andere Klassen nicht auf die tiefere Ebene zugreifen müssen.
    """

    def __init__(self, name: str, ects: int, ist_wahlpflicht: bool = False):
        """Erzeugt ein Modul samt eigener Prüfungsleistung.

        Raises:
            ValueError: bei leerem Namen oder nicht positiven ECTS.
        """
        if not name or not name.strip():
            raise ValueError("Der Modulname darf nicht leer sein.")
        if not isinstance(ects, int) or ects <= 0:
            raise ValueError("Die ECTS müssen eine positive ganze Zahl sein.")
        self._name = name.strip()
        self._ects = ects
        self._ist_wahlpflicht = bool(ist_wahlpflicht)
        self._pruefungsleistung = Pruefungsleistung()

    @property
    def name(self) -> str:
        """Name des Moduls (nur lesbar)."""
        return self._name

    @property
    def ects(self) -> int:
        """ECTS-Punkte des Moduls (nur lesbar)."""
        return self._ects

    @property
    def ist_wahlpflicht(self) -> bool:
        """True, wenn es sich um ein Wahlpflichtmodul handelt (nur lesbar)."""
        return self._ist_wahlpflicht

    @property
    def status(self) -> KursStatus:
        """Status des Moduls (aus der Prüfungsleistung)."""
        return self._pruefungsleistung.status

    @property
    def note(self):
        """Note als Decimal oder None (aus der Prüfungsleistung)."""
        return self._pruefungsleistung.note

    @property
    def datum(self):
        """Prüfungsdatum oder None (aus der Prüfungsleistung)."""
        return self._pruefungsleistung.datum

    def status_setzen(self, neuer_status: KursStatus) -> None:
        """Setzt den Status (siehe Pruefungsleistung.status_setzen)."""
        self._pruefungsleistung.status_setzen(neuer_status)

    def note_eintragen(self, note, datum: date) -> None:
        """Trägt Note und Prüfungsdatum ein (siehe Pruefungsleistung.note_eintragen)."""
        self._pruefungsleistung.note_eintragen(note, datum)


class Semester:
    """Ein Semester, das seine Module selbst erzeugt und verwaltet."""

    def __init__(self, nummer: int):
        """Erzeugt ein Semester mit der angegebenen Nummer (ab 1).

        Raises:
            ValueError: wenn die Nummer keine positive ganze Zahl ist.
        """
        if not isinstance(nummer, int) or nummer < 1:
            raise ValueError("Die Semesternummer muss eine positive ganze Zahl sein.")
        self._nummer = nummer
        self._module = []

    @property
    def nummer(self) -> int:
        """Nummer des Semesters (nur lesbar)."""
        return self._nummer

    @property
    def module(self) -> tuple:
        """Module des Semesters als unveränderliche Sicht."""
        return tuple(self._module)

    def modul_hinzufuegen(self, name: str, ects: int, ist_wahlpflicht: bool = False) -> Modul:
        """Erzeugt ein Modul in diesem Semester und gibt es zurück."""
        modul = Modul(name, ects, ist_wahlpflicht)
        self._module.append(modul)
        return modul


class Studiengang:
    """Der gesamte Studiengang mit Zielen und berechneten Kennzahlen."""

    def __init__(self, name: str, start_datum: date, end_datum: date,
                 ziel_notendurchschnitt: Decimal, ziel_gesamt_ects: int):
        """Erzeugt einen Studiengang ohne Semester.

        Raises:
            ValueError: bei leerem Namen, Ende vor Start oder nicht positiven Zielen.
        """
        if not name or not name.strip():
            raise ValueError("Der Name des Studiengangs darf nicht leer sein.")
        if end_datum <= start_datum:
            raise ValueError("Das Enddatum muss nach dem Startdatum liegen.")
        if ziel_gesamt_ects <= 0:
            raise ValueError("Die Ziel-ECTS müssen positiv sein.")
        self._name = name.strip()
        self._start_datum = start_datum
        self._end_datum = end_datum
        self._ziel_notendurchschnitt = ziel_notendurchschnitt
        self._ziel_gesamt_ects = ziel_gesamt_ects
        self._semester = []

    @property
    def name(self) -> str:
        """Name des Studiengangs (nur lesbar)."""
        return self._name

    @property
    def start_datum(self) -> date:
        """Startdatum des Studiums (nur lesbar)."""
        return self._start_datum

    @property
    def end_datum(self) -> date:
        """Geplantes Enddatum des Studiums (nur lesbar)."""
        return self._end_datum

    @property
    def ziel_notendurchschnitt(self) -> Decimal:
        """Angestrebter Notendurchschnitt (nur lesbar)."""
        return self._ziel_notendurchschnitt

    @property
    def ziel_gesamt_ects(self) -> int:
        """Für den Abschluss nötige ECTS-Punkte (nur lesbar)."""
        return self._ziel_gesamt_ects

    @property
    def semester(self) -> tuple:
        """Semester des Studiengangs als unveränderliche Sicht."""
        return tuple(self._semester)

    def semester_hinzufuegen(self, nummer: int) -> Semester:
        """Erzeugt ein Semester in diesem Studiengang und gibt es zurück.

        Das Semester wird hier erzeugt und nicht von außen übergeben
        (Komposition).

        Raises:
            ValueError: wenn die Semesternummer schon vergeben ist.
        """
        if any(s.nummer == nummer for s in self._semester):
            raise ValueError(f"Semester {nummer} existiert bereits.")
        neues_semester = Semester(nummer)
        self._semester.append(neues_semester)
        self._semester.sort(key=lambda s: s.nummer)
        return neues_semester

    def modul_suchen(self, semester_nr: int, modul_nr: int) -> Modul:
        """Liefert das Modul mit der laufenden Nummer modul_nr (ab 1) im Semester.

        Raises:
            ValueError: wenn Semester oder Modul nicht existieren.
        """
        for semester in self._semester:
            if semester.nummer == semester_nr:
                if 1 <= modul_nr <= len(semester.module):
                    return semester.module[modul_nr - 1]
                raise ValueError(f"Semester {semester_nr} hat kein Modul {modul_nr}.")
        raise ValueError(f"Semester {semester_nr} existiert nicht.")

    def _alle_module(self) -> list:
        """Alle Module aller Semester als Liste."""
        return [modul for semester in self._semester for modul in semester.module]

    def aktueller_notendurchschnitt(self):
        """Durchschnitt aller vorhandenen Noten als Decimal, None ohne Noten."""
        noten = [m.note for m in self._alle_module() if m.note is not None]
        if not noten:
            return None
        return sum(noten) / len(noten)

    def erreichte_ects(self) -> int:
        """Summe der ECTS aller bestandenen Module (wird bei jedem Aufruf neu berechnet)."""
        return sum(m.ects for m in self._alle_module() if m.status == KursStatus.BESTANDEN)

    def fortschritt_prozent(self) -> Decimal:
        """Anteil der erreichten an den nötigen ECTS in Prozent."""
        return Decimal(self.erreichte_ects()) * 100 / Decimal(self._ziel_gesamt_ects)

    def geplante_dauer_jahre(self) -> Decimal:
        """Geplante Studiendauer in Jahren, auf eine Nachkommastelle gerundet."""
        tage = (self._end_datum - self._start_datum).days
        return (Decimal(tage) / Decimal("365.25")).quantize(Decimal("0.1"))


# ======================================================================
# 2. Anzeige
# ======================================================================


class Anzeige:
    """Erzeugt die Textausgabe. Speichert selbst keine Daten.

    Alle Inhalte werden einspaltig von oben nach unten ausgegeben. Der
    Bearbeitungsstatus wird durch Symbole gekennzeichnet:
    [X] bestanden, [~] in Bearbeitung, [ ] offen.
    """

    SYMBOLE = {
        KursStatus.BESTANDEN: "[X]",
        KursStatus.IN_BEARBEITUNG: "[~]",
        KursStatus.OFFEN: "[ ]",
    }
    TRENNLINIE = "=" * 44

    def darstellen(self, studiengang: Studiengang) -> str:
        """Liefert das komplette Dashboard als Text.

        Args:
            studiengang: der anzuzeigende Studiengang.
        """
        zeilen = [
            self.TRENNLINIE,
            f'"{studiengang.name}" - Bachelor Studiengang',
            f"Start: {studiengang.start_datum:%d.%m.%Y}  Ende: {studiengang.end_datum:%d.%m.%Y}",
            self.TRENNLINIE,
            f"ECTS: {studiengang.erreichte_ects()} / {studiengang.ziel_gesamt_ects} "
            f"({studiengang.fortschritt_prozent():.1f}%)",
            f"Notendurchschnitt: {self._note_text(studiengang.aktueller_notendurchschnitt())} "
            f"(Ziel <= {studiengang.ziel_notendurchschnitt:.1f})",
            f"geplante Dauer: {studiengang.geplante_dauer_jahre()} Jahre",
            self.TRENNLINIE,
        ]
        for semester in studiengang.semester:
            zeilen.append("")
            zeilen.append(f"--- Semester {semester.nummer} ---")
            for nummer, modul in enumerate(semester.module, start=1):
                zeile = f"{semester.nummer}.{nummer} {self.SYMBOLE[modul.status]} {modul.name}"
                if modul.ist_wahlpflicht:
                    zeile += " (Wahlpflicht)"
                if modul.note is not None:
                    zeile += f"  Note {modul.note:.1f}"
                zeilen.append(zeile)
        return "\n".join(zeilen)

    def menue_darstellen(self) -> str:
        """Liefert das Hauptmenü als Text."""
        return (
            "\n--- Menü ---\n"
            "1  Dashboard anzeigen\n"
            "2  Semester hinzufügen\n"
            "3  Modul hinzufügen\n"
            "4  Modulstatus ändern\n"
            "5  Note eintragen\n"
            "0  Beenden"
        )

    @staticmethod
    def _note_text(note) -> str:
        """Formatiert eine Note oder '-' wenn noch keine Note vorliegt."""
        return "-" if note is None else f"{note:.1f}"


# ======================================================================
# 3. Speicher
# ======================================================================


class Speicher:
    """Liest und schreibt den Studiengang in eine JSON-Datei.

    Hier erfolgt die gesamte Umwandlung zwischen Objekten und JSON-tauglichen
    Werten. JSON kennt nur Text, Zahlen, Wahrheitswerte, null, Listen und
    Objekte, deshalb gilt:

        KursStatus (Enum) <-> Name als Text, z. B. "BESTANDEN"
        date              <-> ISO-Text, z. B. "2026-03-14"
        Decimal           <-> Text, z. B. "2.3" (float waere ungenau)
        fehlende Werte    <-> null
    """

    def __init__(self, dateipfad):
        """Args: dateipfad: Pfad der JSON-Datei."""
        self._dateipfad = dateipfad

    def speichern(self, studiengang: Studiengang) -> None:
        """Schreibt den Studiengang in die JSON-Datei."""
        daten = self._studiengang_zu_daten(studiengang)
        with open(self._dateipfad, "w", encoding="utf-8") as datei:
            json.dump(daten, datei, indent=2, ensure_ascii=False)

    def laden(self) -> Studiengang:
        """Liest die JSON-Datei und baut den Studiengang daraus auf.

        Raises:
            OSError: wenn die Datei nicht gelesen werden kann.
            ValueError: bei ungültigem JSON oder ungültigen Werten.
            KeyError: wenn ein erwarteter Eintrag in der Datei fehlt.
        """
        with open(self._dateipfad, "r", encoding="utf-8") as datei:
            daten = json.load(datei)
        return self._daten_zu_studiengang(daten)

    # --- Objekte -> JSON-taugliche Werte ---------------------------------

    def _studiengang_zu_daten(self, studiengang: Studiengang) -> dict:
        return {
            "name": studiengang.name,
            "start_datum": studiengang.start_datum.isoformat(),
            "end_datum": studiengang.end_datum.isoformat(),
            "ziel_notendurchschnitt": str(studiengang.ziel_notendurchschnitt),
            "ziel_gesamt_ects": studiengang.ziel_gesamt_ects,
            "semester": [self._semester_zu_daten(s) for s in studiengang.semester],
        }

    def _semester_zu_daten(self, semester: Semester) -> dict:
        return {
            "nummer": semester.nummer,
            "module": [self._modul_zu_daten(m) for m in semester.module],
        }

    def _modul_zu_daten(self, modul: Modul) -> dict:
        return {
            "name": modul.name,
            "ects": modul.ects,
            "ist_wahlpflicht": modul.ist_wahlpflicht,
            "status": modul.status.name,
            "note": str(modul.note) if modul.note is not None else None,
            "datum": modul.datum.isoformat() if modul.datum is not None else None,
        }

    # --- JSON-taugliche Werte -> Objekte ---------------------------------

    def _daten_zu_studiengang(self, daten: dict) -> Studiengang:
        """Baut den Studiengang nur über dessen öffentliche Operationen auf.

        Dadurch gelten Validierung und Komposition auch für geladene Daten.
        """
        studiengang = Studiengang(
            daten["name"],
            date.fromisoformat(daten["start_datum"]),
            date.fromisoformat(daten["end_datum"]),
            Decimal(daten["ziel_notendurchschnitt"]),
            daten["ziel_gesamt_ects"],
        )
        for semester_daten in daten["semester"]:
            semester = studiengang.semester_hinzufuegen(semester_daten["nummer"])
            for modul_daten in semester_daten["module"]:
                modul = semester.modul_hinzufuegen(
                    modul_daten["name"], modul_daten["ects"], modul_daten["ist_wahlpflicht"]
                )
                status = KursStatus[modul_daten["status"]]
                if status == KursStatus.BESTANDEN:
                    modul.note_eintragen(
                        Decimal(modul_daten["note"]),
                        date.fromisoformat(modul_daten["datum"]),
                    )
                else:
                    modul.status_setzen(status)
        return studiengang


# ======================================================================
# 4. Programmsteuerung
# ======================================================================


class Programmsteuerung:
    """Nimmt Eingaben entgegen und delegiert an Studiengang, Anzeige und Speicher.

    Die Klasse enthält keine Fachlogik. Jeder Anwendungsfall hat eine eigene
    Operation (semester_hinzufuegen, modul_hinzufuegen, modul_status_aendern,
    note_eintragen). Nach jeder Änderung wird automatisch gespeichert und das
    Dashboard neu angezeigt.
    """

    def __init__(self, studiengang: Studiengang, anzeige: Anzeige, speicher: Speicher):
        """Args: die von Programm erzeugten und verbundenen Objekte."""
        self._studiengang = studiengang
        self._anzeige = anzeige
        self._speicher = speicher

    # --- Programmablauf --------------------------------------------------

    def starten(self) -> None:
        """Zeigt das Dashboard und führt die Menüschleife bis zum Beenden aus."""
        menuepunkte = {
            "1": self.dashboard_anzeigen,
            "2": self._dialog_semester,
            "3": self._dialog_modul,
            "4": self._dialog_status,
            "5": self._dialog_note,
        }
        self.dashboard_anzeigen()
        while True:
            print(self._anzeige.menue_darstellen())
            try:
                auswahl = input("Auswahl: ").strip()
            except EOFError:
                return
            if auswahl == "0":
                print("Auf Wiedersehen!")
                return
            if auswahl not in menuepunkte:
                print("Unbekannte Auswahl. Bitte eine Zahl aus dem Menü eingeben.")
                continue
            try:
                menuepunkte[auswahl]()
            except ValueError as fehler:
                print(f"Fehler: {fehler}")
            except EOFError:
                return

    # --- Anwendungsfälle -------------------------------------------------

    def dashboard_anzeigen(self) -> None:
        """Gibt das Dashboard aus."""
        print(self._anzeige.darstellen(self._studiengang))

    def semester_hinzufuegen(self, nummer: int) -> None:
        """Fügt ein Semester hinzu."""
        self._studiengang.semester_hinzufuegen(nummer)
        self._nach_aenderung()

    def modul_hinzufuegen(self, semester_nr: int, name: str, ects: int,
                          ist_wahlpflicht: bool) -> None:
        """Fügt dem angegebenen Semester ein Modul hinzu."""
        semester = next((s for s in self._studiengang.semester if s.nummer == semester_nr), None)
        if semester is None:
            raise ValueError(f"Semester {semester_nr} existiert nicht.")
        semester.modul_hinzufuegen(name, ects, ist_wahlpflicht)
        self._nach_aenderung()

    def modul_status_aendern(self, semester_nr: int, modul_nr: int,
                             neuer_status: KursStatus) -> None:
        """Ändert den Status eines Moduls (OFFEN oder IN_BEARBEITUNG)."""
        modul = self._studiengang.modul_suchen(semester_nr, modul_nr)
        modul.status_setzen(neuer_status)
        self._nach_aenderung()

    def note_eintragen(self, semester_nr: int, modul_nr: int, note: Decimal, datum) -> None:
        """Trägt Note und Prüfungsdatum eines Moduls ein."""
        modul = self._studiengang.modul_suchen(semester_nr, modul_nr)
        modul.note_eintragen(note, datum)
        self._nach_aenderung()

    def daten_speichern(self) -> None:
        """Speichert den Studiengang in die Datei."""
        self._speicher.speichern(self._studiengang)

    def _nach_aenderung(self) -> None:
        """Speichert automatisch und zeigt das aktualisierte Dashboard."""
        self.daten_speichern()
        self.dashboard_anzeigen()

    # --- Dialoge: Eingaben lesen, prüfen, Operation aufrufen -------------

    def _dialog_semester(self) -> None:
        self.semester_hinzufuegen(self._lese_ganzzahl("Semesternummer: "))

    def _dialog_modul(self) -> None:
        semester_nr = self._lese_ganzzahl("In welches Semester? ")
        name = input("Modulname: ").strip()
        ects = self._lese_ganzzahl("ECTS: ")
        ist_wahlpflicht = input("Wahlpflichtmodul? (j/n): ").strip().lower() == "j"
        self.modul_hinzufuegen(semester_nr, name, ects, ist_wahlpflicht)

    def _dialog_status(self) -> None:
        semester_nr = self._lese_ganzzahl("Semesternummer: ")
        modul_nr = self._lese_ganzzahl("Modulnummer im Semester: ")
        auswahl = input("Neuer Status (1 = offen, 2 = in Bearbeitung): ").strip()
        stati = {"1": KursStatus.OFFEN, "2": KursStatus.IN_BEARBEITUNG}
        if auswahl not in stati:
            raise ValueError("Bitte 1 oder 2 eingeben. Bestanden wird über die Note gesetzt.")
        self.modul_status_aendern(semester_nr, modul_nr, stati[auswahl])

    def _dialog_note(self) -> None:
        semester_nr = self._lese_ganzzahl("Semesternummer: ")
        modul_nr = self._lese_ganzzahl("Modulnummer im Semester: ")
        note = self._lese_dezimalzahl("Note (z. B. 2,3): ")
        datum = self._lese_datum("Prüfungsdatum (TT.MM.JJJJ): ")
        self.note_eintragen(semester_nr, modul_nr, note, datum)

    @staticmethod
    def _lese_ganzzahl(frage: str) -> int:
        text = input(frage).strip()
        try:
            return int(text)
        except ValueError:
            raise ValueError("Bitte eine ganze Zahl eingeben.") from None

    @staticmethod
    def _lese_dezimalzahl(frage: str) -> Decimal:
        text = input(frage).strip().replace(",", ".")
        try:
            return Decimal(text)
        except InvalidOperation:
            raise ValueError("Bitte eine Zahl eingeben, z. B. 2,3.") from None

    @staticmethod
    def _lese_datum(frage: str):
        text = input(frage).strip()
        try:
            return datetime.strptime(text, "%d.%m.%Y").date()
        except ValueError:
            raise ValueError("Bitte ein Datum im Format TT.MM.JJJJ eingeben.") from None


# ======================================================================
# 5. Programm (Einstieg)
# ======================================================================


class Programm:
    """Setzt die Anwendung zusammen (Speicher, Anzeige, Programmsteuerung)."""

    def main(self) -> None:
        """Lädt den Studiengang und startet die Programmsteuerung."""
        speicher = Speicher(DATEIPFAD)
        try:
            studiengang = speicher.laden()
        except FileNotFoundError:
            print(f"Die Datei {DATEIPFAD} wurde nicht gefunden.")
            return
        except (OSError, ValueError, KeyError) as fehler:
            print(f"Die Datei {DATEIPFAD} konnte nicht gelesen werden: {fehler!r}")
            return
        anzeige = Anzeige()
        programmsteuerung = Programmsteuerung(studiengang, anzeige, speicher)
        programmsteuerung.starten()


if __name__ == "__main__":
    # Sorgt fuer korrekte Umlaute in der Windows-Konsole.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    Programm().main()
