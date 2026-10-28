import shutil
import tempfile
import threading
import time
from pathlib import Path

from core.media import get_formats, MediaDownloader

TEST_SHORT_URL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
TEST_LONG_URL = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"


def test_formats():
    print("test_formats:")
    try:
        result = get_formats(TEST_SHORT_URL)
        assert "formats" in result and len(result["formats"]) > 0
        assert result["title"]
        print(f"  title: {result['title']}")
        print(f"  formats: {len(result['formats'])}")
        for f in result["formats"][:3]:
            print(f"    {f['id']} {f['ext']} {f['resolution']} {f['filesize']}")
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {type(e).__name__}: {e}")


def test_download_progress():
    print("test_download_progress:")
    if shutil.which("ffmpeg") is None:
        print("  SKIPPED: ffmpeg not on PATH")
        return
    tmpdir = tempfile.mkdtemp()
    got = []
    dl = MediaDownloader(tmpdir, progress_cb=lambda d, t: got.append((d, t)))
    try:
        path = dl.download(TEST_SHORT_URL, format_id="best[ext=mp4]/best")
        assert Path(path).exists(), f"missing: {path}"
        assert len(got) > 0, "no progress events"
        size = Path(path).stat().st_size
        print(f"  path: {path}")
        print(f"  size: {size} bytes")
        print(f"  progress events: {len(got)}")
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {type(e).__name__}: {e}")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def test_cancel():
    print("test_cancel:")
    if shutil.which("ffmpeg") is None:
        print("  SKIPPED: ffmpeg not on PATH")
        return
    tmpdir = tempfile.mkdtemp()
    dl = MediaDownloader(tmpdir)
    exc_holder = []

    def runner():
        try:
            dl.download(TEST_LONG_URL, format_id="best[ext=mp4]/best")
        except Exception as e:
            exc_holder.append(e)

    t = threading.Thread(target=runner, daemon=True)
    t.start()
    time.sleep(3)
    dl.cancel()
    t.join(timeout=20)
    shutil.rmtree(tmpdir, ignore_errors=True)
    if not exc_holder:
        print("  FAILED: no exception raised after cancel")
        return
    e = exc_holder[0]
    name = type(e).__name__
    if "cancel" in str(e).lower() or "cancel" in name.lower():
        print(f"  PASSED: {name}")
    else:
        print(f"  FAILED: unexpected exception {name}: {e}")


def main():
    test_formats()
    test_download_progress()
    test_cancel()


if __name__ == "__main__":
    main()
