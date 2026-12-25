# x-video-downloader

Download the videos and GIFs in an X post. A small wrapper around `yt-dlp` for macOS, Linux and Windows.

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python for you if needed. ffmpeg isn't needed for normal X downloads.

## Install

```sh
uv tool install git+https://github.com/Andrew-Girgis/x-video-downloader
x-video-downloader "https://x.com/<user>/status/<id>" -o ~/Downloads
```

If X downloads stop working, update `yt-dlp`:

```sh
uv tool upgrade x-video-downloader
```

## Run from a clone

```sh
uv run x-video-downloader "https://x.com/<user>/status/<id>"
```

## Options

- `-o/--output-dir`: output folder (default: `./downloads`)
- `--filename-template`: yt-dlp output template (default: `%(id)s.%(ext)s`)
- `--format`: yt-dlp format string. Formats that merge video and audio need ffmpeg.
- `--video N`: download only the Nth video in the post (default: all of them)
- `--gif`: also save each video as a looping GIF, up to 480 pixels wide. This needs [ffmpeg](https://ffmpeg.org/download.html) and suits short clips, because GIFs get large.
- `--quiet`: reduce yt-dlp logging
- `--json`: print the result as JSON, with every video in `filepaths` and every GIF in `gifpaths`

Posts with several videos save one file for each, even if the link ends in `/video/1`. X serves GIFs as MP4 files, so use `--gif` to get a real GIF. Posts that need a login aren't supported.

## Tests

```sh
uv run pytest
```

## Licence

[MIT](LICENSE)
