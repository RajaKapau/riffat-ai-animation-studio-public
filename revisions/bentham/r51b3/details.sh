set -eu
export XDG_CACHE_HOME=$(mktemp -d)
rows=()
for f in 61 575;do
  for k in 5 6 7;do rows+=(-label "F$f    /    Level $k" "detail/QC$f-$k.png");done
done
magick montage -font /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf -pointsize 20 -background '#151522' -fill '#f2efff' "${rows[@]}" -tile 3x2 -geometry '+4+10' -sampling-factor 4:4:4 -quality 97 review/QC-Kontak.jpg
magick montage -font /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf -pointsize 21 -background '#151522' -fill '#f2efff' -label 'F094    /    Level 5' detail/QC94-5.png -label 'F094    /    Level 6' detail/QC94-6.png -label 'F094    /    Level 7' detail/QC94-7.png -tile 3x1 -geometry '+4+10' -sampling-factor 4:4:4 -quality 96 review/QC-F094.jpg
