#!/usr/bin/env bash
set -euo pipefail
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
mkdir -p review
common=(-hide_banner -loglevel error -y)
encode=(-c:v libx264 -crf 14 -preset fast -pix_fmt yuv420p -movflags +faststart -threads 3)
ffmpeg "${common[@]}" -framerate 30 -start_number 75 -i soft/motion/Base/F%03d.png -framerate 30 -start_number 75 -i soft/motion/D/F%03d.png -filter_complex "
 [0:v][1:v]hstack=inputs=2:shortest=1,pad=504:534:0:44:0x151422,
 drawtext=fontfile=$font:text='B.3   /   7':fontsize=16:fontcolor=0xe1d6f9:x=126-tw/2:y=13,
 drawtext=fontfile=$font:text='R5.1C   /   L02':fontsize=16:fontcolor=0x85e2c5:x=378-tw/2:y=13,
 split=2[a][b];
 [a]drawtext=fontfile=$font:text='F075 – 110      •      1×':fontsize=15:fontcolor=white:x=(w-tw)/2:y=505[normal];
 [b]drawtext=fontfile=$font:text='F075 – 110      •      0.5×':fontsize=15:fontcolor=white:x=(w-tw)/2:y=505,setpts=2*PTS[slow];
 [normal][slow]concat=n=2:v=1:a=0,tpad=stop_mode=clone:stop_duration=0.1,fps=30[out]" -map '[out]' -frames:v 108 "${encode[@]}" review/Compare.mp4
ffmpeg "${common[@]}" -framerate 30 -start_number 8 -i soft/motion/D/F%03d.png -framerate 30 -start_number 75 -i soft/motion/D/F%03d.png -filter_complex "
 [0:v]trim=end_frame=21,setpts=PTS-STARTPTS[face];[1:v]trim=end_frame=36,setpts=PTS-STARTPTS[move];
 [face][move]concat=n=2:v=1:a=0,split=2[a][b];
 [b]setpts=2*PTS[slow];[a][slow]concat=n=2:v=1:a=0,tpad=stop_mode=clone:stop_duration=0.1,fps=30[out]" -map '[out]' -frames:v 171 "${encode[@]}" review/Bentham.mp4
for n in Compare Bentham; do
 ffmpeg -v error -xerror -i review/"$n".mp4 -f null -
 ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,duration,nb_frames -of json review/"$n".mp4 > evidence/"$n".json
done
