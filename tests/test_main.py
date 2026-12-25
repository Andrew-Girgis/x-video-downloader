"""Offline tests: yt-dlp runs for real, but X's reply and the download are faked."""

import json
import subprocess

import imageio_ffmpeg
import pytest
import yt_dlp

import main

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
URL = "https://x.com/someone/status/1"


@pytest.fixture
def post(monkeypatch):
    """Return a function that sets how many videos the fake post has."""

    def video(n):
        return {
            "id": f"video{n}",
            "title": f"Clip {n} 🎄",
            "ext": "mp4",
            "url": f"https://example.invalid/{n}.mp4",
            "extractor": "fake",
            "extractor_key": "Fake",
            "webpage_url": URL,
        }

    def set_count(count):
        def extract(self, url, download=True, process=True):
            if count == 0:
                self.report_error("No video could be found in this tweet")
            if count == 1:
                info = video(1)
                return self.process_ie_result(info, download) if process else info
            entries = [video(n) for n in range(1, count + 1)]
            playlist = {"_type": "playlist", "id": "1", "title": "Post"}
            playlist |= {"entries": entries, "extractor": "fake", "webpage_url": URL}
            playlist |= {"extractor_key": "Fake"}
            return self.process_ie_result(playlist, download) if process else playlist

        monkeypatch.setattr(yt_dlp.YoutubeDL, "extract_info", extract)

    def download(self, name, info, *args, **kwargs):
        source = "testsrc=size=640x360:rate=30:duration=0.4"
        command = [FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", source, name]
        subprocess.run(command, check=True)
        return True, True

    monkeypatch.setattr(yt_dlp.YoutubeDL, "dl", download)
    return set_count


def run(capsys, tmp_path, *args):
    code = main.main([URL, "-o", str(tmp_path / "out dir"), "--json", *args])
    out = capsys.readouterr()
    return code, json.loads(out.out) if out.out else None, out.err


def names(folder):
    return sorted(p.name for p in (folder / "out dir").glob("*"))


def test_single_video(post, capsys, tmp_path):
    post(1)
    code, result, _ = run(capsys, tmp_path)
    assert code == 0
    assert names(tmp_path) == ["video1.mp4"]
    assert result["filepaths"] == [result["filepath"]]
    assert result["filepath"] == str((tmp_path / "out dir" / "video1.mp4").resolve())
    assert result["gifpaths"] == []


def test_every_video_is_reported(post, capsys, tmp_path):
    post(3)
    code, result, _ = run(capsys, tmp_path)
    assert code == 0
    assert len(result["filepaths"]) == 3
    assert names(tmp_path) == ["video1.mp4", "video2.mp4", "video3.mp4"]


@pytest.mark.parametrize(("count", "pick"), [(3, 1), (3, 2), (1, 1)])
def test_pick_one_video(post, capsys, tmp_path, count, pick):
    post(count)
    code, result, _ = run(capsys, tmp_path, "--video", str(pick))
    assert code == 0
    assert len(result["filepaths"]) == 1
    assert names(tmp_path) == [f"video{pick}.mp4"]


@pytest.mark.parametrize("count", [1, 3])
def test_pick_missing_video(post, capsys, tmp_path, count):
    post(count)
    code, result, err = run(capsys, tmp_path, "--video", "4")
    assert (code, result) == (1, None)
    assert "Video 4 was not found" in err
    assert names(tmp_path) == []


@pytest.mark.parametrize("value", ["0", "-1", "two"])
def test_bad_video_number(value):
    with pytest.raises(SystemExit) as error:
        main.main([URL, f"--video={value}"])
    assert error.value.code == 2


def test_gif(post, capsys, tmp_path, monkeypatch):
    post(2)
    monkeypatch.setattr(main, "find_ffmpeg", lambda: FFMPEG)
    code, result, _ = run(capsys, tmp_path, "--gif")
    assert code == 0
    assert names(tmp_path) == ["video1.gif", "video1.mp4", "video2.gif", "video2.mp4"]
    for path in result["gifpaths"]:
        with open(path, "rb") as file:
            data = file.read()
        assert data[:6] == b"GIF89a"
        assert int.from_bytes(data[6:8], "little") == 480
        assert b"NETSCAPE2.0\x03\x01\x00\x00" in data  # loops forever


def test_gif_without_ffmpeg_downloads_nothing(post, capsys, tmp_path, monkeypatch):
    post(1)
    monkeypatch.setattr(main.shutil, "which", lambda name: None)
    code, result, err = run(capsys, tmp_path, "--gif")
    assert (code, result) == (1, None)
    assert "needs ffmpeg" in err
    assert names(tmp_path) == []


def test_gif_conversion_error(tmp_path):
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"not a video")
    with pytest.raises(OSError, match="Could not convert"):
        main.convert_to_gif(broken, FFMPEG)
    assert not broken.with_suffix(".gif").exists()


def test_post_without_video(post, capsys, tmp_path):
    post(0)
    code, result, err = run(capsys, tmp_path)
    assert (code, result) == (1, None)
    assert "has no video" in err
