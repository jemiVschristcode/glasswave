from dataclasses import dataclass
from typing import Optional


@dataclass
class Track:
    path: str
    title: str
    artist: str
    album: str
    duration: float
    favorite: bool = False
    artwork: Optional[bytes] = None

    @property
    def display_artist(self) -> str:
        return self.artist or "Artiste inconnu"
