from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yt_dlp

# X's "http-*" formats are complete H.264/AAC mp4 files, so they need no ffmpeg.
# The rest are fallbacks (HLS or other sites) and may need ffmpeg to merge.
DEFAULT_FORMAT = (
    "best[ext=mp4][format_id^=http-]"
    "/bestvideo[ext=mp4]+bestaudio[ext=m4a]"
    "/best[ext=mp4]"
    "/bestvideo[ext=mp4]+bestaudio[ext=mp4]"
    "/best"
)

# Keeps GIFs a sensible size. 25 fps is the fastest common rate GIF timing stores exactly.
GIF_FILTER = "fps='min(source_fps,25)',scale='min(480,iw)':-2:flags=lanczos"


def find_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise FileNotFoundError("--gif needs ffmpeg. Install it, then try again.")
    return ffmpeg


def convert_to_gif(video: str | Path, ffmpeg: str) -> str:
    """Write a looping GIF next to the video and return its path."""
    video = Path(video)
    gif = video.with_suffix(".gif")
    with tempfile.TemporaryDirectory() as tmp:
        palette, draft = Path(tmp, "palette.png"), Path(tmp, "draft.gif")
        # Two passes, because doing it in one holds every frame in memory.
        passes = [
            ["-i", video, "-vf", f"{GIF_FILTER},palettegen", palette],
            ["-i", video, "-i", palette, "-lavfi"]
            + [f"[0:v]{GIF_FILTER}[v];[v][1:v]paletteuse=diff_mode=rectangle"]
            + ["-loop", "0", draft],
        ]
        for args in passes:
            done = subprocess.run(
                [ffmpeg, "-nostdin", "-v", "error", "-y", *map(str, args)],
                stderr=subprocess.PIPE,
                check=False,
            )
            if done.returncode:
                detail = done.stderr.decode(errors="replace").strip()
                raise OSError(f"Could not convert {video} to a GIF: {detail}")
        shutil.move(draft, gif)
    return str(gif)


def download_x_video(
    url: str,
    output_dir: str | Path = "./downloads",
    *,
    filename_template: str = "%(id)s.%(ext)s",
    fmt: str = DEFAULT_FORMAT,
    quiet: bool = False,
    video: int | None = None,
    gif: bool = False,
) -> dict[str, Any]:
    ffmpeg = find_ffmpeg() if gif else None  # fail before downloading anything
    output_dir_path = Path(output_dir).expanduser().resolve()
    output_dir_path.mkdir(parents=True, exist_ok=True)

    ydl_opts: dict[str, Any] = {
        "paths": {"home": str(output_dir_path)},
        "outtmpl": filename_template,
        "format": fmt,
        "quiet": quiet,
        "noprogress": quiet,
        "logtostderr": True,
    }
    if video is not None:
        ydl_opts["playlist_items"] = str(video)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        if video is not None and video > 1:
            # yt-dlp ignores playlist_items when the post has only one video.
            post = ydl.extract_info(url, download=False, process=False)
            if post.get("_type") != "playlist":
                raise FileNotFoundError(f"Video {video} was not found in this post")
        info = ydl.extract_info(url, download=True)

    # A post with several videos comes back as a playlist with one entry each.
    entries = list(info["entries"]) if "entries" in info else [info]
    filepaths = [
        d["filepath"] for e in entries if e for d in e.get("requested_downloads") or []
    ]
    if not filepaths and video is not None:
        raise FileNotFoundError(f"Video {video} was not found in this post")
    if not filepaths:
        raise FileNotFoundError("Nothing was downloaded")
    return {
        "title": info.get("title"),
        "filepath": filepaths[0],
        "filepaths": filepaths,
        "gifpaths": [convert_to_gif(f, ffmpeg) for f in filepaths] if ffmpeg else [],
        "duration": info.get("duration"),
        "uploader": info.get("uploader"),
        "webpage_url": info.get("webpage_url"),
    }


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise ValueError
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="x-video-downloader",
        description="Download a video using yt-dlp (e.g., X/Twitter status URL).",
    )
    parser.add_argument("url", help="Video URL to download")
    parser.add_argument(
        "-o",
        "--output-dir",
        default="./downloads",
        help="Directory to write downloads into (default: ./downloads)",
    )
    parser.add_argument(
        "--filename-template",
        default="%(id)s.%(ext)s",
        help="yt-dlp output filename template (default: %(default)s)",
    )
    parser.add_argument(
        "--format",
        dest="fmt",
        default=DEFAULT_FORMAT,
        help="yt-dlp format selection string",
    )
    parser.add_argument(
        "--video",
        type=positive_int,
        metavar="N",
        help="Download only the Nth video in the post (default: all of them)",
    )
    parser.add_argument(
        "--gif",
        action="store_true",
        help="Also save each video as a looping GIF (needs ffmpeg)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress yt-dlp output",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print result metadata as JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        result = download_x_video(
            args.url,
            args.output_dir,
            filename_template=args.filename_template,
            fmt=args.fmt,
            quiet=args.quiet,
            video=args.video,
            gif=args.gif,
        )
    except yt_dlp.utils.DownloadError as e:
        # yt-dlp has already printed its own "ERROR: ..." line to stderr.
        if "No video could be found" in str(e):
            print(
                "The post has no video, was deleted, or is only visible when logged in.",
                file=sys.stderr,
            )
        elif "ffmpeg is not installed" in str(e):
            print(
                "Install ffmpeg, or drop --format to use the default.", file=sys.stderr
            )
        return 1
    except OSError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130

    if args.json:
        # ASCII-escaped, so piping works on Windows' non-UTF-8 code pages.
        print(json.dumps(result))
    else:
        sys.stdout.reconfigure(errors="backslashreplace")
        for path in result["filepaths"] + result["gifpaths"]:
            print(f"Downloaded: {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
