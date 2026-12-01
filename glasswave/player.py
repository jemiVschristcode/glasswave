import random
from typing import List, Optional

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from .models import Track


class AudioPlayer(QObject):
    track_changed = Signal(object)
    position_changed = Signal(int)
    duration_changed = Signal(int)
    playback_changed = Signal(bool)
    error_occurred = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.audio = QAudioOutput(self)
        self.media = QMediaPlayer(self)
        self.media.setAudioOutput(self.audio)
        self.tracks: List[Track] = []
        self.index = -1
        self.shuffle = False
        self.repeat = "off"
        self.media.positionChanged.connect(self.position_changed)
        self.media.durationChanged.connect(self.duration_changed)
        self.media.playbackStateChanged.connect(
            lambda state: self.playback_changed.emit(state == QMediaPlayer.PlaybackState.PlayingState)
        )
        self.media.mediaStatusChanged.connect(self._media_status_changed)
        self.media.errorOccurred.connect(
            lambda _error, message: self.error_occurred.emit(message or "Lecture audio impossible.")
        )

    @property
    def current_track(self) -> Optional[Track]:
        return self.tracks[self.index] if 0 <= self.index < len(self.tracks) else None

    def set_tracks(self, tracks: List[Track]) -> None:
        current_path = self.current_track.path if self.current_track else None
        self.tracks = list(tracks)
        self.index = next(
            (i for i, track in enumerate(self.tracks) if track.path == current_path), -1
        )
        if self.index == -1:
            self.media.stop()
            self.track_changed.emit(None)

    def play_index(self, index: int) -> None:
        if not self.tracks:
            return
        self.index = index % len(self.tracks)
        track = self.tracks[self.index]
        self.media.setSource(QUrl.fromLocalFile(track.path))
        self.media.play()
        self.track_changed.emit(track)

    def toggle_playback(self) -> None:
        if self.media.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.media.pause()
        elif self.current_track:
            self.media.play()
        elif self.tracks:
            self.play_index(0)

    def next(self) -> None:
        if not self.tracks:
            return
        if self.shuffle and len(self.tracks) > 1:
            candidates = [i for i in range(len(self.tracks)) if i != self.index]
            self.play_index(random.choice(candidates))
        elif self.index + 1 < len(self.tracks):
            self.play_index(self.index + 1)
        elif self.repeat == "all":
            self.play_index(0)
        else:
            self.media.stop()

    def previous(self) -> None:
        if not self.tracks:
            return
        if self.media.position() > 3000:
            self.media.setPosition(0)
        elif self.index > 0:
            self.play_index(self.index - 1)
        elif self.repeat == "all":
            self.play_index(len(self.tracks) - 1)
        else:
            self.media.setPosition(0)

    def seek(self, position: int) -> None:
        self.media.setPosition(position)

    def set_volume(self, value: int) -> None:
        self.audio.setVolume(max(0, min(100, value)) / 100)

    def _media_status_changed(self, status: QMediaPlayer.MediaStatus) -> None:
        if status != QMediaPlayer.MediaStatus.EndOfMedia:
            return
        if self.repeat == "one" and self.current_track:
            self.media.setPosition(0)
            self.media.play()
        else:
            self.next()
