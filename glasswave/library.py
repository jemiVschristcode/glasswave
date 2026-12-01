import os
from pathlib import Path
from typing import List, Optional

from mutagen import File as MutagenFile, MutagenError
from mutagen.flac import FLAC
from mutagen.mp4 import MP4
from mutagen.id3 import ID3

from .models import Track

AUDIO_EXTENSIONS = {".mp3", ".flac", ".wav", ".ogg", ".oga", ".m4a", ".aac"}


def scan_folder(folder: str) -> List[Track]:
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(str(root))

    tracks: List[Track] = []
    for current, directories, filenames in os.walk(root):
        directories.sort(key=str.casefold)
        for filename in sorted(filenames, key=str.casefold):
            path = Path(current, filename)
            if path.suffix.casefold() not in AUDIO_EXTENSIONS:
                continue
            track = _read_track(path)
            if track is not None:
                tracks.append(track)
    return tracks


def _read_track(path: Path) -> Optional[Track]:
    try:
        audio = MutagenFile(str(path), easy=True)
        if audio is None:
            return None
        info = audio.info
        title = _first(audio, "title") or path.stem
        artist = _first(audio, "artist") or _first(audio, "albumartist") or "Artiste inconnu"
        album = _first(audio, "album") or "Album inconnu"
        return Track(
            path=str(path.resolve()),
            title=title,
            artist=artist,
            album=album,
            duration=float(getattr(info, "length", 0) or 0),
            artwork=_read_artwork(path),
        )
    except (OSError, ValueError, TypeError, MutagenError):
        return None


def _first(tags: object, key: str) -> str:
    try:
        value = tags[key]  # type: ignore[index]
    except (KeyError, TypeError):
        return ""
    if isinstance(value, (list, tuple)):
        return str(value[0]).strip() if value else ""
    return str(value).strip()


def _read_artwork(path: Path) -> Optional[bytes]:
    try:
        suffix = path.suffix.casefold()
        if suffix == ".flac":
            audio = FLAC(path)
            return audio.pictures[0].data if audio.pictures else None
        if suffix == ".mp3":
            tags = ID3(path)
            return next((frame.data for frame in tags.getall("APIC") if frame.data), None)
        if suffix in {".m4a", ".aac"}:
            audio = MP4(path)
            covers = audio.tags.get("covr", []) if audio.tags else []
            return bytes(covers[0]) if covers else None
    except (OSError, ValueError, TypeError, KeyError, MutagenError):
        return None
    return None
