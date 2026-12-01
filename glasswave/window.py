import random
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
    QFileDialog, QSlider, QVBoxLayout, QWidget,
)

from .database import LibraryDatabase
from .library import scan_folder
from .models import Track
from .player import AudioPlayer
from .theme import APP_STYLE


def format_time(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 60}:{total % 60:02d}"


class MainWindow(QMainWindow):
    def __init__(self, database: LibraryDatabase) -> None:
        super().__init__()
        self.database = database
        self.player = AudioPlayer()
        self.tracks: List[Track] = []
        self.favorites_only = False
        self._seeking = False
        self._drag_offset = None
        self.setWindowTitle("Glasswave")
        self.setMinimumSize(980, 680)
        self.resize(1180, 780)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(APP_STYLE)
        self._build_ui()
        self._connect_player()
        self._install_shortcuts()
        self._load_library()

    def _build_ui(self) -> None:
        outer = QWidget()
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(12, 12, 12, 12)
        self.surface = QFrame()
        self.surface.setObjectName("surface")
        surface_layout = QVBoxLayout(self.surface)
        surface_layout.setContentsMargins(18, 18, 18, 18)
        surface_layout.setSpacing(14)

        title_bar = QWidget()
        title_bar.installEventFilter(self)
        top = QHBoxLayout(title_bar)
        top.setContentsMargins(0, 0, 0, 0)
        title = QLabel("GLASSWAVE")
        title.setObjectName("eyebrow")
        title.installEventFilter(self)
        top.addWidget(title)
        top.addStretch()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechercher dans votre bibliothèque")
        self.search.setMaximumWidth(360)
        self.search.textChanged.connect(self._render_tracks)
        top.addWidget(self.search)
        close_button = self._button("×", "icon")
        close_button.clicked.connect(self.close)
        top.addWidget(close_button)
        surface_layout.addWidget(title_bar)

        content = QHBoxLayout()
        content.setSpacing(14)
        content.addWidget(self._build_rail())
        content.addWidget(self._build_sidebar())

        main_panel = QVBoxLayout()
        main_panel.setSpacing(12)
        main_panel.addWidget(self._build_artist_header())
        tracks_title = QHBoxLayout()
        heading = QLabel("Popular")
        heading.setStyleSheet("font-size: 20px; font-weight: 700;")
        tracks_title.addWidget(heading)
        tracks_title.addStretch()
        self.count_label = QLabel("0 morceaux")
        self.count_label.setObjectName("muted")
        tracks_title.addWidget(self.count_label)
        main_panel.addLayout(tracks_title)
        self.track_list = QListWidget()
        self.track_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.track_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.track_list.itemDoubleClicked.connect(self._play_item)
        main_panel.addWidget(self.track_list, 1)
        content.addLayout(main_panel, 1)
        surface_layout.addLayout(content, 1)
        surface_layout.addWidget(self._build_dock(), 0, Qt.AlignmentFlag.AlignHCenter)
        outer_layout.addWidget(self.surface)
        self.setCentralWidget(outer)

    def _build_rail(self) -> QWidget:
        rail = QFrame()
        rail.setObjectName("sidebar")
        rail.setFixedWidth(54)
        layout = QVBoxLayout(rail)
        layout.setContentsMargins(6, 12, 6, 12)
        layout.setSpacing(10)
        for glyph, tooltip in [("⌂", "Bibliothèque"), ("♫", "Morceaux"), ("♡", "Favoris")]:
            button = self._button(glyph, "icon")
            button.setToolTip(tooltip)
            button.clicked.connect(lambda _checked=False, name=tooltip: self._select_view(name))
            layout.addWidget(button)
        layout.addStretch()
        return rail

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(175)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 14, 12, 14)
        layout.setSpacing(7)
        label = QLabel("DÉCOUVRIR")
        label.setObjectName("eyebrow")
        layout.addWidget(label)
        self.nav_buttons = {}
        for item in ["Popular", "Discography", "Featuring", "Fans also like", "Appears on"]:
            button = self._button(item, "nav")
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, name=item: self._select_view(name))
            layout.addWidget(button)
            self.nav_buttons[item] = button
        self.nav_buttons["Popular"].setChecked(True)
        layout.addStretch()
        add_folder = self._button("＋  Choisir un dossier")
        add_folder.clicked.connect(self._choose_folder)
        layout.addWidget(add_folder)
        scan = self._button("↻  Rescanner")
        scan.clicked.connect(self._rescan)
        layout.addWidget(scan)
        return sidebar

    def _build_artist_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("sidebar")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(22, 18, 18, 18)
        info = QVBoxLayout()
        eyebrow = QLabel("VOTRE COLLECTION  ·  ARTISTE")
        eyebrow.setObjectName("eyebrow")
        info.addWidget(eyebrow)
        artist = QLabel("Local sounds  ✓")
        artist.setStyleSheet("font-size: 28px; font-weight: 800;")
        info.addWidget(artist)
        detail = QLabel("Votre musique, rassemblée au même endroit")
        detail.setObjectName("muted")
        info.addWidget(detail)
        info.addSpacing(8)
        actions = QHBoxLayout()
        play = self._button("▶  Play", "primary")
        play.clicked.connect(self._play_all)
        actions.addWidget(play)
        follow = self._button("♡  Follow")
        follow.clicked.connect(lambda: self._status("Collection locale"))
        actions.addWidget(follow)
        radio = self._button("◉  Radio")
        radio.clicked.connect(self._play_random)
        actions.addWidget(radio)
        share = self._button("↗")
        share.setToolTip("Copier le chemin de la bibliothèque")
        share.clicked.connect(self._share_library)
        actions.addWidget(share)
        info.addLayout(actions)
        layout.addLayout(info, 1)
        art = QLabel()
        art.setFixedSize(145, 130)
        art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        art.setStyleSheet(
            "border-radius:20px; background:qlineargradient(x1:0,y1:1,x2:1,y2:0,"
            "stop:0 #175c58,stop:0.55 #31847a,stop:1 #c0dc9b);"
            "font-size:45px;font-weight:800;color:rgba(255,255,255,210);"
        )
        art.setText("♫")
        layout.addWidget(art)
        return header

    def _build_dock(self) -> QWidget:
        dock = QFrame()
        dock.setObjectName("dock")
        dock.setMinimumHeight(82)
        dock.setMaximumWidth(900)
        layout = QHBoxLayout(dock)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(12)
        self.cover = QLabel("♫")
        self.cover.setFixedSize(54, 54)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setStyleSheet(
            "border-radius:12px;background:rgba(113,237,170,35);font-size:23px;"
        )
        layout.addWidget(self.cover)
        metadata = QVBoxLayout()
        self.now_title = QLabel("Choisissez un morceau")
        self.now_title.setStyleSheet("font-weight:700;")
        self.now_artist = QLabel("Glasswave")
        self.now_artist.setObjectName("muted")
        metadata.addWidget(self.now_title)
        metadata.addWidget(self.now_artist)
        metadata.setSpacing(2)
        layout.addLayout(metadata, 1)
        self.shuffle_button = self._button("⤨", "icon")
        self.shuffle_button.setToolTip("Aléatoire")
        self.shuffle_button.setCheckable(True)
        self.shuffle_button.toggled.connect(self._toggle_shuffle)
        layout.addWidget(self.shuffle_button)
        controls = QVBoxLayout()
        buttons = QHBoxLayout()
        previous = self._button("⏮", "icon")
        previous.clicked.connect(self.player.previous)
        self.play_button = self._button("▶", "icon")
        self.play_button.setStyleSheet("font-size:18px;")
        self.play_button.clicked.connect(self.player.toggle_playback)
        following = self._button("⏭", "icon")
        following.clicked.connect(self.player.next)
        buttons.addStretch()
        buttons.addWidget(previous)
        buttons.addWidget(self.play_button)
        buttons.addWidget(following)
        buttons.addStretch()
        progress = QHBoxLayout()
        self.elapsed = QLabel("0:00")
        self.elapsed.setObjectName("muted")
        self.progress = QSlider(Qt.Orientation.Horizontal)
        self.progress.setRange(0, 0)
        self.progress.sliderPressed.connect(lambda: setattr(self, "_seeking", True))
        self.progress.sliderReleased.connect(self._seek)
        self.total = QLabel("0:00")
        self.total.setObjectName("muted")
        progress.addWidget(self.elapsed)
        progress.addWidget(self.progress, 1)
        progress.addWidget(self.total)
        controls.addLayout(buttons)
        controls.addLayout(progress)
        controls.setSpacing(1)
        layout.addLayout(controls, 2)
        self.volume_button = self._button("🔊", "icon")
        self.volume_button.setToolTip("Muet")
        self.volume_button.setCheckable(True)
        self.volume_button.toggled.connect(self._toggle_mute)
        layout.addWidget(self.volume_button)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(75)
        self.volume.setFixedWidth(90)
        self.volume.valueChanged.connect(self.player.set_volume)
        layout.addWidget(self.volume)
        self.repeat_button = self._button("↻", "icon")
        self.repeat_button.setToolTip("Répétition : désactivée")
        self.repeat_button.clicked.connect(self._cycle_repeat)
        layout.addWidget(self.repeat_button)
        self.player.set_volume(75)
        return dock

    @staticmethod
    def _button(text: str, object_name: str = "") -> QPushButton:
        button = QPushButton(text)
        if object_name:
            button.setObjectName(object_name)
        return button

    def _connect_player(self) -> None:
        self.player.track_changed.connect(self._on_track_changed)
        self.player.position_changed.connect(self._on_position)
        self.player.duration_changed.connect(self._on_duration)
        self.player.playback_changed.connect(
            lambda playing: self.play_button.setText("⏸" if playing else "▶")
        )
        self.player.error_occurred.connect(
            lambda message: self.statusBar().showMessage(f"Erreur audio : {message}", 8000)
        )

    def _install_shortcuts(self) -> None:
        bindings = [
            (QKeySequence(Qt.Key.Key_Space), self.player.toggle_playback),
            (QKeySequence("Ctrl+O"), self._choose_folder),
            (QKeySequence("Ctrl+R"), self._rescan),
            (QKeySequence(Qt.Key.Key_Right), self.player.next),
            (QKeySequence(Qt.Key.Key_Left), self.player.previous),
            (QKeySequence(Qt.Key.Key_Escape), self.close),
        ]
        for sequence, callback in bindings:
            shortcut = QShortcut(sequence, self)
            shortcut.activated.connect(callback)

    def _load_library(self) -> None:
        folder = self.database.setting("music_folder")
        if folder and Path(folder).is_dir():
            self._rescan()
        else:
            QTimer.singleShot(250, self._choose_folder)

    def _choose_folder(self) -> None:
        current = self.database.setting("music_folder") or str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Choisir le dossier musical", current)
        if not folder:
            if not self.tracks:
                self._status("Choisissez un dossier musical depuis le bouton de la barre latérale.")
            return
        self.database.set_setting("music_folder", folder)
        self._rescan()

    def _rescan(self) -> None:
        folder = self.database.setting("music_folder")
        if not folder or not Path(folder).is_dir():
            self._choose_folder()
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            scanned = scan_folder(folder)
            self.database.replace_tracks(scanned)
            self.tracks = self.database.tracks()
            self.player.set_tracks(self.tracks)
            self._render_tracks()
            self._status(f"{len(self.tracks)} morceaux indexés")
        except (OSError, PermissionError) as error:
            QMessageBox.critical(self, "Scan impossible", str(error))
        finally:
            QApplication.restoreOverrideCursor()

    def _render_tracks(self, *_args: object) -> None:
        self.track_list.clear()
        query = self.search.text().casefold().strip()
        filtered = [
            track for track in self.tracks
            if (not self.favorites_only or track.favorite)
            and query in f"{track.title} {track.artist} {track.album}".casefold()
        ]
        self.count_label.setText(f"{len(filtered)} morceaux")
        for number, track in enumerate(filtered, start=1):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, track.path)
            item.setSizeHint(self.track_list.sizeHintForRow(0) if self.track_list.count() else self._row_size())
            self.track_list.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(7, 4, 7, 4)
            row_layout.setSpacing(10)
            cover = self._cover_label(track, 42)
            row_layout.addWidget(cover)
            number_label = QLabel(f"{number:02d}")
            number_label.setObjectName("muted")
            number_label.setFixedWidth(25)
            row_layout.addWidget(number_label)
            labels = QVBoxLayout()
            title = QLabel(track.title)
            title.setStyleSheet("font-weight:600;")
            artist = QLabel(f"{track.display_artist}  ·  {track.album}")
            artist.setObjectName("muted")
            labels.addWidget(title)
            labels.addWidget(artist)
            labels.setSpacing(1)
            row_layout.addLayout(labels, 1)
            duration = QLabel(format_time(track.duration))
            duration.setObjectName("muted")
            row_layout.addWidget(duration)
            favorite = self._button("♥" if track.favorite else "♡", "icon")
            favorite.setStyleSheet(
                "color:#71edaa;font-size:17px;" if track.favorite else "color:#b7c0c6;font-size:17px;"
            )
            favorite.clicked.connect(lambda _checked=False, path=track.path: self._toggle_favorite(path))
            row_layout.addWidget(favorite)
            self.track_list.setItemWidget(item, row)

    @staticmethod
    def _row_size():
        from PySide6.QtCore import QSize
        return QSize(500, 60)

    def _cover_label(self, track: Track, size: int) -> QLabel:
        label = QLabel()
        label.setFixedSize(size, size)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if track.artwork:
            pixmap = QPixmap()
            if pixmap.loadFromData(track.artwork):
                label.setPixmap(pixmap.scaled(
                    size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                ))
                label.setStyleSheet("border-radius:10px;")
                return label
        label.setText((track.title[:1] or "♫").upper())
        hue = sum(track.artist.encode("utf-8")) % 360
        label.setStyleSheet(
            f"border-radius:10px;background:hsl({hue},45%,35%);font-weight:700;font-size:18px;"
        )
        return label

    def _play_item(self, item: QListWidgetItem) -> None:
        path = item.data(Qt.ItemDataRole.UserRole)
        index = next((i for i, track in enumerate(self.tracks) if track.path == path), -1)
        if index >= 0:
            self.player.play_index(index)

    def _play_all(self) -> None:
        if self.tracks:
            self.player.play_index(0)
        else:
            self._status("La bibliothèque est vide. Choisissez un dossier audio.")

    def _play_random(self) -> None:
        if self.tracks:
            self.player.play_index(random.randrange(len(self.tracks)))

    def _on_track_changed(self, track: Optional[Track]) -> None:
        if track is None:
            self.now_title.setText("Choisissez un morceau")
            self.now_artist.setText("Glasswave")
            self.cover.setPixmap(QPixmap())
            self.cover.setText("♫")
            return
        self.now_title.setText(track.title)
        self.now_artist.setText(track.display_artist)
        if track.artwork:
            pixmap = QPixmap()
            if pixmap.loadFromData(track.artwork):
                self.cover.setPixmap(pixmap.scaled(
                    54, 54, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                ))
                self.cover.setText("")
                return
        self.cover.setPixmap(QPixmap())
        self.cover.setText((track.title[:1] or "♫").upper())

    def _on_position(self, position: int) -> None:
        if not self._seeking:
            self.progress.setValue(position)
        self.elapsed.setText(format_time(position / 1000))

    def _on_duration(self, duration: int) -> None:
        self.progress.setRange(0, duration)
        self.total.setText(format_time(duration / 1000))

    def _seek(self) -> None:
        self.player.seek(self.progress.value())
        self._seeking = False

    def _toggle_favorite(self, path: str) -> None:
        track = next((track for track in self.tracks if track.path == path), None)
        if track is None:
            return
        track.favorite = not track.favorite
        self.database.set_favorite(path, track.favorite)
        self._render_tracks()

    def _select_view(self, name: str) -> None:
        if name == "Favoris":
            self.favorites_only = True
            self.search.setText("")
            self._show_tracks(favorites_only=True)
            return
        self.favorites_only = False
        if name in self.nav_buttons:
            self.nav_buttons[name].setChecked(True)
        self._show_tracks()

    def _show_tracks(self, favorites_only: bool = False) -> None:
        if favorites_only:
            self.favorites_only = True
        self._render_tracks()

    def _toggle_shuffle(self, enabled: bool) -> None:
        self.player.shuffle = enabled
        self.shuffle_button.setStyleSheet("color:#71edaa;" if enabled else "")

    def _cycle_repeat(self) -> None:
        modes = ["off", "all", "one"]
        self.player.repeat = modes[(modes.index(self.player.repeat) + 1) % len(modes)]
        label = {"off": "désactivée", "all": "liste", "one": "piste"}[self.player.repeat]
        self.repeat_button.setToolTip(f"Répétition : {label}")
        self.repeat_button.setStyleSheet("color:#71edaa;" if self.player.repeat != "off" else "")
        self.repeat_button.setText("↻¹" if self.player.repeat == "one" else "↻")

    def _toggle_mute(self, muted: bool) -> None:
        self.volume.setEnabled(not muted)
        self.player.set_volume(0 if muted else self.volume.value())
        self.volume_button.setText("🔇" if muted else "🔊")

    def _share_library(self) -> None:
        folder = self.database.setting("music_folder")
        if folder:
            QApplication.clipboard().setText(folder)
            self._status(f"Chemin copié : {folder}")

    def _status(self, message: str) -> None:
        self.statusBar().showMessage(message, 5000)

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            window_handle = self.windowHandle()
            if window_handle and window_handle.startSystemMove():
                return True
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            return True
        if event.type() == QEvent.Type.MouseMove and self._drag_offset is not None:
            if event.buttons() & Qt.MouseButton.LeftButton:
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True
        if event.type() == QEvent.Type.MouseButtonRelease:
            self._drag_offset = None
        return super().eventFilter(watched, event)
