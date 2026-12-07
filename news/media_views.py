import mimetypes
import os
import re
import stat
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.utils.http import http_date

# Make sure video types resolve the same on every host.
mimetypes.add_type("video/mp4", ".mp4")
mimetypes.add_type("video/mp4", ".m4v")
mimetypes.add_type("video/quicktime", ".mov")
mimetypes.add_type("video/webm", ".webm")

CHUNK_SIZE = 64 * 1024
RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


def _resolve(path):
    root = Path(settings.MEDIA_ROOT).resolve()
    if "\x00" in path:
        raise Http404("Not found")
    full = (root / path.lstrip("/")).resolve()
    try:
        full.relative_to(root)
    except ValueError:
        raise Http404("Not found")
    if not full.is_file():
        raise Http404("Not found")
    return full


def _iter_range(fh, start, length):
    fh.seek(start)
    remaining = length
    try:
        while remaining > 0:
            data = fh.read(min(CHUNK_SIZE, remaining))
            if not data:
                break
            remaining -= len(data)
            yield data
    finally:
        fh.close()


def serve_media(request, path):
    """Serve uploaded media with HTTP Range support (iOS Safari needs 206 to play video)."""
    if request.method not in ("GET", "HEAD"):
        return HttpResponse(status=405)
    full = _resolve(path)
    st = full.stat()
    size = st.st_size
    ctype, _ = mimetypes.guess_type(str(full))
    ctype = ctype or "application/octet-stream"
    range_header = request.headers.get("Range", "").strip()

    def finish(resp):
        resp["Accept-Ranges"] = "bytes"
        resp["Last-Modified"] = http_date(st.st_mtime)
        resp["X-Content-Type-Options"] = "nosniff"
        return resp

    m = RANGE_RE.match(range_header) if range_header else None
    if m and (m.group(1) or m.group(2)):
        first, last = m.group(1), m.group(2)
        if first == "":
            # suffix range: last N bytes
            n = int(last)
            if n == 0 or size == 0:
                resp = HttpResponse(status=416)
                resp["Content-Range"] = f"bytes */{size}"
                return finish(resp)
            start, end = max(size - n, 0), size - 1
        else:
            start = int(first)
            end = int(last) if last else size - 1
            if start >= size or (last and end < start):
                resp = HttpResponse(status=416)
                resp["Content-Range"] = f"bytes */{size}"
                return finish(resp)
            end = min(end, size - 1)
        length = end - start + 1
        if request.method == "HEAD":
            resp = HttpResponse(status=206, content_type=ctype)
        else:
            resp = StreamingHttpResponse(
                _iter_range(open(full, "rb"), start, length), status=206, content_type=ctype
            )
        resp["Content-Length"] = str(length)
        resp["Content-Range"] = f"bytes {start}-{end}/{size}"
        return finish(resp)

    # No (or unparseable) Range header: plain 200, streamed by FileResponse.
    resp = FileResponse(open(full, "rb"), content_type=ctype)
    resp["Content-Length"] = str(size)
    if request.method == "HEAD":
        resp = HttpResponse(status=200, content_type=ctype)
        resp["Content-Length"] = str(size)
    return finish(resp)
