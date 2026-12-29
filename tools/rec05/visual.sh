source ./env
source ./rasterenv
w=$W/d2
d=$B/r54d2
export MESA_SHADER_CACHE_DISABLE=true
python3 "$d/review.py" "$w" film "$W/c1" "$W/c"
sed 's/assert len(d)==6/assert set(d)=={"01-Visible.mp4","02-Hidden.mp4"}/' "$d/check_video.py" >"$W/code/r54d2/check_two.py"
python3 "$W/code/r54d2/check_two.py" "$w"
