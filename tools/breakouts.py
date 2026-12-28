#!/usr/bin/env python3
"""Find breakout videos: ones that beat the creator's own normal by a lot.

Uses public TikTok pages only, never a login. Videos are deleted after transcribing.
  python tools/breakouts.py CREATOR [CREATOR ...] [--top 3] [--days 21] [--min-times 5] [--out breakouts/raw.json]
Needs: yt-dlp, faster-whisper, ffmpeg (or imageio-ffmpeg), numpy
"""
import argparse, concurrent.futures as cf, datetime as dt, json, pathlib, shutil, statistics, subprocess, sys, tempfile, time

YT = [sys.executable, "-m", "yt_dlp", "-q", "--no-warnings"]


def ffmpeg():
    if p := shutil.which("ffmpeg"):
        return p
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def pick(entries, top, days, min_times, now):
    """Best breakouts from one creator's recent posts, and their normal (median) views."""
    posts = [e for e in entries if e.get("view_count") and e.get("timestamp")]
    if len(posts) < 10:
        return 0, []
    normal = statistics.median(e["view_count"] for e in posts)
    hot = [e for e in posts if now - e["timestamp"] <= days * 86400 and e["view_count"] >= normal * min_times]
    return normal, sorted(hot, key=lambda e: -e["view_count"])[:top]


def recent(creator, n=40):
    for attempt in range(3):
        r = subprocess.run(YT + ["--flat-playlist", "--playlist-end", str(n), "-J", f"https://www.tiktok.com/@{creator}"],
                           capture_output=True, text=True, timeout=90)
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout).get("entries") or []
        time.sleep(3 * (attempt + 1))
    print(f"! @{creator}: couldn't read the page ({r.stderr.strip()[-160:]})", file=sys.stderr)
    return []


def download(item, folder):
    r = subprocess.run(YT + ["-f", "b[vcodec^=h264]/b", "-o", f"{folder}/{item['id']}.%(ext)s",
                             f"https://www.tiktok.com/@{item['creator']}/video/{item['id']}"], capture_output=True, text=True, timeout=120)
    files = list(pathlib.Path(folder).glob(item["id"] + ".*"))
    if r.returncode or not files:
        print(f"! {item['id']}: download failed", file=sys.stderr)
        return None
    return files[0]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("creators", nargs="+")
    a.add_argument("--top", type=int, default=3)
    a.add_argument("--days", type=int, default=21)
    a.add_argument("--min-times", type=float, default=5)
    a.add_argument("--skip", default="", help="JSON file from an earlier run; its videos are skipped")
    a.add_argument("--out", default="breakouts/raw.json")
    o = a.parse_args()
    seen = {v["id"] for v in json.load(open(o.skip))} if o.skip and pathlib.Path(o.skip).exists() else set()
    items = []
    with cf.ThreadPoolExecutor(3) as pool:
        for creator, entries in zip(o.creators, pool.map(recent, o.creators)):
            normal, hot = pick(entries, o.top, o.days, o.min_times, time.time())
            print(f"@{creator}: {len(entries)} posts, normal {normal:,.0f} views, {len(hot)} breakouts", file=sys.stderr)
            items += [dict(id=e["id"], creator=creator, date=str(dt.datetime.fromtimestamp(e["timestamp"], dt.timezone.utc).date()),
                           views=e["view_count"], likes=e.get("like_count"), normal=round(normal), times=round(e["view_count"] / normal, 1),
                           seconds=e.get("duration"), caption=e.get("title")) for e in hot if e["id"] not in seen]
    import numpy as np
    from faster_whisper import WhisperModel
    model = WhisperModel("small.en", compute_type="int8") if items else None
    with tempfile.TemporaryDirectory() as tmp, cf.ThreadPoolExecutor(4) as pool:
        for item, file in zip(items, pool.map(lambda i: download(i, tmp), items)):
            item["lines"] = []
            if not file:
                continue
            pcm = subprocess.run([ffmpeg(), "-v", "error", "-i", str(file), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
            file.unlink()
            if pcm:
                segments, _ = model.transcribe(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768, beam_size=2)
                item["lines"] = [[round(s.start, 1), s.text.strip()] for s in segments]
    pathlib.Path(o.out).parent.mkdir(parents=True, exist_ok=True)
    json.dump(items, open(o.out, "w"), indent=1, ensure_ascii=False)
    print(f"{len(items)} saved to {o.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
