"""Read one fresh Bambu Studio CLI output directory. Never invoke the slicer."""
import json
import sys
from pathlib import Path


def plate_card(folder, plate):
    number = int(plate["id"])
    path = folder / f"plate_{number}.gcode"
    settings = {}
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith("; CONFIG_BLOCK_END"):
                break
            if line.startswith("; model printing time:"):
                settings["time"] = line.split("total estimated time:")[1].strip()
            if line.startswith("; total filament weight [g]"):
                settings["grams"] = float(line.split(":")[1])
            if line.startswith("; ") and " = " in line:
                key, value = line[2:].split(" = ", 1)
                settings[key] = value.strip().strip('"')
        else:
            raise ValueError(f"Incomplete configuration in {path.name}")
    return {
        "plate": number,
        "objects": [obj["name"] for obj in plate["objects"]],
        "warning": plate["warning_message"],
        **{key: settings[key] for key in (
            "time", "grams", "printer_settings_id", "layer_height",
            "filament_settings_id", "filament_colour", "curr_bed_type", "enable_support"
        )},
    }


def main(folder):
    result = json.loads((folder / "result.json").read_text())
    if result["return_code"] != 0 or result.get("error_string", "").strip().lower().rstrip(".") not in ("", "success"):
        raise ValueError(f"Slice failed: {result.get('error_string')}")
    cards = [plate_card(folder, p) for p in result["sliced_plates"]]
    files = {f"plate_{p['plate']}.gcode" for p in cards}
    if not cards or len(files) != len(cards) or files != {f.name for f in folder.glob("plate_*.gcode")}:
        raise ValueError("Plate IDs and G-code files disagree. Check the output directory.")
    warning = result.get("warning_message", "")
    print(json.dumps({"warning": warning, "plates": cards}, indent=2))
    return 2 if warning or any(p["warning"] for p in cards) else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 plate_card.py STUDIO_OUTPUT_DIRECTORY")
    try:
        sys.exit(main(Path(sys.argv[1])))
    except (OSError, KeyError, ValueError, IndexError, TypeError) as error:
        sys.exit(f"Cannot verify slice: {error}")
