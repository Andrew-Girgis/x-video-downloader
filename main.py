from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yt_dlp


def download_x_video(
    url: str,
    output_dir: str | Path = "./downloads",
    *,
    filename_template: str = "%(id)s.%(ext)s",
    fmt: str = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    quiet: bool = False,
) -> dict[str, Any]:
    output_dir_path = Path(output_dir)
    output_dir_path.mkdir(parents=True, exist_ok=True)

    outtmpl = str(output_dir_path / filename_template)
    ydl_opts: dict[str, Any] = {
        "outtmpl": outtmpl,
        "format": fmt,
        "quiet": quiet,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return {
            "title": info.get("title"),
            "filepath": ydl.prepare_filename(info),
            "duration": info.get("duration"),
            "uploader": info.get("uploader"),
            "webpage_url": info.get("webpage_url"),
        }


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
        default="bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        help="yt-dlp format selection string",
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

    result = download_x_video(
        args.url,
        args.output_dir,
        filename_template=args.filename_template,
        fmt=args.fmt,
        quiet=args.quiet,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(f"Downloaded: {result['filepath']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())