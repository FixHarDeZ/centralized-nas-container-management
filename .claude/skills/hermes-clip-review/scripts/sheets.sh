# 1-fps contact sheet of each final + its ref1, into /opt/data/cache/scratch/review<MMDD>/.
#   sheets.sh <job> [<job> …]     then copy back:  ssh nas "… tar cf - -C /opt/data/cache/scratch review<MMDD>" | tar xf -
set -e
O=/opt/data/cache/scratch/review$(date +%m%d); mkdir -p "$O"
for j in "$@"; do
  f=/opt/data/clips/finals/$j-rev.mp4; [ -f "$f" ] || f=/opt/data/clips/finals/$j.mp4; [ -f "$f" ] || f=/opt/data/clips/work/$j/out.mp4
  [ -f "$f" ] || { echo "$j: no final"; continue; }
  ffmpeg -loglevel error -y -i "$f" -vf "fps=1,scale=240:-1,tile=6x3" -frames:v 1 "$O/$j.jpg"
  r=/opt/data/clips/work/$j/ref1.jpg; [ -f "$r" ] || r=$(ls /opt/data/clips/finals/"$j"_ref.* 2>/dev/null | head -1); [ -f "$r" ] && ffmpeg -loglevel error -y -i "$r" -vf "scale=320:-1" "$O/${j}_ref.jpg"
  echo "$O/$j.jpg"
done
