"""
Binary composition-gradient plate for the Opentrons Flex.
Two stocks (A and B) mixed across 12 columns in 11 equal steps:
column 1 = 100% B, column 12 = 100% A. Each row is a replicate.
Each stock has its own liquid class. Edit LIQUID_CLASSES to match your liquids.
Run:  opentrons_simulate gradient_plate_flex.py
"""
from opentrons import protocol_api

metadata = {
    "protocolName": "Binary composition gradient plate",
    "author": "Richard Luna",
    "description": "Two-stock gradient across 12 columns with per-stock liquid classes.",
}
requirements = {"robotType": "Flex", "apiLevel": "2.20"}

LIQUID_CLASSES = {
    "aqueous": {
        "aspirate_rate": 160, "dispense_rate": 160, "blow_out_rate": 80,
        "aspirate_delay": 0.0, "dispense_delay": 0.0, "air_gap": 10,
        "touch_tip": False, "blow_out": True,
    },
    "viscous": {
        "aspirate_rate": 20, "dispense_rate": 20, "blow_out_rate": 10,
        "aspirate_delay": 2.0,   # let the liquid finish entering the tip
        "dispense_delay": 2.0,   # let it finish draining before withdrawal
        "air_gap": 0,            # air gaps can pull viscous liquid out of shape
        "touch_tip": True,       # remove the droplet hanging on the tip
        "blow_out": True,
    },
}

def add_parameters(parameters):
    parameters.add_int(variable_name="total_volume", display_name="Total volume per well (uL)",
                       default=100, minimum=20, maximum=200)
    parameters.add_int(variable_name="replicate_rows", display_name="Replicate rows",
                       default=3, minimum=1, maximum=8)
    for stock in ("a", "b"):
        parameters.add_str(
            variable_name=f"class_{stock}", display_name=f"Stock {stock.upper()} liquid class",
            choices=[{"display_name": "Aqueous", "value": "aqueous"},
                     {"display_name": "Viscous", "value": "viscous"}],
            default="aqueous" if stock == "a" else "viscous")
    parameters.add_bool(variable_name="mix_after", display_name="Mix wells (new tip each)",
                        default=False)

def gradient_volumes(total, steps=12):
    out = []
    for i in range(steps):
        a = round(total * i / (steps - 1), 1)
        out.append((a, round(total - a, 1)))
    return out

def run(protocol: protocol_api.ProtocolContext):
    p = protocol.params
    rows = p.replicate_rows
    # 2 tips for the stocks, plus one per well if mixing; add a second rack when 96 isn't enough.
    tips_needed = 2 + (12 * rows if p.mix_after else 0)
    tip_racks = [protocol.load_labware("opentrons_flex_96_tiprack_200ul", "C1")]
    if tips_needed > 96:
        tip_racks.append(protocol.load_labware("opentrons_flex_96_tiprack_200ul", "B1"))
    reservoir = protocol.load_labware("nest_12_reservoir_15ml", "C2")
    plate = protocol.load_labware("corning_96_wellplate_360ul_flat", "D2")
    protocol.load_trash_bin("A3")
    pipette = protocol.load_instrument("flex_1channel_1000", "left", tip_racks=tip_racks)

    stock_a = protocol.define_liquid("Stock A", "Gradient component A", "#1D9E75")
    stock_b = protocol.define_liquid("Stock B", "Gradient component B", "#D85A30")
    vols = gradient_volumes(p.total_volume)
    reservoir["A1"].load_liquid(stock_a, sum(v[0] for v in vols) * rows + 2000)
    reservoir["A2"].load_liquid(stock_b, sum(v[1] for v in vols) * rows + 2000)

    def apply_class(name):
        lc = LIQUID_CLASSES[name]
        pipette.flow_rate.aspirate = lc["aspirate_rate"]
        pipette.flow_rate.dispense = lc["dispense_rate"]
        pipette.flow_rate.blow_out = lc["blow_out_rate"]
        return lc

    def dispense_stock(source, column_volumes, class_name):
        # One tip per stock; dispense at the well top so the tip never touches liquid.
        lc = apply_class(class_name)
        protocol.comment(f"--- {source.display_name}: liquid class '{class_name}' ---")
        pipette.pick_up_tip()
        for col_idx, vol in enumerate(column_volumes):
            if vol <= 0:
                continue
            for row in plate.rows()[:rows]:
                dest = row[col_idx]
                pipette.aspirate(vol, source.bottom(2))
                if lc["aspirate_delay"]:
                    protocol.delay(seconds=lc["aspirate_delay"])
                if lc["air_gap"]:
                    pipette.air_gap(lc["air_gap"])
                pipette.dispense(vol + lc["air_gap"], dest.top(-2))
                if lc["dispense_delay"]:
                    protocol.delay(seconds=lc["dispense_delay"])
                if lc["blow_out"]:
                    pipette.blow_out(dest.top(-2))
                if lc["touch_tip"]:
                    pipette.touch_tip(dest)
        pipette.drop_tip()

    dispense_stock(reservoir["A1"], [v[0] for v in vols], p.class_a)
    dispense_stock(reservoir["A2"], [v[1] for v in vols], p.class_b)

    if p.mix_after:
        apply_class("viscous" if "viscous" in (p.class_a, p.class_b) else "aqueous")
        mix_vol = min(p.total_volume * 0.6, 150)
        for col_idx in range(12):
            for row in plate.rows()[:rows]:
                pipette.pick_up_tip()
                pipette.mix(5, mix_vol, row[col_idx].bottom(1))
                pipette.drop_tip()

    protocol.comment("Gradient map (uL A / uL B by column): "
                     + ", ".join(f"C{i+1}:{a}/{b}" for i, (a, b) in enumerate(vols)))
