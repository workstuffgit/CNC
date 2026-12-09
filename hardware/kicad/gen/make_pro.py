"""Write CNC_Board.kicad_pro (design rules + net classes) and the project library tables."""
import json, os, sys

KDIR = sys.argv[1]
pro = {
    "board": {
        "design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "silk_line_width": 0.12,
                         "silk_text_size_h": 1.0, "silk_text_size_v": 1.0, "silk_text_thickness": 0.15},
            "rules": {"min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5,
                      "min_through_hole_diameter": 0.2, "min_via_annular_width": 0.1, "min_hole_clearance": 0.15,
                      "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3, "min_silk_clearance": 0.0,
                      "solder_mask_clearance": 0.05, "solder_mask_min_width": 0.0, "use_height_for_length_calcs": True},
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore", "silk_edge_clearance": "ignore",
                                "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore",
                                "footprint_type_mismatch": "ignore", "text_height": "ignore", "text_thickness": "ignore"},
            "track_widths": [0.0, 0.2, 0.3, 0.4, 0.6, 0.8],
            "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}],
            "diff_pair_dimensions": [{"gap": 0.0, "via_gap": 0.0, "width": 0.0}],
        },
    },
    "net_settings": {
        "classes": [
            {"name": "Default", "clearance": 0.15, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3,
             "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
             "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
             "schematic_color": "rgba(0, 0, 0, 0.000)"},
            {"name": "Power", "clearance": 0.15, "track_width": 0.4, "via_diameter": 0.6, "via_drill": 0.3,
             "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
             "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
             "schematic_color": "rgba(0, 0, 0, 0.000)"},
        ],
        "meta": {"version": 3},
        "netclass_patterns": [{"netclass": "Power", "pattern": p} for p in
                              ["+5V", "+3V3", "VBUS", "VBUS_F", "EXT_5V", "SPINDLE_SW"]],
    },
    "meta": {"filename": "CNC_Board.kicad_pro", "version": 1},
}
with open(os.path.join(KDIR, "CNC_Board.kicad_pro"), "w") as f:
    json.dump(pro, f, indent=2)
with open(os.path.join(KDIR, "sym-lib-table"), "w") as f:
    f.write('(sym_lib_table\n  (lib (name "CNC_Board")(type "KiCad")(uri "${KIPRJMOD}/CNC_Board.kicad_sym")(options "")(descr "RP2350A, LM66100"))\n)\n')
with open(os.path.join(KDIR, "fp-lib-table"), "w") as f:
    f.write('(fp_lib_table\n  (lib (name "CNC_Board")(type "KiCad")(uri "${KIPRJMOD}/CNC_Board.pretty")(options "")(descr "RP2350A QFN-60, 2016 inductor"))\n)\n')
print("project written")
