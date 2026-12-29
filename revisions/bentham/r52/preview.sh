#!/usr/bin/env bash
# Run in the private work folder with a package of extracted runtime assets.
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
mkdir -p Review
common=(-v error -y -hide_banner)
ffmpeg "${common[@]}" -framerate 30 -start_number 8 -i soft/production/D/F%03d.png \
 -framerate 30 -start_number 75 -i soft/production/D/F%03d.png \
 -framerate 30 -start_number 211 -i soft/production/D/F%03d.png \
 -i "Candidate/waw 2.wav" -filter_complex "
 [0:v]trim=end_frame=21,setpts=PTS-STARTPTS[v0];
 [1:v]trim=end_frame=36,setpts=PTS-STARTPTS[v1];
 [2:v]trim=end_frame=30,setpts=PTS-STARTPTS[v2];
 [3:a]asplit=3[x][y][z];
 [x]atrim=start_sample=11200:end_sample=44800,asetpts=PTS-STARTPTS[a0];
 [y]atrim=start_sample=118400:end_sample=176000,asetpts=PTS-STARTPTS[a1];
 [z]atrim=start_sample=336000:end_sample=384000,asetpts=PTS-STARTPTS[a2];
 [v0][v1][v2]concat=n=3:v=1:a=0,split=2[regular][slow];
 [a0][a1][a2]concat=n=3:v=0:a=1,apad=pad_dur=5.8[aud];
 [slow]setpts=2*PTS,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='0.5x':fontcolor=white:fontsize=13:x=9:y=9:box=1:boxcolor=black@0.6:boxborderw=4[half];
 [regular][half]concat=n=2:v=1:a=0,tpad=stop_mode=clone:stop_duration=0.1,fps=30[all]" \
 -map '[all]' -map '[aud]' -t 8.7 -c:v libx264 -crf 14 -pix_fmt yuv420p -c:a aac -b:a 160k -threads 2 -movflags +faststart Review/Bars-D.mp4
python3 "$d/compare.py" . Review Bars
