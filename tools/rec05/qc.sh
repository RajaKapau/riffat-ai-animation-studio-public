source ./env
source ./rasterenv
python3 "$B/r54d2/surface_report.py" "$W/d2"
python3 "$B/r54d2/h1_visibility.py" "$W/d2" Release
python3 "$B/r54c2/full_audit.py" "$W/d2" A D Release
