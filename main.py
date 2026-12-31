import os
import sys
import math
import random
import tempfile
import threading
import time
import pygame
import mido

try:
    from AppKit import NSApp, NSFloatingWindowLevel, NSNormalWindowLevel, NSURL, NSDraggingItem
    HAS_COCOA = True
except Exception:
    HAS_COCOA = False

PORT_NAME = "Mac 3D MIDI Keyboard"

KEY_MAP = {
    # Untere Reihe (Y bis -): C3 bis E4
    pygame.K_y: 0, pygame.K_s: 1, pygame.K_x: 2, pygame.K_d: 3,
    pygame.K_c: 4, pygame.K_v: 5, pygame.K_g: 6, pygame.K_b: 7,
    pygame.K_h: 8, pygame.K_n: 9, pygame.K_j: 10, pygame.K_m: 11,
    pygame.K_COMMA: 12, pygame.K_l: 13, pygame.K_PERIOD: 14,
    pygame.K_SEMICOLON: 15, pygame.K_MINUS: 16,
    # Obere Reihe (Q bis +) & echte schwarze Tasten (2, 3, 5, 6, 7, 9, 0)
    pygame.K_q: 12, pygame.K_2: 13, pygame.K_w: 14, pygame.K_3: 15,
    pygame.K_e: 16, pygame.K_r: 17, pygame.K_5: 18, pygame.K_t: 19,
    pygame.K_6: 20, pygame.K_z: 21, pygame.K_7: 22, pygame.K_u: 23,
    pygame.K_i: 24, pygame.K_9: 25, pygame.K_o: 26, pygame.K_0: 27,
    pygame.K_p: 28, pygame.K_LEFTBRACKET: 29,
    pygame.K_RIGHTBRACKET: 31, pygame.K_PLUS: 31,
}

CHAR_MAP = {
    "y": 0, "s": 1, "x": 2, "d": 3, "c": 4, "v": 5, "g": 6,
    "b": 7, "h": 8, "n": 9, "j": 10, "m": 11,
    ",": 12, "l": 13, ".": 14, "ö": 15, "-": 16,
    "q": 12, "2": 13, "w": 14, "3": 15, "e": 16, "r": 17, "5": 18,
    "t": 19, "6": 20, "z": 21, "7": 22, "u": 23,
    "i": 24, "9": 25, "o": 26, "0": 27, "p": 28, "ü": 29, "+": 31,
}

KEY_LABELS = {
    0: "Y", 1: "S", 2: "X", 3: "D", 4: "C", 5: "V", 6: "G",
    7: "B", 8: "H", 9: "N", 10: "J", 11: "M",
    12: ",/Q", 13: "L/2", 14: "./W", 15: "Ö/3", 16: "-/E",
    17: "R", 18: "5", 19: "T", 20: "6", 21: "Z", 22: "7", 23: "U",
    24: "I", 25: "9", 26: "O", 27: "0", 28: "P", 29: "Ü", 31: "+",
}

BLACK_NOTES = {1, 3, 6, 8, 10}
ROOT_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

SCALES = {
    "Minor": {0, 2, 3, 5, 7, 8, 10},
    "Dorian": {0, 2, 3, 5, 7, 9, 10},     # G-Funk / Westcoast
    "Phrygian": {0, 1, 3, 5, 7, 8, 10},   # Dark Trap / Drill
    "Major": {0, 2, 4, 5, 7, 9, 11},
    "HarmMin": {0, 2, 3, 5, 7, 8, 11},
    "Blues": {0, 3, 5, 6, 7, 10},
    "Hicaz/Hijaz": {0, 1, 4, 5, 7, 8, 10},
    "Kürdi": {0, 1, 3, 5, 7, 8, 10},
}

GENRE_CHORDS = {
    "G-Funk": [
        ("Min7", [0, 3, 7, 10]), ("Min9", [0, 3, 7, 10, 14]),
        ("Min11", [0, 3, 7, 10, 14, 17]), ("Dom9", [0, 4, 7, 10, 14]),
        ("Dom13", [0, 4, 7, 10, 14, 21]), ("Maj9", [0, 4, 7, 11, 14]),
        ("m7b5", [0, 3, 6, 10]), ("7#9", [0, 4, 7, 10, 15]),
        ("7b9", [0, 4, 7, 10, 13]), ("Min6/9", [0, 3, 7, 9, 14]),
        ("13sus4", [0, 5, 7, 10, 14, 21]), ("Maj7#5", [0, 4, 8, 11]),
        ("mMaj7", [0, 3, 7, 11]), ("Dim7", [0, 3, 6, 9]),
        ("9sus4", [0, 5, 7, 10, 14]), ("WestLead", [0, 7, 10, 14, 15]),
    ],
    "Westcoast": [
        ("Min9", [0, 3, 7, 10, 14]), ("Dom13", [0, 4, 7, 10, 14, 21]),
        ("7#9", [0, 4, 7, 10, 15]), ("Min11", [0, 3, 7, 10, 14, 17]),
        ("Maj9", [0, 4, 7, 11, 14]), ("7b13", [0, 4, 7, 10, 20]),
        ("m7b5", [0, 3, 6, 10]), ("Sus4/9", [0, 5, 7, 10, 14]),
        ("Min6", [0, 3, 7, 9]), ("Dom7alt", [0, 4, 8, 10, 13]),
        ("Maj6/9", [0, 4, 7, 9, 14]), ("Min7", [0, 3, 7, 10]),
        ("Dim7", [0, 3, 6, 9]), ("Aug7", [0, 4, 8, 10]),
        ("mAdd9", [0, 3, 7, 14]), ("G-Stab", [0, 3, 7, 10, 15]),
    ],
    "Boom Bap": [
        ("Min7", [0, 3, 7, 10]), ("Maj7", [0, 4, 7, 11]),
        ("Min9", [0, 3, 7, 10, 14]), ("Dom7", [0, 4, 7, 10]),
        ("m7b5", [0, 3, 6, 10]), ("Maj9", [0, 4, 7, 11, 14]),
        ("6/9", [0, 4, 7, 9, 14]), ("mMaj9", [0, 3, 7, 11, 14]),
        ("Dom9", [0, 4, 7, 10, 14]), ("7#5#9", [0, 4, 8, 10, 15]),
        ("Dim7", [0, 3, 6, 9]), ("Min11", [0, 3, 7, 10, 14, 17]),
        ("Sus4/7", [0, 5, 7, 10]), ("Maj7#11", [0, 4, 7, 11, 18]),
        ("Min6", [0, 3, 7, 9]), ("Soul13", [0, 4, 7, 10, 14, 21]),
    ],
    "Trap": [
        ("Minor", [0, 3, 7]), ("Min(b6)", [0, 3, 7, 8]),
        ("Phrygian", [0, 1, 7, 8]), ("Sus2", [0, 2, 7]),
        ("Sus4", [0, 5, 7]), ("Dim", [0, 3, 6]),
        ("Dim7", [0, 3, 6, 9]), ("mAdd9", [0, 3, 7, 14]),
        ("Min6", [0, 3, 7, 9]), ("Power5", [0, 7, 12]),
        ("Darkb2", [0, 1, 5, 7]), ("mMaj7", [0, 3, 7, 11]),
        ("Min7", [0, 3, 7, 10]), ("Sus2b6", [0, 2, 7, 8]),
        ("Aug", [0, 4, 8]), ("Quartal", [0, 5, 10, 15]),
    ],
    "R&B": [
        ("Maj9", [0, 4, 7, 11, 14]), ("Min9", [0, 3, 7, 10, 14]),
        ("Min11", [0, 3, 7, 10, 14, 17]), ("Maj7#11", [0, 4, 7, 11, 18]),
        ("6/9", [0, 4, 7, 9, 14]), ("mMaj9", [0, 3, 7, 11, 14]),
        ("13sus4", [0, 5, 7, 10, 14, 21]), ("Add9", [0, 4, 7, 14]),
        ("Dom13", [0, 4, 7, 10, 14, 21]), ("m7b5", [0, 3, 6, 10]),
        ("Maj13", [0, 4, 7, 11, 14, 21]), ("7b9b13", [0, 4, 7, 10, 13, 20]),
        ("Min7", [0, 3, 7, 10]), ("Maj7", [0, 4, 7, 11]),
        ("9sus4", [0, 5, 7, 10, 14]), ("Neo11", [0, 7, 10, 14, 17]),
    ],
    "A-Z All": [
        ("Add9", [0, 4, 7, 14]), ("Aug", [0, 4, 8]),
        ("Dim7", [0, 3, 6, 9]), ("Dom7", [0, 4, 7, 10]),
        ("Dom9", [0, 4, 7, 10, 14]), ("Dom13", [0, 4, 7, 10, 14, 21]),
        ("Maj7", [0, 4, 7, 11]), ("Maj9", [0, 4, 7, 11, 14]),
        ("Min", [0, 3, 7]), ("Min(b6)", [0, 3, 7, 8]),
        ("Min6", [0, 3, 7, 9]), ("Min7", [0, 3, 7, 10]),
        ("Min9", [0, 3, 7, 10, 14]), ("Min11", [0, 3, 7, 10, 14, 17]),
        ("m7b5", [0, 3, 6, 10]), ("Sus4", [0, 5, 7]),
    ],
}

GURU_MODELS = {
    "G-Funk": {
        "bpm": 94, "strum": 0.025,
        "templates": [
            ("90s Compton Cruise", [(0, "Min9"), (5, "Dom13"), (3, "Maj9"), (7, "7#9")]),
            ("G-Funk Smooth Vamp", [(0, "Min7"), (5, "Min7"), (8, "Maj7"), (7, "Min7")]),
            ("Chronic Lead Bounce", [(0, "Min11"), (8, "Maj9"), (5, "Min7"), (7, "Dom9")]),
            ("Long Beach Sunset", [(0, "Min9"), (7, "7b9"), (8, "Maj9"), (7, "7#9")]),
        ]
    },
    "Westcoast": {
        "bpm": 98, "strum": 0.02,
        "templates": [
            ("LA Club Bounce", [(0, "Min7"), (5, "Min7"), (10, "Dom9"), (0, "Min7")]),
            ("Sunset Cruising", [(0, "Min7"), (8, "Maj7"), (7, "Min7"), (0, "Min9")]),
            ("Cali Lowrider", [(0, "Min11"), (3, "Maj9"), (5, "Min9"), (7, "Dom7alt")]),
        ]
    },
    "Boom Bap": {
        "bpm": 88, "strum": 0.036,
        "templates": [
            ("NY Vinyl II-V-I", [(2, "Min9"), (7, "Dom9"), (0, "Maj9"), (9, "Min7")]),
            ("90s MPC Jazz Loop", [(0, "Min7"), (5, "Dom7"), (10, "Maj7"), (7, "7#5#9")]),
            ("Golden Era Chop", [(0, "6/9"), (9, "Min9"), (2, "Min11"), (7, "Soul13")]),
        ]
    },
    "Trap": {
        "bpm": 140, "strum": 0.0,
        "templates": [
            ("Dark Atlanta 808", [(0, "Minor"), (8, "Maj7"), (7, "Sus4"), (0, "Min(b6)")]),
            ("Melodic Trap Anthem", [(0, "Minor"), (3, "Maj7"), (8, "Maj7"), (10, "Sus2")]),
            ("Metro Phrygian", [(0, "mAdd9"), (1, "Phrygian"), (0, "Minor"), (6, "Dim7")]),
        ]
    },
    "R&B": {
        "bpm": 82, "strum": 0.045,
        "templates": [
            ("Late Night Neo-Soul", [(0, "Maj9"), (9, "Min9"), (2, "Min11"), (7, "13sus4")]),
            ("90s Slow Jam", [(0, "Min9"), (5, "Min11"), (8, "Maj9"), (7, "7b9b13")]),
        ]
    },
    "A-Z All": {
        "bpm": 100, "strum": 0.025,
        "templates": [
            ("Studio I-IV-V", [(0, "Maj9"), (5, "Min9"), (7, "Dom13"), (0, "Add9")]),
            ("Minor Cadence", [(0, "Min9"), (8, "Maj7"), (3, "Maj9"), (7, "Dom9")]),
        ]
    }
}

def apply_inversion(notes, inv):
    res = sorted(list(notes))
    if not res:
        return res
    for _ in range(abs(inv)):
        if inv > 0:
            res[0] = min(108, res[0] + 12)
        else:
            res[-1] = max(24, res[-1] - 12)
        res.sort()
    return res

def generate_guru_progression(genre, root_pc, base_octave, inv=0):
    model = GURU_MODELS.get(genre, GURU_MODELS["G-Funk"])
    vibe_name, template = random.choice(model["templates"])
    chord_lookup = dict(GENRE_CHORDS[genre])
    all_lookup = {name: ivs for g in GENRE_CHORDS.values() for name, ivs in g}

    progression = []
    base_midi = (base_octave + 1) * 12
    for offset, cname in template:
        chord_root = (root_pc + offset) % 12
        ivs = chord_lookup.get(cname) or all_lookup.get(cname, [0, 3, 7, 10])
        voiced = apply_inversion([base_midi + chord_root + iv for iv in ivs], inv)
        bass_note = max(24, base_midi - 12 + chord_root)
        full_notes = sorted(list(set([bass_note] + voiced)))
        progression.append({
            "label": f"{ROOT_NAMES[chord_root]} {cname}",
            "root": chord_root,
            "notes": full_notes,
            "beats": 4.0,
        })
    return vibe_name, progression, model["bpm"], model["strum"]

GENRE_SCALES = {
    "G-Funk": [0, 2, 3, 5, 7, 9, 10],       # Dorian / Natural Minor
    "Westcoast": [0, 2, 3, 5, 7, 8, 10],    # Natural Minor
    "Trap": [0, 1, 3, 5, 7, 8, 11],         # Phrygian / Harmonic Minor Tension
    "Boom Bap": [0, 3, 5, 6, 7, 10],        # Blues / Minor Pentatonic
    "R&B": [0, 2, 3, 5, 7, 9, 10],          # Neo-Soul Dorian / 9th
    "A-Z All": [0, 2, 3, 5, 7, 8, 10],
}

def _degree_to_midi(base_oct, root_pc, scale_list, degree, octave_offset=0):
    """Wandelt eine Skalenstufe (auch negativ oder >7) sauber in eine MIDI-Note um."""
    n = len(scale_list)
    oct_shift, idx = divmod(degree, n)
    return base_oct + root_pc + scale_list[idx] + (oct_shift + octave_offset) * 12

def generate_bass_and_lead(prog_steps, genre, root_pc, base_octave):
    """Generiert bei jedem Aufruf eine neue, genre-typische Bassline & Lead-Melodie."""
    bass_events = []
    lead_events = []

    scale = GENRE_SCALES.get(genre, GENRE_SCALES["G-Funk"])
    bass_oct = 36  # C2 (Sub / 808 / Moog Bass)
    lead_oct = 72 if genre in ("G-Funk", "Westcoast") else 60

    # --- 1. GENRE-SPEZIFISCHE BASSLINE MIT VARIATIONEN ---
    bass_pools = {
        "G-Funk": [
            [(0.0, 0.75, 0, 122), (1.0, 0.25, 0, 95), (1.5, 0.5, 7, 115), (2.25, 0.5, 6, 108), (3.0, 0.5, 4, 106), (3.5, 0.5, "WALK", 112)],
            [(0.0, 1.25, 0, 120), (1.5, 0.5, 4, 104), (2.0, 0.75, 7, 116), (3.0, 0.5, 6, 106), (3.5, 0.5, "WALK", 110)],
            [(0.0, 0.5, 0, 122), (0.75, 0.5, 0, 98), (1.5, 0.75, 7, 116), (2.5, 0.5, 4, 108), (3.0, 0.5, 5, 105), (3.5, 0.5, "WALK", 114)],
            [(0.0, 1.0, 0, 122), (1.25, 0.5, 7, 112), (2.0, 0.5, 4, 104), (2.75, 0.5, 6, 108), (3.5, 0.5, "WALK", 112)],
        ],
        "Westcoast": [
            [(0.0, 0.5, 0, 124), (0.75, 0.5, 0, 102), (1.5, 0.75, 7, 118), (2.5, 0.5, 4, 108), (3.0, 0.5, 6, 110), (3.5, 0.5, 7, 115)],
            [(0.0, 0.75, 0, 122), (1.0, 0.5, 7, 112), (1.75, 0.5, 0, 100), (2.5, 0.75, 4, 110), (3.5, 0.5, "WALK", 114)],
            [(0.0, 1.5, 0, 124), (1.75, 0.25, 7, 104), (2.0, 0.75, 7, 116), (3.0, 0.5, 6, 108), (3.5, 0.5, "WALK", 112)],
        ],
        "Trap": [
            [(0.0, 1.5, 0, 125), (1.75, 0.75, 0, 110), (2.75, 0.75, 4, 114), (3.5, 0.5, 7, 118)],
            [(0.0, 1.25, 0, 125), (1.5, 1.0, 0, 108), (2.75, 0.5, 5, 115), (3.25, 0.375, 4, 110), (3.625, 0.375, 7, 118)],
            [(0.0, 1.75, 0, 126), (2.25, 0.75, 7, 116), (3.0, 0.5, 1, 114), (3.5, 0.5, 0, 112)],
            [(0.0, 1.0, 0, 125), (1.25, 0.75, 0, 106), (2.25, 1.0, 4, 114), (3.5, 0.25, 7, 116), (3.75, 0.25, 7, 120)],
        ],
        "Boom Bap": [
            [(0.0, 1.0, 0, 118), (1.5, 0.5, 3, 102), (2.0, 1.0, 4, 110), (3.25, 0.75, "WALK", 98)],
            [(0.0, 0.75, 0, 116), (1.0, 0.5, 3, 100), (1.75, 0.75, 6, 110), (2.75, 0.75, 4, 104), (3.5, 0.5, "WALK", 98)],
            [(0.0, 1.25, 0, 118), (1.5, 0.5, 4, 104), (2.25, 0.75, 5, 108), (3.25, 0.75, "WALK", 100)],
        ],
        "R&B": [
            [(0.0, 1.75, 0, 114), (2.0, 1.25, 4, 102), (3.5, 0.5, "WALK", 94)],
            [(0.0, 2.0, 0, 115), (2.5, 0.75, 7, 104), (3.25, 0.75, 6, 98)],
            [(0.0, 1.5, 0, 114), (1.75, 0.75, 2, 98), (2.5, 1.0, 4, 104), (3.5, 0.5, "WALK", 96)],
        ],
    }

    pool = bass_pools.get(genre, bass_pools["G-Funk"])
    chosen_bass = random.choice(pool)

    for idx, step in enumerate(prog_steps):
        c_root = step.get("root", root_pc)
        next_root = prog_steps[(idx + 1) % len(prog_steps)].get("root", root_pc)
        # Bei Takt 3 oder 4 leichte rhythmische Variation einstreuen
        bar_groove = random.choice(pool) if (idx == 3 and random.random() < 0.6) else chosen_bass

        cursor = 0.0
        for start_b, dur_b, deg, vel in bar_groove:
            if start_b > cursor:
                bass_events.append({"notes": [], "beats": start_b - cursor, "vel": 0, "glide": False})
            if deg == "WALK":
                # Chromatischer Übergang (1 oder 2 Halbtöne unter den nächsten Akkord)
                note = bass_oct + next_root - random.choice([1, 2])
            else:
                note = _degree_to_midi(bass_oct, c_root, scale, deg)
            note = max(28, min(55, note))
            bass_events.append({"notes": [note], "beats": dur_b, "vel": vel, "glide": False})
            cursor = start_b + dur_b

        if cursor < 4.0:
            bass_events.append({"notes": [], "beats": 4.0 - cursor, "vel": 0, "glide": False})

    # --- 2. ALGORITHMISCHER LEAD-GENERATOR PRO GENRE (IMMER NEUE VARIATIONEN) ---
    # Rhythmische Gerüste (Start, Dauer, Slide-Chance) pro Genre
    rhythm_pools = {
        "G-Funk": [
            [(0.0, 1.5, True), (1.5, 0.5, True), (2.0, 1.5, True), (3.5, 0.5, False)],
            [(0.5, 1.25, False), (2.0, 0.5, True), (2.5, 0.5, True), (3.0, 1.0, True)],
            [(0.0, 0.75, False), (1.0, 1.25, True), (2.5, 0.5, False), (3.0, 0.5, True), (3.5, 0.5, True)],
            [(0.0, 2.0, True), (2.25, 0.75, True), (3.0, 1.0, True)],
        ],
        "Westcoast": [
            [(0.0, 1.0, False), (1.0, 0.5, True), (1.5, 0.5, False), (2.0, 1.5, True)],
            [(0.5, 1.0, False), (1.5, 1.0, True), (2.5, 0.75, False), (3.25, 0.75, True)],
            [(0.0, 1.5, True), (2.0, 0.75, False), (2.75, 0.75, True), (3.5, 0.5, False)],
        ],
        "Trap": [
            [(0.0, 0.5, False), (0.5, 0.5, False), (1.0, 1.0, False), (2.5, 0.5, False), (3.0, 0.5, False)],
            [(0.0, 0.75, False), (0.75, 0.75, False), (1.5, 0.5, False), (2.5, 0.75, False), (3.25, 0.75, False)],
            [(0.0, 0.5, False), (0.5, 0.5, False), (1.0, 0.5, False), (1.5, 0.5, False), (2.0, 1.0, False)],
            [(0.5, 0.5, False), (1.0, 0.5, False), (1.5, 1.0, False), (3.0, 0.5, False), (3.5, 0.5, False)],
        ],
        "Boom Bap": [
            [(0.25, 0.75, False), (1.0, 0.5, False), (1.5, 1.0, True), (2.75, 0.5, False), (3.25, 0.75, False)],
            [(0.0, 1.0, True), (1.25, 0.5, False), (1.75, 0.75, False), (2.5, 1.0, True)],
            [(0.5, 0.75, False), (1.5, 0.75, True), (2.5, 0.5, False), (3.0, 1.0, False)],
        ],
        "R&B": [
            [(0.5, 0.75, True), (1.25, 0.5, False), (1.75, 0.5, False), (2.25, 1.25, True)],
            [(0.0, 0.5, False), (0.5, 0.5, False), (1.0, 1.5, True), (3.0, 0.5, False), (3.5, 0.5, False)],
            [(0.75, 1.25, True), (2.25, 0.5, False), (2.75, 0.5, False), (3.25, 0.75, True)],
        ],
    }

    r_pool = rhythm_pools.get(genre, rhythm_pools["G-Funk"])
    motif_a = random.choice(r_pool)
    motif_b = random.choice(r_pool)

    # Dynamische Tonhöhen-Kontur pro Takt erzeugen (Call & Response)
    anchor_choices = [0, 2, 4, 6, 7] if genre in ("G-Funk", "Westcoast", "R&B") else [0, 1, 2, 4, 5]
    start_deg = random.choice([4, 6, 7]) if genre in ("G-Funk", "Westcoast") else random.choice([0, 2, 4])

    # Erzeuge Kern-Melodiefolge für Motiv A
    motif_a_degrees = []
    cur_deg = start_deg
    for idx_m in range(len(motif_a)):
        if idx_m == 0:
            cur_deg = start_deg
        else:
            if genre == "Trap":
                # Trap nutzt enge Halbton-/Sekund-Schritte (z.B. b2 -> 1 oder b6 -> 5)
                step_move = random.choice([-1, 1, -2, 2, 3])
            elif genre in ("G-Funk", "Westcoast"):
                # G-Funk nutzt singende Terz- und Quint-Sprünge nach oben/unten
                step_move = random.choice([-2, -1, 1, 2, 3, -3])
            else:
                step_move = random.choice([-2, -1, 1, 2])
            cur_deg = max(0, min(10, cur_deg + step_move))
        motif_a_degrees.append(cur_deg)

    for bar_idx in range(len(prog_steps)):
        # Takt 1 & 3 nutzen Motiv A, Takt 2 & 4 nutzen variierte Antwort (Motiv B)
        is_answer = (bar_idx % 2 == 1)
        active_rhythm = motif_b if is_answer else motif_a
        shift_deg = random.choice([-1, 1, 2]) if bar_idx == 2 else (0 if bar_idx == 0 else random.choice([-2, -1, 0, 1]))

        cursor = 0.0
        for m_i, (start_b, dur_b, allow_slide) in enumerate(active_rhythm):
            if start_b > cursor:
                lead_events.append({"notes": [], "beats": start_b - cursor, "vel": 0, "glide": False})

            base_d = motif_a_degrees[m_i % len(motif_a_degrees)] + shift_deg
            # Auf Beat 0 immer auf einen stabilen Zielton (Grundton, Terz, Quinte oder Septime) einrasten
            if m_i == 0:
                base_d = random.choice(anchor_choices)
            # Am Ende von Takt 4 sauber auf Oktave oder Quinte auflösen
            if bar_idx == len(prog_steps) - 1 and m_i == len(active_rhythm) - 1:
                base_d = 7 if genre in ("G-Funk", "Westcoast") else 4

            note = _degree_to_midi(lead_oct, root_pc, scale, base_d)
            note = max(58, min(98, note))
            vel = random.randint(95, 115) if m_i == 0 else random.randint(80, 102)
            lead_events.append({"notes": [note], "beats": dur_b, "vel": vel, "glide": allow_slide})
            cursor = start_b + dur_b

        if cursor < 4.0:
            lead_events.append({"notes": [], "beats": 4.0 - cursor, "vel": 0, "glide": False})

    return bass_events, lead_events


import json

GROOVE_PATTERNS = {
    "SUSTAINED": [(0.0, 4.0, 1.0)],
    "G-FUNK STABS": [(0.5, 0.4, 1.05), (1.5, 0.4, 0.95), (2.5, 0.4, 1.08), (3.25, 0.35, 0.92), (3.75, 0.25, 1.0)],
    "WESTCOAST": [(0.0, 0.75, 1.08), (1.5, 0.5, 1.0), (2.25, 0.5, 0.95), (3.0, 0.75, 1.05)],
    "BOOM BAP CHOP": [(0.0, 0.75, 1.05), (1.0, 0.45, 0.92), (1.75, 0.75, 1.02), (2.75, 0.45, 0.90), (3.5, 0.5, 0.98)],
    "TRAP PULSE": [(0.0, 0.45, 1.08), (0.5, 0.45, 0.90), (1.0, 0.45, 0.96), (1.5, 0.45, 0.88), (2.0, 0.9, 1.05), (3.0, 0.45, 0.95), (3.5, 0.45, 0.90)],
}

def apply_chord_groove(prog_steps, groove_name):
    """Zerlegt 4-Beat-Akkorde in rhythmische Studio-Grooves (Stabs, Chops, Offbeats)."""
    pat = GROOVE_PATTERNS.get(groove_name, GROOVE_PATTERNS["SUSTAINED"])
    if groove_name == "SUSTAINED":
        return prog_steps
    grooved = []
    for step in prog_steps:
        notes = step["notes"]
        cursor = 0.0
        for start_b, dur_b, vel_mult in pat:
            if start_b > cursor:
                grooved.append({"notes": [], "beats": start_b - cursor, "vel": 0, "glide": False})
            base_v = int(round(102 * vel_mult))
            grooved.append({"notes": list(notes), "beats": dur_b, "vel": base_v, "glide": False})
            cursor = start_b + dur_b
        if cursor < 4.0:
            grooved.append({"notes": [], "beats": 4.0 - cursor, "vel": 0, "glide": False})
    return grooved

def _write_events_to_track(track, events, bpm, strum_sec=0.02, humanize=0.0, channel=0):
    """Schreibt Events inkl. Micro-Timing, Velocity-Betonung & Pitch-Glides auf einen MIDI-Track."""
    track.append(mido.Message("pitchwheel", channel=channel, pitch=0, time=0))
    strum_ticks = int(round((strum_sec * bpm / 60.0) * 480))
    max_jitter_ticks = int(round(humanize * 22))  # bis zu ~22 Ticks Micro-Timing
    pending_rest = 0
    prev_note = None

    for step in events:
        notes = sorted(step["notes"])
        total_ticks = int(round(step["beats"] * 480))
        if not notes:
            pending_rest += total_ticks
            prev_note = None
            continue

        used_ticks = 0
        do_glide = step.get("glide", False) and prev_note is not None and len(notes) == 1 and 1 <= abs(notes[0] - prev_note) <= 4

        if do_glide:
            bend_start = -1800 if notes[0] > prev_note else 1800
            track.append(mido.Message("pitchwheel", channel=channel, pitch=bend_start, time=pending_rest))
            pending_rest = 0
        else:
            track.append(mido.Message("pitchwheel", channel=channel, pitch=0, time=pending_rest))
            pending_rest = 0

        for i, n in enumerate(notes):
            jitter = random.randint(0, max_jitter_ticks) if (humanize > 0 and i > 0) else 0
            dt = (0 if i == 0 else strum_ticks + jitter)
            used_ticks += dt

            base_vel = step.get("vel") or 104
            if len(notes) > 1:
                # Top-Note (Melodie des Akkords) betonen, Mittelstimmen etwas weicher
                if i == len(notes) - 1:
                    vel = base_vel + int(round(10 * humanize))
                elif i == 0:
                    vel = base_vel + int(round(6 * humanize))
                else:
                    vel = base_vel - int(round(random.uniform(4, 14) * humanize))
            else:
                vel = base_vel + (random.randint(-int(10 * humanize), int(10 * humanize)) if humanize > 0 else 0)

            track.append(mido.Message("note_on", channel=channel, note=n, velocity=max(15, min(127, vel)), time=dt))

        if do_glide:
            glide_len = min(110, total_ticks // 4)
            for g in range(1, 5):
                p_val = int(bend_start * (1.0 - g / 4))
                track.append(mido.Message("pitchwheel", channel=channel, pitch=p_val, time=glide_len // 4))
            used_ticks += (glide_len // 4) * 4

        hold_ticks = max(25, total_ticks - used_ticks)
        for i, n in enumerate(notes):
            track.append(mido.Message("note_off", channel=channel, note=n, velocity=0, time=hold_ticks if i == 0 else 0))

        prev_note = notes[0] if len(notes) == 1 else None

    track.append(mido.Message("pitchwheel", channel=channel, pitch=0, time=pending_rest))

def build_midi_file(prog_steps, out_path, bpm=95, strum_sec=0.02, humanize=0.0):
    mid = mido.MidiFile(ticks_per_beat=480)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    _write_events_to_track(track, prog_steps, bpm, strum_sec, humanize, channel=0)
    mid.save(out_path)
    return out_path

def build_multitrack_midi(chord_steps, bass_steps, lead_steps, out_path, bpm=95, strum_sec=0.02, humanize=0.0):
    """Erzeugt eine 3-Track Multi-Channel MIDI-Datei (Chords, Bass, Lead) für FL Studio."""
    mid = mido.MidiFile(ticks_per_beat=480)
    for idx, (name, evs, st, ch) in enumerate((
        ("AI Chords", chord_steps, strum_sec, 0),
        ("AI Bassline", bass_steps, 0.0, 1),
        ("AI Lead", lead_steps, 0.0, 2),
    )):
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        if idx == 0:
            tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
        tr.append(mido.MetaMessage("track_name", name=name, time=0))
        _write_events_to_track(tr, evs, bpm, st, humanize, channel=ch)
    mid.save(out_path)
    return out_path



SYNTH_THEMES = [
    {"name": "TITANIUM DARK", "accent": (110, 185, 225), "accent2": (58, 98, 128), "alu": (44, 47, 54), "wood": (36, 32, 30), "led": (95, 210, 165)},
    {"name": "SILVER DAYLIGHT", "accent": (45, 155, 240), "accent2": (30, 98, 175), "alu": (206, 211, 220), "wood": (92, 56, 36), "led": (55, 220, 155)},
    {"name": "LA G-FUNK CYAN", "accent": (55, 205, 255), "accent2": (35, 130, 210), "alu": (148, 154, 164), "wood": (78, 42, 26), "led": (70, 240, 175)},
    {"name": "MOOG VINTAGE GOLD", "accent": (245, 185, 65), "accent2": (195, 125, 35), "alu": (132, 136, 144), "wood": (92, 48, 24), "led": (255, 195, 75)},
    {"name": "MPC STUDIO RED", "accent": (240, 75, 85), "accent2": (185, 42, 55), "alu": (156, 160, 168), "wood": (45, 42, 44), "led": (255, 95, 105)},
    {"name": "JUPITER ORANGE", "accent": (255, 130, 50), "accent2": (210, 85, 30), "alu": (122, 128, 138), "wood": (58, 36, 28), "led": (255, 150, 65)},
    {"name": "MIDNIGHT PURPLE", "accent": (185, 105, 255), "accent2": (125, 60, 205), "alu": (138, 142, 155), "wood": (42, 34, 58), "led": (205, 135, 255)},
    {"name": "MATRIX EMERALD", "accent": (65, 230, 140), "accent2": (35, 165, 95), "alu": (135, 144, 142), "wood": (36, 48, 42), "led": (85, 250, 160)},
]

def create_brushed_alu_surface(w, h, base_rgb):
    """Erzeugt eine realistische gebuerstete Aluminium-Oberflaeche."""
    surf = pygame.Surface((w, h))
    r0, g0, b0 = base_rgb
    for y in range(h):
        # Sanfter vertikaler Lichtverlauf + feine horizontale Metall-Haarlinien
        grad = int(14 * math.sin((y / max(1, h)) * math.pi))
        grain = random.randint(-4, 4)
        r = max(20, min(235, r0 + grad + grain))
        g = max(20, min(235, g0 + grad + grain))
        b = max(20, min(235, b0 + grad + grain))
        pygame.draw.line(surf, (r, g, b), (0, y), (w, y))
    return surf

def create_3d_white_key(w, h, pressed=False, accent=(55, 205, 255)):
    """Rendert eine fotorealistische 3D-Elfenbein-Taste mit Lichtkanten & Frontlippe."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    lip_h = 7 if pressed else 15
    body_h = h - lip_h

    # Hauptflaeche mit vertikalem 3D-Lichtverlauf
    for y in range(body_h):
        t = y / max(1, body_h)
        if pressed:
            base = int(218 - t * 26)
            col = (base - 14, base - 4, min(255, base + 18))
        else:
            base = int(252 - t * 22)
            col = (base, base, min(255, base + 4))
        pygame.draw.line(surf, col, (1, y), (w - 2, y))

    # Abgeschrägte 3D-Vorderkante (Frontlippe)
    for y in range(lip_h):
        t = y / max(1, lip_h)
        shade = int((165 if pressed else 198) - t * 48)
        pygame.draw.line(surf, (shade, shade + 2, shade + 8), (1, body_h + y), (w - 2, body_h + y))

    # Seitliche 3D-Licht- und Schattenkanten
    pygame.draw.line(surf, (255, 255, 255), (1, 1), (1, body_h - 1), 2)
    pygame.draw.line(surf, (175, 180, 190), (w - 2, 1), (w - 2, body_h - 1), 1)
    pygame.draw.line(surf, (235, 238, 245), (2, body_h), (w - 3, body_h), 1)
    if pressed:
        pygame.draw.line(surf, accent, (3, body_h - 1), (w - 4, body_h - 1), 2)
    pygame.draw.rect(surf, (65, 70, 80), (0, 0, w, h), 1, border_bottom_left_radius=5, border_bottom_right_radius=5)
    return surf

def create_3d_black_key(w, h, pressed=False, accent=(55, 205, 255)):
    """Rendert eine realistische 3D-Ebenholz-Taste mit abgeschrägter Front & Glanzkante."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(surf, (18, 20, 24), (0, 0, w, h), border_bottom_left_radius=4, border_bottom_right_radius=4)

    front_h = 9 if pressed else 17
    top_h = h - front_h
    face = pygame.Rect(3, 2, w - 6, top_h - 2)

    # Obere 3D-Fläche mit Glanzverlauf
    for y in range(face.height):
        t = y / max(1, face.height)
        shade = int((56 if pressed else 44) + t * 18)
        col = (shade, shade + 6, shade + 16) if pressed else (shade, shade + 2, shade + 6)
        pygame.draw.line(surf, col, (face.x, face.y + y), (face.right - 1, face.y + y))

    # Abgeschrägte Front-Fläche der schwarzen Taste
    pygame.draw.polygon(surf, (28, 32, 40) if pressed else (14, 15, 19), [
        (3, top_h), (w - 4, top_h), (w - 1, h - 2), (0, h - 2)
    ])
    # Specular Highlight auf der Kante
    pygame.draw.line(surf, accent if pressed else (120, 128, 142), (4, top_h), (w - 5, top_h), 2)
    pygame.draw.line(surf, (95, 102, 115), (4, 2), (w - 5, 2), 1)
    return surf

def draw_3d_kmbeatz_logo(surface, x, y, theme):
    """Zeichnet ein erhabenes 3D-Metall-Emblem 'KMBeatz61' im Synthesizer-Look."""
    badge = pygame.Rect(x, y, 224, 42)
    # Eingelassene Metall-Plakette mit 3D-Rahmen
    pygame.draw.rect(surface, (22, 24, 29), badge.move(0, 2), border_radius=8)
    pygame.draw.rect(surface, (34, 38, 46), badge, border_radius=8)
    pygame.draw.rect(surface, (110, 118, 132), badge, 1, border_radius=8)

    # 3D-Badge Icon links ("KM")
    emblem = pygame.Rect(x + 8, y + 7, 34, 28)
    pygame.draw.rect(surface, theme["accent2"], emblem, border_radius=5)
    pygame.draw.rect(surface, theme["accent"], emblem, 1, border_radius=5)
    f_icon = pygame.font.SysFont("Helvetica Neue", 14, bold=True)
    it = f_icon.render("KM", True, (255, 255, 255))
    surface.blit(it, (emblem.centerx - it.get_width() // 2, emblem.centery - it.get_height() // 2))

    # 3D-Schriftzug KMBeatz61 (Schatten + Metall-Hauptschrift + Glanz)
    f_logo = pygame.font.SysFont("Helvetica Neue", 19, bold=True)
    f_sub = pygame.font.SysFont("Helvetica Neue", 9, bold=True)
    tx = x + 50
    ty = y + 6
    surface.blit(f_logo.render("KMBeatz61", True, (10, 12, 15)), (tx + 2, ty + 2))
    surface.blit(f_logo.render("KMBeatz61", True, (242, 246, 252)), (tx, ty))
    surface.blit(f_sub.render("SYNTHESIS WORKSTATION", True, theme["accent"]), (tx + 1, ty + 22))



CHORD_FORMULAS = [
    ("Maj", (0, 4, 7)), ("Min", (0, 3, 7)), ("Sus2", (0, 2, 7)), ("Sus4", (0, 5, 7)),
    ("Dim", (0, 3, 6)), ("Aug", (0, 4, 8)), ("Maj7", (0, 4, 7, 11)), ("Min7", (0, 3, 7, 10)),
    ("Dom7", (0, 4, 7, 10)), ("m7b5", (0, 3, 6, 10)), ("Dim7", (0, 3, 6, 9)),
    ("Min6", (0, 3, 7, 9)), ("Maj6", (0, 4, 7, 9)), ("Add9", (0, 2, 4, 7)),
    ("mAdd9", (0, 2, 3, 7)), ("Min9", (0, 2, 3, 7, 10)), ("Maj9", (0, 2, 4, 7, 11)),
    ("Dom9", (0, 2, 4, 7, 10)), ("Min11", (0, 2, 3, 5, 7, 10)), ("Dom13", (0, 2, 4, 7, 9, 10)),
]

MPC_PADS = [
    {"name": "KICK", "note": 36, "col": (235, 75, 75)},
    {"name": "SNARE", "note": 38, "col": (245, 155, 55)},
    {"name": "CLAP", "note": 39, "col": (240, 205, 65)},
    {"name": "RIM", "note": 37, "col": (195, 115, 245)},
    {"name": "CH-HAT", "note": 42, "col": (65, 210, 245)},
    {"name": "OH-HAT", "note": 46, "col": (70, 235, 165)},
    {"name": "CRASH", "note": 49, "col": (255, 115, 175)},
    {"name": "TOM/808", "note": 45, "col": (115, 155, 255)},
]

def detect_live_chord(midi_notes):
    """Erkennt in Echtzeit den Akkordnamen aus aktuell gedrueckten Tasten."""
    if len(midi_notes) < 3:
        return "---"
    pcs = sorted({n % 12 for n in midi_notes})
    if len(pcs) < 3:
        return "---"
    for root in pcs:
        rel = tuple(sorted((p - root) % 12 for p in pcs))
        for cname, formula in CHORD_FORMULAS:
            if rel == formula:
                return f"{ROOT_NAMES[root]} {cname}"
    # Fallback auf tiefste Note als Grundton
    bass_pc = min(midi_notes) % 12
    rel_b = {((p - bass_pc) % 12) for p in pcs}
    if 3 in rel_b and 7 in rel_b:
        return f"{ROOT_NAMES[bass_pc]} Min*"
    if 4 in rel_b and 7 in rel_b:
        return f"{ROOT_NAMES[bass_pc]} Maj*"
    return f"{ROOT_NAMES[bass_pc]} Poly"

def apply_open_voicing(notes, open_mode=False):
    """Spreizt Akkorde im Open-Drop-2-Stil fuer maximal breiten Studio-Mix."""
    s = sorted(list(notes))
    if not open_mode or len(s) < 3:
        return s
    # Drop-2 + Oktav-Spread: zweithoechste Note eine Oktave tiefer, oberste Note anheben
    res = list(s)
    res[-2] = max(36, res[-2] - 12)
    if len(res) >= 4:
        res[-1] = min(104, res[-1] + 12)
    return sorted(list(set(res)))



EXTRA_GENRE_CHORDS = {
    "Türkisch": [
        ("Hicaz Maj", [0, 1, 4, 7]), ("Hicaz 7", [0, 1, 4, 7, 10]),
        ("Hicaz b9", [0, 1, 4, 7, 10, 13]), ("Kürdi m7", [0, 1, 3, 7, 10]),
        ("Nihavend m9", [0, 3, 7, 10, 14]), ("Uşşak Sus", [0, 2, 5, 7, 10]),
        ("Saba Dim4", [0, 3, 4, 7]), ("Rast Maj6", [0, 4, 7, 9]),
        ("Hüzzam b5", [0, 3, 6, 11]), ("Bağlama 5", [0, 5, 7, 12]),
        ("Saz Drone", [0, 7, 12, 13]), ("Arabesk m7", [0, 3, 7, 8, 10]),
        ("Kanun Maj7", [0, 1, 4, 7, 11]), ("Taksîm Sus", [0, 1, 5, 7]),
        ("Istanbul 9", [0, 3, 7, 11, 14]), ("Anadolu 4", [0, 5, 10, 12]),
    ],
    "Arabisch": [
        ("Hijaz Maj", [0, 1, 4, 7]), ("Hijaz Dom7", [0, 1, 4, 7, 10]),
        ("HijazKar", [0, 1, 4, 7, 8, 11]), ("Bayati Sus", [0, 2, 5, 7, 10]),
        ("Nahawand m9", [0, 3, 7, 10, 14]), ("Ajam Maj9", [0, 4, 7, 11, 14]),
        ("Kurd m7b9", [0, 1, 3, 7, 10]), ("Saba Tension", [0, 3, 4, 8]),
        ("Oud Open5", [0, 7, 12, 19]), ("Qanun 7b9", [0, 4, 7, 10, 13]),
        ("Tarab mMaj7", [0, 3, 7, 11]), ("Maqam Drone", [0, 1, 7, 12]),
        ("Desert Dim7", [0, 3, 6, 9]), ("Cairo Night", [0, 1, 4, 8, 11]),
        ("Phryg Dom", [0, 1, 4, 5, 7]), ("Habibi m11", [0, 3, 7, 10, 14, 17]),
    ],
    "Drill": [
        ("Dark Min", [0, 3, 7]), ("Drill b2", [0, 1, 7, 12]),
        ("Min(b6)", [0, 3, 7, 8]), ("Phryg Sus", [0, 1, 5, 7]),
        ("Dim7", [0, 3, 6, 9]), ("mMaj7", [0, 3, 7, 11]),
        ("Tritone 5", [0, 6, 12]), ("UK Tension", [0, 1, 3, 7]),
        ("808 Slide5", [0, 7, 12, 13]), ("Piano Min9", [0, 3, 7, 10, 14]),
        ("Cold Sus2", [0, 2, 7, 12]), ("Choir b6", [0, 3, 8, 12]),
        ("Dark Aug", [0, 4, 8]), ("Grime m6", [0, 3, 7, 9]),
        ("Sub Oct", [0, 12, 24]), ("Haunted 7", [0, 3, 6, 11]),
    ],
    "Afrobeats": [
        ("Maj9", [0, 4, 7, 11, 14]), ("Min9", [0, 3, 7, 10, 14]),
        ("Min11", [0, 3, 7, 10, 14, 17]), ("6/9", [0, 4, 7, 9, 14]),
        ("Add9", [0, 4, 7, 14]), ("13sus4", [0, 5, 7, 10, 14, 21]),
        ("Maj7", [0, 4, 7, 11]), ("Min7", [0, 3, 7, 10]),
        ("Dom9", [0, 4, 7, 10, 14]), ("Lagos Guitar", [0, 7, 11, 14, 16]),
        ("Amapiano 11", [0, 3, 10, 14, 17]), ("LogDrum 5", [0, 7, 12]),
        ("Warm Sus2", [0, 2, 7, 11]), ("Burna Min7", [0, 3, 7, 10, 12]),
        ("Sunset 13", [0, 4, 7, 10, 14, 21]), ("Wizkid Maj9", [0, 4, 7, 11, 14, 19]),
    ],
}

EXTRA_GURU_MODELS = {
    "Türkisch": {
        "bpm": 92, "strum": 0.032,
        "templates": [
            ("Istanbul Hicaz", [(0, "Hicaz 7"), (1, "Maj9"), (3, "Min7"), (0, "Hicaz Maj")]),
            ("Arabesk Damar", [(0, "Nihavend m9"), (8, "Maj7"), (7, "Hicaz 7"), (0, "Kürdi m7")]),
            ("Anadolu Modern", [(0, "Kürdi m7"), (10, "Dom9"), (8, "Maj9"), (7, "Hicaz b9")]),
        ]
    },
    "Arabisch": {
        "bpm": 96, "strum": 0.03,
        "templates": [
            ("Cairo Hijaz Night", [(0, "Hijaz Dom7"), (1, "Ajam Maj9"), (3, "Min7"), (0, "Hijaz Maj")]),
            ("Dubai Trap Oud", [(0, "Kurd m7b9"), (8, "Maj7"), (7, "Qanun 7b9"), (0, "Oud Open5")]),
            ("Tarab Nahawand", [(0, "Nahawand m9"), (5, "Min11"), (8, "Ajam Maj9"), (7, "Hijaz Dom7")]),
        ]
    },
    "Drill": {
        "bpm": 142, "strum": 0.0,
        "templates": [
            ("London Dark 808", [(0, "Dark Min"), (8, "Min(b6)"), (7, "Drill b2"), (0, "Dark Min")]),
            ("NY Sample Drill", [(0, "Piano Min9"), (5, "Dark Min"), (8, "Choir b6"), (7, "Dim7")]),
        ]
    },
    "Afrobeats": {
        "bpm": 102, "strum": 0.035,
        "templates": [
            ("Lagos Sunset", [(0, "Min9"), (5, "Min11"), (8, "Maj9"), (7, "13sus4")]),
            ("Amapiano Deep", [(0, "Amapiano 11"), (3, "Maj9"), (8, "6/9"), (7, "Dom9")]),
        ]
    },
}

EXTRA_SCALES = {
    "Türkisch": list((0, 1, 4, 5, 7, 8, 10)),
    "Arabisch": list((0, 1, 4, 5, 7, 8, 11)),
    "Drill": list((0, 1, 3, 5, 7, 8, 11)),
    "Afrobeats": list((0, 2, 3, 5, 7, 9, 10)),
}

GENRE_CHORDS.update(EXTRA_GENRE_CHORDS)
GURU_MODELS.update(EXTRA_GURU_MODELS)
GENRE_SCALES.update(EXTRA_SCALES)

class MidiKeyboard3D:
    def __init__(self):
        pygame.init()
        self.W, self.H = 1520, 520
        self.scale = 1.0
        self.win_w, self.win_h = self.W, self.H
        self.canvas = pygame.Surface((self.W, self.H))
        self.window = pygame.display.set_mode((self.win_w, self.win_h), pygame.RESIZABLE)
        pygame.display.set_caption("KM61 Midi Keyboard")
        self._set_app_icon()
        self.clock = pygame.time.Clock()

        self.font_title = pygame.font.SysFont("Helvetica Neue", 15, bold=True)
        self.font_ui = pygame.font.SysFont("Helvetica Neue", 12, bold=True)
        self.font_small = pygame.font.SysFont("Helvetica Neue", 11, bold=True)
        self.font_key = pygame.font.SysFont("Helvetica Neue", 10, bold=True)

        try:
            self.port = mido.open_output(PORT_NAME, virtual=True)
            self.midi_ok = True
        except Exception as e:
            print("MIDI Port Fehler:", e)
            self.port = None
            self.midi_ok = False

        self.daw_synced = False
        self._clock_ticks = []
        try:
            self.in_port = mido.open_input("Mac 3D MIDI Sync In", virtual=True, callback=self._on_midi_clock)
        except Exception:
            self.in_port = None

        self.pinned = False
        self.mini_mode = False
        self._mini_dragging = False
        self._mini_moved = False
        self._mini_drag_offset = (0, 0)
        self.themes = list(SYNTH_THEMES)
        self.theme_idx = 0
        self.theme = dict(self.themes[0])
        self.resizing_corner = False
        self.octave = 3
        self.velocity = 105
        self.bpm = 96
        self.sustain = False
        self.pitch = 0.0
        self.mod = 0.0

        # Scale-Lock State
        self.scale_names = list(SCALES.keys())
        self.scale_idx = 0
        self.scale_lock = False

        # Arpeggiator State
        self.arp_modes = ["OFF", "UP", "DOWN", "UP/DN", "TRAP 1/16T"]
        self.arp_idx = 0
        self.arp_step = 0
        self.arp_last_tick = 0.0
        self.arp_last_note = None

        # 7 Studio 3D-Drehregler (CC-Knobs + Strum + Humanize)
        self.knobs = [
            {"label": "CUTOFF", "cc": 74, "val": 0.75},
            {"label": "RESO", "cc": 71, "val": 0.30},
            {"label": "REVERB", "cc": 91, "val": 0.25},
            {"label": "CHORUS", "cc": 93, "val": 0.20},
            {"label": "STRUM", "cc": -1, "val": 0.25},
            {"label": "HUMAN", "cc": -2, "val": 0.45},
        ]
        self.groove_names = list(GROOVE_PATTERNS.keys())
        self.groove_idx = 0
        self.dragging_knob = None
        self.drag_start_y = 0
        self.drag_start_val = 0.0

        # Chord & AI State
        self.genres = list(GENRE_CHORDS.keys())
        self.genre_idx = 0
        self.root_idx = 0
        self.inversion = 0
        self.open_voicing = False
        self.live_chord_label = "---"
        self.mpc_flash = {}  # pad_idx -> timestamp
        self.selected_chord_name = "C Min9"
        self.current_prog = [{"label": "C Min9", "root": 0, "notes": list((36, 48, 51, 55, 58, 62)), "beats": 4.0}]
        self.bass_prog = [{"notes": list((36,)), "beats": 4.0}]
        self.lead_prog = [{"notes": list((72,)), "beats": 4.0}]
        self.ai_vibe_text = "AI Ready"
        self.ai_status_text = "C Min9"

        self.active_notes = set()
        self.held_input_notes = set()
        self.chord_held_notes = set()
        self.held_key_semis = {}
        self.mapped_chords = {}       # semi -> {"label": str, "notes": list}
        self.map_learn_mode = False   # True = nächste Taste bindet aktuellen Akkord
        self.active_mapped_semi = None
        self.mouse_note = None
        self.dragging_wheel = None
        self._preview_token = 0

        # Geometrie
        self.pitch_rect = pygame.Rect(36, 285, 38, 190)
        self.mod_rect = pygame.Rect(90, 285, 38, 190)
        self.kb_x = 156
        self.kb_y = 265
        self.num_octaves = 4
        self.white_w = 47
        self.white_h = 222
        self.black_w = 29
        self.black_h = 138

        self.white_keys = []
        self.black_keys = []
        self._build_keys()
        self._rebuild_theme_assets()

        # Top-Buttons: Oktave -/+, Map/Unmap, Zoom -/+, Pin
        self.oct_down_rect = pygame.Rect(962, 20, 58, 34)
        self.oct_up_rect = pygame.Rect(1024, 20, 58, 34)
        self.map_btn_rect = pygame.Rect(1086, 20, 82, 34)
        self.unmap_btn_rect = pygame.Rect(1172, 20, 64, 34)
        self.mini_btn_rect = pygame.Rect(1294, 20, 62, 34)
        self.pin_rect = pygame.Rect(1360, 20, 124, 34)
        self.resize_grip_rect = pygame.Rect(self.W - 34, self.H - 34, 28, 28)

        # Performance-Leiste (Zeile 2: Scale-Lock, Arp, Inv, Open-Voicing, 6 Knobs)
        self.scale_btn_rect = pygame.Rect(30, 66, 122, 34)
        self.lock_btn_rect = pygame.Rect(156, 66, 84, 34)
        self.arp_btn_rect = pygame.Rect(244, 66, 118, 34)
        self.inv_down_rect = pygame.Rect(366, 66, 40, 34)
        self.inv_up_rect = pygame.Rect(410, 66, 42, 34)
        self.voicing_btn_rect = pygame.Rect(456, 66, 96, 34)

        self.knob_rects = []
        for i in range(6):
            self.knob_rects.append(pygame.Rect(560 + i * 70, 62, 56, 44))

        # Genre (10 Tabs) & Root (12 Tasten) nebeneinander
        self.genre_rects = []
        for i, g in enumerate(self.genres):
            self.genre_rects.append((i, g, pygame.Rect(156 + i * 68, 114, 65, 30)))
        self.root_rects = []
        for i, name in enumerate(ROOT_NAMES):
            self.root_rects.append((i, name, pygame.Rect(844 + i * 53, 114, 50, 30)))

        # 16 Chord-Pads (kompakt: 88px breit) + 8 3D-MPC-Drum-Pads (2x4) + AI & Drag-Boxen
        self.chord_pad_rects = []
        for i in range(16):
            row, col = i // 8, i % 8
            self.chord_pad_rects.append((i, pygame.Rect(156 + col * 91, 154 + row * 46, 86, 41)))

        self.mpc_pad_rects = []
        for i in range(8):
            row, col = i // 4, i % 4
            self.mpc_pad_rects.append((i, pygame.Rect(890 + col * 52, 154 + row * 46, 47, 41)))

        self.ai_btn_rect = pygame.Rect(1104, 154, 146, 87)
        self.drag_chord_rect = pygame.Rect(1256, 154, 228, 27)
        self.drag_bass_rect = pygame.Rect(1256, 184, 228, 27)
        self.drag_lead_rect = pygame.Rect(1256, 214, 228, 27)

        self.groove_btn_rect = pygame.Rect(988, 66, 178, 34)
        self.bpm_down_rect = pygame.Rect(1172, 66, 58, 34)
        self.bpm_up_rect = pygame.Rect(1234, 66, 58, 34)
        self.lang = "EN"
        self.lang_btn_rect = pygame.Rect(1240, 20, 50, 34)
        self.theme_btn_rect = pygame.Rect(1298, 66, 118, 34)
        self.rand_theme_rect = pygame.Rect(1420, 66, 64, 34)
        self._load_mappings()
        self._prepare_drag_files()
        self.master_clock_on = True
        self.toggle_pin()  # Direkt beim Start im Vordergrund anheften
        self._clock_running = True
        threading.Thread(target=self._master_clock_loop, daemon=True).start()

    def _set_app_icon(self):
        icon = pygame.Surface((256, 256), pygame.SRCALPHA)
        pygame.draw.rect(icon, (22, 25, 32), (8, 8, 240, 240), border_radius=54)
        pygame.draw.rect(icon, (110, 185, 225), (8, 8, 240, 240), 6, border_radius=54)
        f_big = pygame.font.SysFont("Helvetica Neue", 64, bold=True)
        f_sub = pygame.font.SysFont("Helvetica Neue", 24, bold=True)
        t_big = f_big.render("KM61", True, (255, 255, 255))
        t_sub = f_sub.render("Midi Keyboard", True, (110, 185, 225))
        icon.blit(t_big, (128 - t_big.get_width() // 2, 62))
        icon.blit(t_sub, (128 - t_sub.get_width() // 2, 146))
        pygame.display.set_icon(icon)

    def _build_keys(self):
        self.white_keys.clear()
        self.black_keys.clear()
        w_idx = 0
        for semi in range(self.num_octaves * 12):
            if semi % 12 not in BLACK_NOTES:
                self.white_keys.append((semi, pygame.Rect(self.kb_x + w_idx * self.white_w, self.kb_y, self.white_w - 2, self.white_h)))
                w_idx += 1
            else:
                self.black_keys.append((semi, pygame.Rect(self.kb_x + w_idx * self.white_w - (self.black_w // 2) - 1, self.kb_y, self.black_w, self.black_h)))

    def set_zoom(self, new_scale):
        self.scale = max(0.65, min(1.50, round(new_scale, 2)))
        self.win_w = int(round(self.W * self.scale))
        self.win_h = int(round(self.H * self.scale))
        self.window = pygame.display.set_mode((self.win_w, self.win_h), pygame.RESIZABLE)
        if self.pinned:
            self.pinned = False
            self.toggle_pin()

    def _to_virtual_pos(self, pos):
        if self.win_w <= 0 or self.win_h <= 0:
            return pos
        return (int(pos[0] * (self.W / self.win_w)), int(pos[1] * (self.H / self.win_h)))

    def _present_frame(self):
        if self.win_w == self.W and self.win_h == self.H:
            self.window.blit(self.canvas, (0, 0))
        else:
            self.window.blit(pygame.transform.smoothscale(self.canvas, (self.win_w, self.win_h)), (0, 0))
        pygame.display.flip()

    def _master_clock_loop(self):
        """Sendet 24 MIDI-Clock-Ticks pro Beat an FL Studio (Keyboard = Master Tempo)."""
        next_tick = time.perf_counter()
        while getattr(self, "_clock_running", False):
            if self.port and getattr(self, "master_clock_on", True):
                bpm = max(40, min(240, self.bpm))
                interval = 60.0 / (bpm * 24.0)
                now = time.perf_counter()
                if now >= next_tick:
                    try:
                        self.port.send(mido.Message("clock"))
                    except Exception:
                        pass
                    next_tick += interval
                    if now - next_tick > 0.2:
                        next_tick = now + interval
                else:
                    time.sleep(min(0.002, next_tick - now))
            else:
                time.sleep(0.02)
                next_tick = time.perf_counter()

    def _on_midi_clock(self, msg):
        if msg.type == "clock":
            now = time.perf_counter()
            self._clock_ticks.append(now)
            if len(self._clock_ticks) > 25:
                self._clock_ticks.pop(0)
            if len(self._clock_ticks) == 25:
                dt = self._clock_ticks[-1] - self._clock_ticks[0]
                if dt > 0:
                    measured_bpm = int(round(60.0 / dt))
                    if 40 <= measured_bpm <= 240:
                        self.bpm = measured_bpm
                        self.daw_synced = True
        elif msg.type in ("stop", "start"):
            self._clock_ticks.clear()
            if msg.type == "stop":
                self.daw_synced = False

    def _rebuild_theme_assets(self):
        self.alu_bg = create_brushed_alu_surface(self.W - 18, self.H - 20, self.theme["alu"])
        acc = self.theme["accent"]
        self.surf_w_up = create_3d_white_key(self.white_w - 2, self.white_h, False, acc)
        self.surf_w_dn = create_3d_white_key(self.white_w - 2, self.white_h - 4, True, acc)
        self.surf_b_up = create_3d_black_key(self.black_w, self.black_h, False, acc)
        self.surf_b_dn = create_3d_black_key(self.black_w, self.black_h - 3, True, acc)

        # Logo & Schluessel-Labels einmalig vorrendern (spart hunderte Font-Renders pro Sekunde)
        self.logo_cache = pygame.Surface((228, 46), pygame.SRCALPHA)
        draw_3d_kmbeatz_logo(self.logo_cache, 0, 0, self.theme)

        self.b_shadow_cache = pygame.Surface((self.black_w + 4, self.black_h + 5), pygame.SRCALPHA)
        pygame.draw.rect(self.b_shadow_cache, (0, 0, 0, 95), (2, 4, self.black_w, self.black_h), border_bottom_left_radius=5, border_bottom_right_radius=5)

        self.w_label_cache = {s_id: self.font_key.render(txt, True, (95, 102, 115)) for s_id, txt in KEY_LABELS.items()}
        self.b_label_cache = {s_id: self.font_key.render(txt, True, (185, 195, 210)) for s_id, txt in KEY_LABELS.items()}
        self._dirty = True

    def next_theme(self):
        self.theme_idx = (self.theme_idx + 1) % len(self.themes)
        self.theme = dict(self.themes[self.theme_idx])
        self._rebuild_theme_assets()

    def generate_random_theme(self):
        hue = random.random()
        # Harmonische Synthesizer-Farbe aus dem Farbkreis berechnen
        import colorsys
        r1, g1, b1 = [int(c * 255) for c in colorsys.hsv_to_rgb(hue, 0.78, 0.98)]
        r2, g2, b2 = [int(c * 255) for c in colorsys.hsv_to_rgb(hue, 0.85, 0.68)]
        alu_tone = random.choice([(126, 132, 142), (148, 154, 164), (112, 118, 128), (158, 162, 168)])
        wood_tone = random.choice([(78, 42, 26), (48, 34, 28), (38, 40, 46), (92, 46, 24)])
        self.theme = {
            "name": f"CUSTOM #{random.randint(10, 99)}",
            "accent": (r1, g1, b1),
            "accent2": (r2, g2, b2),
            "alu": alu_tone,
            "wood": wood_tone,
            "led": (min(255, r1 + 35), min(255, g1 + 35), min(255, b1 + 35)),
        }
        self._rebuild_theme_assets()

    def toggle_mini_mode(self):
        self.mini_mode = not self.mini_mode
        if self.mini_mode:
            self.window = pygame.display.set_mode((76, 76), pygame.NOFRAME)
        else:
            self.win_w = int(round(self.W * self.scale))
            self.win_h = int(round(self.H * self.scale))
            self.window = pygame.display.set_mode((self.win_w, self.win_h), pygame.RESIZABLE)
        # Vordergrund-Status (PIN) nach Groessenaenderung sofort beibehalten
        was_pinned = self.pinned
        self.pinned = False
        if was_pinned:
            self.toggle_pin()

    def _draw_mini_icon(self):
        self.window.fill((18, 20, 26))
        acc = self.theme["accent"]
        acc2 = self.theme["accent2"]
        pygame.draw.circle(self.window, (10, 12, 16), (39, 40), 34)
        pygame.draw.circle(self.window, acc2, (38, 38), 33)
        pygame.draw.circle(self.window, (28, 32, 40), (38, 38), 29)
        pygame.draw.circle(self.window, acc, (38, 38), 33, 2)
        f1 = pygame.font.SysFont("Helvetica Neue", 15, bold=True)
        f2 = pygame.font.SysFont("Helvetica Neue", 9, bold=True)
        t1 = f1.render("KM61", True, (255, 255, 255))
        t2 = f2.render("MIDI KB", True, acc)
        self.window.blit(t1, (38 - t1.get_width() // 2, 23))
        self.window.blit(t2, (38 - t2.get_width() // 2, 43))
        pygame.display.flip()

    def toggle_pin(self):
        self.pinned = not self.pinned
        if HAS_COCOA:
            try:
                level = NSFloatingWindowLevel if self.pinned else NSNormalWindowLevel
                for win in NSApp.windows():
                    win.setLevel_(level)
            except Exception as e:
                print("Pin-Fehler:", e)

    def _quantize_to_scale(self, midi_note):
        if not self.scale_lock:
            return midi_note
        allowed = SCALES[self.scale_names[self.scale_idx]]
        rel = (midi_note - self.root_idx) % 12
        if rel in allowed:
            return midi_note
        for offset in (1, -1, 2, -2):
            if (rel + offset) % 12 in allowed:
                return max(0, min(127, midi_note + offset))
        return midi_note

    def _mappings_file(self):
        base_dir = os.path.expanduser("~/Library/Application Support/3DMidiKeyboard")
        os.makedirs(base_dir, exist_ok=True)
        return os.path.join(base_dir, "mappings.json")

    def _save_mappings(self):
        try:
            serializable = {str(k): v for k, v in self.mapped_chords.items()}
            with open(self._mappings_file(), "w") as f:
                json.dump(serializable, f, indent=2)
        except Exception as e:
            print("Save-Fehler:", e)

    def _load_mappings(self):
        try:
            p = self._mappings_file()
            if os.path.exists(p):
                with open(p, "r") as f:
                    raw = json.load(f)
                self.mapped_chords = {int(k): v for k, v in raw.items()}
        except Exception as e:
            print("Load-Fehler:", e)

    def _strum_sec(self):
        return round(self.knobs[4]["val"] * 0.08, 4)

    def _humanize_amt(self):
        return round(self.knobs[5]["val"], 2)

    def _grooved_chords(self):
        gname = self.groove_names[self.groove_idx]
        return apply_chord_groove(self.current_prog, gname)

    def _prepare_drag_files(self):
        tmp_dir = tempfile.gettempdir()
        safe = self.selected_chord_name.replace(" ", "_").replace("/", "-").replace("#", "s")
        g_chords = self._grooved_chords()
        hum = self._humanize_amt()
        st = self._strum_sec()
        self.drag_chord_path = build_midi_file(g_chords, os.path.join(tmp_dir, f"{safe}_Chords.mid"), self.bpm, st, hum)
        self.drag_bass_path = build_midi_file(self.bass_prog, os.path.join(tmp_dir, f"{safe}_Bassline.mid"), self.bpm, 0.0, hum * 0.5)
        self.drag_lead_path = build_midi_file(self.lead_prog, os.path.join(tmp_dir, f"{safe}_Lead.mid"), self.bpm, 0.0, hum * 0.6)
        self.drag_full_path = build_multitrack_midi(g_chords, self.bass_prog, self.lead_prog, os.path.join(tmp_dir, f"{safe}_FULL_3TRACKS.mid"), self.bpm, st, hum)

    def send(self, msg):
        if self.port:
            self.port.send(msg)

    def _raw_note_on(self, midi_note):
        if midi_note not in self.active_notes:
            self.active_notes.add(midi_note)
            self.send(mido.Message("note_on", note=midi_note, velocity=self.velocity))

    def _raw_note_off(self, midi_note):
        if midi_note in self.active_notes:
            self.active_notes.remove(midi_note)
            self.send(mido.Message("note_off", note=midi_note, velocity=0))

    def bind_current_chord_to_semi(self, semi):
        notes = list(self.current_prog[0]["notes"]) if self.current_prog else [60, 64, 67]
        self.mapped_chords[semi] = {"label": self.selected_chord_name, "notes": notes}
        self.map_learn_mode = False
        self._save_mappings()
        self.ai_vibe_text = f"Saved -> Key {KEY_LABELS.get(semi, semi)}" if self.lang == "EN" else f"Saved -> Taste {KEY_LABELS.get(semi, semi)}"

    def clear_all_mappings(self):
        self.mapped_chords.clear()
        self.map_learn_mode = False
        self._save_mappings()
        self.ai_vibe_text = "All key chords cleared" if self.lang == "EN" else "Alle Tasten-Chords geloescht"

    def note_on(self, semi):
        if self.map_learn_mode:
            self.bind_current_chord_to_semi(semi)
            return
        if semi in self.mapped_chords:
            for n in self.mapped_chords[semi]["notes"]:
                self.held_input_notes.add(n)
                if self.arp_idx == 0:
                    self._raw_note_on(n)
            return
        raw = max(0, min(127, (self.octave + 1) * 12 + semi))
        q = self._quantize_to_scale(raw)
        self.held_input_notes.add(q)
        if self.arp_idx == 0:
            self._raw_note_on(q)

    def note_off(self, semi):
        if semi in self.mapped_chords:
            for n in self.mapped_chords[semi]["notes"]:
                self.held_input_notes.discard(n)
                if self.arp_idx == 0:
                    self._raw_note_off(n)
            return
        raw = max(0, min(127, (self.octave + 1) * 12 + semi))
        q = self._quantize_to_scale(raw)
        self.held_input_notes.discard(q)
        if self.arp_idx == 0:
            self._raw_note_off(q)

    def update_arpeggiator(self):
        if self.arp_idx == 0:
            if self.arp_last_note is not None:
                self._raw_note_off(self.arp_last_note)
                self.arp_last_note = None
            return
        pool = sorted(list(self.held_input_notes.union(self.chord_held_notes)))
        if not pool:
            if self.arp_last_note is not None:
                self._raw_note_off(self.arp_last_note)
                self.arp_last_note = None
            self.arp_step = 0
            return

        mode = self.arp_modes[self.arp_idx]
        div = 6.0 if "1/16T" in mode else 4.0  # 1/16T Triplets vs 1/16
        interval = (60.0 / self.bpm) / div
        now = time.perf_counter()
        if now - self.arp_last_tick < interval:
            return
        self.arp_last_tick = now

        if self.arp_last_note is not None:
            self._raw_note_off(self.arp_last_note)

        if mode == "DOWN":
            seq = list(reversed(pool))
        elif mode == "UP/DN" and len(pool) > 1:
            seq = pool + list(reversed(pool[1:-1]))
        else:
            seq = pool

        note = seq[self.arp_step % len(seq)]
        self.arp_step += 1
        self._raw_note_on(note)
        self.arp_last_note = note

    def trigger_mpc_pad(self, pad_idx):
        pad = MPC_PADS[pad_idx]
        self.mpc_flash[pad_idx] = time.perf_counter()
        n = pad["note"]
        self.send(mido.Message("note_on", channel=9, note=n, velocity=self.velocity))
        t = threading.Timer(0.12, self.send, args=[mido.Message("note_off", channel=9, note=n, velocity=0)])
        t.daemon = True
        t.start()

    def play_chord_pad(self, intervals, label):
        self._preview_token += 1
        self.stop_chord_pad()
        base = (self.octave + 1) * 12 + self.root_idx
        voiced = apply_inversion([base + iv for iv in intervals], self.inversion)
        voiced = apply_open_voicing(voiced, self.open_voicing)
        bass = max(24, base - 12)
        notes = sorted(list(set([bass] + voiced)))

        self.selected_chord_name = label
        self.current_prog = [{"label": label, "root": self.root_idx, "notes": notes, "beats": 4.0}]
        self.bass_prog, self.lead_prog = generate_bass_and_lead(self.current_prog, self.genres[self.genre_idx], self.root_idx, self.octave)
        self.ai_status_text = label
        self._prepare_drag_files()

        for n in notes:
            self.chord_held_notes.add(n)
            if self.arp_idx == 0:
                self._raw_note_on(n)

    def stop_chord_pad(self):
        for n in list(self.chord_held_notes):
            if self.arp_idx == 0:
                self._raw_note_off(n)
        self.chord_held_notes.clear()

    def trigger_ai_guru(self):
        genre = self.genres[self.genre_idx]
        vibe, prog, bpm, _st = generate_guru_progression(genre, self.root_idx, self.octave, self.inversion)
        if self.open_voicing:
            for st_item in prog:
                b_n = st_item["notes"][0]
                upper = apply_open_voicing(st_item["notes"][1:], True)
                st_item["notes"] = sorted(list(set([b_n] + upper)))
        self.bpm = bpm
        self.current_prog = prog
        self.bass_prog, self.lead_prog = generate_bass_and_lead(prog, genre, self.root_idx, self.octave)
        self.ai_vibe_text = f"{vibe} #{random.randint(10, 99)}"
        self.selected_chord_name = f"AI_{genre}_{ROOT_NAMES[self.root_idx]}"
        self.ai_status_text = " -> ".join(s["label"] for s in prog)
        self._prepare_drag_files()

        self._preview_token += 1
        token = self._preview_token
        threading.Thread(target=self._play_preview, args=(self._grooved_chords(), bpm, self._strum_sec(), token), daemon=True).start()

    def _play_preview(self, prog, bpm, strum, token):
        sec_beat = 60.0 / bpm
        for step in prog:
            if token != self._preview_token:
                return
            self.stop_chord_pad()
            for n in step["notes"]:
                if token != self._preview_token:
                    return
                self.chord_held_notes.add(n)
                if self.arp_idx == 0:
                    self._raw_note_on(n)
                if strum > 0:
                    time.sleep(strum)
            time.sleep(max(0.2, step["beats"] * sec_beat * 0.85))
        if token == self._preview_token:
            self.stop_chord_pad()

    def all_notes_off(self):
        self._preview_token += 1
        for n in list(self.active_notes):
            self.send(mido.Message("note_off", note=n, velocity=0))
        self.active_notes.clear()
        self.held_input_notes.clear()
        self.chord_held_notes.clear()
        self.held_key_semis.clear()
        self.arp_last_note = None
    def draw_all(self):
        s = self.canvas
        acc = self.theme["accent"]
        acc2 = self.theme["accent2"]
        s.fill((14, 15, 18))

        # Gebuerstetes Aluminium-Chassis mit 3D-Lichtkanten & Holz-Seitenwangen
        pygame.draw.rect(s, (8, 9, 11), (12, 16, self.W - 20, self.H - 20), border_radius=14)
        s.blit(self.alu_bg, (8, 8))
        pygame.draw.rect(s, (225, 230, 238), (8, 8, self.W - 18, self.H - 20), 2, border_radius=14)
        pygame.draw.line(s, (55, 60, 68), (24, self.H - 13), (self.W - 24, self.H - 13), 3)

        # Studio-Seitenwangen mit 3D-Inbusschrauben
        wcol = self.theme["wood"]
        pygame.draw.rect(s, wcol, (8, 8, 18, self.H - 20), border_top_left_radius=14, border_bottom_left_radius=14)
        pygame.draw.rect(s, wcol, (self.W - 28, 8, 18, self.H - 20), border_top_right_radius=14, border_bottom_right_radius=14)
        for sx in (17, self.W - 19):
            for sy in (28, self.H - 32):
                pygame.draw.circle(s, (35, 38, 44), (sx, sy), 4)
                pygame.draw.circle(s, (165, 172, 184), (sx, sy), 2)

        # Dunkles Synthesizer-Bedienfeld (Control Deck)
        pygame.draw.rect(s, (24, 27, 33), (26, 60, self.W - 54, 192), border_radius=10)
        pygame.draw.rect(s, (75, 82, 95), (26, 60, self.W - 54, 192), 1, border_radius=10)

        # 3D-Logo KMBeatz61 oben links + kompaktes OLED-Display daneben
        s.blit(self.logo_cache, (30, 16))

        disp = pygame.Rect(262, 18, 692, 38)
        pygame.draw.rect(s, (10, 13, 18), disp, border_radius=8)
        pygame.draw.rect(s, acc2, disp, 2, border_radius=8)
        pygame.draw.circle(s, self.theme["led"] if self.midi_ok else (240, 80, 80), (278, 37), 5)
        bpm_lbl = f"BPM:{self.bpm} (MASTER)"
        oct_lbl = "OCT" if self.lang == "EN" else "OKT"
        s.blit(self.font_ui.render(f"{oct_lbl}:C{self.octave}-B{self.octave+3} | VEL:{self.velocity} | {bpm_lbl}", True, acc), (292, 29))
        if self.map_learn_mode:
            live_str = "PRESS A KEY!" if self.lang == "EN" else "TASTE DRUECKEN!"
            lcol = (255, 200, 90)
        elif self.live_chord_label != "---":
            live_str = f"LIVE CHORD: {self.live_chord_label}"
            lcol = self.theme["led"]
        else:
            live_str = f"Mapped:{len(self.mapped_chords)} | Live: ---"
            lcol = (175, 185, 200)
        s.blit(self.font_ui.render(live_str, True, lcol), (615, 29))

        is_en = (self.lang == "EN")
        for r, txt, col in (
            (self.oct_down_rect, "OCT -" if is_en else "OKT -", (48, 53, 64)),
            (self.oct_up_rect, "OCT +" if is_en else "OKT +", (48, 53, 64)),
            (self.map_btn_rect, ("PRESS KEY..." if is_en else "ZIEL-TASTE...") if self.map_learn_mode else "MAP", (215, 115, 35) if self.map_learn_mode else (52, 88, 145)),
            (self.unmap_btn_rect, "CLEAR" if is_en else "UNMAP", (95, 45, 52) if self.mapped_chords else (42, 46, 55)),
            (self.lang_btn_rect, self.lang, (48, 95, 145)),
        ):
            pygame.draw.rect(s, col, r, border_radius=7)
            pygame.draw.rect(s, (105, 118, 138), r, 1, border_radius=7)
            bt = self.font_small.render(txt, True, (245, 250, 255))
            s.blit(bt, (r.centerx - bt.get_width() // 2, r.centery - bt.get_height() // 2))


        pygame.draw.rect(s, (58, 72, 98), self.mini_btn_rect, border_radius=7)
        pygame.draw.rect(s, acc, self.mini_btn_rect, 1, border_radius=7)
        mt = self.font_small.render("MINI", True, (245, 250, 255))
        s.blit(mt, (self.mini_btn_rect.centerx - mt.get_width() // 2, self.mini_btn_rect.centery - mt.get_height() // 2))

        pygame.draw.rect(s, (40, 135, 95) if self.pinned else (52, 56, 66), self.pin_rect, border_radius=7)
        pygame.draw.rect(s, (110, 220, 165) if self.pinned else (90, 96, 110), self.pin_rect, 1, border_radius=7)
        pin_txt = ("PIN: ON TOP" if self.pinned else "PIN: FLOAT") if is_en else ("PIN: ANGEHEFTET" if self.pinned else "PIN: ANHEFTEN")
        pt = self.font_ui.render(pin_txt, True, (245, 250, 255))
        s.blit(pt, (self.pin_rect.centerx - pt.get_width() // 2, self.pin_rect.centery - pt.get_height() // 2))

        sc_name = self.scale_names[self.scale_idx]
        for r, txt, col in (
            (self.scale_btn_rect, f"SCALE: {sc_name}", (45, 85, 140)),
            (self.lock_btn_rect, ("LOCK: ON" if self.scale_lock else "LOCK: OFF") if is_en else ("LOCK: AN" if self.scale_lock else "LOCK: AUS"), (40, 145, 95) if self.scale_lock else (45, 49, 58)),
            (self.arp_btn_rect, f"ARP: {self.arp_modes[self.arp_idx]}", (145, 75, 45) if self.arp_idx > 0 else (45, 49, 58)),
            (self.inv_down_rect, "INV-", (45, 49, 58)),
            (self.inv_up_rect, f"INV+{self.inversion}", (45, 49, 58)),
            (self.voicing_btn_rect, "OPEN WIDE" if self.open_voicing else "CLOSE VOIC", (45, 125, 155) if self.open_voicing else (45, 49, 58)),
        ):
            pygame.draw.rect(s, col, r, border_radius=6)
            pygame.draw.rect(s, (95, 108, 130), r, 1, border_radius=6)
            t = self.font_small.render(txt, True, (240, 246, 255))
            s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))

        for i, r in enumerate(self.knob_rects):
            k = self.knobs[i]
            cx, cy = r.centerx, r.y + 16
            pygame.draw.circle(s, (16, 18, 22), (cx, cy + 2), 15)
            pygame.draw.circle(s, (58, 64, 76), (cx, cy), 14)
            pygame.draw.circle(s, (30, 34, 42), (cx, cy), 11)
            ang = math.radians(135 + k["val"] * 270)
            px = cx + int(math.cos(ang) * 10)
            py = cy + int(math.sin(ang) * 10)
            pygame.draw.line(s, acc, (cx, cy), (px, py), 3)
            kl = self.font_key.render(k["label"], True, (185, 195, 210))
            s.blit(kl, (cx - kl.get_width() // 2, r.y + 33))

        # Groove-Button & Multi-Track Full-Beat Drag Button rechts neben den Knobs
        g_label = f"GROOVE: {self.groove_names[self.groove_idx]}"
        g_col = (52, 118, 165) if self.groove_idx > 0 else (45, 49, 58)
        pygame.draw.rect(s, g_col, self.groove_btn_rect, border_radius=6)
        pygame.draw.rect(s, (105, 175, 225), self.groove_btn_rect, 1, border_radius=6)
        gt = self.font_small.render(g_label, True, (245, 250, 255))
        s.blit(gt, (self.groove_btn_rect.centerx - gt.get_width() // 2, self.groove_btn_rect.centery - gt.get_height() // 2))

        for r, txt in ((self.bpm_down_rect, "BPM -"), (self.bpm_up_rect, "BPM +")):
            pygame.draw.rect(s, (45, 49, 58), r, border_radius=6)
            pygame.draw.rect(s, (105, 118, 138), r, 1, border_radius=6)
            bt = self.font_small.render(txt, True, (245, 250, 255))
            s.blit(bt, (r.centerx - bt.get_width() // 2, r.centery - bt.get_height() // 2))

        pygame.draw.rect(s, acc2, self.theme_btn_rect, border_radius=6)
        pygame.draw.rect(s, acc, self.theme_btn_rect, 1, border_radius=6)
        tt = self.font_key.render(self.theme["name"][:14], True, (255, 255, 255))
        s.blit(tt, (self.theme_btn_rect.centerx - tt.get_width() // 2, self.theme_btn_rect.centery - tt.get_height() // 2))

        pygame.draw.rect(s, (55, 60, 72), self.rand_theme_rect, border_radius=6)
        pygame.draw.rect(s, acc, self.rand_theme_rect, 1, border_radius=6)
        rt = self.font_key.render("AI COLOR", True, acc)
        s.blit(rt, (self.rand_theme_rect.centerx - rt.get_width() // 2, self.rand_theme_rect.centery - rt.get_height() // 2))

        s.blit(self.font_ui.render("CHORD STUDIO:", True, (190, 198, 212)), (32, 121))
        for i, g, r in self.genre_rects:
            act = (i == self.genre_idx)
            pygame.draw.rect(s, (52, 115, 195) if act else (30, 33, 40), r, border_radius=6)
            pygame.draw.rect(s, (110, 175, 255) if act else (65, 70, 82), r, 1, border_radius=6)
            t = self.font_small.render(g, True, (255, 255, 255) if act else (180, 188, 202))
            s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
        for i, name, r in self.root_rects:
            act = (i == self.root_idx)
            pygame.draw.rect(s, (185, 95, 45) if act else (30, 33, 40), r, border_radius=6)
            pygame.draw.rect(s, (245, 150, 90) if act else (65, 70, 82), r, 1, border_radius=6)
            t = self.font_small.render(name, True, (255, 255, 255) if act else (180, 188, 202))
            s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))

        genre = self.genres[self.genre_idx]
        chords = GENRE_CHORDS[genre]
        rname = ROOT_NAMES[self.root_idx]
        for i, r in self.chord_pad_rects:
            cname, _ivs = chords[i]
            lbl = f"{rname} {cname}"
            sel = (self.selected_chord_name == lbl)
            pygame.draw.rect(s, (42, 68, 98) if sel else (26, 29, 36), r, border_radius=6)
            pygame.draw.rect(s, (95, 185, 255) if sel else (62, 68, 80), r, 1, border_radius=6)
            t = self.font_small.render(lbl, True, (235, 245, 255))
            s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))

        # 8 beleuchtete 3D-MPC-Drum-Pads (CH 10)
        now_t = time.perf_counter()
        self.mpc_flash = {k: v for k, v in self.mpc_flash.items() if (now_t - v) < 0.16}
        for i, r in self.mpc_pad_rects:
            pad = MPC_PADS[i]
            lit = i in self.mpc_flash
            pcol = pad["col"]
            # 3D-Gummi-Pad Schatten & Koerper
            pygame.draw.rect(s, (12, 13, 16), r.move(0, 2), border_radius=6)
            bg = pcol if lit else (36, 40, 48)
            pygame.draw.rect(s, bg, r, border_radius=6)
            pygame.draw.rect(s, pcol, r, 2 if lit else 1, border_radius=6)
            ptxt = self.font_key.render(pad["name"], True, (15, 18, 22) if lit else (225, 232, 242))
            s.blit(ptxt, (r.centerx - ptxt.get_width() // 2, r.centery - ptxt.get_height() // 2))

        # Kompakter AI Chord Guru Button
        pygame.draw.rect(s, (125, 50, 195), self.ai_btn_rect, border_radius=8)
        pygame.draw.rect(s, (215, 150, 255), self.ai_btn_rect, 2, border_radius=8)
        s.blit(self.font_ui.render("AI CHORD GURU", True, (255, 245, 255)), (self.ai_btn_rect.x + 22, self.ai_btn_rect.y + 12))
        s.blit(self.font_key.render(self.ai_vibe_text[:21], True, (230, 200, 255)), (self.ai_btn_rect.x + 12, self.ai_btn_rect.y + 38))
        s.blit(self.font_key.render("Click = AI Idea" if is_en else "Klick = AI Idee", True, (195, 165, 235)), (self.ai_btn_rect.x + 30, self.ai_btn_rect.y + 60))

        # 3 Drag-and-Drop Boxen rechts
        for rect, title, col, border in (
            (self.drag_chord_rect, f"DRAG CHORDS: {self.ai_status_text[:17]}", (25, 98, 68), (95, 230, 170)),
            (self.drag_bass_rect, f"DRAG BASS: {genre}", (135, 68, 32), (245, 165, 95)),
            (self.drag_lead_rect, f"DRAG LEAD: {genre}", (32, 82, 118), (105, 195, 250)),
        ):
            pygame.draw.rect(s, col, rect, border_radius=6)
            pygame.draw.rect(s, border, rect, 1, border_radius=6)
            s.blit(self.font_key.render(title, True, (245, 252, 255)), (rect.x + 8, rect.y + 7))

        pygame.draw.rect(s, (20, 22, 26), (28, 258, 110, 236), border_radius=8)
        pygame.draw.rect(s, (14, 15, 18), (self.kb_x - 6, self.kb_y - 6, len(self.white_keys) * self.white_w + 10, self.white_h + 14), border_radius=6)

        for rect, val, lbl, is_p in ((self.pitch_rect, self.pitch, "PITCH", True), (self.mod_rect, self.mod, "MOD", False)):
            lt = self.font_ui.render(lbl, True, (190, 196, 210))
            s.blit(lt, (rect.centerx - lt.get_width() // 2, rect.y - 20))
            pygame.draw.rect(s, (10, 11, 14), rect.inflate(6, 6), border_radius=8)
            for i in range(rect.height):
                sh = int(28 + 48 * (1 - abs((i / rect.height) - 0.5) * 2))
                pygame.draw.line(s, (sh, sh + 2, sh + 6), (rect.x, rect.y + i), (rect.right - 1, rect.y + i))
            norm = (1.0 - val) * 0.5 if is_p else (1.0 - val)
            ty = int(rect.y + 14 + norm * (rect.height - 28))
            pygame.draw.line(s, (90, 200, 255), (rect.x + 5, ty), (rect.right - 6, ty), 4)

        # Roter Synthesizer-Filzstreifen oberhalb der Tasten
        pygame.draw.line(s, (165, 28, 38), (self.kb_x, self.kb_y - 2), (self.kb_x + len(self.white_keys) * self.white_w - 2, self.kb_y - 2), 3)

        allowed_scale = SCALES[self.scale_names[self.scale_idx]]
        for semi, rect in self.white_keys:
            mn = (self.octave + 1) * 12 + semi
            pr = mn in self.active_notes
            r = rect.copy()
            if pr:
                r.y += 4
                r.height -= 4
                s.blit(self.surf_w_dn, (r.x, r.y))
            else:
                s.blit(self.surf_w_up, (r.x, r.y))
            lh = 7 if pr else 15
            if ((mn - self.root_idx) % 12) in allowed_scale:
                pygame.draw.circle(s, acc2, (r.centerx, r.bottom - lh - 30), 4)
            if semi in self.mapped_chords:
                pygame.draw.circle(s, (245, 175, 45), (r.centerx, r.bottom - lh - 44), 5)
            if semi in self.w_label_cache:
                kl = self.w_label_cache[semi]
                s.blit(kl, (r.centerx - kl.get_width() // 2, r.bottom - lh - 18))

        for semi, rect in self.black_keys:
            mn = (self.octave + 1) * 12 + semi
            pr = mn in self.active_notes
            r = rect.copy()
            if pr:
                r.y += 3
                r.height -= 3
            s.blit(self.b_shadow_cache, (r.x, r.y))

            s.blit(self.surf_b_dn if pr else self.surf_b_up, (r.x, r.y))
            fh = r.height - (9 if pr else 17)
            if ((mn - self.root_idx) % 12) in allowed_scale:
                pygame.draw.circle(s, acc, (r.centerx, r.y + fh - 26), 3)
            if semi in self.mapped_chords:
                pygame.draw.circle(s, (245, 175, 45), (r.centerx, r.y + fh - 38), 4)
            if semi in self.b_label_cache:
                kl = self.b_label_cache[semi]
                s.blit(kl, (r.centerx - kl.get_width() // 2, r.y + fh - 16))

        gx, gy = self.resize_grip_rect.x, self.resize_grip_rect.y
        pygame.draw.polygon(s, (55, 60, 72), [(gx + 26, gy + 4), (gx + 26, gy + 26), (gx + 4, gy + 26)])
        for off in (8, 14, 20):
            pygame.draw.line(s, (145, 160, 185), (gx + off, gy + 25), (gx + 25, gy + off), 2)

    def _hit_test_key(self, pos):
        for semi, rect in self.black_keys:
            if rect.collidepoint(pos):
                return semi
        for semi, rect in self.white_keys:
            if rect.collidepoint(pos):
                return semi
        return None

    def _start_drag(self, filepath):
        if not HAS_COCOA:
            return
        try:
            win = NSApp.keyWindow() or (NSApp.windows()[0] if NSApp.windows() else None)
            if not win:
                return
            view = win.contentView()
            event = NSApp.currentEvent()
            url = NSURL.fileURLWithPath_(filepath)
            item = NSDraggingItem.alloc().initWithPasteboardWriter_(url)
            loc = event.locationInWindow()
            item.setDraggingFrame_contents_(((loc.x - 20, loc.y - 20), (40, 40)), None)
            view.beginDraggingSessionWithItems_event_source_([item], event, view)
        except Exception as e:
            print("Drag-Hinweis:", e)

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                self._dirty = True
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE:
                    self.win_w = max(760, event.w)
                    self.win_h = max(260, int(round(self.win_w * (self.H / self.W))))
                    self.scale = round(self.win_w / self.W, 2)
                    self.window = pygame.display.set_mode((self.win_w, self.win_h), pygame.RESIZABLE)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.all_notes_off()
                        self.pitch = 0.0
                        self.send(mido.Message("pitchwheel", pitch=0))
                    elif event.key == pygame.K_LEFT:
                        self.all_notes_off()
                        self.octave = max(1, self.octave - 1)
                    elif event.key == pygame.K_RIGHT:
                        self.all_notes_off()
                        self.octave = min(6, self.octave + 1)
                    elif event.key == pygame.K_UP:
                        self.velocity = min(127, self.velocity + 10)
                    elif event.key == pygame.K_DOWN:
                        self.velocity = max(15, self.velocity - 10)
                    elif event.key == pygame.K_SPACE:
                        self.sustain = True
                        self.send(mido.Message("control_change", control=64, value=127))
                    else:
                        ch = (event.unicode or "").lower()
                        semi = CHAR_MAP.get(ch) if ch in CHAR_MAP else KEY_MAP.get(event.key)
                        if semi is not None and event.key not in self.held_key_semis:
                            self.held_key_semis[event.key] = semi
                            self.note_on(semi)
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_SPACE:
                        self.sustain = False
                        self.send(mido.Message("control_change", control=64, value=0))
                    elif event.key in self.held_key_semis:
                        self.note_off(self.held_key_semis.pop(event.key))
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                    pos = self._to_virtual_pos(event.pos)
                    semi = self._hit_test_key(pos)
                    if semi is not None and semi in self.mapped_chords:
                        self.note_off(semi)
                        del self.mapped_chords[semi]
                        self._save_mappings()
                        self.ai_vibe_text = "Key mapping cleared" if self.lang == "EN" else "Taste wieder freigegeben"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.mini_mode:
                        self._mini_dragging = True
                        self._mini_moved = False
                        if HAS_COCOA:
                            try:
                                from AppKit import NSEvent
                                mloc = NSEvent.mouseLocation()
                                win = NSApp.keyWindow() or (NSApp.windows()[0] if NSApp.windows() else None)
                                if win:
                                    worg = win.frame().origin
                                    self._mini_drag_offset = (mloc.x - worg.x, mloc.y - worg.y)
                            except Exception:
                                pass
                        continue
                    pos = self._to_virtual_pos(event.pos)
                    if self.mini_btn_rect.collidepoint(pos):
                        self.toggle_mini_mode()
                    elif self.oct_down_rect.collidepoint(pos):
                        self.all_notes_off()
                        self.octave = max(1, self.octave - 1)
                    elif self.oct_up_rect.collidepoint(pos):
                        self.all_notes_off()
                        self.octave = min(6, self.octave + 1)
                    elif self.map_btn_rect.collidepoint(pos):
                        self.map_learn_mode = not self.map_learn_mode
                    elif self.unmap_btn_rect.collidepoint(pos):
                        self.all_notes_off()
                        self.clear_all_mappings()
                    elif self.lang_btn_rect.collidepoint(pos):
                        self.lang = "DE" if self.lang == "EN" else "EN"
                        self.ai_vibe_text = "AI Ready" if self.lang == "EN" else "AI Bereit"
                    elif self.resize_grip_rect.inflate(12, 12).collidepoint(pos):
                        self.resizing_corner = True

                    elif self.pin_rect.collidepoint(pos):
                        self.toggle_pin()
                    elif self.scale_btn_rect.collidepoint(pos):
                        self.scale_idx = (self.scale_idx + 1) % len(self.scale_names)
                    elif self.lock_btn_rect.collidepoint(pos):
                        self.scale_lock = not self.scale_lock
                    elif self.arp_btn_rect.collidepoint(pos):
                        self.arp_idx = (self.arp_idx + 1) % len(self.arp_modes)
                    elif self.inv_down_rect.collidepoint(pos):
                        self.inversion = max(-2, self.inversion - 1)
                    elif self.inv_up_rect.collidepoint(pos):
                        self.inversion = min(2, self.inversion + 1)
                    elif self.voicing_btn_rect.collidepoint(pos):
                        self.open_voicing = not self.open_voicing
                    elif self.groove_btn_rect.collidepoint(pos):
                        self.groove_idx = (self.groove_idx + 1) % len(self.groove_names)
                        self._prepare_drag_files()
                    elif self.bpm_down_rect.collidepoint(pos):
                        self.daw_synced = False
                        self.bpm = max(50, self.bpm - 1)
                        self._prepare_drag_files()
                    elif self.bpm_up_rect.collidepoint(pos):
                        self.daw_synced = False
                        self.bpm = min(220, self.bpm + 1)
                        self._prepare_drag_files()
                    elif self.theme_btn_rect.collidepoint(pos):
                        self.next_theme()
                    elif self.rand_theme_rect.collidepoint(pos):
                        self.generate_random_theme()
                    elif self.ai_btn_rect.collidepoint(pos):
                        self.trigger_ai_guru()
                    elif self.drag_chord_rect.collidepoint(pos):
                        self._prepare_drag_files()
                        self._start_drag(self.drag_chord_path)
                    elif self.drag_bass_rect.collidepoint(pos):
                        self._prepare_drag_files()
                        self._start_drag(self.drag_bass_path)
                    elif self.drag_lead_rect.collidepoint(pos):
                        self._prepare_drag_files()
                        self._start_drag(self.drag_lead_path)
                    elif self.pitch_rect.inflate(10, 10).collidepoint(pos):
                        self.dragging_wheel = "pitch"
                    elif self.mod_rect.inflate(10, 10).collidepoint(pos):
                        self.dragging_wheel = "mod"
                    else:
                        hit_ui = False
                        for idx, kr in enumerate(self.knob_rects):
                            if kr.collidepoint(pos):
                                self.dragging_knob = idx
                                self.drag_start_y = pos[1]
                                self.drag_start_val = self.knobs[idx]["val"]
                                hit_ui = True
                                break
                        if not hit_ui:
                            for i, _g, r in self.genre_rects:
                                if r.collidepoint(pos):
                                    self.genre_idx = i
                                    hit_ui = True
                                    break
                        if not hit_ui:
                            for i, _n, r in self.root_rects:
                                if r.collidepoint(pos):
                                    self.root_idx = i
                                    hit_ui = True
                                    break
                        if not hit_ui:
                            for idx_m, mr in self.mpc_pad_rects:
                                if mr.collidepoint(pos):
                                    self.trigger_mpc_pad(idx_m)
                                    hit_ui = True
                                    break
                        if not hit_ui:
                            chords = GENRE_CHORDS[self.genres[self.genre_idx]]
                            for i, r in self.chord_pad_rects:
                                if r.collidepoint(pos):
                                    cname, ivs = chords[i]
                                    self.play_chord_pad(ivs, f"{ROOT_NAMES[self.root_idx]} {cname}")
                                    hit_ui = True
                                    break
                        if not hit_ui:
                            semi = self._hit_test_key(pos)
                            if semi is not None:
                                self.mouse_note = semi
                                self.note_on(semi)
                elif event.type == pygame.MOUSEMOTION:
                    if self.mini_mode and self._mini_dragging:
                        self._mini_moved = True
                        if HAS_COCOA:
                            try:
                                from AppKit import NSEvent
                                mloc = NSEvent.mouseLocation()
                                win = NSApp.keyWindow() or (NSApp.windows()[0] if NSApp.windows() else None)
                                if win:
                                    nx = mloc.x - self._mini_drag_offset[0]
                                    ny = mloc.y - self._mini_drag_offset[1]
                                    win.setFrameOrigin_((nx, ny))
                            except Exception:
                                pass
                        continue
                    if self.resizing_corner:
                        self.set_zoom(max(760, min(2400, event.pos[0] + 15)) / self.W)
                    elif self.dragging_knob is not None:
                        vpos = self._to_virtual_pos(event.pos)
                        delta = (self.drag_start_y - vpos[1]) / 120.0
                        nv = max(0.0, min(1.0, self.drag_start_val + delta))
                        self.knobs[self.dragging_knob]["val"] = nv
                        cc = self.knobs[self.dragging_knob]["cc"]
                        if cc >= 0:
                            self.send(mido.Message("control_change", control=cc, value=int(round(nv * 127))))
                    elif self.dragging_wheel == "pitch":
                        vpos = self._to_virtual_pos(event.pos)
                        norm = (vpos[1] - (self.pitch_rect.y + 14)) / max(1, (self.pitch_rect.height - 28))
                        self.pitch = max(-1.0, min(1.0, 1.0 - 2.0 * norm))
                        self.send(mido.Message("pitchwheel", pitch=int(round(self.pitch * 8191))))
                    elif self.dragging_wheel == "mod":
                        vpos = self._to_virtual_pos(event.pos)
                        norm = (vpos[1] - (self.mod_rect.y + 14)) / max(1, (self.mod_rect.height - 28))
                        self.mod = max(0.0, min(1.0, 1.0 - norm))
                        self.send(mido.Message("control_change", control=1, value=int(round(self.mod * 127))))
                    elif self.mouse_note is not None:
                        semi = self._hit_test_key(self._to_virtual_pos(event.pos))
                        if semi != self.mouse_note:
                            self.note_off(self.mouse_note)
                            self.mouse_note = semi
                            if semi is not None:
                                self.note_on(semi)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if self.mini_mode and self._mini_dragging:
                        self._mini_dragging = False
                        if not self._mini_moved:
                            self.toggle_mini_mode()
                        continue
                    self.resizing_corner = False
                    self.dragging_knob = None
                    if self.dragging_wheel == "pitch":
                        self.pitch = 0.0
                        self.send(mido.Message("pitchwheel", pitch=0))
                    self.dragging_wheel = None
                    if self.chord_held_notes and self.arp_idx == 0:
                        self.stop_chord_pad()
                    if self.mouse_note is not None:
                        self.note_off(self.mouse_note)
                        self.mouse_note = None

            self.update_arpeggiator()
            is_busy = bool(self.active_notes or self.mpc_flash or self.dragging_wheel or self.dragging_knob is not None or self.resizing_corner or self._mini_dragging or self.arp_idx > 0)
            if self.mini_mode:
                if getattr(self, "_dirty", True) or is_busy:
                    self._draw_mini_icon()
                    self._dirty = False
            else:
                if getattr(self, "_dirty", True) or is_busy:
                    self.live_chord_label = detect_live_chord(self.active_notes)
                    self.draw_all()
                    self._present_frame()
                    self._dirty = False
            self.clock.tick(60 if is_busy else 12)

        self._clock_running = False
        self.all_notes_off()
        if self.port:
            self.port.close()
        if getattr(self, "in_port", None):
            self.in_port.close()
        pygame.quit()

if __name__ == "__main__":
    MidiKeyboard3D().run()
