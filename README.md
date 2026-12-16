# Opentrons Flex: Binary Composition-Gradient Plate

An Opentrons Flex protocol that mixes two stocks (A and B) across the 12 columns of a 96-well plate in 11 equal steps. Column 1 is 100% B and column 12 is 100% A. Each row is a replicate.

Gradient plates like this are used to screen mixing ratios, for example precursor ratios in materials work or buffer and additive titrations in assay development.

## Per-stock liquid classes

Each stock is pipetted with its own liquid class, so a viscous stock and an aqueous stock in the same run each get handling that fits them:

| Setting | Aqueous | Viscous |
|---|---|---|
| Aspirate / dispense rate (uL/s) | 160 / 160 | 20 / 20 |
| Delay after aspirate / dispense (s) | 0 / 0 | 2 / 2 |
| Air gap (uL) | 10 | 0 |
| Touch tip | No | Yes |
| Blow out | Yes | Yes |

The values live in the `LIQUID_CLASSES` dictionary at the top of the script. Edit them to match your liquids.

## Run-time parameters

These can be changed in the Opentrons App without editing code:

- Total volume per well: 20 to 200 uL (default 100)
- Replicate rows: 1 to 8 (default 3)
- Liquid class for stock A and stock B: aqueous or viscous (defaults: A aqueous, B viscous)
- Mix wells after dispensing, with a new tip per well (default off)

## Deck layout

| Slot | Labware |
|---|---|
| C1 | Opentrons Flex 96 tip rack, 200 uL |
| B1 | Second 200 uL tip rack (only when mixing needs more than 96 tips) |
| C2 | NEST 12-well reservoir, 15 mL (A1 = stock A, A2 = stock B) |
| D2 | Corning 96-well flat plate, 360 uL |
| A3 | Trash bin |

Pipette: Flex 1-channel 1000 uL, left mount.

## Run it in the simulator

```
pip install opentrons
opentrons_simulate gradient_plate_flex.py
```

The last line of the run log prints the gradient map, for example:

```
Gradient map (uL A / uL B by column): C1:0.0/100.0, C2:9.1/90.9, ... C12:100.0/0.0
```

## Testing

- Passes `opentrons_simulate` (Opentrons 10.1.0, API level 2.20) with default settings: 2 tips, 3 replicate rows.
- Also simulated at the limits: 8 rows with mixing (98 tips, second rack loaded) and 1 row with mixing (14 tips).
- Not yet run on a physical Flex. The liquid-class values are starting points and should be tuned with gravimetric checks on the real liquids.

## Notes

Written with an AI coding assistant (Claude) and reviewed by me.

Author: Richard Luna
