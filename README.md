# 🎹 KM61 Midi Keyboard — 3D MIDI Studio Workstation

Youtube Page KMBeatz 61

[![YouTube](https://shields.io)](https://www.youtube.com/Duisburg55)

> **Direct Download for macOS:** Download the standalone app (`KM61-Midi-Keyboard-macOS.zip`) from **[Releases](https://github.com)**, unzip it, and open **`KM61 Midi Keyboard.app`** via **Right-Click → Open** on first launch.

A virtual 3D MIDI keyboard and studio workstation for **macOS** (with **English / German** UI toggle built-in), built with Python, Pygame, and Mido. Designed for playing chords, melodies, drum patterns, and dragging generated MIDI progressions directly into DAWs like **FL Studio**, **Logic Pro**, or **Ableton Live**.

## ✨ Features

* **Bilingual Interface (`EN` / `DE`):** Switch seamlessly between English and German directly inside the top toolbar.
* **Virtual MIDI Port & Master Clock Sync:** Automatically creates a virtual MIDI output (`Mac 3D MIDI Keyboard`) and sends 24 PPQN master MIDI clock signals to your DAW.
* **AI Chord Guru & Genre Presets:** Generates chord progressions, basslines, and lead melodies for *G-Funk, Westcoast, Boom Bap, Trap, R&B, Drill, Afrobeats, Turkish,* and *Arabic*.
* **Native MIDI Drag-and-Drop (macOS):** Drag generated **Chords**, **Basslines**, or **Lead Melodies** straight from the app window into your DAW timeline.
* **Scale-Lock & Arpeggiator:** Stay locked in key (*Minor, Dorian, Phrygian, Hijaz, Kürdi*, etc.) or use built-in arpeggiator modes including Trap triplets (`1/16T`).
* **Custom Chord Mapping & Live Detection:** Bind any chord to individual keyboard keys (`MAP`) with persistent storage and real-time chord name recognition.
* **8 MPC Drum Pads & 6 Studio Knobs:** Send MIDI CC messages (`Cutoff`, `Resonance`, `Reverb`, `Chorus`) plus real-time `Strum` and `Humanize` controls.
* **Always-on-Top & Floating Mini-Mode:** Pin the keyboard above your DAW (`PIN`) or collapse it into a floating widget (`MINI`).

## 🚀 Run from Source

```bash
git clone https://github.com
cd KMBeatz61-MIDI-Workstation
pip install -r requirements.txt
python3 main.py
```

## 🎹 Keyboard Controls

| Key | Action |
| :--- | :--- |
| **Y – -** / **Q – +** | Play notes (2 octaves + black keys on `2, 3, 5, 6, 7, 9, 0`) |
| **Left / Right Arrow** | Shift octave (`C1` – `C6`) |
| **Up / Down Arrow** | Adjust note velocity |
| **Spacebar** | Hold sustain pedal (CC 64) |
| **ESC** | Panic button (Stop all active MIDI notes & reset pitch) |
| **Right-Click on Key** | Clear mapped chord from a key |


---

## 🎬 Creator & Links

* **YouTube:** [KMBeatz (@Duisburg55)](https://www.youtube.com/Duisburg55)

## 📄 License
MIT License — see [LICENSE](LICENSE) for details.
