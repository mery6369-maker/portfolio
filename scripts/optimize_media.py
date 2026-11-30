"""
One-shot media optimization script for the portfolio website.
Run from D:\240811_PF\01_웹포트폴리오_소스코드\260713_PF:
    python scripts/optimize_media.py

Requires: Pillow (pip install pillow) and ffmpeg on PATH (optional for MP4/GIF conversion).
"""
from pathlib import Path
import json
import shutil
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
PROJECTS_DIR = PUBLIC / "projects"
PROJECTS_JSON = ROOT / "projects.json"
INDEX_HTML = ROOT / "index.html"


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def download_kmj_photos() -> dict[str, str]:
    targets = {
        "https://cdn.kmjournal.net/news/photo/202509/3974_7639_1237.jpg": "slw_kmj_booth.jpg",
        "https://cdn.kmjournal.net/news/photo/202509/3974_7641_178.jpg": "slw_kmj_hmd.jpg",
    }
    downloaded = {}
    for url, filename in targets.items():
        dest = PROJECTS_DIR / filename
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                dest.write_bytes(resp.read())
            downloaded[url] = f"/projects/{filename}"
            print(f"[OK] Downloaded {filename} ({dest.stat().st_size // 1024} KB)")
        except Exception as e:
            print(f"[WARN] Could not download {url}: {e}")
    return downloaded


def optimize_hero():
    hero_mp4 = PUBLIC / "hero_showreel.mp4"
    if not has_ffmpeg() or not hero_mp4.exists():
        print("[SKIP] ffmpeg or hero_showreel.mp4 missing")
        return

    poster_jpg = PUBLIC / "hero_poster.jpg"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(hero_mp4), "-vframes", "1", "-q:v", "4", str(poster_jpg)],
        check=True,
    )
    print(f"[OK] Generated hero_poster.jpg ({poster_jpg.stat().st_size // 1024} KB)")

    opt_mp4 = PUBLIC / "hero_showreel_opt.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(hero_mp4),
            "-vf", "scale='min(1280,iw)':-2",
            "-c:v", "libx264", "-crf", "26", "-preset", "slow",
            "-an", "-movflags", "+faststart", str(opt_mp4),
        ],
        check=True,
    )
    old_mb = hero_mp4.stat().st_size / (1024 * 1024)
    new_mb = opt_mp4.stat().st_size / (1024 * 1024)
    if new_mb < old_mb:
        backup = PUBLIC / "hero_showreel.orig.mp4"
        if not backup.exists():
            hero_mp4.rename(backup)
        opt_mp4.rename(hero_mp4)
        print(f"[OK] Compressed hero_showreel.mp4: {old_mb:.2f} MB -> {new_mb:.2f} MB")
    else:
        opt_mp4.unlink()


def convert_gifs_to_mp4() -> dict[str, str]:
    replacements = {}
    if not has_ffmpeg():
        print("[SKIP] ffmpeg missing; skipping GIF->MP4 conversion")
        return replacements

    for gif_path in PROJECTS_DIR.glob("*.gif"):
        mp4_path = gif_path.with_suffix(".mp4")
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(gif_path),
                "-movflags", "faststart", "-pix_fmt", "yuv420p",
                "-vf", "scale='trunc(iw/2)*2':'trunc(ih/2)*2'",
                "-c:v", "libx264", "-crf", "24", str(mp4_path),
            ],
            check=True,
        )
        old_kb = gif_path.stat().st_size // 1024
        new_kb = mp4_path.stat().st_size // 1024
        print(f"[OK] {gif_path.name} ({old_kb} KB) -> {mp4_path.name} ({new_kb} KB)")
        replacements[f"/projects/{gif_path.name}"] = f"/projects/{mp4_path.name}"
    return replacements


def compress_images_to_webp() -> dict[str, str]:
    try:
        from PIL import Image
    except ImportError:
        print("[SKIP] Pillow not installed (`pip install pillow`)")
        return {}

    replacements = {}
    for img_path in list(PROJECTS_DIR.glob("*.png")) + list(PROJECTS_DIR.glob("*.jpg")):
        if img_path.stat().st_size < 300 * 1024:
            continue
        webp_path = img_path.with_suffix(".webp")
        with Image.open(img_path) as im:
            im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            if im.mode in ("RGBA", "P"):
                im.save(webp_path, "WEBP", quality=82, method=6)
            else:
                im.convert("RGB").save(webp_path, "WEBP", quality=82, method=6)
        old_kb = img_path.stat().st_size // 1024
        new_kb = webp_path.stat().st_size // 1024
        print(f"[OK] {img_path.name} ({old_kb} KB) -> {webp_path.name} ({new_kb} KB)")
        replacements[f"/projects/{img_path.name}"] = f"/projects/{webp_path.name}"
    return replacements


def update_references(replacements: dict[str, str]):
    if not replacements:
        return
    json_text = PROJECTS_JSON.read_text(encoding="utf-8")
    html_text = INDEX_HTML.read_text(encoding="utf-8")
    for old, new in replacements.items():
        json_text = json_text.replace(old, new)
        html_text = html_text.replace(old, new)
    PROJECTS_JSON.write_text(json_text, encoding="utf-8")
    INDEX_HTML.write_text(html_text, encoding="utf-8")
    print(f"[OK] Updated {len(replacements)} asset paths in projects.json & index.html")


if __name__ == "__main__":
    all_replacements = {}
    all_replacements.update(download_kmj_photos())
    optimize_hero()
    all_replacements.update(convert_gifs_to_mp4())
    all_replacements.update(compress_images_to_webp())
    update_references(all_replacements)
    print("Done! Run `npm run build` to verify before deploying.")
