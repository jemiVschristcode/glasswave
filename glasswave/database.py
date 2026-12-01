import os
import sqlite3
from pathlib import Path
from typing import List, Optional

from .models import Track


class LibraryDatabase:
    def __init__(self) -> None:
        data_dir = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
        app_dir = data_dir / "glasswave"
        app_dir.mkdir(parents=True, exist_ok=True)
        self.path = app_dir / "library.sqlite3"
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(str(self.path))
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS tracks (
                    path TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    artist TEXT NOT NULL,
                    album TEXT NOT NULL,
                    duration REAL NOT NULL DEFAULT 0,
                    favorite INTEGER NOT NULL DEFAULT 0,
                    artwork BLOB
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )"""
            )

    def setting(self, key: str) -> Optional[str]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value FROM settings WHERE key = ?", (key,)
            ).fetchone()
        return str(row["value"]) if row else None

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO settings(key, value) VALUES(?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                (key, value),
            )

    def replace_tracks(self, tracks: List[Track]) -> None:
        with self._connect() as connection:
            connection.execute("CREATE TEMP TABLE scanned_paths(path TEXT PRIMARY KEY)")
            for track in tracks:
                connection.execute(
                    """INSERT INTO tracks(path, title, artist, album, duration, artwork)
                       VALUES(?, ?, ?, ?, ?, ?)
                       ON CONFLICT(path) DO UPDATE SET
                         title=excluded.title, artist=excluded.artist,
                         album=excluded.album, duration=excluded.duration,
                         artwork=excluded.artwork""",
                    (
                        track.path, track.title, track.artist, track.album,
                        track.duration, track.artwork,
                    ),
                )
                connection.execute(
                    "INSERT OR IGNORE INTO scanned_paths(path) VALUES(?)",
                    (track.path,),
                )
            connection.execute(
                "DELETE FROM tracks WHERE path NOT IN (SELECT path FROM scanned_paths)"
            )

    def tracks(self) -> List[Track]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT path, title, artist, album, duration, favorite, artwork
                   FROM tracks ORDER BY artist COLLATE NOCASE, album COLLATE NOCASE,
                   title COLLATE NOCASE"""
            ).fetchall()
        return [
            Track(
                path=row["path"], title=row["title"], artist=row["artist"],
                album=row["album"], duration=row["duration"],
                favorite=bool(row["favorite"]), artwork=row["artwork"],
            )
            for row in rows
        ]

    def set_favorite(self, path: str, favorite: bool) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE tracks SET favorite = ? WHERE path = ?",
                (int(favorite), path),
            )
