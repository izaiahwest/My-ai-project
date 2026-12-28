#!/bin/bash
# Mac only: makes small real videos with real speech for RealVideoTests. Usage: make-test-videos.sh OUT_DIR
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$1"; cd "$1"
f() { "${FFMPEG:-ffmpeg}" -v error -y "$@"; }
say -o one.aiff "Stop buying boring gifts. This little printer makes stickers from your phone, and my whole family fought over it on Christmas morning. It is on sale right now."
say -o two.aiff "I was so wrong about this thing. I thought it was junk. Then my car was clean in five minutes, and now I keep one in every single room of the house."
bg="testsrc2=size=720x1280:rate=30"
enc=(-c:v libx264 -preset veryfast -pix_fmt yuv420p -c:a aac)
f -f lavfi -i $bg -i one.aiff -shortest "${enc[@]}" a.mp4
f -f lavfi -i $bg -i two.aiff -shortest "${enc[@]}" same-spot-new-words.mp4
f -ss 1.3 -i a.mp4 -vf scale=540:960 -crf 33 "${enc[@]}" -b:a 64k a-trimmed-reexport.mp4
f -i a.mp4 -i "$here/Tests/watermark.png" -filter_complex overlay "${enc[@]}" watermark.mp4
f -f lavfi -i color=c=orange:size=720x1280:rate=30 -t 8 -an -c:v libx264 -pix_fmt yuv420p still.mp4
f -i a.mp4 -c copy -metadata creation_time=2020-01-01T00:00:00Z old.mp4
f -i a.mp4 -vf scale=1280:720,setsar=1 "${enc[@]}" wide.mp4
