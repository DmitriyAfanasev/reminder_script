import os
import sys
import socket

import atexit
from datetime import datetime, timedelta
from pathlib import Path
from socket import socket as socket_type, error as SocketError
from typing import ClassVar, cast

import psutil
from PySide6.QtCore import Qt, QTimer, QSettings, QUrl, QSize, QPoint
from PySide6.QtGui import QIcon, QAction, QCloseEvent
from PySide6.QtWidgets import (
    QMainWindow,
    QLabel,
    QWidget,
    QVBoxLayout,
    QPushButton,
    QCheckBox,
    QSlider,
    QSystemTrayIcon,
    QMenu,
    QHBoxLayout,
    QSpacerItem,
    QSpinBox,
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from focus_spinbox import FocusSpinBox
from reminder_dialog import ReminderDialog
from title_bar import TitleBar

BASEDIR = Path(__file__).resolve().parent


class ReminderApp(QMainWindow):
    """Главное окно приложения напоминаний о разминке."""

    SOCKET_PATH: ClassVar[str] = "/tmp/reminder_socket"

    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("xAI", "ReminderApp")
        self.reminder_interval: int = int(
            cast(int, self.settings.value("interval", 60))
        )
        self.play_sound = self._get_bool_setting("play_sound")
        self.auto_dismiss = self._get_bool_setting("auto_dismiss")
        self.running = False
        self.is_fullscreen = False
        self.start_time = datetime.now()
        self.last_time = datetime.now()

        self.sound: QMediaPlayer
        self.audio_output: QAudioOutput

        self.title_bar: TitleBar
        self.interval_slider: QSlider
        self.interval_spin: FocusSpinBox
        self.sound_check: QCheckBox
        self.auto_dismiss_check: QCheckBox
        self.start_button: QPushButton
        self.stop_button: QPushButton

        self.tray_icon: QSystemTrayIcon
        self.tray_menu: QMenu
        self.show_action: QAction
        self.status_action: QAction
        self.time_action: QAction
        self.remaining_action: QAction
        self.toggle_action: QAction
        self.quit_action: QAction

        self.timer: QTimer
        self.menu_update_timer: QTimer
        self.time_update_timer: QTimer

        self.server_socket: socket_type

        self.icon_path = str(BASEDIR / "icons/icon.png")

        self.setWindowTitle("Напоминание о разминке")
        self.setWindowIcon(QIcon(self.icon_path))
        self.setWindowFlags(Qt.Window | Qt.CustomizeWindowHint)
        self.setMinimumSize(500, 850)

        self._setup_ui()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.show_reminder)
        self.time_update_timer = QTimer(self)
        self.time_update_timer.timeout.connect(self._update_time)
        self.time_update_timer.start(100)
        self._setup_tray()
        self.tray_icon.show()
        self._setup_socket()
        QTimer.singleShot(200, self._init_sound)
        self.normal_size: QSize
        self.normal_pos: QPoint

    def _get_bool_setting(self, key: str, default: bool = False) -> bool:
        """Преобразует значение QSettings в bool."""
        value = self.settings.value(key, int(default))
        return str(value).lower() in {"true", "1", "yes"}

    @classmethod
    def _load_styles(
        cls,
        widget: QWidget,
        style_path: Path = BASEDIR / "styles.qss",
    ) -> None:
        """Загружает стили из файла."""
        with open(style_path, "r", encoding="utf-8") as f:
            widget.setStyleSheet(f.read())

    def _setup_ui(self) -> None:
        """Настраивает основной интерфейс приложения такие как:
        - Создание элементов управления (интервал, чекбоксы, кнопки)
        - Установка стилей
        - Подключение слотов и сигналов
        """
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.title_bar = TitleBar(self)
        main_layout.addWidget(self.title_bar)
        main_layout.addWidget(self._build_content())
        container = QWidget()
        container.setObjectName("container")
        self._load_styles(container)
        container.setLayout(main_layout)
        self.setCentralWidget(container)

    def _build_content(self) -> QWidget:
        """Создаёт содержимое главного окна.

        :return QWidget: Контейнер с интерфейсом.
        """
        content = QWidget()
        content.setObjectName("content")
        layout = QVBoxLayout(content)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(16)
        title_label = QLabel("Напоминание о разминке", self)
        title_label.setObjectName("titleLabel")
        layout.addWidget(title_label)
        layout.addItem(QSpacerItem(20, 20))
        layout.addWidget(self._create_interval_controls())
        layout.addItem(QSpacerItem(20, 20))
        layout.addWidget(self._create_checkboxes())
        layout.addItem(QSpacerItem(20, 20))
        layout.addWidget(self._create_buttons())
        layout.addStretch()
        return content

    def _create_interval_controls(self) -> QWidget:
        """Создаёт элементы управления для настройки интервала.

        :return QWidget: Контейнер с ползунком, полем ввода и кнопками.
        """
        wrapper = QWidget()
        v = QVBoxLayout(wrapper)
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(12)

        label = QLabel("Интервал напоминаний:", self)
        label.setObjectName("intervalLabel")
        v.addWidget(label)

        self.interval_slider = QSlider(Qt.Horizontal, self)
        self.interval_slider.setRange(1, 1440)
        self.interval_slider.setValue(self.reminder_interval)
        self.interval_slider.valueChanged.connect(self._on_slider_change)
        self.interval_slider.sliderReleased.connect(self._save_interval)
        v.addWidget(self.interval_slider)

        spin_wrapper = QWidget()
        spin_layout = QHBoxLayout(spin_wrapper)
        spin_layout.setContentsMargins(0, 0, 0, 0)
        spin_layout.setSpacing(6)
        spin_layout.setAlignment(Qt.AlignCenter)

        self.interval_spin = FocusSpinBox(self)
        self.interval_spin.setRange(1, 1440)
        self.interval_spin.setValue(self.reminder_interval)
        self.interval_spin.valueChanged.connect(self._on_spin_change)
        self.interval_spin.setButtonSymbols(QSpinBox.NoButtons)
        self.interval_spin.setFixedHeight(44)
        spin_layout.addWidget(self.interval_spin)

        minutes_label = QLabel("мин.", self)
        minutes_label.setStyleSheet("font-size: 15px; color: #34495e;")
        spin_layout.addWidget(minutes_label)

        buttons_wrapper = QWidget()
        buttons_layout = QVBoxLayout(buttons_wrapper)
        buttons_layout.setContentsMargins(0, 0, 0, 0)

        plus_button = QPushButton("+", self)
        plus_button.setFixedSize(36, 20)
        plus_button.setStyleSheet(
            """
            QPushButton {
                font-size: 16px;
                font-weight: bold;
                background-color: #3498db;
                color: white;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """
        )
        plus_button.clicked.connect(lambda: self.interval_spin.stepUp())
        buttons_layout.addWidget(plus_button)

        minus_button = QPushButton("−", self)
        minus_button.setFixedSize(36, 20)
        minus_button.setStyleSheet(
            """
            QPushButton {
                font-size: 16px;
                font-weight: bold;
                background-color: #3498db;
                color: white;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """
        )
        minus_button.clicked.connect(lambda: self.interval_spin.stepDown())
        buttons_layout.addWidget(minus_button)

        spin_layout.addWidget(buttons_wrapper)
        v.addWidget(spin_wrapper)
        return wrapper

    def _create_checkboxes(self) -> QWidget:
        """Создаёт флажки для включения звука и авто-закрытия.

        :return QWidget: Контейнер с чекбоксами
        """
        wrapper = QWidget()
        v = QVBoxLayout(wrapper)
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(12)
        self.sound_check = QCheckBox("Включить звук уведомления", self)
        self.sound_check.setChecked(self.play_sound)
        self.sound_check.stateChanged.connect(self._toggle_sound)
        v.addWidget(self.sound_check)
        self.auto_dismiss_check = QCheckBox("Автоматическое закрытие", self)
        self.auto_dismiss_check.setChecked(self.auto_dismiss)
        self.auto_dismiss_check.stateChanged.connect(self._toggle_auto_dismiss)
        v.addWidget(self.auto_dismiss_check)
        return wrapper

    def _create_buttons(self) -> QWidget:
        """Создаёт кнопки запуска и остановки напоминаний.

        :return QWidget: Контейнер с кнопками.
        """
        wrapper = QWidget()
        v = QVBoxLayout(wrapper)
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(12)
        self.start_button = QPushButton("Запустить напоминания", self)
        self.start_button.setObjectName("startButton")
        self.start_button.clicked.connect(self.start_reminders)
        v.addWidget(self.start_button)
        self.stop_button = QPushButton("Остановить напоминания", self)
        self.stop_button.setObjectName("stopButton")
        self.stop_button.clicked.connect(self.stop_reminders)
        self.stop_button.setEnabled(False)
        v.addWidget(self.stop_button)
        return wrapper

    def _init_sound(self, sound_path=str(BASEDIR / "notification.wav")) -> None:
        """Инициализирует звуковое уведомление.

        :param sound_path: Путь до файла звукового-уведомления.
        """
        self.sound = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.sound.setAudioOutput(self.audio_output)
        self.sound.setSource(QUrl.fromLocalFile(sound_path))
        self.audio_output.setVolume(0.8)

    def _update_time(self) -> None:
        """Обновляет время последнего запуска напоминалки в меню трея."""
        self.last_time = datetime.now()

    def _on_slider_change(self) -> None:
        """Обновляет значение интервала при изменении ползунка."""
        self.reminder_interval = self.interval_slider.value()
        self.interval_spin.blockSignals(True)
        self.interval_spin.setValue(self.reminder_interval)
        self.interval_spin.blockSignals(False)

    def _on_spin_change(self) -> None:
        """Обновляет значение интервала при изменении поля ввода."""
        self.reminder_interval = self.interval_spin.value()
        self.interval_slider.blockSignals(True)
        self.interval_slider.setValue(self.reminder_interval)
        self.interval_slider.blockSignals(False)

    def _save_interval(self) -> None:
        """Сохраняет интервал в настройки и перезапускает таймер."""
        self.settings.setValue("interval", self.reminder_interval)
        if self.running:
            self.timer.stop()
            self.start_time = datetime.now()
            self.timer.start(self.reminder_interval * 60000)

    def _toggle_sound(self) -> None:
        """Переключает настройку звука и сохраняет её."""
        self.play_sound = self.sound_check.isChecked()
        self.settings.setValue("play_sound", int(self.play_sound))

    def _toggle_auto_dismiss(self) -> None:
        """Переключает настройку авто-закрытия и сохраняет её."""
        self.auto_dismiss = self.auto_dismiss_check.isChecked()
        self.settings.setValue("auto_dismiss", int(self.auto_dismiss))

    def _setup_tray(self) -> None:
        """Настраивает системный трей и его меню."""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon(self.icon_path))
        self.tray_icon.setToolTip("Напоминание о разминке")
        self.tray_menu = QMenu()
        self._load_styles(self.tray_menu)
        self.show_action = self.tray_menu.addAction("Показать окно")
        self.show_action.triggered.connect(self.show_window)
        self.status_action = self.tray_menu.addAction("Статус: Не запущено")
        self.status_action.setEnabled(False)
        self.time_action = self.tray_menu.addAction(
            f"Начало: {self.start_time.strftime('%H:%M:%S')}"
        )
        self.time_action.setEnabled(False)
        self.remaining_action = self.tray_menu.addAction("Следующее: Не активно")
        self.remaining_action.setEnabled(False)
        self.toggle_action = self.tray_menu.addAction("Запустить напоминания")
        self.toggle_action.triggered.connect(self.toggle_reminders)
        self.quit_action = self.tray_menu.addAction("Выход")
        self.quit_action.triggered.connect(self.quit_app)
        self.tray_menu.aboutToShow.connect(self.update_tray_menu)
        self.menu_update_timer = QTimer(self)
        self.menu_update_timer.timeout.connect(self.update_tray_menu)
        self.tray_menu.aboutToShow.connect(lambda: self.menu_update_timer.start(100))
        self.tray_menu.aboutToHide.connect(self.menu_update_timer.stop)
        self.tray_icon.setContextMenu(self.tray_menu)

    def update_tray_menu(self) -> None:
        """Обновляет содержимое меню системного трея."""
        self.status_action.setVisible(self.running)
        self.time_action.setVisible(self.running)
        self.remaining_action.setVisible(self.running)
        if self.running:
            self.status_action.setText("Статус: Работает")
            self.time_action.setText(f"Начало: {self.start_time.strftime('%H:%M:%S')}")
            self.toggle_action.setText("Остановить напоминания")
            elapsed = self.last_time - self.start_time
            interval_ms = self.reminder_interval * 60000
            remaining_ms = interval_ms - (
                int(elapsed.total_seconds() * 1000) % interval_ms
            )
            remaining = timedelta(milliseconds=remaining_ms)
            self.remaining_action.setText(f"Следующее: {str(remaining).split('.')[0]}")
        else:
            self.status_action.setText("Статус: Не запущено")
            self.time_action.setText(f"Начало: {self.start_time.strftime('%H:%M:%S')}")
            self.toggle_action.setText("Запустить напоминания")
            self.remaining_action.setText("Следующее: Не активно")

    def toggle_fullscreen(self) -> None:
        """Переключает полноэкранный режим окна."""
        if self.is_fullscreen:
            self.setWindowState(Qt.WindowNoState)
            self.resize(self.normal_size)
            self.move(self.normal_pos)
            self.title_bar.fullscreen_button.setText("🗖")
            self.is_fullscreen = False
        else:
            self.normal_size = self.size()
            self.normal_pos = self.pos()
            self.setWindowState(Qt.WindowFullScreen)
            self.title_bar.fullscreen_button.setText("🗗")
            self.is_fullscreen = True

    def show_reminder(self) -> None:
        """Показывает уведомление о разминке."""
        if self.play_sound:
            self.sound.stop()
            self.sound.play()

        dialog = ReminderDialog(
            "Пора размяться! 🏃 Сделай перерыв!",
            self.auto_dismiss,
            2000 if self.auto_dismiss else 5000,
            self,
        )
        dialog.show()
        self.tray_icon.showMessage(
            "Напоминание",
            "Пора размяться! 🏃 Сделай перерыв!",
            QSystemTrayIcon.Information,
            2000 if self.auto_dismiss else 5000,
        )

    @classmethod
    def is_pycharm_running(cls) -> bool:
        """Проверяет, запущен ли PyCharm.

        :return bool: True, если PyCharm запущен, иначе False.
        """
        for proc in psutil.process_iter(["name"]):
            if "pycharm" in proc.info["name"].lower():
                return True
        return False

    def _setup_socket(self) -> None:
        """Настраивает UNIX-сокет для предотвращения множественных запусков."""
        if os.path.exists(self.SOCKET_PATH):
            try:
                client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                client.connect(self.SOCKET_PATH)
                client.send(b"show")
                client.close()
                sys.exit(0)
            except SocketError:
                os.remove(self.SOCKET_PATH)

        self.server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server_socket.bind(self.SOCKET_PATH)
        self.server_socket.listen(1)
        atexit.register(self.cleanup_socket)
        self.server_socket.settimeout(1.0)
        QTimer.singleShot(100, self._check_socket)

    def cleanup_socket(self) -> None:
        """Очищает UNIX-сокет при закрытии приложения."""
        if self.server_socket:
            self.server_socket.close()
        if os.path.exists(self.SOCKET_PATH):
            os.remove(self.SOCKET_PATH)

    def _check_socket(self) -> None:
        """Проверяет входящие сообщения через UNIX-сокет."""
        try:
            conn, _ = self.server_socket.accept()
            data = conn.recv(1024)
            if data == b"show":
                self.show_window()
            conn.close()
        except socket.timeout:
            pass
        QTimer.singleShot(100, self._check_socket)

    def start_reminders(self) -> None:
        """Запускает таймер напоминаний."""
        if not self.running:
            if self.reminder_interval <= 0:
                self.tray_icon.showMessage(
                    "Ошибка",
                    "Укажите положительный интервал!",
                    QSystemTrayIcon.Warning,
                    3000,
                )
                return
            self.running = True
            self.start_time = datetime.now()
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.timer.start(self.reminder_interval * 60000)
            self.tray_icon.showMessage(
                "Напоминания",
                "Напоминания успешно запущены",
                QSystemTrayIcon.Information,
                3000,
            )

    def stop_reminders(self) -> None:
        """Останавливает таймер напоминаний."""
        if self.running:
            self.running = False
            self.timer.stop()
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.tray_icon.showMessage(
                "Напоминания",
                "Напоминания остановлены",
                QSystemTrayIcon.Information,
                3000,
            )

    def toggle_reminders(self) -> None:
        """Переключает состояние напоминаний (запуск/остановка)."""
        if self.running:
            self.stop_reminders()
        else:
            self.start_reminders()

    def show_window(self) -> None:
        """Показывает главное окно приложения (меню)."""
        self.show()
        self.raise_()
        self.activateWindow()

    def quit_app(self) -> None:
        """Завершает работу приложения."""
        self.tray_icon.hide()
        self.cleanup_socket()
        self.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Обрабатывает событие закрытия окна.

        Если приложение запущено в полноэкранном режиме,
        и нажата кнопка "Закрыть (X)", то окно сворачивается в трей, а не завершается.

        :param event: Событие закрытия окна.
        """
        if self.running:
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "Напоминания",
                "Приложение свёрнуто в трей. Используйте меню для управления.",
                QSystemTrayIcon.Information,
                3000,
            )
        else:
            event.accept()
