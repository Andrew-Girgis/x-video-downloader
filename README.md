
# x-video-downloader

Simple terminal-friendly wrapper around `yt-dlp`.

## Run without installing

```powershell
python .\main.py "https://x.com/<user>/status/<id>" -o .\downloads
```

Print metadata as JSON:

```powershell
python .\main.py "https://x.com/<user>/status/<id>" --json
```

## Install as a command (editable)

```powershell
pip install -e .
x-video-downloader "https://x.com/<user>/status/<id>" -o .\downloads
```

## Options

- `-o/--output-dir`: output folder (default: `./downloads`)
- `--filename-template`: yt-dlp output template (default: `%(id)s.%(ext)s`)
- `--format`: yt-dlp format string
- `--quiet`: reduce yt-dlp logging
- `--json`: print result metadata
