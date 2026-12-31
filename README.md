# 🎹 KM61 Midi Keyboard — 3D MIDI Studio Workstation

<img width="1347" height="630" alt="Bildschirmfoto 2026-12-31 um 15 40 43" src="https://github.com/user-attachments/assets/3fbdea0b-2716-4374-9c56-3575ae20794a" />


Ein virtuelles 3D-MIDI-Keyboard und Studio-Tool für **macOS**, entwickelt mit Python, Pygame und Mido. Perfekt zum Einspielen von Akkorden, Melodien, Drum-Patterns und zum direkten Drag-and-Drop von MIDI-Dateien in DAWs wie **FL Studio**, **Logic Pro** oder **Ableton Live**.

## ✨ Features

* **Virtueller MIDI-Port & Clock-Sync:** Erstellt automatisch einen virtuellen MIDI-Port (`Mac 3D MIDI Keyboard`) und sendet Master-MIDI-Clock-Signale an deine DAW.
* **AI Chord Guru & Genre-Presets:** Generiert Akkordfolgen, Basslines und Lead-Melodien für *G-Funk, Westcoast, Boom Bap, Trap, R&B, Drill, Afrobeats, Türkisch* und *Arabisch*.
* **MIDI Drag-and-Drop (macOS):** Ziehe generierte **Chords**, **Basslines** oder **Lead-Melodien** direkt per Maus aus dem Fenster in deine DAW.
* **Scale-Lock & Arpeggiator:** Spiele immer in der richtigen Tonart (*Minor, Dorian, Phrygian, Hijaz, Kürdi* u.v.m.) oder nutze integrierte Arpeggiator-Modi inklusive Trap-Triplets (`1/16T`).
* **Chord-Mapping & Live-Erkennung:** Binde beliebige Akkorde auf einzelne Tastaturtasten (`MAP CHORD`).
* **8 MPC Drum-Pads & 6 Studio-Knobs:** Sende MIDI-CC-Befehle (`Cutoff`, `Resonance`, `Reverb`, `Chorus`) sowie `Strum`- und `Humanize`-Werte.

## 🚀 Installation & Start

```bash
git clone https://github.com/Kmbeatz/KMBeatz61-MIDI-Workstation.git
cd KMBeatz61-MIDI-Workstation
pip install -r requirements.txt
python3 main.py
```

## 🎹 Tastatur-Steuerung

| Taste | Funktion |
| :--- | :--- |
| **Y – -** / **Q – +** | Klaviatur spielen (2 Oktaven + schwarze Tasten auf `2, 3, 5, 6, 7, 9, 0`) |
| **Pfeil Links / Rechts** | Oktave wechseln (`C1` – `C6`) |
| **Pfeil Hoch / Runter** | Anschlagstärke (Velocity) anpassen |
| **Leertaste (Space)** | Sustain-Pedal halten |
| **ESC** | Panic-Button (Alle hängenden MIDI-Noten stoppen) |
| **Rechtsklick auf Taste** | Belegten Akkord von einer Taste löschen |

## 📄 Lizenz
MIT-Lizenz — siehe [LICENSE](LICENSE).
