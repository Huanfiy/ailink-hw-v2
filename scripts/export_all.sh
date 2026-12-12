#!/usr/bin/env bash
# Review exports are available even on violations. Fabrication requires clean checks.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=outputs
REPORT=$OUT/reports
MODE=review
SAVE=0
for arg in "$@"; do
    case "$arg" in
        review|fabrication) MODE=$arg ;;
        --save) SAVE=1 ;;
        *) echo 'Usage: scripts/export_all.sh [review|fabrication] [--save]' >&2; exit 2 ;;
    esac
done
TMP=$(mktemp -d /tmp/ailink-hv2-export.XXXXXX)
trap 'rm -rf "$TMP"' EXIT
WORK=hardware
if (( ! SAVE )); then
    WORK=$TMP/hardware
    cp -a hardware "$WORK"
fi
SCH=$WORK/ailink-hv2.kicad_sch
PCB=$WORK/ailink-hv2.kicad_pcb
export AILINK_HW="$WORK" AILINK_PCB="$PCB"
mkdir -p "$REPORT"

# Withdraw previous release outputs before re-running gates.
rm -f "$OUT"/{ailink-hv2-fab.zip,ailink-hv2-schematic.pdf,ailink-hv2-bom.csv,ailink-hv2-positions.csv} \
    "$REPORT"/{verification.json,drc-report.json,erc-report.txt,si-report.txt,netlist-check.txt,product-check.txt,assembly-check.txt}

status=0
python3 scripts/verify_netlist.py > "$REPORT/netlist-check.txt" || status=1
kicad-cli sch erc --severity-all --exit-code-violations --format report \
    -o "$REPORT/erc-report.txt" "$SCH" || status=1
python3 scripts/pcb_drc.py --refill-zones --save-board --exit-code-violations \
    --format json -o "$REPORT/drc-report.json" "$PCB" || status=1
python3 scripts/si_check.py "$PCB" > "$REPORT/si-report.txt" || status=1
python3 scripts/check_product.py > "$REPORT/product-check.txt" || status=1

# Schematic PDF (use custom theme if installed, else KiCad default), BOM, and native positions.
PDF_ARGS=(sch export pdf -o "$OUT/ailink-hv2-schematic.pdf")
if [[ -f "$HOME/.config/kicad/10.0/colors/ailink-st-mb1137.json" ]]; then
    PDF_ARGS+=(--theme ailink-st-mb1137 --default-font 'Times New Roman')
fi
kicad-cli "${PDF_ARGS[@]}" "$SCH"
kicad-cli sch export bom --exclude-dnp --fields 'Reference,Value,Footprint,MPN,Spec' \
    --labels 'Ref,Value,Footprint,MPN,Spec' -o "$OUT/ailink-hv2-bom.csv" "$SCH"
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp --use-drill-file-origin \
    -o "$OUT/ailink-hv2-positions.csv" "$PCB"
python3 scripts/check_assembly.py "$OUT" "$PCB" > "$REPORT/assembly-check.txt" 2>&1 || status=1
python3 scripts/render_layout.py

python3 - "$status" "$REPORT/verification.json" <<'PY'
import hashlib, json, pathlib, sys
sys.path.insert(0, 'scripts')
from product_config import REVISION
files = [
    'hardware/ailink-hv2.kicad_sch',
    'hardware/ailink-hv2-architecture.kicad_sch',
    'hardware/lib/ailink.kicad_sym',
    'hardware/lib/ST_Nucleo.kicad_sym',
    'hardware/sym-lib-table',
    'hardware/ailink-hv2.kicad_pcb',
    'hardware/ailink-hv2.kicad_pro',
    'hardware/ailink-hv2.kicad_dru',
    'hardware/ailink-hv2-schematic.kicad_wks',
    'hardware/fp-lib-table',
]
files.extend(str(p) for p in sorted(pathlib.Path('hardware/lib').glob('*/*')) if p.is_file())
pathlib.Path(sys.argv[2]).write_text(json.dumps({
    'revision': REVISION,
    'digital_checks_passed': sys.argv[1] == '0',
    'production_qualified': False,
    'sha256': {p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in files},
}, indent=2) + '\n')
PY

if (( status != 0 )); then
    echo "Review exports written; digital checks failed (see $REPORT/). Fabrication outputs withheld." >&2
    exit 1
fi

if [[ "$MODE" == fabrication ]]; then
    FAB=$TMP/fab
    mkdir -p "$FAB/gerbers" "$FAB/assembly"
    kicad-cli pcb export gerbers --use-drill-file-origin --check-zones \
        --layers 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts' \
        -o "$FAB/gerbers/" "$PCB"
    kicad-cli pcb export drill --drill-origin plot --excellon-separate-th \
        --generate-map --map-format pdf --generate-report \
        --report-path "$FAB/gerbers/ailink-hv2-drill-report.txt" -o "$FAB/gerbers/" "$PCB"
    cp "$OUT"/ailink-hv2-{bom,positions}.csv "$FAB/assembly/"
    if [[ -f docs/design/fab-notes.md ]]; then
        cp docs/design/fab-notes.md "$FAB/FAB-NOTES.md"
    fi
    cp "$REPORT/verification.json" "$FAB/"
    (cd "$FAB" && zip -qr ../ailink-hv2-fab.zip gerbers assembly verification.json $( [[ -f FAB-NOTES.md ]] && echo FAB-NOTES.md ))
    mv "$TMP/ailink-hv2-fab.zip" "$OUT/"
fi
echo "Current review exports written to $OUT/; see docs/design/fab-notes.md for physical qualification."
