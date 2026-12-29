#!/usr/bin/env bash
# Silent production-frame excerpt, then the same frames at half speed.
set -euo pipefail
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
mkdir -p review
inputs=()
for k in 5 6 7; do
  inputs+=(-framerate 30 -start_number 75 -i "clips/%04d-$k.png")
done
ffmpeg -hide_banner -loglevel error -y "${inputs[@]}" -filter_complex "
  [0:v][1:v][2:v]hstack=inputs=3,pad=756:540:0:48:0x151521,
  drawtext=fontfile=$font:text='LEVEL 5    /    D':fontsize=18:fontcolor=0xc6befa:x=126-tw/2:y=15,
  drawtext=fontfile=$font:text='6  REVISI':fontsize=18:fontcolor=0x64e4be:x=378-tw/2:y=15,
  drawtext=fontfile=$font:text='7  REVISI':fontsize=18:fontcolor=0xffb97d:x=630-tw/2:y=15,
  split=2[a][b];
  [a]drawtext=fontfile=$font:text='BENTHAM    /    F075 – F110       •       1×':fontsize=15:fontcolor=white:x=(w-tw)/2:y=511[normal];
  [b]drawtext=fontfile=$font:text='BENTHAM    /    F075 – F110       •       0.5×':fontsize=15:fontcolor=white:x=(w-tw)/2:y=511,setpts=2*PTS[slow];
  [normal][slow]concat=n=2:v=1:a=0,tpad=stop_mode=clone:stop_duration=0.1,fps=30[out]" -map '[out]' -frames:v 108 -c:v libx264 -crf 15 -pix_fmt yuv420p -movflags +faststart review/Motion.mp4
ffmpeg -v error -i review/Motion.mp4 -f null -
ffprobe -v error -show_entries stream=width,height,nb_frames,r_frame_rate,duration -of json review/Motion.mp4
