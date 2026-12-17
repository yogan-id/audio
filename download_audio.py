"""Download audio from YouTube (a single video or a whole playlist) as MP3.

Usage:
    py download_audio.py                 - prompts for links one by one
    py download_audio.py <url> [<url>]   - downloads the given links right away
"""
import glob
import os
import shutil
import sys
from urllib.parse import parse_qs, urlparse

import yt_dlp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "music")
ARCHIVE = os.path.join(OUT_DIR, ".downloaded.txt")  # IDs already downloaded, skipped next time
QUALITY = "320"  # MP3 bitrate, kbit/s


def find_ffmpeg():
    """Find ffmpeg on PATH, or fall back to the folder where winget installs it."""
    path = shutil.which("ffmpeg")
    if path:
        return os.path.dirname(path)
    pattern = os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        r"Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin\ffmpeg.exe",
    )
    found = glob.glob(pattern)
    return os.path.dirname(found[0]) if found else None


def wants_playlist(url):
    """For a watch?v=...&list=... link, ask whether to get the whole playlist or just the video."""
    query = parse_qs(urlparse(url).query)
    if "list" not in query or "v" not in query:
        return True  # a plain video, or a playlist link (/playlist?list=...)
    answer = input("This link has both a video and a playlist. Download the whole playlist? [y/N]: ")
    return answer.strip().lower() in ("y", "yes")


def download(url, ffmpeg_dir):
    playlist = wants_playlist(url)
    if playlist:
        outtmpl = {
            "default": os.path.join(OUT_DIR, "%(title)s.%(ext)s"),
            "pl_video": os.path.join(
                OUT_DIR, "%(playlist_title)s", "%(playlist_index)03d - %(title)s.%(ext)s"
            ),
        }
    else:
        outtmpl = os.path.join(OUT_DIR, "%(title)s.%(ext)s")

    opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "noplaylist": not playlist,
        "ignoreerrors": True,  # an unavailable video does not stop the rest of a playlist
        "download_archive": ARCHIVE,
        "windowsfilenames": True,
        "writethumbnail": True,
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": QUALITY},
            {"key": "FFmpegMetadata", "add_metadata": True},
            {"key": "EmbedThumbnail"},  # cover art inside the MP3
        ],
        "no_warnings": True,
    }
    if ffmpeg_dir:
        opts["ffmpeg_location"] = ffmpeg_dir

    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])


def main():
    ffmpeg_dir = find_ffmpeg()
    if not ffmpeg_dir:
        print("ffmpeg not found. Install it with: winget install --id Gyan.FFmpeg -e")
        sys.exit(1)

    os.makedirs(OUT_DIR, exist_ok=True)

    urls = sys.argv[1:]
    if urls:
        for url in urls:
            download(url, ffmpeg_dir)
    else:
        while True:
            url = input("\nVideo or playlist link (Enter to quit): ").strip()
            if not url:
                break
            try:
                download(url, ffmpeg_dir)
            except Exception as e:  # noqa: BLE001
                print(f"Error: {e}")

    print(f"\nDone. Files are in: {OUT_DIR}")


if __name__ == "__main__":
    main()
