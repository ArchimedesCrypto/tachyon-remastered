"""Build the editable station scenes and render their independent plate art."""

import argparse
from math import atan2, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import (
    bora_dispatch,
    bora_room,
    concourse,
    europa,
    framing,
    galspan_dispatch,
    galspan_room,
    quarantine,
    station_wings,
    vegas_room,
)
from tools.studio.author import item, normals, part_mesh

ROOT = Path(__file__).resolve().parents[2]
SURFACES = {
    # Linear albedo, metal, roughness
    "Charcoal": ((0.026, 0.041, 0.064), 0.42, 0.38),
    "Rubber": ((0.008, 0.013, 0.022), 0.07, 0.46),
    "Deck": ((0.119, 0.15, 0.168), 0.64, 0.28),
    "Iron": ((0.064, 0.087, 0.121), 0.69, 0.39),
    "Steel": ((0.156, 0.195, 0.247), 0.72, 0.31),
    "Nickel": ((0.289, 0.352, 0.407), 0.82, 0.265),
    "Aluminium": ((0.481, 0.548, 0.583), 0.55, 0.345),
    "Copper": ((0.611, 0.225, 0.054), 0.67, 0.282),
    "Ochre": ((0.643, 0.254, 0.048), 0.39, 0.326),
    "Ivory": ((0.729, 0.781, 0.76), 0.18, 0.328),
    "Glass": ((0.012, 0.066, 0.083), 0.56, 0.146),
    "Screen": ((0.002, 0.008, 0.016), 0.025, 0.495),
    "Gold": ((0.895, 0.56, 0.068), 0.57, 0.28),
}
LAMPS = {
    "Jackpot": ((0.28, 1, 0.43), 0.94),
    "Arcade": ((0.07, 0.23, 1), 0.95),
    "Winner": ((1, 0.88, 0.1), 1.2),
    "Guide": ((1, 0.81, 0.07), 1.75),
    "Ruby": ((1, 0.012, 0.003), 0.56),
    "Chart well": ((0.005, 0.027, 0.013), 0.7),
    "Chart wire": ((0.07, 0.59, 0.14), 0.19),
    "White": ((1.0, 0.862, 0.68), 5.7),
    "Ice": ((0.23, 0.846, 1.0), 4.7),
    "Azure": ((0.056, 0.4, 1.0), 3.7),
    "Amber": ((1.0, 0.278, 0.045), 5.4),
    "Frost": ((0.698, 0.842, 0.877), 1.12),
    # Practical lights and indicator caps of the control rooms.
    "Tube": ((0.86, 0.95, 1.0), 11.0),
    "Frosted": ((0.75, 0.82, 0.86), 0.55),
    "Tread": ((0.82, 0.88, 0.9), 1.5),
    "Ember": ((1.0, 0.12, 0.02), 9.0),
    "Sodium": ((1.0, 0.42, 0.06), 8.0),
    "Tube dim": ((0.86, 0.95, 1.0), 1.6),
    "Ember dim": ((1.0, 0.3, 0.14), 5.0),
    "Relay": ((0.12, 1.0, 0.3), 5.0),
    "Relay dim": ((0.08, 0.8, 0.2), 0.5),
    "Pip": ((0.86, 0.9, 1.0), 0.85),
    "Pip amber": ((1.0, 0.45, 0.08), 1.1),
    "Pip red": ((1.0, 0.07, 0.03), 1.3),
    "Pip green": ((0.08, 0.85, 0.2), 0.8),
    "Star": ((0.86, 0.92, 1.0), 2.4),
    "Star dim": ((0.8, 0.86, 1.0), 0.7),
    "Lens": ((1.0, 0.94, 0.82), 2.6),
    "Violet tube": ((0.55, 0.55, 1.0), 2.6),
    "Rose lamp": ((1.0, 0.3, 0.25), 7.0),
    "Glow teal": ((0.2, 0.75, 1.0), 1.6),
    "Glow green": ((0.05, 0.5, 0.13), 0.32),
    "Pip gold": ((1.0, 0.56, 0.05), 1.0),
    "Pip lime": ((0.2, 0.9, 0.3), 0.65),
    "Pip orange": ((1.0, 0.3, 0.06), 1.0),
    "Holo disc": ((1.0, 0.5, 0.05), 0.36),
    "Holo core": ((1.0, 0.57, 0.08), 0.75),
    "Holo rim": ((1.0, 0.66, 0.2), 0.9),
    "Holo line": ((1.0, 0.56, 0.04), 0.3),
    "Holo thread": ((1.0, 0.5, 0.03), 0.17),
    "Dish glow": ((1.0, 0.6, 0.07), 0.9),
    "Dish ember": ((1.0, 0.5, 0.05), 0.5),
    "Spot lamp": ((0.95, 0.96, 1.0), 9.0),
    "Lime tube": ((0.4, 1.0, 0.12), 2.6),
    "Glow lime": ((0.12, 0.9, 0.12), 1.2),
    "Glow bottle": ((0.03, 0.2, 0.09), 0.06),
    "Beacon amber": ((1.0, 0.5, 0.06), 5.0),
    "Beacon rose": ((1.0, 0.36, 0.3), 3.2),
    "Ember deep": ((1.0, 0.09, 0.02), 1.6),
    # The outpost runs on yellowed light pipes and furnace light from below.
    "Gate lamp": ((0.85, 1.0, 0.55), 3.2),
    "Exit sign": ((1.0, 0.42, 0.04), 1.5),
    "Bay lamp": ((0.95, 0.95, 1.0), 2.6),
    "Badge cross": ((1.0, 0.07, 0.015), 0.5),
    "Pip red dim": ((1.0, 0.05, 0.03), 0.28),
    # GalSpan dispatch: cold slots, amber shafts and a cyan chart.
    "Cove lamp": ((0.86, 0.92, 1.0), 1.1),
    "Slot lamp": ((0.9, 0.96, 1.0), 1.0),
    "Exit beacon": ((1.0, 0.035, 0.012), 0.95),
    "Shaft lamp": ((1.0, 0.55, 0.28), 1.7),
    "Cyan rim": ((0.16, 0.55, 0.72), 0.15),
    "Cyan line": ((0.2, 0.66, 0.84), 0.27),
    "Cyan thread": ((0.12, 0.46, 0.6), 0.085),
    # The quarantine dock: live boards, one arc lamp and two tired strips.
    "Circuit": ((0.05, 1.0, 0.09), 0.055),
    "Circuit dim": ((0.03, 0.7, 0.05), 0.022),
    "Teal trace": ((0.12, 0.5, 0.36), 0.1),
    "Teal trace dim": ((0.1, 0.4, 0.3), 0.045),
    "Arc lamp": ((0.88, 0.93, 1.0), 9.0),
    "Gate strip": ((0.9, 1.0, 0.84), 1.5),
    "Gate strip dim": ((0.62, 0.9, 0.5), 0.45),
    "Exit strip": ((1.0, 0.36, 0.07), 1.5),
}
# Linear albedo, metal, roughness, share of grime, share of worn edges
WEATHERED = {
    "Drab": ((0.118, 0.112, 0.082), 0.35, 0.52, 0.75, 0.5),
    "Drab dark": ((0.05, 0.048, 0.038), 0.4, 0.5, 0.7, 0.4),
    "Drab light": ((0.158, 0.148, 0.102), 0.3, 0.5, 0.85, 0.65),
    "Bone": ((0.29, 0.275, 0.222), 0.3, 0.48, 0.65, 0.5),
    "Plate": ((0.074, 0.071, 0.068), 0.5, 0.45, 0.6, 0.6),
    "Charred": ((0.024, 0.024, 0.025), 0.45, 0.42, 0.35, 0.55),
    "Gunmetal": ((0.15, 0.148, 0.14), 0.75, 0.36, 0.5, 0.6),
    "Raw steel": ((0.31, 0.31, 0.295), 0.85, 0.34, 0.45, 0.4),
    "Raw bezel": ((0.3, 0.3, 0.31), 0.6, 0.42, 0.5, 0.5),
    "Slate": ((0.05, 0.056, 0.078), 0.4, 0.48, 0.5, 0.4),
    "Bay floor": ((0.16, 0.17, 0.2), 0.3, 0.5, 0.6, 0.3),
    "Oxide": ((0.15, 0.052, 0.034), 0.3, 0.5, 0.75, 0.5),
    "Oxide dark": ((0.07, 0.032, 0.028), 0.3, 0.55, 0.6, 0.3),
    "Blast": ((0.2, 0.215, 0.21), 0.25, 0.46, 0.6, 0.45),
    "Floor plate": ((0.108, 0.106, 0.092), 0.45, 0.4, 0.95, 0.55),
    "Floor plate dark": ((0.046, 0.046, 0.043), 0.45, 0.42, 0.95, 0.55),
    "Scuff": ((0.15, 0.15, 0.155), 0.5, 0.36, 0.9, 0.0),
    "Hose": ((0.21, 0.15, 0.09), 0.1, 0.62, 0.5, 0.2),
    "Brass": ((0.21, 0.16, 0.105), 0.5, 0.45, 0.6, 0.5),
    "Bottle": ((0.14, 0.17, 0.23), 0.7, 0.24, 0.35, 0.2),
    "Console blue": ((0.03, 0.036, 0.058), 0.4, 0.42, 0.3, 0.3),
    "Soot": ((0.007, 0.007, 0.009), 0.1, 0.6, 0.0, 0.0),
    "Hazard yellow": ((0.36, 0.235, 0.04), 0.05, 0.55, 1.0, 0.0),
    "Hazard black": ((0.022, 0.021, 0.02), 0.1, 0.55, 0.5, 0.0),
    "Pale stencil": ((0.3, 0.29, 0.25), 0.0, 0.6, 1.0, 0.0),
    "Red stencil": ((0.2, 0.045, 0.025), 0.0, 0.6, 1.0, 0.0),
    "Enamel": ((0.37, 0.375, 0.366), 0.15, 0.5, 0.36, 0.3),
    "Enamel dark": ((0.2, 0.205, 0.205), 0.3, 0.46, 0.35, 0.45),
    "Enamel green": ((0.27, 0.295, 0.265), 0.2, 0.46, 0.34, 0.45),
    "Door olive": ((0.098, 0.1, 0.082), 0.35, 0.5, 0.8, 0.3),
    "Hazard faded": ((0.22, 0.2, 0.09), 0.1, 0.55, 0.9, 0.0),
    "Cast grey": ((0.2, 0.198, 0.182), 0.35, 0.5, 0.65, 0.45),
    "Brushed light": ((0.46, 0.465, 0.475), 0.62, 0.32, 0.36, 0.35),
    "Brushed": ((0.27, 0.274, 0.284), 0.62, 0.34, 0.42, 0.5),
    "Brushed dark": ((0.12, 0.122, 0.13), 0.45, 0.38, 0.32, 0.55),
    "Deck slate": ((0.066, 0.084, 0.118), 0.5, 0.42, 0.7, 0.4),
    "Deck slate dark": ((0.045, 0.057, 0.082), 0.5, 0.42, 0.7, 0.4),
    "Pit plate": ((0.13, 0.105, 0.062), 0.3, 0.52, 0.8, 0.4),
    "Tank steel": ((0.42, 0.42, 0.42), 0.5, 0.34, 0.95, 0.3),
    "Cradle": ((0.1, 0.17, 0.27), 0.4, 0.42, 0.5, 0.5),
    "Crate": ((0.16, 0.115, 0.045), 0.1, 0.6, 0.8, 0.4),
    "Canvas": ((0.3, 0.28, 0.24), 0.1, 0.7, 0.7, 0.2),
    "Gold line": ((0.62, 0.31, 0.045), 0.75, 0.34, 0.4, 0.2),
    "Foil": ((0.56, 0.215, 0.018), 0.96, 0.24, 0.0, 0.0),
    "Key bone": ((0.27, 0.27, 0.255), 0.0, 0.42, 0.35, 0.0),
    "Key green": ((0.03, 0.16, 0.05), 0.0, 0.42, 0.3, 0.0),
    "Void": ((0.0, 0.0, 0.0), 0.0, 1.0, 0.0, 0.0),
    "Key white": ((0.62, 0.62, 0.6), 0.0, 0.4, 0.35, 0.0),
    "Key red": ((0.36, 0.03, 0.02), 0.0, 0.4, 0.3, 0.0),
    "Key amber": ((0.66, 0.3, 0.03), 0.0, 0.4, 0.3, 0.0),
    # GalSpan keeps its plant clean: cool castings, violet steel, dark polish.
    "Soffit": ((0.085, 0.085, 0.09), 0.35, 0.44, 0.22, 0.2),
    "Ash": ((0.12, 0.12, 0.126), 0.45, 0.4, 0.25, 0.4),
    "Ash dark": ((0.045, 0.045, 0.049), 0.45, 0.4, 0.22, 0.35),
    "Ash light": ((0.26, 0.26, 0.275), 0.6, 0.34, 0.25, 0.35),
    "Hull": ((0.15, 0.15, 0.156), 0.45, 0.38, 0.28, 0.35),
    "Hull light": ((0.32, 0.32, 0.335), 0.55, 0.34, 0.26, 0.3),
    "Hull white": ((0.46, 0.46, 0.48), 0.35, 0.34, 0.15, 0.0),
    "Shaft": ((0.25, 0.245, 0.245), 0.7, 0.33, 0.25, 0.2),
    "Chute": ((0.155, 0.142, 0.142), 0.5, 0.36, 0.34, 0.3),
    "Louvre": ((0.06, 0.072, 0.13), 0.6, 0.3, 0.2, 0.4),
    "Pod grey": ((0.105, 0.105, 0.115), 0.45, 0.4, 0.34, 0.4),
    "Door grey": ((0.18, 0.172, 0.172), 0.5, 0.38, 0.4, 0.4),
    "Olive paint": ((0.07, 0.064, 0.042), 0.2, 0.5, 0.45, 0.0),
    "Ochre faded": ((0.125, 0.105, 0.055), 0.1, 0.5, 0.6, 0.0),
    "Badge": ((0.13, 0.13, 0.19), 0.5, 0.34, 0.2, 0.0),
    "Badge dark": ((0.075, 0.072, 0.075), 0.5, 0.4, 0.2, 0.0),
    "Copper plate": ((0.05, 0.041, 0.035), 0.6, 0.34, 0.15, 0.3),
    "Bronze": ((0.115, 0.098, 0.072), 0.5, 0.38, 0.35, 0.3),
    "Bezel olive": ((0.043, 0.04, 0.028), 0.35, 0.42, 0.2, 0.3),
    "Violet steel": ((0.16, 0.16, 0.25), 0.55, 0.34, 0.25, 0.4),
    "Violet light": ((0.36, 0.36, 0.53), 0.45, 0.34, 0.22, 0.3),
    "Navy panel": ((0.036, 0.037, 0.056), 0.45, 0.38, 0.25, 0.4),
    "Walkway": ((0.15, 0.15, 0.153), 0.3, 0.22, 0.06, 0.0),
    "Walkway dark": ((0.15, 0.148, 0.155), 0.25, 0.3, 0.08, 0.0),
    "Tread steel": ((0.065, 0.068, 0.105), 0.6, 0.34, 0.25, 0.5),
    "Arm": ((0.013, 0.013, 0.012), 0.5, 0.32, 0.15, 0.4),
    "Arm light": ((0.045, 0.045, 0.04), 0.5, 0.36, 0.2, 0.5),
    "Chrome trim": ((0.52, 0.52, 0.53), 0.7, 0.28, 0.0, 0.0),
    "Chrome": ((0.5, 0.5, 0.52), 0.95, 0.2, 0.0, 0.0),
    "Polished": ((0.66, 0.66, 0.67), 0.85, 0.27, 0.0, 0.0),
    "Hose teal": ((0.012, 0.03, 0.033), 0.2, 0.36, 0.0, 0.0),
    "Key lime": ((0.09, 0.34, 0.09), 0.0, 0.4, 0.3, 0.0),
    # Bora patches its station with rusted, oil-stained salvage.
    "Oil black": ((0.009, 0.0085, 0.008), 0.3, 0.45, 0.3, 0.25),
    "Olive wall": ((0.052, 0.049, 0.033), 0.35, 0.5, 0.85, 0.45),
    "Olive dark": ((0.024, 0.023, 0.017), 0.35, 0.5, 0.7, 0.4),
    "Olive light": ((0.1, 0.095, 0.066), 0.35, 0.48, 0.8, 0.5),
    "Rust bone": ((0.25, 0.222, 0.15), 0.3, 0.48, 0.8, 0.55),
    "Rust plate": ((0.17, 0.138, 0.084), 0.35, 0.48, 0.85, 0.55),
    "Rust brown": ((0.115, 0.077, 0.049), 0.35, 0.5, 0.85, 0.5),
    "Rust dark": ((0.045, 0.033, 0.023), 0.35, 0.5, 0.8, 0.4),
    "Rust ochre": ((0.16, 0.125, 0.045), 0.3, 0.48, 0.85, 0.5),
    "Rust panel": ((0.105, 0.095, 0.052), 0.3, 0.5, 0.8, 0.35),
    "Rust red": ((0.11, 0.063, 0.045), 0.35, 0.5, 0.85, 0.5),
    "Olive rim": ((0.085, 0.076, 0.035), 0.3, 0.5, 0.6, 0.4),
    "Rust door": ((0.115, 0.092, 0.075), 0.3, 0.52, 0.9, 0.35),
    "Rust scuff": ((0.05, 0.04, 0.026), 0.4, 0.42, 0.9, 0.0),
    "Mesh rust": ((0.2, 0.095, 0.04), 0.4, 0.5, 0.8, 0.3),
    "Ochre worn": ((0.15, 0.13, 0.02), 0.05, 0.55, 1.0, 0.0),
    "Slate worn": ((0.095, 0.098, 0.104), 0.45, 0.45, 0.75, 0.5),
    "Duct": ((0.17, 0.158, 0.135), 0.55, 0.38, 0.7, 0.4),
    "Spot shell": ((0.08, 0.075, 0.05), 0.5, 0.4, 0.6, 0.4),
    "Deck olive": ((0.07, 0.058, 0.03), 0.3, 0.46, 0.7, 0.2),
    "Deck brown": ((0.082, 0.062, 0.034), 0.3, 0.46, 0.7, 0.2),
    "Deck grey": ((0.056, 0.052, 0.047), 0.2, 0.62, 0.8, 0.2),
    "Violet pit": ((0.3, 0.27, 0.4), 0.2, 0.45, 0.6, 0.0),
    "Dish shade": ((0.3, 0.17, 0.05), 0.6, 0.4, 0.5, 0.2),
    "Dish gold": ((0.6, 0.43, 0.11), 0.75, 0.3, 0.3, 0.0),
    "Cable": ((0.004, 0.004, 0.004), 0.0, 1.0, 0.0, 0.0),
    "Cable tan": ((0.07, 0.054, 0.034), 0.0, 0.65, 0.5, 0.0),
    # The dispatch outpost wears mottled camouflage over rust.
    "Camo": ((0.235, 0.17, 0.092), 0.2, 0.5, 0.5, 0.45),
    "Camo grey": ((0.2, 0.17, 0.13), 0.3, 0.46, 0.5, 0.5),
    "Camo dark": ((0.05, 0.045, 0.028), 0.3, 0.5, 0.6, 0.45),
    "Slate paint": ((0.075, 0.08, 0.092), 0.3, 0.46, 0.7, 0.5),
    "Trim bone": ((0.34, 0.27, 0.17), 0.35, 0.42, 0.5, 0.3),
    "Bezel iron": ((0.055, 0.047, 0.036), 0.45, 0.42, 0.6, 0.55),
    "Outpost wall": ((0.036, 0.032, 0.02), 0.35, 0.5, 0.8, 0.45),
    "Outpost trim": ((0.105, 0.09, 0.06), 0.3, 0.5, 0.8, 0.45),
    "Outpost panel": ((0.12, 0.1, 0.062), 0.25, 0.5, 0.75, 0.4),
    "Shelf tan": ((0.25, 0.21, 0.135), 0.2, 0.48, 0.5, 0.45),
    "Shelf dark": ((0.105, 0.082, 0.05), 0.3, 0.5, 0.75, 0.45),
    "Gate steel": ((0.17, 0.17, 0.155), 0.35, 0.46, 0.7, 0.35),
    "Gate ochre": ((0.23, 0.2, 0.08), 0.1, 0.55, 0.95, 0.0),
    "Hatch steel": ((0.2, 0.185, 0.18), 0.3, 0.46, 0.65, 0.3),
    "Rust steel": ((0.155, 0.12, 0.105), 0.5, 0.42, 0.75, 0.5),
    "Roof rust": ((0.3, 0.1, 0.03), 0.25, 0.55, 0.75, 0.3),
    "Roof orange": ((0.42, 0.14, 0.025), 0.2, 0.55, 0.7, 0.3),
    "Roof brown": ((0.2, 0.085, 0.04), 0.25, 0.55, 0.8, 0.3),
    "Roof edge": ((0.24, 0.08, 0.02), 0.2, 0.55, 0.5, 0.0),
    "Roof slate": ((0.026, 0.027, 0.032), 0.35, 0.5, 0.5, 0.3),
    "Beam brown": ((0.042, 0.032, 0.021), 0.3, 0.5, 0.7, 0.35),
    "Duct dark": ((0.05, 0.049, 0.052), 0.45, 0.4, 0.5, 0.2),
    "Hose slate": ((0.04, 0.042, 0.052), 0.2, 0.45, 0.4, 0.0),
    "Dispatch deck": ((0.115, 0.068, 0.042), 0.25, 0.4, 0.85, 0.25),
    "Deck umber": ((0.135, 0.083, 0.054), 0.25, 0.42, 0.85, 0.25),
    "Deck soot": ((0.042, 0.032, 0.024), 0.25, 0.42, 0.8, 0.2),
    "Deck slab": ((0.075, 0.062, 0.056), 0.3, 0.46, 0.85, 0.35),
    "Deck edge": ((0.26, 0.21, 0.16), 0.4, 0.42, 0.6, 0.0),
    "Mesh dark": ((0.02, 0.016, 0.013), 0.4, 0.46, 0.5, 0.0),
    "Mesh steel": ((0.075, 0.066, 0.058), 0.6, 0.36, 0.5, 0.0),
    "Pit wall": ((0.17, 0.08, 0.025), 0.2, 0.55, 0.7, 0.0),
    "Rail tan": ((0.29, 0.21, 0.115), 0.45, 0.4, 0.55, 0.0),
    "Seat grey": ((0.03, 0.035, 0.034), 0.05, 0.5, 0.25, 0.0),
    "Seat pad": ((0.12, 0.125, 0.115), 0.05, 0.5, 0.25, 0.0),
    "Seat dark": ((0.018, 0.014, 0.012), 0.1, 0.5, 0.3, 0.0),
    "Seat spring": ((0.24, 0.23, 0.21), 0.75, 0.34, 0.3, 0.0),
    "Key slate": ((0.052, 0.056, 0.064), 0.0, 0.42, 0.3, 0.0),
    "Key grey": ((0.095, 0.098, 0.1), 0.0, 0.42, 0.3, 0.0),
    "Badge rim": ((0.42, 0.1, 0.03), 0.1, 0.46, 0.4, 0.0),
    "Badge plate": ((0.012, 0.03, 0.016), 0.1, 0.5, 0.2, 0.0),
    "Case white": ((0.38, 0.39, 0.4), 0.1, 0.46, 0.6, 0.3),
    "Case gold": ((0.42, 0.3, 0.075), 0.05, 0.5, 0.65, 0.0),
    "Case print": ((0.2, 0.06, 0.02), 0.0, 0.6, 0.6, 0.0),
    "Strip olive": ((0.34, 0.32, 0.012), 0.0, 0.5, 0.5, 0.0),
    "Strip lit": ((0.42, 0.44, 0.16), 0.0, 0.5, 0.45, 0.0),
    "Bay violet": ((0.12, 0.13, 0.34), 0.1, 0.55, 0.6, 0.0),
    "Bay ember": ((0.9, 0.2, 0.015), 0.1, 0.55, 0.7, 0.0),
    "Tube green": ((0.04, 0.22, 0.015), 0.0, 0.4, 0.8, 0.0),
    # GalSpan dispatch is brushed steel over a charcoal frame.
    "Drum wall": ((0.085, 0.085, 0.09), 0.4, 0.42, 0.5, 0.35),
    "Drum panel": ((0.24, 0.242, 0.256), 0.4, 0.4, 0.42, 0.3),
    "Drum trim": ((0.3, 0.295, 0.295), 0.5, 0.36, 0.5, 0.3),
    "Drum bright": ((0.44, 0.44, 0.445), 0.3, 0.42, 0.5, 0.2),
    "Drum pale": ((0.36, 0.35, 0.35), 0.3, 0.42, 0.5, 0.0),
    "Drum shade": ((0.085, 0.086, 0.094), 0.4, 0.42, 0.4, 0.2),
    "Drum charcoal": ((0.024, 0.024, 0.026), 0.4, 0.42, 0.4, 0.3),
    "Drum hazard": ((0.15, 0.135, 0.045), 0.05, 0.55, 0.75, 0.0),
    "Drum hazard black": ((0.028, 0.028, 0.032), 0.1, 0.55, 0.4, 0.0),
    "Red ghost": ((0.15, 0.042, 0.038), 0.05, 0.6, 1.0, 0.0),
    "Blade": ((0.05, 0.047, 0.045), 0.55, 0.38, 0.4, 0.0),
    "Blade edge": ((0.17, 0.155, 0.147), 0.6, 0.34, 0.5, 0.0),
    "Hatch grey": ((0.11, 0.11, 0.114), 0.4, 0.42, 0.5, 0.3),
    "Hatch rib": ((0.17, 0.17, 0.178), 0.45, 0.4, 0.45, 0.3),
    "Hangar steel": ((0.105, 0.108, 0.118), 0.55, 0.36, 0.6, 0.2),
    "Badge blue": ((0.055, 0.075, 0.15), 0.3, 0.42, 0.3, 0.0),
    "Hose steel": ((0.07, 0.071, 0.076), 0.6, 0.32, 0.3, 0.0),
    "Shaft amber": ((0.07, 0.05, 0.022), 0.3, 0.5, 0.7, 0.3),
    "Canister": ((0.36, 0.38, 0.34), 0.15, 0.42, 0.9, 0.3),
    "Mast": ((0.09, 0.085, 0.082), 0.45, 0.4, 0.4, 0.4),
    "Mast light": ((0.15, 0.138, 0.132), 0.45, 0.4, 0.4, 0.4),
    "Pod white": ((0.4, 0.4, 0.405), 0.3, 0.4, 0.4, 0.3),
    "Pod light": ((0.19, 0.196, 0.2), 0.45, 0.38, 0.4, 0.4),
    "Pod steel": ((0.1, 0.114, 0.117), 0.45, 0.4, 0.5, 0.45),
    "Pod shade": ((0.055, 0.057, 0.06), 0.45, 0.4, 0.4, 0.3),
    "Pod glint": ((0.3, 0.33, 0.34), 0.5, 0.36, 0.3, 0.0),
    "Terminal": ((0.42, 0.41, 0.41), 0.35, 0.38, 0.38, 0.3),
    "Terminal cap": ((0.6, 0.605, 0.62), 0.25, 0.36, 0.2, 0.0),
    "Terminal shade": ((0.15, 0.148, 0.15), 0.35, 0.4, 0.4, 0.35),
    "Skirt": ((0.21, 0.207, 0.208), 0.4, 0.4, 0.5, 0.35),
    "Bay grey": ((0.07, 0.07, 0.072), 0.35, 0.44, 0.4, 0.0),
    "Name plate": ((0.3, 0.265, 0.21), 0.5, 0.34, 0.5, 0.4),
    "Side glass": ((0.06, 0.24, 0.29), 0.2, 0.3, 0.3, 0.0),
    "Coolant": ((0.13, 0.5, 0.62), 0.1, 0.36, 0.7, 0.0),
    "Teal steel": ((0.03, 0.13, 0.16), 0.3, 0.4, 0.4, 0.0),
    "Teal dark": ((0.02, 0.1, 0.125), 0.2, 0.45, 0.5, 0.0),
    "Dispatch plate": ((0.1, 0.1, 0.103), 0.45, 0.3, 0.3, 0.0),
    "Dispatch plate dark": ((0.06, 0.06, 0.063), 0.45, 0.32, 0.3, 0.0),
    "Deck lip": ((0.17, 0.16, 0.15), 0.6, 0.34, 0.3, 0.0),
    "Trench tan": ((0.19, 0.135, 0.07), 0.3, 0.48, 0.7, 0.3),
    "Trench floor": ((0.12, 0.09, 0.05), 0.3, 0.5, 0.8, 0.0),
    "Trench steel": ((0.27, 0.24, 0.19), 0.6, 0.36, 0.5, 0.3),
    "Trench box": ((0.16, 0.12, 0.065), 0.4, 0.44, 0.6, 0.4),
    "Trench teal": ((0.03, 0.12, 0.15), 0.3, 0.4, 0.3, 0.0),
    "Crate gold": ((0.33, 0.24, 0.04), 0.1, 0.55, 0.85, 0.3),
    # The quarantine dock is raw plate: rust runs, soot and rubbed edges.
    "Mono steel": ((0.19, 0.174, 0.17), 0.45, 0.42, 0.8, 0.5),
    "Mono light": ((0.27, 0.253, 0.248), 0.45, 0.4, 0.75, 0.45),
    "Mono dark": ((0.05, 0.044, 0.041), 0.4, 0.46, 0.7, 0.4),
    "Mono rust": ((0.19, 0.125, 0.1), 0.4, 0.46, 0.85, 0.45),
    "Mono under": ((0.1, 0.088, 0.08), 0.4, 0.46, 0.7, 0.4),
    "Ledge": ((0.8, 0.75, 0.71), 0.25, 0.4, 0.55, 0.0),
    "Ledge dull": ((0.33, 0.29, 0.26), 0.35, 0.42, 0.55, 0.0),
    "Ledge salmon": ((0.55, 0.36, 0.28), 0.25, 0.44, 0.6, 0.0),
    "Bolt": ((0.6, 0.57, 0.54), 0.6, 0.3, 0.2, 0.0),
    "Plinth iron": ((0.13, 0.1, 0.098), 0.35, 0.44, 0.75, 0.35),
    "Plinth ochre": ((0.29, 0.16, 0.065), 0.2, 0.5, 1.0, 0.0),
    "Board black": ((0.002, 0.004, 0.006), 0.0, 0.6, 0.0, 0.0),
    "Board green": ((0.05, 0.2, 0.07), 0.0, 0.5, 0.6, 0.0),
    "Board teal": ((0.075, 0.13, 0.12), 0.1, 0.45, 0.6, 0.0),
    "Dock soot": ((0.032, 0.028, 0.027), 0.25, 0.55, 0.8, 0.3),
    "Dock dark": ((0.036, 0.03, 0.029), 0.3, 0.5, 0.8, 0.35),
    "Dock wall": ((0.12, 0.092, 0.086), 0.25, 0.5, 0.85, 0.35),
    "Dock bone": ((0.36, 0.32, 0.235), 0.2, 0.46, 0.85, 0.3),
    "Dock ochre": ((0.12, 0.09, 0.025), 0.2, 0.55, 0.8, 0.0),
    "Exit rust": ((0.13, 0.04, 0.035), 0.25, 0.5, 0.7, 0.3),
    "Exit door": ((0.4, 0.2, 0.19), 0.25, 0.46, 0.7, 0.3),
    "Gate slate": ((0.13, 0.13, 0.145), 0.4, 0.44, 0.7, 0.35),
    "Gate brown": ((0.17, 0.13, 0.12), 0.35, 0.46, 0.75, 0.35),
    "Gate green": ((0.27, 0.33, 0.2), 0.2, 0.46, 0.7, 0.25),
    "Gate sand": ((0.34, 0.34, 0.2), 0.15, 0.48, 0.7, 0.2),
    "Gate olive": ((0.17, 0.16, 0.085), 0.25, 0.5, 0.8, 0.35),
    "Hazard rust": ((0.48, 0.29, 0.13), 0.1, 0.5, 0.7, 0.0),
    "Hoist olive": ((0.26, 0.24, 0.185), 0.25, 0.46, 0.85, 0.35),
    "Hoist dark": ((0.14, 0.13, 0.095), 0.25, 0.48, 0.8, 0.35),
    "Lantern gold": ((0.7, 0.55, 0.15), 0.4, 0.35, 0.3, 0.0),
    "Pedestal rim": ((0.36, 0.35, 0.32), 0.3, 0.42, 0.65, 0.3),
    "Pedestal shade": ((0.2, 0.19, 0.17), 0.3, 0.44, 0.65, 0.35),
    "Pedestal olive": ((0.115, 0.105, 0.08), 0.3, 0.46, 0.75, 0.4),
    "Pedestal dark": ((0.05, 0.046, 0.036), 0.3, 0.48, 0.7, 0.4),
    "Rack tan": ((0.25, 0.2, 0.14), 0.25, 0.48, 0.75, 0.3),
    "Rail steel": ((0.36, 0.33, 0.31), 0.6, 0.34, 0.5, 0.0),
    "Rail dark": ((0.05, 0.046, 0.044), 0.5, 0.4, 0.4, 0.0),
    "Roof umber": ((0.1, 0.066, 0.054), 0.25, 0.55, 0.85, 0.3),
    "Roof ash": ((0.07, 0.064, 0.064), 0.3, 0.52, 0.8, 0.3),
    "Roof coal": ((0.024, 0.022, 0.024), 0.3, 0.52, 0.6, 0.3),
    "Truss brown": ((0.12, 0.076, 0.058), 0.3, 0.5, 0.8, 0.35),
    "Truss ash": ((0.085, 0.074, 0.07), 0.35, 0.48, 0.75, 0.35),
    "Sky pale": ((0.42, 0.4, 0.4), 0.0, 0.6, 0.7, 0.0),
    "Sky dull": ((0.24, 0.23, 0.225), 0.0, 0.6, 0.8, 0.0),
    "Unit pale": ((0.2, 0.19, 0.175), 0.3, 0.44, 0.7, 0.3),
    "Unit olive": ((0.12, 0.112, 0.08), 0.3, 0.48, 0.75, 0.4),
    "Unit dark": ((0.022, 0.02, 0.018), 0.3, 0.5, 0.6, 0.35),
    "Wet deck": ((0.09, 0.092, 0.074), 0.25, 0.5, 0.85, 0.2),
    "Wet deck dark": ((0.07, 0.072, 0.064), 0.25, 0.48, 0.85, 0.25),
    "Puddle": ((0.085, 0.078, 0.036), 0.0, 0.14, 0.6, 0.0),
    "Deck cleat": ((0.18, 0.18, 0.165), 0.45, 0.42, 0.6, 0.0),
    "Wire light": ((0.6, 0.56, 0.52), 0.35, 0.32, 0.2, 0.0),
    "Wire steel": ((0.27, 0.245, 0.225), 0.35, 0.36, 0.4, 0.0),
    "Violet dull": ((0.04, 0.036, 0.1), 0.0, 0.6, 0.3, 0.0),
    "Wire dark": ((0.055, 0.05, 0.047), 0.3, 0.42, 0.4, 0.0),
}
# Lit panels glow through their own dirt: emission as a share of the painted tone
BACKLIT = {
    "Strip olive": 0.1,
    "Strip lit": 0.28,
    "Bay violet": 0.35,
    "Bay ember": 0.75,
    "Tube green": 0.22,
    "Coolant": 0.55,
    "Teal dark": 0.35,
    "Side glass": 0.3,
    "Board green": 0.35,
    "Board teal": 0.12,
    "Sky pale": 0.16,
    "Sky dull": 0.12,
}
# Decks under standing water
SOAKED = {"Wet deck", "Wet deck dark"}
# Second coat, as a share of the first, with the scale and spread of its patches
MOTTLED = {
    "Camo": ((0.42, 0.52, 0.78), 6.5, 0.57, 0.6),
    "Camo grey": ((1.0, 0.86, 0.6), 2.6, 0.5, 0.56),
    "Camo dark": ((0.42, 0.42, 0.6), 1.7, 0.5, 0.52),
    "Slate paint": ((2.1, 1.75, 0.55), 6.0, 0.62, 0.64),
    "Dispatch deck": ((0.42, 0.38, 0.38), 0.55, 0.42, 0.7),
    "Deck umber": ((0.5, 0.45, 0.42), 0.8, 0.42, 0.7),
    "Deck slab": ((2.0, 1.75, 0.7), 1.6, 0.6, 0.62),
    "Roof rust": ((0.4, 0.42, 0.5), 0.7, 0.45, 0.62),
    "Mono rust": ((0.62, 0.72, 0.8), 1.9, 0.44, 0.64),
    "Mono steel": ((1.05, 0.72, 0.58), 1.6, 0.54, 0.7),
    "Plinth iron": ((0.4, 0.36, 0.38), 3.2, 0.42, 0.62),
    "Plinth ochre": ((0.42, 0.45, 0.6), 2.6, 0.46, 0.62),
    "Dock bone": ((0.7, 0.8, 0.85), 1.1, 0.42, 0.62),
    "Hoist olive": ((1.3, 0.85, 0.42), 2.2, 0.56, 0.68),
}


def ramp(nodes, low, high, start=0.0, end=1.0):
    node = nodes.new("ShaderNodeValToRGB")
    node.color_ramp.elements[0].position = low
    node.color_ramp.elements[0].color = (start,) * 3 + (1,)
    node.color_ramp.elements[1].position = high
    node.color_ramp.elements[1].color = (end,) * 3 + (1,)
    return node


def weathered(mat, albedo, metal, rough, grime, wear):
    """Old service paint: stains, runs, soot in the corners and bare metal at edges."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    mat.diffuse_color = (*albedo, 1)
    coord = nodes.new("ShaderNodeTexCoord")

    def noise(scale, detail, stretch=(1, 1, 1), roughness=0.62):
        place = nodes.new("ShaderNodeMapping")
        place.inputs["Scale"].default_value = stretch
        link(coord.outputs["Object"], place.inputs[0])
        node = nodes.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = roughness
        link(place.outputs[0], node.inputs["Vector"])
        return node.outputs["Fac"]

    def mix(kind, amount, a, b):
        node = nodes.new("ShaderNodeMixRGB")
        node.blend_type = kind
        for slot, value in zip(("Fac", "Color1", "Color2"), (amount, a, b)):
            if isinstance(value, (int, float)):
                node.inputs[slot].default_value = value
            elif isinstance(value, tuple):
                node.inputs[slot].default_value = (*value, 1)
            else:
                link(value, node.inputs[slot])
        return node.outputs[0]

    def shaped(value, low, high, start=0.0, end=1.0):
        node = ramp(nodes, low, high, start, end)
        link(value, node.inputs[0])
        return node.outputs[0]

    stain = min(1, grime)
    broad = shaped(noise(2.3, 8, roughness=0.7), 0.3, 0.72, 1 - 0.75 * stain, 1 + 0.5 * stain)
    tone = mix("MULTIPLY", 1.0, albedo, broad)
    tone = mix("MULTIPLY", 0.95 * stain, tone, shaped(noise(11, 6, roughness=0.72), 0.34, 0.7, 0.5, 1.25))
    if grime:
        rust = tuple(0.42 * c + d for c, d in zip(albedo, (0.02, 0.011, 0.0)))
        tone = mix("MIX", shaped(noise(0.93, 9, roughness=0.7), 0.47, 0.64, 0, 0.82 * grime), tone, rust)
        # Runs follow gravity. The mapping draws the noise out along Z.
        runs = noise(3.7, 5, (1.9, 1.9, 0.16))
        tone = mix("MULTIPLY", shaped(runs, 0.48, 0.66, 0, 0.9 * grime), tone, (0.3, 0.25, 0.17))
        speck = shaped(noise(31, 4, roughness=0.75), 0.55, 0.68, 0, 0.75 * grime)
        tone = mix("MULTIPLY", speck, tone, (0.34, 0.27, 0.2))
        corner = nodes.new("ShaderNodeAmbientOcclusion")
        corner.samples = 6
        corner.inputs["Distance"].default_value = 0.34
        tone = mix(
            "MULTIPLY", 0.85 * min(1, grime + 0.2), tone, shaped(corner.outputs["AO"], 0.34, 0.94, 0.12, 1.0)
        )
    shine = shaped(noise(4.6, 7, roughness=0.74), 0.27, 0.73, rough * 0.62, min(1.0, rough * 1.5))
    if wear:
        # Compare a rounded normal with the true face to find exposed corners.
        soft = nodes.new("ShaderNodeBevel")
        soft.samples = 6
        soft.inputs["Radius"].default_value = 0.021
        face = nodes.new("ShaderNodeNewGeometry")
        same = nodes.new("ShaderNodeVectorMath")
        same.operation = "DOT_PRODUCT"
        link(soft.outputs[0], same.inputs[0])
        link(face.outputs["Normal"], same.inputs[1])
        edge = shaped(same.outputs["Value"], 0.86, 0.985, 1, 0)
        chips = shaped(noise(8.3, 8, roughness=0.78), 0.42, 0.6)
        mask = mix("MULTIPLY", 1.0, edge, chips)
        amount = mix("MULTIPLY", 1.0, mask, (wear,) * 3)
        bare = tuple(0.17 + 0.5 * c for c in albedo)
        tone = mix("MIX", amount, tone, bare)
        shine = mix("MIX", amount, shine, (0.33,) * 3)
        shell = mix("MIX", amount, (metal,) * 3, (0.85,) * 3)
        link(shell, bs.inputs["Metallic"])
    else:
        bs.inputs["Metallic"].default_value = metal
    link(tone, bs.inputs["Base Color"])
    link(shine, bs.inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.2
    bump.inputs["Distance"].default_value = 0.004
    link(mix("MIX", 0.35, noise(17, 6), noise(120, 3)), bump.inputs["Height"])
    link(bump.outputs[0], bs.inputs["Normal"])
    return mat


def mottled(mat, ratio, scale, low, high):
    """Brush a second coat over the first in soft-edged patches."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    tone = bs.inputs["Base Color"].links[0].from_socket
    coord = nodes.new("ShaderNodeTexCoord")
    shape = nodes.new("ShaderNodeTexNoise")
    shape.inputs["Scale"].default_value = scale
    shape.inputs["Detail"].default_value = 3
    shape.inputs["Roughness"].default_value = 0.5
    link(coord.outputs["Object"], shape.inputs["Vector"])
    level = ramp(nodes, low, high)
    link(shape.outputs["Fac"], level.inputs[0])
    coat = nodes.new("ShaderNodeVectorMath")
    coat.operation = "MULTIPLY"
    coat.inputs[1].default_value = ratio
    link(tone, coat.inputs[0])
    blend = nodes.new("ShaderNodeMixRGB")
    link(level.outputs[0], blend.inputs[0])
    link(tone, blend.inputs[1])
    link(coat.outputs[0], blend.inputs[2])
    link(blend.outputs[0], bs.inputs["Base Color"])


def soaked(mat):
    """Lay a thin film of water over parts of a deck."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    coord, place = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    place.inputs["Scale"].default_value = (0.42, 1.0, 1.0)
    link(coord.outputs["Object"], place.inputs[0])
    film = nodes.new("ShaderNodeTexNoise")
    film.inputs["Scale"].default_value = 1.1
    film.inputs["Detail"].default_value = 5
    link(place.outputs[0], film.inputs["Vector"])
    level = ramp(nodes, 0.46, 0.58, 0.0, 0.85)
    link(film.outputs["Fac"], level.inputs[0])
    link(level.outputs[0], bs.inputs["Clearcoat"])
    bs.inputs["Clearcoat Roughness"].default_value = 0.12


def furnace(mat):
    """Uneven firelight on a service floor under the gratings."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    nodes.remove(nodes.get("Principled BSDF"))
    coord, heat = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise")
    heat.inputs["Scale"].default_value = 0.9
    heat.inputs["Detail"].default_value = 4
    link(coord.outputs["Object"], heat.inputs["Vector"])
    tone = nodes.new("ShaderNodeValToRGB")
    for at, color, stop in zip(
        (0.34, 0.68), ((0.05, 0.008, 0.001, 1), (0.95, 0.24, 0.018, 1)), tone.color_ramp.elements
    ):
        stop.position, stop.color = at, color
    link(heat.outputs["Fac"], tone.inputs[0])
    glow = nodes.new("ShaderNodeEmission")
    glow.inputs[1].default_value = 1.7
    link(tone.outputs[0], glow.inputs[0])
    link(glow.outputs[0], nodes["Material Output"].inputs[0])
    return mat


def crumple(mat):
    """Thermal foil: sharp random facets with fine secondary creases."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    coord = nodes.new("ShaderNodeTexCoord")
    warp = nodes.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 6
    warp.inputs["Detail"].default_value = 4
    link(coord.outputs["Object"], warp.inputs["Vector"])
    bend = nodes.new("ShaderNodeVectorMath")
    bend.operation = "MULTIPLY_ADD"
    link(warp.outputs["Color"], bend.inputs[0])
    bend.inputs[1].default_value = (0.35, 0.35, 0.35)
    link(coord.outputs["Object"], bend.inputs[2])
    last = None
    for scale, distance in ((13, 0.05), (34, 0.016)):
        fold = nodes.new("ShaderNodeTexVoronoi")
        fold.inputs["Scale"].default_value = scale
        link(bend.outputs[0], fold.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 1.0
        bump.inputs["Distance"].default_value = distance
        link(fold.outputs["Distance"], bump.inputs["Height"])
        if last:
            link(last.outputs[0], bump.inputs["Normal"])
        last = bump
    link(last.outputs[0], bs.inputs["Normal"])


def plating(mat):
    """Small bolted deck inserts vary in tone, set at an angle to the room."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    tone = bs.inputs["Base Color"].links[0].from_socket
    coord = nodes.new("ShaderNodeTexCoord")
    turn = nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, -0.42)
    link(coord.outputs["Object"], turn.inputs[0])
    for step in ((0.47, 0.235, 50), (0.235, 0.94, 50), (0.118, 0.118, 50)):
        snap = nodes.new("ShaderNodeVectorMath")
        snap.operation = "SNAP"
        snap.inputs[1].default_value = step
        link(turn.outputs[0], snap.inputs[0])
        cell = nodes.new("ShaderNodeTexWhiteNoise")
        link(snap.outputs[0], cell.inputs[0])
        level = ramp(nodes, 0.0, 1.0, 0.45, 1.6)
        link(cell.outputs["Value"], level.inputs[0])
        blend = nodes.new("ShaderNodeMixRGB")
        blend.blend_type = "MULTIPLY"
        blend.inputs[0].default_value = 0.8
        link(tone, blend.inputs[1])
        link(level.outputs[0], blend.inputs[2])
        tone = blend.outputs[0]
    link(tone, bs.inputs["Base Color"])


def brushing(mat):
    """Long directional scratches break up reflections on bare consoles."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    coord = nodes.new("ShaderNodeTexCoord")
    draw = nodes.new("ShaderNodeMapping")
    draw.inputs["Rotation"].default_value = (0, 0.12, 0.1)
    draw.inputs["Scale"].default_value = (2.2, 40, 70)
    link(coord.outputs["Object"], draw.inputs[0])
    lines = nodes.new("ShaderNodeTexNoise")
    lines.inputs["Scale"].default_value = 2.6
    lines.inputs["Detail"].default_value = 5
    link(draw.outputs[0], lines.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.004
    link(lines.outputs["Fac"], bump.inputs["Height"])
    link(bs.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    link(bump.outputs[0], bs.inputs["Normal"])


# Factory-fresh finishes with one even roughness.
SMOOTH = {"Chrome trim", "Chrome", "Polished", "Hull white", "Walkway", "Ash light"}
# Bora's chart is pure light and takes none from the set.
PROJECTED = {
    "Holo disc",
    "Holo core",
    "Holo rim",
    "Holo line",
    "Holo thread",
    "Dish glow",
    "Dish ember",
    "Glow bottle",
    "Cyan rim",
    "Cyan line",
    "Cyan thread",
}


def veil(mat, tint, strength, opacity):
    """Clear projected light. It adds a glow and casts no shadow."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    nodes.remove(nodes.get("Principled BSDF"))
    ray, glow = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeEmission")
    glow.inputs[0].default_value = (*tint, 1)
    glow.inputs[1].default_value = strength
    rim = nodes.new("ShaderNodeLayerWeight")
    rim.inputs["Blend"].default_value = 0.35
    level = ramp(nodes, 0.0, 1.0, opacity, min(1, opacity * 2.6))
    link(rim.outputs["Facing"], level.inputs[0])
    seen = nodes.new("ShaderNodeMath")
    seen.operation = "MULTIPLY"
    link(ray.outputs["Is Camera Ray"], seen.inputs[0])
    link(level.outputs[0], seen.inputs[1])
    blend = nodes.new("ShaderNodeMixShader")
    link(seen.outputs[0], blend.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], blend.inputs[1])
    link(glow.outputs[0], blend.inputs[2])
    link(blend.outputs[0], nodes["Material Output"].inputs[0])
    return mat


def surface(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if name == "Chart veil":
        return veil(mat, (0.03, 0.47, 0.1), 0.18, 0.12)
    if name == "Holo veil":
        return veil(mat, (1.0, 0.58, 0.03), 0.075, 0.2)
    if name == "Cyan veil":
        return veil(mat, (0.14, 0.62, 0.78), 0.04, 0.13)
    if name == "Pit fire":
        return furnace(mat)
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    if name in LAMPS:
        tint, power = LAMPS[name]
        bs.inputs["Base Color"].default_value = (*tint, 1)
        bs.inputs["Emission"].default_value = (*tint, 1)
        bs.inputs["Emission Strength"].default_value = power
        if name in PROJECTED:
            bs.inputs["Base Color"].default_value = (0, 0, 0, 1)
            bs.inputs["Specular"].default_value = 0
        if hasattr(mat.cycles, "use_multiple_importance_sampling"):
            mat.cycles.use_multiple_importance_sampling = False
        return mat
    if name in WEATHERED:
        weathered(mat, *WEATHERED[name])
        if name in BACKLIT:
            link(bs.inputs["Base Color"].links[0].from_socket, bs.inputs["Emission"])
            bs.inputs["Emission Strength"].default_value = BACKLIT[name]
        if name in MOTTLED:
            mottled(mat, *MOTTLED[name])
        if name in SOAKED:
            soaked(mat)
        if name == "Puddle":
            bs.inputs["Alpha"].default_value = 0.6
        if name == "Foil":
            crumple(mat)
        elif name.startswith("Deck slate"):
            plating(mat)
        elif name.startswith("Brushed"):
            brushing(mat)
        elif name == "Violet pit":
            bs.inputs["Emission"].default_value = (0.3, 0.26, 0.46, 1)
            bs.inputs["Emission Strength"].default_value = 0.06
        elif name in ("Void", "Cable"):
            bs.inputs["Specular"].default_value = 0
        elif name in SMOOTH:
            link = bs.inputs["Roughness"].links[0]
            mat.node_tree.links.remove(link)
            bs.inputs["Roughness"].default_value = WEATHERED[name][2]
        return mat
    albedo, metal, rough = SURFACES[name]
    mat.diffuse_color = (*albedo, 1)
    bs.inputs["Base Color"].default_value = (*albedo, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if name in ("Glass", "Screen"):
        bs.inputs["Clearcoat"].default_value = 0.38 if name == "Glass" else 0.0
        if name == "Screen":
            bs.inputs["Specular"].default_value = 0.13
        return mat
    coord = nodes.new("ShaderNodeTexCoord")
    # Break up broad reflections with scuffed metal, brushed across each panel.
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 3.94
    grain.inputs["Detail"].default_value = 6.0
    grain.inputs["Roughness"].default_value = 0.72
    link(coord.outputs["Object"], grain.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (rough * 0.556,) * 3 + (1,)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (rough * 1.61,) * 3 + (1,)
    link(grain.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs[0], bs.inputs["Roughness"])
    fine = nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 161
    fine.inputs["Detail"].default_value = 2.6
    link(coord.outputs["Object"], fine.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.187 if name == "Deck" else 0.109
    bump.inputs["Distance"].default_value = 0.00076
    link(fine.outputs[0], bump.inputs["Height"])
    link(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def realize(scene, kit):
    mats = {}
    sections = {}
    for (section, finish, bevel), body in kit.bodies.items():
        if section not in sections:
            sections[section] = bpy.data.collections.new(section)
            scene.collection.children.link(sections[section])
        if finish not in mats:
            mats[finish] = surface(finish)
        name = section + " | " + finish
        mesh = part_mesh(name, body, mats[finish], 0.37)
        obj = item(name, mesh, sections[section])
        if bevel:
            mod = obj.modifiers.new("Edge radius", "BEVEL")
            mod.width = bevel
            mod.segments = 3
            mod.limit_method = "ANGLE"
            mod.angle_limit = 0.67
            mod.harden_normals = True
        normals(obj)


def light(scene, name, position, focus, power, tint, size, depth=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = tint
    data.shape = "RECTANGLE" if depth else "DISK"
    data.size = size
    if depth:
        data.size_y = depth
    obj = item(name, data, scene.collection)
    obj.location = Vector(position)
    obj.rotation_euler = (Vector(focus) - obj.location).to_track_quat("-Z", "Y").to_euler()


def ambient(scene, tint, strength):
    """Fill the shadows without lifting the black sky seen by the camera."""
    scene.world = bpy.data.worlds.new("Ambient")
    scene.world.use_nodes = True
    nodes, link = scene.world.node_tree.nodes, scene.world.node_tree.links.new
    fill = nodes["Background"]
    fill.inputs[0].default_value = (*tint, 1)
    fill.inputs[1].default_value = strength
    black = nodes.new("ShaderNodeBackground")
    black.inputs[0].default_value = (0, 0, 0, 1)
    ray = nodes.new("ShaderNodeLightPath")
    choose = nodes.new("ShaderNodeMixShader")
    link(ray.outputs["Is Camera Ray"], choose.inputs[0])
    link(fill.outputs[0], choose.inputs[1])
    link(black.outputs[0], choose.inputs[2])
    link(choose.outputs[0], nodes["World Output"].inputs[0])


def haze(scene, name, u, v, depth, width, height, tint, strength, opacity):
    """One soft card of lit air, visible only to the camera."""
    data = bpy.data.meshes.new(name)
    data.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    coord = nodes.new("ShaderNodeTexCoord")
    fade = nodes.new("ShaderNodeTexGradient")
    fade.gradient_type = "QUADRATIC_SPHERE"
    link(coord.outputs["Object"], fade.inputs[0])
    density = ramp(nodes, 0.0, 0.62, 0.0, opacity)
    density.color_ramp.interpolation = "EASE"
    link(fade.outputs["Fac"], density.inputs[0])
    air = nodes.new("ShaderNodeEmission")
    air.inputs[0].default_value = (*tint, 1)
    air.inputs[1].default_value = strength
    clear = nodes.new("ShaderNodeBsdfTransparent")
    blend = nodes.new("ShaderNodeMixShader")
    link(density.outputs[0], blend.inputs[0])
    link(clear.outputs[0], blend.inputs[1])
    link(air.outputs[0], blend.inputs[2])
    link(blend.outputs[0], nodes["Material Output"].inputs[0])
    data.materials.append(mat)
    obj = item(name, data, scene.collection)
    obj.location = concourse.point(u, v, depth)
    obj.scale = (width * depth / concourse.FOCAL, 1, height * depth / concourse.FOCAL)
    for kind in ("diffuse", "glossy", "shadow", "transmission"):
        setattr(obj, "visible_" + kind, False)


def studio(scene):
    """Alpha is lit by its own fixtures. Leave the port side of the pit in shadow."""
    ambient(scene, (0.44, 0.5, 0.6), 0.045)
    left, right = concourse.LEFT, concourse.RIGHT
    white, warm, cold = (0.9, 0.97, 1), (1, 0.93, 0.8), (0.42, 0.52, 1)
    for name, position, focus, power, tint, size, depth in (
        ("Port worklight", left.at(94, 132, 1.0), left.at(94, 200, 0.4), 110, white, 1.4, 0.3),
        ("Starboard worklight", right.at(517, 133, 1.0), right.at(500, 220, 0.6), 150, white, 1.4, 0.3),
        ("Service light", right.at(518, 66, 1.4), right.at(520, 92, 0), 55, warm, 1.4, 0.3),
        ("Pillar wash", (-0.9, 6.4, 6.6), (-0.1, 12.8, 4.2), 112, warm, 1.6, None),
        ("Arm rake", (2.9, 6.9, 7.2), (3.1, 12.6, 4.3), 120, warm, 1.4, None),
        ("Port rake", (-4.4, 6.6, 6.4), (-3.4, 12.4, 4.6), 105, warm, 1.4, None),
        ("Bullseye", left.at(238, 107, 0.9), concourse.KITE.at(290, 120, 0), 70, white, 0.3, None),
        (
            "Lower port",
            concourse.KITE.at(303, 150, -1.0),
            concourse.KITE.at(303, 230, 1.5),
            120,
            white,
            0.8,
            None,
        ),
        ("Exit beacon", (-4.35, 12.4, 3.0), (-4.7, 14.2, 2.2), 34, (1, 0.09, 0.03), 0.35, None),
        ("Alcove return", (-3.9, 11.6, 3.4), (-3.7, 14, 1.8), 34, (0.95, 0.9, 0.85), 0.8, None),
        ("Exit spill", (-4.4, 11.9, 1.7), (-4.4, 13.4, 0.4), 18, (1, 0.35, 0.12), 0.6, None),
        ("Hangar light", (7.2, 12.6, 4.1), (5.4, 15.5, 1.6), 210, cold, 1.6, 0.4),
        ("Hangar glow", (12.0, 21, 3.4), (7.4, 15, 1.8), 900, (0.55, 0.62, 1), 4.0, None),
        ("Lock signal", (3.95, 14.1, 2.75), (4.1, 15.2, 1.2), 26, (0.3, 1, 0.5), 0.3, None),
        ("Lock lamps", (4.1, 13.5, 2.5), (4.2, 15.2, 1.2), 30, (0.95, 0.97, 0.9), 0.7, None),
        ("Chart spill", (-0.7, 8.9, 2.4), (-0.6, 9.4, 1.2), 14, (0.2, 1, 0.35), 0.8, None),
        ("Table light", (0.9, 6.2, 6.0), (0.1, 7.2, 1.2), 105, warm, 0.9, None),
        ("Terminal light", (2.0, 1.5, 4.7), (1.75, 3.4, 1.4), 58, warm, 0.7, None),
        ("Hood light", (2.6, 4.6, 5.0), (2.0, 3.9, 2.0), 40, warm, 0.6, None),
        ("Pit light", (2.2, 3.4, 5.2), (1.3, 5.2, 0), 26, warm, 0.7, None),
        ("Rack light", (1.5, 1.3, 1.9), (1.75, 2.9, 0.9), 9, white, 0.5, None),
        ("Dock daylight", (-11, 17.5, 4.6), (-12, 20.5, 2.8), 130, (0.8, 0.86, 1), 2.0, None),
    ):
        light(scene, name, position, focus, power, tint, size, depth)
    for u, power in ((410, 34), (158, 16), (42, 5)):
        x, y, z = concourse.RISER.at(u, 306, 0.35)
        light(scene, "Step light", (x, y, z), (x, y - 1.2, 0), power, (1, 0.46, 0.07), 0.8, 0.12)
    blue = (0.27, 0.31, 0.62)
    haze(scene, "Far bay", 618, 246, 30, 150, 110, (0.42, 0.46, 0.68), 0.55, 1.0)
    haze(scene, "Bay air", 604, 232, 18.5, 118, 84, blue, 0.42, 0.7)
    haze(scene, "Bay core", 622, 240, 21, 62, 62, (0.62, 0.66, 0.8), 0.6, 0.75)
    haze(scene, "Doorway air", 560, 238, 14.8, 110, 76, blue, 0.2, 0.42)
    haze(scene, "Exit glow", 160, 180, 12.6, 40, 32, (1, 0.09, 0.03), 0.4, 0.42)
    haze(scene, "Step glow", 410, 304, 11.3, 44, 22, (1, 0.45, 0.06), 0.45, 0.5)


def orbital(scene):
    """Europa: hard white service lights, slate shadows and a dark cargo side."""
    ambient(scene, (0.4, 0.48, 0.62), 0.05)
    wall = europa.WALL
    white, cold, warm = (0.93, 0.97, 1), (0.6, 0.74, 1), (1, 0.86, 0.68)
    for name, position, focus, power, tint, size, depth in (
        ("Door header", wall.at(226, 104, 1.8), wall.at(222, 150, 0), 330, white, 3.4, 0.5),
        ("Header wash", wall.at(226, 112, 3.2), wall.at(226, 96, 0), 340, white, 3.0, 0.5),
        ("Wall wash", wall.at(150, 10, 6.5), wall.at(110, 110, 0), 760, white, 3.0, None),
        ("Bay wash", wall.at(400, 20, 7.0), wall.at(420, 130, 0), 560, white, 2.6, None),
        ("Alcove light", wall.at(430, 128, -1.2), wall.at(440, 180, -1.0), 330, white, 1.6, 0.5),
        ("Post light", wall.at(330, 60, 9.0), wall.at(340, 160, 2.0), 260, white, 1.6, None),
        ("Hatch lamp", wall.at(86, 178, 4.2), wall.at(84, 200, 2.4), 110, (1, 0.24, 0.1), 0.5, None),
        ("Hatch halo", wall.at(84, 174, 4.0), wall.at(84, 150, 1.8), 44, (1, 0.28, 0.14), 0.6, None),
        ("Podium key", (-1.9, 2.0, 6.2), (0.1, 3.6, 1.9), 300, white, 0.9, None),
        ("Console key", (0.9, 3.0, 6.6), (-0.4, 4.7, 2.4), 125, white, 0.7, None),
        ("Podium rim", (2.6, 6.4, 4.4), (0.7, 3.6, 2.0), 75, cold, 1.0, None),
        ("Foil glint", (0.4, 1.2, 1.1), (0.4, 3.2, 1.5), 9, warm, 0.5, None),
        ("Canopy key", (-1.3, 3.0, 3.7), (0.1, 5.4, 4.3), 22, white, 0.6, None),
        ("Deck pool", (-4.5, 9.0, 7.5), (-4.4, 10.0, -3), 380, cold, 1.8, None),
        ("Cargo pool", (6.0, 9.5, 7.0), (6.2, 12.0, -1.5), 420, cold, 1.6, None),
        ("Tank light", (4.6, 8.4, 5.2), (6.8, 11.6, 0.6), 420, white, 0.9, None),
        ("Rail light", (3.0, 2.0, 4.0), (2.2, 3.6, 0.2), 30, warm, 0.7, None),
    ):
        light(scene, name, position, focus, power, tint, size, depth)
    floor = europa.FLOOR
    for u, v, power in (
        (56, 270, 18),
        (140, 258, 15),
        (186, 250, 14),
        (478, 211, 20),
        (520, 205, 24),
        (567, 201, 26),
        (620, 208, 24),
        (400, 228, 14),
    ):
        x, y, z = floor.at(u, v, 0.55)
        light(scene, "Pit strip", (x, y, z), (x, y - 1.6, z - 1.2), power, white, 0.9, 0.12)
    haze(scene, "Door bloom", 228, 112, 23.0, 84, 30, (0.8, 0.86, 0.92), 0.5, 0.42)
    haze(scene, "Hatch bloom", 85, 178, 20.4, 34, 20, (1, 0.3, 0.14), 0.5, 0.42)


def corporate(scene):
    """GalSpan: small hard downlights, violet strips and a bright operator desk."""
    ambient(scene, (0.5, 0.5, 0.6), 0.055)
    white, violet = (0.96, 0.97, 1), (0.6, 0.55, 1)
    point = galspan_room.point
    for u, v, d, power in (
        (128, 62.5, 10.9, 130),
        (317, 90, 13.2, 60),
        (404, 89, 13.0, 55),
        (507, 78, 11.8, 110),
        (5, 24, 8.3, 110),
    ):
        x, y, z = point(u, v, d)
        light(scene, "Downlight", (x, y, z - 0.03), (x, y - 0.4, 0), power, white, 0.4)
        light(
            scene,
            "Downlight halo",
            (x * 0.93, y - 0.75, z - 0.5),
            (x, y + 0.4, z + 0.3),
            power * 0.07,
            white,
            0.4,
        )
    for name, position, focus, power, tint, size, depth in (
        ("Dome wash", (0.9, 10.4, 5.9), (0.9, 13.9, 7.6), 120, white, 0.8, None),
        ("Dome wash port", (-2.0, 7.6, 6.4), (-4.4, 10.4, 7.6), 22, white, 0.7, None),
        ("Dome wash starboard", (3.6, 7.6, 6.6), (5.6, 10.6, 7.6), 22, white, 0.7, None),
        ("Pod lamp", (-1.95, 9.7, 3.6), (-2.0, 11.1, 2.6), 26, white, 0.5, None),
        ("Pod key", (-2.6, 7.2, 5.0), (-2.0, 11.0, 1.8), 52, white, 0.7, None),
        ("Chute key", (-0.9, 8.0, 4.4), (-1.6, 11.0, 4.0), 15, (1, 0.96, 0.93), 0.8, None),
        ("Fin key", (3.4, 7.8, 5.6), (5.2, 9.4, 3.0), 24, (0.82, 0.85, 1), 0.7, None),
        ("Shaft key", (1.4, 10.6, 4.6), (2.5, 13.2, 3.0), 34, white, 0.5, None),
        ("Service lift lamp", (2.45, 12.6, 2.1), (2.45, 13.2, 1.2), 5, (1, 0.35, 0.25), 0.3, None),
        ("Desk key", (1.0, 4.6, 4.5), (1.5, 5.0, 1.4), 88, white, 0.6, None),
        ("Desk rake", (3.6, 5.6, 3.6), (2.0, 4.8, 1.2), 42, white, 0.6, None),
        ("Desk fill", (1.2, 1.4, 2.4), (1.5, 4.8, 1.3), 13, (0.75, 0.75, 1), 0.9, None),
        ("Crane rim", (2.6, 8.6, 6.4), (2.2, 6.9, 4.0), 34, white, 0.6, None),
        ("Crane glint", (3.6, 3.0, 7.4), (2.2, 6.9, 4.0), 28, white, 1.8, 0.25),
        ("Flank light", (3.0, 3.6, 3.2), (2.3, 5.2, 1.4), 16, white, 0.5, None),
        ("Deck pool", (-0.7, 6.0, 5.6), (-0.8, 7.6, 0), 105, white, 1.2, None),
        ("Well light", (0.9, 3.8, 4.6), (0.9, 4.3, -0.3), 95, white, 0.6, None),
        ("Apron violet", (0.3, 3.4, 0.5), (1.3, 4.6, 0.7), 13, violet, 0.6, None),
        ("Kiosk lamp", (-2.6, 4.7, 2.1), (-2.7, 5.3, 1.75), 5, (1, 0.72, 0.36), 0.2, None),
        ("Kiosk key", (-2.4, 3.6, 4.0), (-3.0, 5.2, 1.4), 48, white, 0.6, None),
        ("Kiosk pit light", (-2.0, 4.9, 0.15), (-2.8, 4.9, 0.3), 5, violet, 0.4, None),
        ("Far kiosk lamp", (4.9, 7.6, 2.6), (5.2, 8.7, 1.4), 9, white, 0.3, None),
    ):
        light(scene, name, position, focus, power, tint, size, depth)
    for u, v, d, power in ((148, 387, 6.2, 6), (240, 428, 4.95, 2), (288, 405, 5.8, 5), (296, 308, 10.3, 14)):
        x, y, z = point(u, v, d)
        light(scene, "Violet strip", (x, y, z), (x + 0.3, y - 1.0, z - 0.5), power, violet, 0.5, 0.1)
    for u, v, d, w, strength in (
        (128, 60, 10.4, 34, 0.7),
        (317, 88, 12.6, 27, 0.55),
        (404, 87, 12.4, 27, 0.55),
        (507, 76, 11.2, 30, 0.5),
        (5, 20, 7.9, 46, 0.7),
    ):
        haze(scene, "Lamp bloom", u, v, d, w, w * 0.8, (0.92, 0.93, 1), strength, 0.75)
    haze(scene, "Door bloom", 236, 206, 9.0, 40, 15, (0.92, 0.93, 1), 0.45, 0.6)
    haze(scene, "Step bloom", 148, 387, 6.1, 26, 14, violet, 0.4, 0.45)


def frontier(scene):
    """Bora: amber chart light, tired spots under the roof and a violet lower deck."""
    ambient(scene, (0.6, 0.55, 0.42), 0.04)
    white, tan, amber, violet = (0.95, 0.97, 1), (1, 0.83, 0.53), (1, 0.62, 0.12), (0.68, 0.62, 1)
    point = bora_room.point
    for name, position, focus, power, tint, size, depth in (
        ("Emitter", (0.06, 6.1, 3.66), (0.06, 6.1, 2.0), 55, amber, 1.1, None),
        ("Dish return", (0.06, 6.1, 2.05), (0.06, 6.1, 4.0), 10, amber, 0.9, None),
        ("Slit glow", (0.0, 5.05, 0.72), (0.0, 4.7, 0.5), 12, amber, 0.8, 0.1),
        ("Podium key", (-1.3, 0.6, 3.3), (0.0, 5.0, 0.9), 150, tan, 0.6, None),
        ("Strut light", (-3.4, 1.6, 2.6), (-1.7, 5.3, 0.6), 80, tan, 0.5, None),
        ("Rim wash port", (-2.9, 5.6, 3.3), (-2.4, 6.4, 4.6), 6, tan, 0.8, None),
        ("Rim wash starboard", (3.0, 5.6, 3.3), (2.4, 6.4, 4.6), 4, tan, 0.8, None),
        ("Podium rake", (-2.6, 4.6, 3.6), (0.2, 5.4, 1.2), 50, tan, 0.7, None),
        ("Chest light", (0.1, 0.7, 2.7), (1.0, 4.8, 0.6), 100, tan, 0.5, None),
        ("Saucer key", (-0.6, 2.6, 2.4), (0.0, 5.4, 4.5), 10, tan, 1.0, None),
        ("Port walk", (-3.4, 8.0, 4.4), (-3.4, 8.6, 0.0), 50, white, 1.0, None),
        ("Starboard walk", (3.6, 8.0, 4.4), (3.8, 8.6, 0.0), 50, white, 1.0, None),
        ("Port hull wash", (-4.5, 11.0, 4.0), (-7.0, 15.0, 2.4), 72, tan, 1.0, None),
        ("Starboard hull wash", (5.0, 11.0, 4.0), (8.0, 15.4, 2.4), 72, tan, 1.0, None),
        ("Bay wash", (-1.6, 11.6, 3.4), (-3.0, 16.0, 2.4), 60, tan, 1.0, None),
        ("Bay wash", (2.0, 11.6, 3.4), (3.2, 16.0, 2.4), 45, tan, 1.0, None),
    ):
        light(scene, name, position, focus, power, tint, size, depth)
    for u, v, d, r in bora_room.SPOTS:
        x, y, z = point(u, v, d)
        light(scene, "Roof spot", (x, y, z - 0.03), (x * 1.05, y + 0.3, 0), 24, white, r * 2)
        light(scene, "Roof spill", (x, y - 0.5, z - 0.4), (x, y + 0.6, z + 0.4), 0.8, white, 0.3)
    for name, u, v, d, aim, power, tint in (
        ("Port strip", 40, 280, 12.6, (0, -1, -1), 26, white),
        ("Starboard strip", 558, 273, 12.8, (0, -1, -1), 26, white),
        ("Port beacon", 22, 211, 13.6, (0, 0.4, -1), 16, (1, 0.55, 0.12)),
        ("Lime tube", 606, 199, 13.2, (0, 0.6, -1), 9, (0.5, 1, 0.2)),
        ("Rose beacon", 242, 216, 5.2, (0, 0.6, 1), 1.5, (1, 0.4, 0.3)),
    ):
        x, y, z = point(u, v, d)
        light(scene, name, (x, y, z), (x + aim[0], y + aim[1], z + aim[2]), power, tint, 0.8)
    for name, position, power, size in (
        ("Port pit", (-5.0, 11.4, -0.2), 60, 1.0),
        ("Port lower pit", (-4.6, 6.6, -0.2), 40, 0.8),
        ("Starboard pit", (5.6, 11.8, -0.2), 60, 0.8),
        ("Starboard lower pit", (4.9, 6.9, -0.2), 22, 0.8),
    ):
        x, y, _ = position
        light(scene, name, position, (x, y + 0.2, -2), power, violet, size)
    for i, (u, v, d, _) in enumerate(bora_room.SPOTS):
        # Neighboring halos overlap, so each card has its own depth.
        haze(scene, "Spot bloom", u, v, d - 0.4 - 0.03 * i, 27, 21, (0.9, 0.92, 1), 0.42, 0.65)
    for name, u, v, d, w, h, tint, strength in (
        ("Port strip bloom", 41, 279, 12.0, 44, 15, white, 0.45),
        ("Starboard strip bloom", 558, 272, 12.0, 40, 14, white, 0.45),
        ("Lime bloom", 606, 199, 13.0, 50, 13, (0.4, 1, 0.12), 0.35),
        ("Beacon bloom", 22, 209, 13.0, 18, 13, (1, 0.5, 0.06), 0.4),
        ("Rose bloom", 242, 214, 5.0, 22, 14, (1, 0.45, 0.35), 0.25),
        ("Port ember", 232, 101, 5.6, 14, 9, (1, 0.14, 0.04), 0.4),
        ("Starboard ember", 425, 92, 5.2, 14, 11, (1, 0.14, 0.04), 0.4),
        ("Slit bloom", 298, 381, 4.7, 52, 9, (1, 0.72, 0.08), 0.5),
        ("Dish bloom", 322, 246, 5.3, 66, 30, (1, 0.66, 0.1), 0.35),
        ("Emitter bloom", 324, 123, 5.2, 74, 24, (1, 0.7, 0.15), 0.3),
    ):
        haze(scene, name, u, v, d, w, h, tint, strength, 0.7)


<<<<<<< HEAD
def casino(scene):
    ambient(scene, (0.73, 0.74, 0.85), 0.105)
    white, warm = (0.89, 0.93, 1), (1, 0.86, 0.73)
    haze(scene, "Marquee glow", 93, 52, 5.4, 126, 52, (0.35, 1, 0.47), 0.24, 0.52)
    haze(scene, "Prize glow", 438, 56, 5.4, 90, 58, (1, 0.92, 0.32), 0.32, 0.55)
    haze(scene, "Bay glow", 564, 161, 9.5, 85, 50, (0.4, 1, 0.43), 0.31, 0.42)
    haze(scene, "Slots spill", 218, 254, 6.3, 167, 106, (1, 0.85, 0.74), 0.135, 0.5)
    for name, position, focus, power, tint, size, depth in (
        ("Reel spots", (-2.55, 7.3, 4.25), (-1.52, 8.1, 2.5), 68, warm, 1.8, 0.39),
        ("Port spots", (-3.38, 5.1, 4.2), (-4.0, 6.6, 1.9), 84, warm, 1.6, 0.45),
        ("Apron wash", (0.44, 7.7, 4.7), (0.2, 9.9, 1.8), 96, white, 1.45, None),
        ("Ship bay", (5.55, 9.2, 4.4), (5.73, 10.6, 3.2), 18, warm, 0.65, None),
        (
            "Port bounce",
            (-2.3, 5.6, 1.3),
            (-3.4, 5.4, 0.3),
            9,
            (1, 0.21, 0.05),
            0.8,
            0.12,
        ),
        ("Screen fill", (0.15, 1.3, 2.1), (-0.2, 4.45, 1.28), 23, warm, 3.1, 1.15),
        ("Bay spill", (5.42, 9.75, 3.7), (5.62, 10.55, 3.15), 18, (0.56, 1, 0.63), 0.52, None),
        ("Riser", (-2.82, 4.78, 0.99), (-3.21, 5.45, 0.41), 4, (1, 0.22, 0.06), 0.48, 0.08),
        ("Rim", (-1, 6.1, 4.8), (-2.2, 8.12, 3.1), 33, white, 2.3, 0.1),
        ("Vault", (-1.4, 3.4, 3.8), (0, 6, 4.6), 42, white, 2.4, 0.64),
        ("Console key", (-1.25, 3.76, 3.6), (-0.8, 4.25, 1.6), 75, white, 2.8, 0.42),
        ("Hood reflection", (0.25, 2.6, 3.05), (0.25, 4.3, 1.75), 31, warm, 3.6, 0.21),
        ("Navigator", (3, 4.4, 3.7), (2, 4.6, 1.7), 47, white, 1.5, 0.28),
        ("Step glint", (-2.5, 4.75, 0.81), (-3.2, 5.4, 0.45), 3, (1, 0.26, 0.07), 0.32, 0.09),
        ("Footlights", (-0.8, 2.4, 0.95), (0.2, 4.1, 0.25), 3, white, 2.0, 0.3),
        ("Deck light", (-1.4, 4.85, 3.3), (-1, 5.6, 0), 35, white, 0.8, None),
    ):
        light(scene, name, position, focus, power, tint, size, depth)


def casino_signs(scene, face):
    """Fit the lettering directly to the four sloping sign panels."""
    from tools.studio.sightline import facing, inside, patch

    for index, message, finish, bounds in (
        (0, "JACKPOT", "Jackpot", (0.08, 0.29, 0.92, 0.71)),
        (1, "STAR", "Arcade", (0.22, 0.14, 0.78, 0.42)),
        (1, "ACES", "Arcade", (0.08, 0.54, 0.92, 0.88)),
        (2, "WIN BIG", "Winner", (0.16, 0.4, 0.84, 0.63)),
        (3, "SHIP BAY", "Pale stencil", (0.21, 0.145, 0.70, 0.224)),
    ):
        bay = index == 3
        plane = facing(10.7) if bay else vegas_room.display_plane(index)
        quad = patch(vegas_room.BAY if bay else vegas_room.MARQUEES[index], *bounds)
        txt = bpy.data.curves.new(message, "FONT")
        txt.font = face
        txt.body = message
        txt.space_character = 1.13
        sign = item(message, txt, scene.collection)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(
            sign.evaluated_get(bpy.context.evaluated_depsgraph_get())
        )
        xs, ys, _ = zip(*(v.co for v in mesh.vertices))
        x, y, w, h = min(xs), max(ys), max(xs) - min(xs), max(ys) - min(ys)
        for v in mesh.vertices:
            uv = inside(quad, (v.co.x - x) / w, (y - v.co.y) / h)
            v.co = plane.at(*uv, 0.045 if bay else 0.093)
        mesh.materials.append(surface(finish))
        item(message, mesh, scene.collection)
        bpy.data.objects.remove(sign, do_unlink=True)
=======
def outpost(scene):
    """Bora dispatch: hard roof lamps, a green gate, a red exit and fire below deck."""
    ambient(scene, (0.6, 0.52, 0.42), 0.02)
    white, tan, green, red = (1, 0.93, 0.82), (1, 0.8, 0.56), (0.45, 1, 0.3), (1, 0.3, 0.13)
    point, gate, hatch = bora_dispatch.point, bora_dispatch.GATE, bora_dispatch.EXIT
    for i, (u, v, d, r) in enumerate(bora_dispatch.LAMPS):
        x, y, z = point(u, v, d)
        power = 62 if r > 0.15 else 12
        light(scene, "Roof lamp", (x, y, z - 0.04), (x, y - 0.2, 0), power, white, r * 2)
        light(scene, "Lamp spill", (x, y - 0.6, z - 0.4), (x, y + 0.5, z + 0.4), power * 0.035, white, 0.3)
        haze(scene, "Lamp bloom", u, v, d - 0.5 - 0.03 * i, 150 * r, 110 * r, (1, 0.97, 0.9), 0.42, 0.6)
        if r > 0.15:
            haze(scene, "Lamp cone", u, v + 34, d - 0.8 - 0.03 * i, 190 * r, 300 * r, white, 0.05, 0.5)
    for name, position, focus, power, tint, size, depth in (
        ("Table key", (-0.7, 2.6, 5.6), (0.1, 5.0, 0.8), 95, tan, 0.8, None),
        ("Table fill", (1.8, 1.0, 3.6), (0.6, 4.6, 0.6), 22, tan, 0.9, None),
        ("Housing key", (-1.2, 3.2, 4.4), (0.3, 6.0, 1.8), 22, tan, 0.7, None),
        ("Port face", (-2.4, 1.4, 2.4), (-1.2, 4.6, 0.5), 24, tan, 0.6, None),
        ("Roof glow", (-1.0, 8.6, 5.4), (-0.6, 10.6, 8.1), 150, (1, 0.6, 0.34), 1.6, None),
        ("Roof glow", (5.0, 8.4, 5.4), (5.4, 10.6, 8.1), 150, (1, 0.6, 0.34), 1.6, None),
        ("Roof glow", (-5.6, 8.0, 5.2), (-6.0, 9.6, 8.0), 34, tan, 1.4, None),
        ("Gate wash", gate.at(205, 137, 0.75), gate.at(203, 180, 0), 26, green, 0.5, None),
        ("Gate fill", (-3.6, 12.4, 3.4), (-4.4, 16.2, 2.4), 20, white, 1.0, None),
        ("Bay wash", (1.2, 13.4, 5.4), (1.6, 16.8, 4.6), 26, (0.95, 1, 0.75), 0.8, None),
        ("Exit wash", hatch.at(507, 146, 0.8), hatch.at(506, 180, 0), 75, (1, 0.17, 0.07), 0.4, None),
        ("Trade lamp", (5.7, 9.4, 3.5), (6.2, 10.6, 2.0), 22, tan, 0.6, None),
        ("Trade shelf", (6.0, 8.8, 3.0), (6.2, 10.2, 1.4), 10, tan, 0.5, None),
        ("Seat key", (3.6, 8.0, 3.6), (4.5, 9.5, 1.4), 12, white, 0.6, None),
        ("Pilot lamp", (-7.2, 11.4, 4.3), (-7.4, 12.6, 2.2), 17, tan, 0.6, None),
        ("Ramp key", (-2.0, 3.0, 4.8), (-3.0, 5.4, 0.4), 26, tan, 0.6, None),
        ("Freight key", (-4.6, 6.0, 4.0), (-5.0, 8.2, 1.4), 24, tan, 0.6, None),
        ("Deck pool", (2.0, 4.8, 5.0), (2.2, 5.6, 0), 52, (1, 0.8, 0.62), 0.8, None),
        ("Deck pool", (-1.9, 6.4, 5.0), (-2.4, 7.4, 0), 22, (1, 0.8, 0.62), 0.8, None),
        ("Case key", (1.4, 1.6, 3.6), (1.6, 2.6, 1.1), 13, white, 0.4, None),
    ):
        light(scene, name, position, focus, power, tint, size, depth)
    for u, v, d, power in (
        (150, 285, 13.6, 60),
        (230, 280, 13.8, 60),
        (490, 282, 13.6, 60),
        (640, 400, 5.8, 40),
    ):
        x, y, z = point(u, v, d)
        light(scene, "Pit light", (x, y, z - 0.3), (x, y + 0.1, z + 3), power, (1, 0.5, 0.12), 1.2)
    haze(scene, "Gate bloom", 205, 134, 14.4, 46, 26, (0.55, 1, 0.4), 0.22, 0.6)
    haze(scene, "Exit bloom", 506, 152, 15.0, 40, 28, red, 0.42, 0.6)
    for u, v, d in (
        (99, 190, 15.4),
        (457, 185.5, 16.4),
        (95, 106, 15.0),
        (292, 110, 15.6),
        (463, 113, 16.2),
        (547, 111, 16.2),
    ):
        haze(scene, "Pipe bloom", u, v, d, 15, 14, white, 0.4, 0.6)


def drum(scene):
    """GalSpan dispatch: cold downlight on pale steel and amber light below deck."""
    ambient(scene, (0.5, 0.52, 0.6), 0.025)
    white, warm, amber, cyan = (0.94, 0.97, 1), (1, 0.93, 0.86), (1, 0.62, 0.24), (0.25, 0.8, 1)
    point, port, star = galspan_dispatch.point, galspan_dispatch.PORT, galspan_dispatch.STAR
    for name, position, focus, power, tint, size, depth in (
        ("Ring key", (0.3, 0.6, 3.9), (-1.0, 4.6, 1.0), 190, warm, 0.6, None),
        ("Ring fill", (-1.0, 1.0, 3.4), (-1.0, 4.6, 0.8), 14, white, 0.8, None),
        ("Ring rim", (-1.2, 7.0, 4.8), (-1.2, 5.0, 1.8), 14, white, 0.8, None),
        ("Port wall wash", port.at(110, 150, 2.4), port.at(90, 300, 0), 44, white, 1.4, None),
        ("Port gallery", port.at(90, 60, 2.2), port.at(90, 170, 0), 9, white, 1.6, None),
        ("Starboard wall wash", star.at(480, 150, 2.6), star.at(480, 290, 0), 42, white, 1.4, None),
        ("Starboard gallery", star.at(440, 50, 2.2), star.at(440, 170, 0), 9, white, 1.6, None),
        ("Cabinet wash", star.at(640, 160, 2.0), star.at(640, 300, 0), 15, white, 1.0, None),
        ("Port cove", port.at(200, 50, 1.4), port.at(160, 10, 0), 13, white, 0.8, None),
        ("Starboard cove", star.at(400, 60, 1.6), star.at(410, 14, 0), 13, white, 0.8, None),
        ("Pod key", (-1.6, 3.0, 4.9), (-0.4, 5.0, 4.0), 17, white, 0.5, None),
        ("Pod rake", (1.5, 4.0, 5.6), (0.0, 5.0, 4.4), 8, warm, 0.5, None),
        ("Hangar light", star.at(470, 292, 1.0), star.at(470, 360, 0), 7, white, 0.8, 0.2),
        ("Exit glow", port.at(38, 300, 0.5), port.at(38, 306, 0), 3.5, (1, 0.2, 0.08), 0.3, None),
        ("Deck pool", (1.4, 3.6, 5.4), (1.2, 5.0, 0), 24, white, 0.9, None),
        ("Coolant glow", (-1.75, 4.3, 0.75), (-1.75, 4.9, 0.7), 1.2, cyan, 0.3, None),
        ("Chart glow", (-1.1, 5.4, 2.6), (-1.1, 5.4, 1.4), 4, cyan, 0.8, None),
    ):
        light(scene, name, position, focus, power, tint, size, depth)
    for x, y, power in ((-5.4, 5.9, 4), (-3.4, 6.1, 2), (2.6, 5.9, 4), (4.4, 5.8, 4.5), (6.6, 5.8, 4)):
        light(scene, "Trench lamp", (x, y, -0.55), (x, y + 0.6, -0.4), power, amber, 0.5)
    for x in (2.6, 3.8, 5.6):
        light(scene, "Near trench lamp", (x, 4.3, -0.5), (x + 0.1, 5.0, -0.5), 3, amber, 0.4)
    for u, v, d, w, _ in galspan_dispatch.LAMPS:
        x, y, z = point(u, v, d)
        light(scene, "Shaft light", (x, y - 0.25, z), (x, y, z - 0.6), 1.6, amber, 0.2)
        haze(scene, "Shaft bloom", u, v, d - 0.3, w * 2.1, w * 1.5, (1, 0.45, 0.2), 0.3, 0.6)
    haze(scene, "Exit bloom", 38.6, 299, 6.3, 34, 20, (1, 0.16, 0.05), 0.4, 0.6)


def berth(scene):
    """Quarantine: one hard overhead lamp, a green gate and an orange exit in the dark."""
    ambient(scene, (0.5, 0.52, 0.6), 0.014)
    white, tan, green, orange = (1, 0.97, 0.98), (1, 0.92, 0.86), (0.8, 1, 0.64), (1, 0.34, 0.27)
    point, wall, hatch = quarantine.point, quarantine.GATE, quarantine.EXIT
    for name, position, focus, power, tint, size in (
        ("Monolith key", (0.1, 2.4, 6.4), (1.5, 5.9, 1.6), 165, white, 0.5),
        ("Monolith crown", (2.4, 5.0, 7.4), (2.0, 6.0, 2.0), 45, white, 0.4),
        ("Monolith fill", (1.6, 1.2, 1.4), (1.8, 5.8, 1.9), 17, tan, 0.9),
        ("Flank fill", (4.6, 3.6, 3.4), (2.5, 6.1, 1.8), 15, tan, 0.7),
        ("Bay rake", (1.2, 4.6, 2.4), (1.5, 6.0, 0.4), 5, white, 0.3),
        ("Far key", (-0.4, 5.2, 6.2), (0.1, 8.5, 1.6), 62, white, 0.5),
        ("Far fill", (-0.3, 5.0, 1.8), (0.0, 8.4, 2.0), 5, tan, 0.6),
        ("Chart key", (-1.5, 4.8, 4.4), (-2.0, 6.9, 1.0), 9, white, 0.5),
        ("Relay key", (-1.6, 2.6, 3.4), (-2.0, 3.6, 1.2), 2.6, white, 0.4),
        ("Freight key", (-2.4, 3.4, 1.7), (-2.9, 4.8, 3.4), 1.8, tan, 0.5),
        ("Freight key", (-2.2, 5.4, 1.9), (-2.1, 7.1, 3.5), 4.5, tan, 0.5),
        ("Roof wash", (0.4, 7.0, 3.4), (0.6, 10.5, 6.0), 17, tan, 1.6),
        ("Roof wash", (5.0, 6.6, 3.2), (6.0, 10.2, 5.6), 9, tan, 1.6),
        ("Roof wash", (-4.6, 6.4, 3.6), (-4.4, 10.2, 5.6), 6, tan, 1.4),
        ("Deck pool", (0.2, 4.4, 5.8), (0.2, 5.4, 0), 50, (0.88, 1, 0.92), 1.2),
        ("Deck pool", (3.6, 5.4, 5.4), (3.6, 6.2, 0), 38, (0.88, 1, 0.92), 1.0),
        ("Deck pool", (-1.4, 3.2, 5.0), (-1.3, 4.2, 0), 14, white, 1.0),
        ("Gate wash", wall.at(118, 196, 0.9), wall.at(108, 252, 0), 24, green, 0.6),
        ("Gate fill", wall.at(70, 250, 2.2), wall.at(80, 262, 0), 3.5, tan, 0.8),
        ("Exit wash", hatch.at(622, 250, 0.7), hatch.at(626, 300, 0), 13, orange, 0.4),
        ("Exit bone", hatch.at(600, 200, 1.8), hatch.at(620, 240, 0), 7, (1, 0.93, 0.8), 0.8),
        ("Starboard wash", hatch.at(552, 170, 2.0), hatch.at(555, 280, 0), 5, tan, 0.8),
        ("Arc wash", point(264, 230, 9.1), point(258, 290, 10.4), 4, white, 0.15),
        ("Rack glow", point(367, 290, 8.7), point(367, 290, 9.6), 1.2, (0.2, 1, 0.3), 0.3),
    ):
        light(scene, name, position, focus, power, tint, size)
    u, v, d = quarantine.ARC
    haze(scene, "Arc bloom", u, v, d - 0.4, 30, 26, (0.85, 0.9, 1), 0.3, 0.6)
    haze(scene, "Arc core", u, v, d - 0.45, 9, 8, (0.95, 0.97, 1), 1.4, 0.9)
    haze(scene, "Arc streak", u - 6, v, d - 0.5, 50, 1.6, (0.8, 0.85, 1), 0.8, 0.8)
    haze(scene, "Arc ray", u, v, d - 0.52, 1.8, 30, (0.85, 0.9, 1), 0.5, 0.6)
    haze(scene, "Gate bloom", 122, 198, 9.6, 50, 18, (0.85, 1, 0.75), 0.25, 0.6)
    haze(scene, "Exit bloom", 622, 262, 8.7, 56, 26, (1, 0.5, 0.25), 0.3, 0.6)
    haze(scene, "Rack bloom", 367, 288, 8.3, 30, 44, (0.2, 1, 0.3), 0.05, 0.6)
>>>>>>> d4951b840cd4783cd8d7c930e06f09e4116132f6


def markings(scene, room="alpha"):
    path = ROOT / ".local/glide/sources/type/BarlowSemiCondensed-SemiBold.ttf"
    if not path.is_file():
        raise FileNotFoundError("Prepare the Barlow face with the local renderer build first")
    face = bpy.data.fonts.load(str(path))
    if room == "vegas":
        return casino_signs(scene, face)
    pigment = surface("Pale stencil")
    signs = (
        [(msg, concourse.point(x, y, d), size) for msg, x, y, d, size in SIGNS[room]]
        if room in SIGNS
        else [
            ("A - 01", concourse.KITE.at(287, 116.5, 0.2), 0.15),
            ("CAUTION", concourse.KITE.at(321, 116.5, 0.2), 0.12),
            ("BAY 02", concourse.RIGHT.at(461, 129.5, 0.27), 0.17),
        ]
    )
    # The arch steps toward the camera on its outer side. Turn its stencil with it.
    a, b = concourse.RIGHT.at(450, 130, 0), concourse.RIGHT.at(472, 130, 0)
    yaw = {"BAY 02": atan2(b[1] - a[1], b[0] - a[0])}
    for msg, position, size in signs:
        txt = bpy.data.curves.new(msg, "FONT")
        txt.font = face
        txt.body = msg
        txt.align_x = "CENTER"
        txt.align_y = "CENTER"
        txt.space_character = 1.28
        txt.size = size
        txt.extrude = 0.001
        txt.materials.append(pigment)
        sign = item(msg, txt, scene.collection)
        sign.location = position
        sign.rotation_euler = (pi / 2, 0, yaw.get(msg, 0))


def settings(scene, width, samples, device, aspect="4:3"):
    width, height = framing.dimensions(int(width), aspect)
    cam = bpy.data.cameras.new("Concourse")
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width = 36
    cam.lens, cam.shift_y = framing.camera(aspect)
    cam.clip_end = 400
    obj = item(cam.name, cam, scene.collection)
    obj.location = (0, 0, concourse.EYE)
    obj.rotation_euler = (pi / 2, 0, 0)
    scene.camera = obj
    scene.render.engine = "CYCLES"
    if device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device
        prefs.get_devices()
        if not any(card.type == device for card in prefs.devices):
            raise RuntimeError("No " + device + " device")
        for card in prefs.devices:
            card.use = card.type == device
        scene.cycles.device = "GPU"
    scene.cycles.samples = int(samples)
    scene.cycles.max_bounces = 5
    scene.cycles.sample_clamp_indirect = 4
    scene.cycles.use_denoising = True
    scene.cycles.seed = 137
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.753
    scene.use_nodes = True
    tree = scene.node_tree
    glow = tree.nodes.new("CompositorNodeGlare")
    glow.glare_type = "FOG_GLOW"
    glow.quality = "HIGH"
    glow.threshold = 1.3
    glow.size = 8 if int(width) >= 2000 else 7
    glow.mix = -0.67
    tree.links.new(tree.nodes.get("Render Layers").outputs[0], glow.inputs[0])
    tree.links.new(glow.outputs[0], tree.nodes.get("Composite").inputs[0])


SIGNS = {
    "europa": europa.SIGNS,
    "galspan": galspan_room.SIGNS,
    "bora": bora_room.SIGNS,
    "bora_dispatch": bora_dispatch.SIGNS,
    "galspan_dispatch": galspan_dispatch.SIGNS,
    "quarantine": quarantine.SIGNS,
}
# Each room has a set, a lighting plan and a camera exposure.
ROOMS = {
    "alpha": (concourse.alpha, studio, -0.62),
    "europa": (europa.departures, orbital, -0.62),
    "galspan": (galspan_room.headquarters, corporate, -0.62),
    "vegas": (vegas_room.casino, casino, -0.62),
    "bora": (bora_room.headquarters, frontier, -0.62),
    "bora_dispatch": (bora_dispatch.dispatch, outpost, -0.62),
    "galspan_dispatch": (galspan_dispatch.dispatch, drum, -0.62),
    "quarantine": (quarantine.dock, berth, -0.62),
}


def render(destination, width, samples, device, room="alpha", aspect="4:3"):
    if room not in ROOMS:
        raise ValueError("Unknown station")
    assemble, illuminate, exposure = ROOMS[room]
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use a fresh background Blender session")
    output = Path(destination).resolve()
    if int(width) not in (960, 1280, 1920, 2880, 3840) or not 1 <= int(samples) <= 512:
        raise ValueError("Invalid render settings")
    if output.suffix.lower() != ".png" or output.exists() or output.with_suffix(".blend").exists():
        raise ValueError("Select a new PNG and Blender output name")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    settings(scene, width, samples, device, aspect)
    kit = assemble()
    if aspect == "16:9":
        station_wings.extend(kit, room)
    realize(scene, kit)
    illuminate(scene)
    if aspect == "16:9" and room in ("alpha", "europa"):
        orbital_room = room == "europa"
        for u, wall in ((-63, concourse.LEFT), (703, concourse.RIGHT)):
            if orbital_room:
                wall = europa.WALL
            v = 60 if orbital_room else 80
            tint = (0.68, 0.78, 1) if orbital_room or u > 640 else (1, 0.54, 0.3)
            light(
                scene,
                "Service wash",
                wall.at(u, v, 4 if orbital_room else 2),
                wall.at(u, v + 46),
                170 if orbital_room else 32,
                tint,
                1.2,
                0.25,
            )
    markings(scene, room)
    scene.view_settings.exposure = exposure
    scene.render.filepath = str(output)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(output.with_suffix(".blend")), compress=True, relative_remap=True
    )
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination")
    parser.add_argument("width", type=int)
    parser.add_argument("samples", type=int)
    parser.add_argument("device")
    parser.add_argument("room", nargs="?", default="alpha", choices=ROOMS)
    parser.add_argument("--aspect", choices=framing.SPANS, default="4:3")
    render(**vars(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
