"""Draw original Space Industry inventory sprites from geometry and color."""

import argparse
import csv
import random
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / 'kubejs/assets/kubejs/textures/item/space_industry'
LEDGER = ROOT / 'dev/docs/space-industry-original-item-textures.csv'
INK = '#151c23'
RUBBER = '#34404a'
STEEL = '#777f81'
BRASS = '#b89a66'
GLASS = '#83c6d1'


# The numbers select geometry details within each family. Paint distinguishes
# materials with the same physical interface, such as the gas cylinders.
DESIGNS = {
    'vessel': [
        ('pressure_vessel', '#638786', 0), ('reinforced_pressure_vessel', '#9e8860', 1),
        ('aerospace_pressure_vessel', '#8b9db0', 2), ('venus_pressure_vessel', '#b18652', 3),
        ('empty_gas_cylinder', '#767f86', 4), ('oxygen_cylinder', '#549195', 5),
        ('hydrogen_cylinder', '#7d97b6', 6), ('methane_cylinder', '#6e9060', 7),
        ('propellant_tank_section', '#a1a49c', 8),
    ],
    'valve': [
        ('precision_valve', '#8c9caa', 0), ('high_pressure_valve', '#b47654', 1),
        ('cryogenic_valve', '#6999bb', 2), ('oxygen_regulator', '#638e8c', 3),
    ],
    'pump': [
        ('aerospace_pump', '#6c9caa', 0), ('incomplete_turbopump', '#9c7964', 1),
        ('turbopump', '#8a9da6', 2), ('gimbal_actuator', '#a69b79', 3),
        ('humidity_reclaimer', '#69968a', 4),
    ],
    'manifold': [
        ('oxygen_manifold', '#789a86', 0), ('propellant_manifold', '#c28957', 1),
    ],
    'electronics': [
        ('sensor_package', '#688497', 0), ('guidance_computer', '#527a8e', 1),
        ('navigation_unit', '#769696', 2), ('power_distribution_unit', '#a19263', 3),
        ('incomplete_avionics_controller', '#7c8760', 4), ('avionics_controller', '#51928c', 5),
        ('radiation_hardened_controller', '#a38656', 6), ('flight_control_computer', '#738aaf', 7),
        ('avionics_bay', '#718b8f', 8), ('life_support_controller', '#7a9a79', 9),
        ('ignition_controller', '#ba7855', 10),
    ],
    'material': [
        ('ceramic_fiber', '#bfac85', 0), ('thermal_shield_tile', '#8b7063', 1),
        ('radiation_laminate', '#a78f58', 2), ('structural_composite', '#758092', 3),
        ('aerospace_composite', '#6d8d9f', 4), ('extreme_environment_composite', '#8a7871', 5),
        ('thermal_protection_package', '#a29a89', 6), ('electrolysis_membrane', '#69a3b3', 7),
        ('injector_plate', '#b99771', 8), ('lunar_ceramic', '#bbb7a1', 9),
        ('martian_geopolymer', '#ad7556', 10), ('venus_superalloy', '#a38e67', 11),
    ],
    'filter': [
        ('carbon_scrubber', '#577b71', 0), ('spent_scrubber', '#877357', 1),
        ('venus_atmospheric_sorbent', '#a8885b', 2),
    ],
    'life_support': [
        ('incomplete_life_support_assembly', '#89908a', 0),
        ('closed_loop_life_support', '#5e9d92', 1), ('life_support_module', '#9b9b73', 2),
    ],
    'engine': [
        ('combustion_chamber', '#b58d69', 0), ('engine_nozzle', '#888f9e', 1),
        ('petroleum_engine_assembly', '#ae7652', 2), ('methalox_engine_assembly', '#698e7b', 3),
        ('hydrogen_engine_assembly', '#7f9fb8', 4), ('service_module', '#a4a092', 5),
    ],
    'minerals': [
        ('crushed_ilmenite', '#787987', 0), ('lunar_oxygen_feed', '#94a5ae', 1),
        ('titanium_concentrate', '#969ca7', 2), ('rare_earth_concentrate', '#9281ae', 3),
        ('helium3_adsorbate', '#76b1a8', 4), ('crushed_hematite', '#aa6c57', 5),
        ('sulfate_salts', '#b9a465', 6), ('perchlorate_salts', '#c4a997', 7),
        ('nickel_cobalt_concentrate', '#6d9397', 8), ('brine_salts', '#9bb8ab', 9),
        ('martian_catalyst', '#ad8256', 10), ('sulfur_concentrate', '#ba9b52', 11),
        ('vanadium_concentrate', '#799b8f', 12), ('tungsten_concentrate', '#7c8b9f', 13),
        ('refractory_concentrate', '#a38aac', 14),
    ],
    'pallet': [
        ('lunar_material_pallet', '#a2a89c', 0), ('martian_chemical_pallet', '#b58161', 1),
        ('venus_material_pallet', '#ba9859', 2),
    ],
    'package': [
        ('earth_launch_package', '#728f96', 0), ('lunar_cargo_package', '#9ea29a', 1),
        ('mars_transfer_package', '#ab7757', 2), ('venus_return_package', '#b19a5c', 3),
        ('emergency_return_package', '#ad6454', 4),
    ],
    'relic': [
        ('meridian_core', '#609b90', 0), ('martian_signal_prism', '#bc8065', 1),
        ('venusian_pressure_seal', '#b6a05e', 2), ('burrower_carapace', '#a46b54', 3),
    ],
}


def shade(color, amount):
    """Lighten or darken a hex color while holding its hue."""
    rgb = [int(color[offset:offset + 2], 16) for offset in (1, 3, 5)] if isinstance(color, str) else color
    return tuple(max(0, min(255, component + amount)) for component in rgb)


def bolt(draw, x, y):
    draw.rectangle((x - 1, y - 1, x + 2, y + 2), fill=INK)
    draw.point((x, y), fill='#bdc2ba')


def housing(draw, x, y, width, height, depth, color):
    """Three visible faces of an oblique machined enclosure."""
    right, bottom = x + width, y + height
    draw.polygon([(x, y), (x + depth, y - depth), (right + depth, y - depth), (right, y)],
                 fill=shade(color, 28), outline=INK)
    draw.polygon([(right, y), (right + depth, y - depth), (right + depth, bottom - depth),
                  (right, bottom)], fill=shade(color, -29), outline=INK)
    draw.rectangle((x, y, right, bottom), fill=color, outline=INK)
    draw.line((x + 2, y + 2, right - 2, y + 2), fill=shade(color, 41), width=1)
    draw.line((x + 2, bottom - 2, right - 2, bottom - 2), fill=shade(color, -18), width=1)
    for offset in (3, width - 4):
        bolt(draw, x + offset, bottom - 4)


def banded_body(draw, x0, y0, x1, y1, color):
    radius = min(8, (x1 - x0) // 3)
    draw.rounded_rectangle((x0, y0, x1, y1), radius, fill=shade(color, -21), outline=INK, width=2)
    draw.rounded_rectangle((x0 + 3, y0 + 3, x1 - 6, y1 - 2), radius - 1,
                           fill=color)
    draw.line((x0 + 5, y0 + 7, x0 + 5, y1 - 7), fill=shade(color, 40), width=2)
    draw.line((x1 - 4, y0 + 7, x1 - 4, y1 - 7), fill=shade(color, -39), width=2)


def pipe(draw, points, width=7, color=STEEL):
    draw.line(points, fill=INK, width=width + 3, joint='curve')
    draw.line(points, fill=color, width=width, joint='curve')
    draw.line([(x - 1, y - 1) for x, y in points], fill=shade(color, 40), width=2, joint='curve')


def vessel(draw, color, variant, rng):
    width = (27, 32, 25, 33, 21, 23, 22, 26, 37)[variant]
    x0, x1 = 32 - width // 2, 32 + width // 2
    banded_body(draw, x0, 12, x1, 57, color)
    draw.rounded_rectangle((27, 6, 37, 15), 2, fill=STEEL, outline=INK, width=2)
    draw.rectangle((29, 5, 35, 8), fill=BRASS, outline=INK)
    if variant in (1, 3, 8):
        for height in (20, 47):
            draw.rectangle((x0 - 2, height, x1 + 2, height + 4), fill=RUBBER, outline=INK)
            draw.line((x0 + 1, height + 1, x1 - 1, height + 1), fill=STEEL)
    stripe = '#ceb883' if variant in (3, 7, 8) else '#ccdad0'
    draw.rectangle((x0 + 6, 28, x1 - 6, 38), fill=RUBBER, outline=INK)
    for tick in range((variant % 4) + 1):
        draw.line((x0 + 8 + tick * 2, 31, x0 + 8 + tick * 2, 35), fill=stripe)
    if variant in (2, 6, 8):
        pipe(draw, [(x1 - 1, 16), (x1 + 4, 16), (x1 + 4, 26)], 4, color)


def valve(draw, color, variant, rng):
    pipe(draw, [(9, 37), (54, 37)], 13, STEEL)
    for x in (10, 50):
        draw.rectangle((x, 28, x + 4, 46), fill=RUBBER, outline=INK)
        draw.line((x + 1, 30, x + 1, 44), fill=STEEL)
    draw.ellipse((20, 26, 45, 49), fill=color, outline=INK, width=2)
    draw.ellipse((24, 28, 40, 36), fill=shade(color, 25), outline=INK)
    pipe(draw, [(32, 29), (32, 17)], 5, BRASS)
    if variant in (0, 1):
        draw.ellipse((17 - variant * 2, 8, 47 + variant * 2, 20), fill=color, outline=INK, width=2)
        draw.ellipse((24, 12, 40, 16), fill=RUBBER, outline=INK)
        draw.line((21, 12, 43, 12), fill=shade(color, 43), width=1)
    else:
        draw.ellipse((23, 5, 41, 23), fill=RUBBER, outline=INK, width=2)
        draw.ellipse((26, 8, 38, 20), fill='#c7d7d4', outline=INK)
        draw.line((32, 14, 36, 10 + variant), fill='#a14c46', width=2)
    bolt(draw, 32, 42)


def pump(draw, color, variant, rng):
    if variant == 3:
        pipe(draw, [(11, 48), (48, 16)], 11, color)
        pipe(draw, [(34, 27), (49, 14)], 6, STEEL)
        for x, y in ((11, 48), (50, 14)):
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=RUBBER, outline=INK, width=2)
            draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=STEEL)
        housing(draw, 18, 30, 17, 13, 4, color)
        return
    pipe(draw, [(16, 38), (16, 25), (23, 20), (46, 20), (51, 12)], 7, STEEL)
    housing(draw, 9, 40, 38, 12, 5, color)
    draw.ellipse((19, 17, 49, 46), fill=shade(color, 16), outline=INK, width=2)
    draw.ellipse((24, 22, 44, 41), fill=RUBBER, outline=INK, width=2)
    draw.ellipse((27, 24, 41, 39), fill=color, outline=INK)
    draw.arc((28, 25, 40, 38), 174, 315, fill=shade(color, 45), width=2)
    for x, y in ((32, 24), (25, 34), (39, 35)):
        bolt(draw, x, y)
    if variant != 1:
        pipe(draw, [(44, 34), (55, 34), (55, 46)], 7, color)
        draw.rectangle((49, 45, 59, 48), fill=BRASS, outline=INK)
    if variant == 4:
        draw.rectangle((16, 43, 28, 47), fill='#89c8bd', outline=INK)


def manifold(draw, color, variant, rng):
    pipe(draw, [(10, 38), (49, 38), (54, 31)], 13, color)
    for x, y in ((16, 19), (30, 15), (43, 11)):
        pipe(draw, [(x, 36), (x, y), (x + 4, y - 3)], 5, STEEL)
        draw.rectangle((x - 3, y, x + 6, y + 4), fill=BRASS, outline=INK)
    if variant == 1:
        pipe(draw, [(21, 44), (21, 51), (41, 51), (47, 44)], 4, color)
    for x in (15, 29, 43):
        bolt(draw, x, 40)


def electronics(draw, color, variant, rng):
    if variant in (3, 4, 5):
        housing(draw, 10, 19, 35, 32, 6, shade(color, -20))
        for x in range(14, 41, 7):
            draw.line((x, 26, x, 41), fill=BRASS, width=1)
            draw.line((x, 41, x + 3, 44), fill=BRASS, width=1)
            draw.ellipse((x - 1, 26, x + 2, 29), fill='#d4c083')
        for x, y in ((13, 29), (30, 23), (33, 36 + (variant % 2) * 5)):
            draw.rectangle((x, y, x + 9, y + 7), fill=RUBBER, outline=INK)
            draw.line((x + 2, y + 2, x + 6, y + 2), fill=STEEL)
        if variant == 5:
            draw.rectangle((20, 35, 30, 43), fill=color, outline=INK)
        return
    y = 18 + (variant % 3) * 3
    width = 34 if variant in (7, 8, 10) else 30
    housing(draw, 10, y, width, 33 - (variant % 3) * 3, 8, color)
    draw.rectangle((14, y + 6, 29, y + 17), fill=RUBBER, outline=INK)
    if variant == 0:
        draw.ellipse((17, y + 7, 26, y + 16), fill=GLASS, outline=INK)
        draw.point((20, y + 10), fill='#d6f2e0')
        pipe(draw, [(42, 15), (49, 10), (53, 10)], 3, STEEL)
    else:
        draw.rectangle((16, y + 8, 27, y + 15), fill=shade(color, 18))
        wave = [(17, y + 13), (20, y + 11), (22, y + 13), (24, y + 9), (26, y + 12)]
        draw.line(wave, fill=GLASS, width=1)
    for row in range(2 + variant % 3):
        dy = y + 8 + 4 * row
        draw.line((32, dy, 37, dy), fill=INK, width=2)
        draw.point((33, dy), fill=BRASS if row % 2 == 0 else GLASS)
    if variant in (6, 7, 8, 10):
        for x in range(17, 38, 5):
            draw.line((x, y - 3, x + 3, y - 6), fill=RUBBER, width=2)


def material(draw, color, variant, rng):
    polygon = [(9, 36), (24, 19), (54, 19), (55, 28), (42, 43), (13, 45)]
    draw.polygon([(x, y + 8) for x, y in polygon], fill=shade(color, -31), outline=INK)
    draw.polygon([(x, y + 4) for x, y in polygon], fill=shade(color, -8), outline=INK)
    draw.polygon(polygon, fill=color, outline=INK, width=2)
    draw.line((13, 36, 25, 22, 49, 22), fill=shade(color, 45), width=2)
    if variant in (0, 3, 4, 5, 7):
        for index in range(6):
            x = 16 + index * 5
            end_y = 40 if x <= 39 else 36
            draw.line((x, 36, x + 11, 23), fill=shade(color, -24), width=1)
            draw.line((x, end_y, x + 2, end_y - 2), fill=shade(color, 35), width=1)
        for y in (29, 34, 39):
            draw.line((23, y, 44, y), fill=shade(color, 31 if variant == 7 else -8), width=1)
    elif variant in (2, 6, 8):
        for x, y in ((21, 32), (29, 26), (35, 34), (42, 26), (46, 29)):
            draw.ellipse((x - 2, y - 1, x + 2, y + 2), fill=INK)
            draw.point((x, y + 1), fill=shade(color, 39))
    else:
        for _ in range(18):
            x, y = rng.randint(23, 45), rng.randint(25, 34)
            draw.line((x, y, x + 2, y), fill=shade(color, rng.choice((-20, 20))))
        if variant == 1:
            draw.line((30, 22, 35, 27, 32, 32, 39, 37), fill=shade(color, -44), width=1)


def filter_body(draw, color, variant, rng):
    banded_body(draw, 16, 9 + variant * 3, 48, 55, color)
    for y in range(21, 47, 5):
        draw.rounded_rectangle((21, y, 43, y + 3), 1, fill=RUBBER)
        draw.line((23, y + 1, 41, y + 1), fill=shade(color, -32))
    for y in (13 + variant * 3, 48):
        draw.ellipse((16, y, 48, y + 7), fill=shade(color, 16), outline=INK, width=2)
    draw.rectangle((29, 17, 35, 48), fill=shade(color, 19), outline=INK)
    if variant == 1:
        draw.line((31, 25, 33, 30, 29, 34, 35, 42), fill='#624833', width=2)
    elif variant == 2:
        draw.line((31, 22, 31, 42), fill='#ddb976', width=2)


def life_support(draw, color, variant, rng):
    housing(draw, 13, 21, 32, 30, 7, color)
    pipe(draw, [(11, 21), (11, 12), (44, 12), (48, 17)], 5, STEEL)
    pipe(draw, [(15, 41), (8, 41), (8, 51), (26, 55), (42, 52)], 4, BRASS)
    if variant:
        for x in (17, 29):
            banded_body(draw, x, 25, x + 10, 45, color)
    else:
        for y in (26, 33, 40):
            draw.line((18, y, 33, y), fill=RUBBER, width=2)
    draw.rectangle((39, 27, 44, 40), fill=INK)
    draw.rectangle((40, 29, 43, 31), fill=GLASS)
    if variant == 2:
        draw.rectangle((22, 20, 36, 24), fill=RUBBER, outline=INK)
        draw.line((24, 22, 33, 22), fill=BRASS)


def engine(draw, color, variant, rng):
    if variant == 5:
        housing(draw, 11, 25, 34, 24, 9, color)
        draw.ellipse((22, 10, 48, 27), fill=SHAFT, outline=INK, width=2)
        draw.ellipse((29, 12, 42, 20), fill=RUBBER, outline=INK)
        for y in (30, 36):
            draw.rectangle((17, y, 37, y + 2), fill=RUBBER)
        return
    throat = 12 + variant % 3 * 2
    if variant != 1:
        banded_body(draw, 21, 9, 43, 37, color)
        draw.ellipse((21, 8, 43, 17), fill=shade(color, 22), outline=INK, width=2)
    if variant >= 2:
        pipe(draw, [(22, 20), (11, 20), (11, 37), (19, 39)], 6, color)
        pipe(draw, [(42, 18), (51, 18), (52, 31), (45, 36)], 5, STEEL)
    if variant == 0:
        for y in (20, 27, 34):
            draw.ellipse((20, y, 44, y + 9), fill=shade(color, 14), outline=INK, width=2)
        return
    top = 21 if variant == 1 else 33
    draw.polygon([(32 - throat // 2, top), (32 + throat // 2, top), (50, 50), (43, 56),
                  (21, 56), (14, 50)], fill=color, outline=INK, width=2)
    draw.polygon([(34, top + 3), (38, top + 2), (47, 50), (40, 52)], fill=shade(color, -30))
    draw.line((29, top + 2, 19, 49), fill=shade(color, 45), width=2)
    draw.ellipse((14, 46, 50, 57), fill=shade(color, 10), outline=INK, width=2)
    draw.ellipse((21, 49, 43, 55), fill=RUBBER, outline=INK, width=2)


SHAFT = '#949b9e'


def minerals(draw, color, variant, rng):
    nuggets = [(18, 45, 10), (30, 45, 13), (45, 44, 10), (24, 36, 9),
               (41, 35, 10), (33, 30, 10)]
    if variant in (1, 6, 7, 9, 11):
        nuggets += [(13, 41, 4), (49, 40, 5), (37, 25, 5)]
    for x, y, r in nuggets:
        x, y = x + rng.randint(-4, 4), y + rng.randint(-3, 3)
        y0 = y - r + rng.randint(-3, 2)
        points = [(x - r, y + 2), (x - r + 2, y - 5), (x - 1, y0),
                  (x + r - 2, y0 + 4), (x + r, y + 2), (x + 2, y + 5)]
        dark = rng.randint(-29, 4)
        draw.polygon(points, fill=shade(color, dark), outline=INK)
        draw.polygon([points[1], points[2], points[3], (x + 1, y - 2)], fill=shade(color, dark + 22))
        draw.line((x - 2, y0 + 2, x + 2, y0 + 3), fill=shade(color, dark + 43), width=1)
        if variant in (3, 4, 8, 12, 14):
            draw.point((x + 4, y + 1), fill=shade(color, 58))


def pallet(draw, color, variant, rng):
    for x in (9, 25, 41):
        housing(draw, x, 45, 12, 7, 6, BRASS)
    if variant == 1:
        for x in (11, 24, 37):
            banded_body(draw, x, 18, x + 14, 44, color)
    else:
        for x in (10, 30):
            housing(draw, x, 22, 19, 21, 6, color)
            draw.line((x + 2, 26, x + 16, 39), fill=shade(color, -23), width=2)
    for x in (18, 44):
        draw.line((x, 20, x, 48), fill=INK, width=2)
        draw.line((x + 1, 22, x + 1, 44), fill=BRASS)


def package(draw, color, variant, rng):
    top = 18 + variant % 3 * 3
    housing(draw, 9, top + 7, 39, 27, 7, color)
    draw.rounded_rectangle((22, top - 7, 37, top + 3), 3, fill=RUBBER, outline=INK, width=2)
    draw.rectangle((26, top - 5, 33, top - 2), fill=shade(color, 43), outline=INK)
    for x in (16, 40):
        draw.line((x + 4, top + 1, x, top + 8, x, top + 33), fill=INK, width=3)
        draw.line((x + 4, top + 1, x + 1, top + 8, x + 1, top + 32), fill=BRASS, width=1)
    draw.rectangle((20, top + 14, 36, top + 25), fill=RUBBER, outline=INK)
    if variant == 4:
        draw.line((24, top + 19, 32, top + 19), fill='#e6d9c0', width=2)
        draw.line((28, top + 16, 28, top + 22), fill='#e6d9c0', width=2)
    else:
        for index in range(variant + 1):
            x = 23 + index * 3
            draw.line((x, top + 17, x, top + 21), fill=GLASS)


def relic(draw, color, variant, rng):
    if variant == 0:
        outer = [(32, 6), (52, 16), (56, 36), (43, 55), (20, 54), (8, 37), (13, 16)]
        draw.polygon(outer, fill=RUBBER, outline=INK, width=2)
        draw.polygon([(32, 14), (45, 25), (47, 38), (32, 49), (18, 36), (20, 24)],
                     fill=shade(color, -25), outline=INK, width=2)
        draw.polygon([(31, 18), (40, 29), (40, 38), (30, 45), (24, 33)], fill=color, outline=INK)
        draw.line((30, 23, 26, 33, 33, 37), fill='#bde7bc', width=2)
        for x, y in ((16, 19), (48, 20), (32, 51)):
            bolt(draw, x, y)
    elif variant == 1:
        outline = [(32, 6), (47, 25), (47, 46), (30, 57), (16, 41), (17, 22)]
        draw.polygon(outline, fill=color, outline=INK, width=2)
        draw.polygon([(32, 8), (31, 36), (46, 25)], fill=shade(color, 36))
        draw.polygon([(46, 26), (31, 36), (30, 55), (46, 45)], fill=shade(color, -26))
        draw.line((32, 8, 31, 35, 17, 24), fill='#e0b18f', width=2)
        pipe(draw, [(18, 37), (29, 45), (47, 36)], 5, BRASS)
    elif variant == 2:
        draw.ellipse((9, 11, 55, 54), fill=shade(color, -30), outline=INK, width=2)
        draw.ellipse((12, 10, 52, 48), fill=color, outline=INK, width=2)
        draw.ellipse((19, 17, 45, 42), fill=INK)
        draw.ellipse((24, 20, 40, 37), fill=(0, 0, 0, 0))
        for x, y in ((14, 25), (26, 14), (41, 16), (48, 33), (31, 45), (19, 40)):
            bolt(draw, x, y)
    else:
        for offset in (0, 8, 16):
            draw.polygon([(13 + offset, 45), (13 + offset, 31), (21 + offset, 19),
                          (35 + offset, 13 + offset // 3), (41 + offset, 17 + offset // 3),
                          (35 + offset, 33), (25 + offset, 47)], fill=shade(color, offset // 2),
                         outline=INK, width=2)
            draw.line((15 + offset, 33, 22 + offset, 22, 34 + offset, 17 + offset // 3),
                      fill=shade(color, 46), width=2)


ARTISTS = {
    'vessel': vessel, 'valve': valve, 'pump': pump, 'manifold': manifold,
    'electronics': electronics, 'material': material, 'filter': filter_body,
    'life_support': life_support, 'engine': engine, 'minerals': minerals,
    'pallet': pallet, 'package': package, 'relic': relic,
}


def render(item_id, family, color, variant):
    image = Image.new('RGBA', (64, 64))
    draw = ImageDraw.Draw(image)
    rng = random.Random(item_id)
    ARTISTS[family](draw, color, variant, rng)
    # Apply fine surface wear only inside painted faces; preserve the cutout.
    for _ in range(49):
        x, y = rng.randint(9, 54), rng.randint(10, 55)
        r, g, b, a = image.getpixel((x, y))
        if a == 255 and min(r, g, b) > 58:
            value = rng.choice((-17, -11, 12, 20))
            draw.point((x, y), fill=tuple(max(0, min(255, c + value)) for c in (r, g, b)) + (255,))
    return image.resize((128, 128), Image.Resampling.NEAREST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=TARGET)
    parser.add_argument('--ledger', type=Path, default=LEDGER)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for family, designs in DESIGNS.items():
        for item_id, color, variant in designs:
            render(item_id, family, color, variant).save(args.output / f'{item_id}.png', optimize=True)
            rows.append((item_id, family, color, variant, '128x128', 'Original geometric artwork'))
    with args.ledger.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(('ItemId', 'DesignFamily', 'BodyColor', 'DesignVariant', 'FinalSize', 'Provenance'))
        writer.writerows(rows)
    print(f'Generated {len(rows)} original Space Industry textures.')


if __name__ == '__main__':
    main()
