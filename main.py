import atexit
import os
import socket
import sys
from datetime import datetime, timedelta
from typing import Optional
from PySide6.QtCore import QTimer, QSettings, Qt
from PySide6.QtGui import QIcon, QFont, QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
    QCheckBox,
    QSlider,
    QSpinBox,
    QHBoxLayout,
)
import pygame
import pulsectl
import psutil


class TitleBar(QWidget):
    """Кастомный заголовок с поддержкой двойного клика."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.setFixedHeight(40)
        self.setStyleSheet("background-color: #2c3e50;")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 10, 0)
        layout.addStretch()

        # Кнопки заголовка
        self.minimize_button = QPushButton("🗕")
        self.minimize_button.setFixedSize(30, 30)
        self.minimize_button.setStyleSheet(
            """
            QPushButton {
                background-color: #3498db;
                color: white;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """
        )
        self.minimize_button.clicked.connect(parent.showMinimized)
        layout.addWidget(self.minimize_button)

        self.fullscreen_button = QPushButton("🗖")
        self.fullscreen_button.setFixedSize(30, 30)
        self.fullscreen_button.setStyleSheet(
            """
            QPushButton {
                background-color: #2ecc71;
                color: white;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #27ae60;
            }
        """
        )
        self.fullscreen_button.clicked.connect(parent.toggle_fullscreen)
        layout.addWidget(self.fullscreen_button)

        self.close_button = QPushButton("🗙")
        self.close_button.setFixedSize(30, 30)
        self.close_button.setStyleSheet(
            """
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """
        )
        self.close_button.clicked.connect(parent.close)
        layout.addWidget(self.close_button)

    def mouseDoubleClickEvent(self, event):
        """Обрабатывает двойной клик на заголовке для переключения полноэкранного режима."""
        if event.button() == Qt.LeftButton:
            self.parent.toggle_fullscreen()


class ReminderApp(QMainWindow):
    """Класс приложения для напоминаний о разминке."""

    def __init__(self) -> None:
        """
        Инициализация приложения напоминаний.
        Настраивает интерфейс, системный трей и сокет для single instance.
        """
        super().__init__()
        self.settings: QSettings = QSettings("xAI", "ReminderApp")
        self.reminder_interval: int = int(self.settings.value("interval", 60))
        self.play_sound: bool = bool(self.settings.value("play_sound", False))
        self.auto_dismiss: bool = bool(self.settings.value("auto_dismiss", False))
        self.running: bool = False
        self.start_time: datetime = datetime.now()
        self.is_fullscreen: bool = False

        pygame.mixer.init()
        self.sound: pygame.mixer.Sound = pygame.mixer.Sound(
            os.path.join(os.path.dirname(__file__), "notification.wav")
        )

        self.setWindowTitle("Напоминание о разминке")
        self.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))
        self.setWindowFlags(Qt.Window | Qt.CustomizeWindowHint)

        # Настройка интерфейса
        self.setup_ui()

        # Таймер для напоминаний
        self.timer: QTimer = QTimer(self)
        self.timer.timeout.connect(self.show_reminder)

        # Системный трей
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(
            QIcon(os.path.join(os.path.dirname(__file__), "icon.png"))
        )
        self.tray_icon.setToolTip("Напоминание о разминке")
        self.setup_tray_menu()
        self.tray_icon.show()

        # UNIX-сокет для single instance
        self.socket_path: str = "/tmp/reminder_app_socket"
        self.server_socket: Optional[socket.socket] = None
        self.setup_socket()

    def setup_ui(self) -> None:
        """Настраивает пользовательский интерфейс с компактным заголовком."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Кастомный заголовок
        self.title_bar = TitleBar(self)
        main_layout.addWidget(self.title_bar)

        # Основной контент
        content: QWidget = QWidget()
        content.setStyleSheet(
            "background-color: #ffffff; border-radius: 15px; padding: 20px;"
        )
        content_layout = QVBoxLayout(content)
        content_layout.setAlignment(Qt.AlignCenter)

        # Заголовок приложения
        title_label = QLabel("Напоминание о разминке", self)
        title_label.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #2c3e50; margin: 40px; text-align: center;")
        content_layout.addWidget(title_label)

        # Интервал (ползунок и поле ввода)
        custom_label: QLabel = QLabel("Интервал (минуты):", self)
        custom_label.setStyleSheet("color: #34495e; margin: 15px; font-size: 16px;")
        content_layout.addWidget(custom_label)

        self.interval_slider: QSlider = QSlider(Qt.Orientation.Horizontal, self)
        self.interval_slider.setMinimum(1)
        self.interval_slider.setMaximum(1440)
        self.interval_slider.setValue(self.reminder_interval)
        self.interval_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.interval_slider.setTickInterval(60)
        self.interval_slider.valueChanged.connect(self.change_interval_from_slider)
        self.interval_slider.setStyleSheet(
            """
            QSlider::groove:horizontal {
                height: 10px;
                background: #dfe6e9;
                border-radius: 5px;
            }
            QSlider::handle:horizontal {
                background: #2ecc71;
                border: 1px solid #27ae60;
                width: 24px;
                height: 24px;
                margin: -7px 0;
                border-radius: 12px;
            }
            QSlider::handle:horizontal:hover {
                background: #27ae60;
            }
            QSlider::sub-page:horizontal {
                background: #55efc4;
                border-radius: 5px;
            }
            QSlider::tick-mark:horizontal {
                width: 1px;
                height: 6px;
                background: #2c3e50;
            }
        """
        )
        content_layout.addWidget(self.interval_slider)

        # Поле ввода под ползунком
        self.interval_spin: QSpinBox = QSpinBox(self)
        self.interval_spin.setMinimum(1)
        self.interval_spin.setMaximum(1440)
        self.interval_spin.setValue(self.reminder_interval)
        self.interval_spin.setSuffix(" мин")
        self.interval_spin.valueChanged.connect(self.change_interval_from_spin)
        self.interval_spin.setStyleSheet(
            """
            QSpinBox {
                padding: 12px;
                border-radius: 10px;
                background-color: #ecf0f1;
                color: #2c3e50;
                font-size: 16px;
                max-width: 150px;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 30px;
                background-color: #3498db;
                border-radius: 4px;
            }
            QSpinBox::up-arrow, QSpinBox::down-arrow {
                width: 10px;
                height: 10px;
            }
        """
        )
        content_layout.addWidget(self.interval_spin)

        # Флажок звука
        self.sound_check: QCheckBox = QCheckBox("Звук уведомления", self)
        self.sound_check.setChecked(self.play_sound)
        self.sound_check.stateChanged.connect(self.toggle_sound)
        self.sound_check.setStyleSheet("color: #34495e; margin: 20px; font-size: 16px;")
        content_layout.addWidget(self.sound_check)

        # Флажок авто-закрытия
        self.auto_dismiss_check: QCheckBox = QCheckBox("Авто-закрытие", self)
        self.auto_dismiss_check.setChecked(self.auto_dismiss)
        self.auto_dismiss_check.stateChanged.connect(self.toggle_auto_dismiss)
        self.auto_dismiss_check.setStyleSheet(
            "color: #34495e; margin: 20px; font-size: 16px;"
        )
        content_layout.addWidget(self.auto_dismiss_check)

        # Кнопки
        self.start_button: QPushButton = QPushButton("Запустить напоминания", self)
        self.start_button.setStyleSheet(
            """
            QPushButton {
                background-color: #3498db;
                color: white;
                font-size: 18px;
                padding: 15px;
                border-radius: 10px;
                margin: 15px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """
        )
        self.start_button.clicked.connect(self.start_reminders)
        content_layout.addWidget(self.start_button)

        self.stop_button: QPushButton = QPushButton("Остановить напоминания", self)
        self.stop_button.setStyleSheet(
            """
            QPushButton {
                background-color: #e74c3c;
                color: white;
                font-size: 18px;
                padding: 15px;
                border-radius: 10px;
                margin: 15px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """
        )
        self.stop_button.clicked.connect(self.stop_reminders)
        self.stop_button.setEnabled(False)
        content_layout.addWidget(self.stop_button)

        main_layout.addWidget(content)
        container: QWidget = QWidget()
        container.setStyleSheet("background-color: #f0f2f5;")
        container.setLayout(main_layout)
        self.setCentralWidget(container)

    def setup_tray_menu(self) -> None:
        """Настраивает компактное меню системного трея."""
        self.tray_menu: QMenu = QMenu()
        self.tray_menu.setStyleSheet(
            """
            QMenu {
                background-color: #ffffff;
                border: 1px solid #dfe6e9;
                border-radius: 8px;
                padding: 5px;
            }
            QMenu::item {
                padding: 8px 20px;
                color: #2c3e50;
                font-size: 14px;
            }
            QMenu::item:selected {
                background-color: #3498db;
                color: white;
                border-radius: 4px;
            }
            QMenu::item:disabled {
                color: #7f8c8d;
            }
        """
        )

        self.show_action = self.tray_menu.addAction("Показать окно")
        self.show_action.triggered.connect(self.show_window)

        self.status_action = self.tray_menu.addAction("Статус: Не запущено")
        self.status_action.setEnabled(False)

        self.time_action = self.tray_menu.addAction(
            f"Запущено: {self.start_time.strftime('%H:%M:%S')}"
        )
        self.time_action.setEnabled(False)

        self.remaining_action = self.tray_menu.addAction("До следующего: Н/Д")
        self.remaining_action.setEnabled(False)

        self.toggle_action = self.tray_menu.addAction("Запустить напоминания")
        self.toggle_action.triggered.connect(self.toggle_reminders)

        self.quit_action = self.tray_menu.addAction("Выход")
        self.quit_action.triggered.connect(self.quit_app)

        self.tray_menu.aboutToShow.connect(self.update_tray_menu)
        self.menu_update_timer = QTimer(self)
        self.menu_update_timer.timeout.connect(self.update_tray_menu)
        self.tray_menu.aboutToShow.connect(lambda: self.menu_update_timer.start(1000))
        self.tray_menu.aboutToHide.connect(self.menu_update_timer.stop)

        self.tray_icon.setContextMenu(self.tray_menu)

    def update_tray_menu(self) -> None:
        """Обновляет меню трея с текущим статусом и временем."""
        self.status_action.setVisible(self.running)
        self.time_action.setVisible(self.running)
        self.remaining_action.setVisible(self.running)
        if self.running:
            self.status_action.setText("Статус: Запущено")
            self.time_action.setText(
                f"Запущено: {self.start_time.strftime('%H:%M:%S')}"
            )
            self.toggle_action.setText("Остановить напоминания")
            elapsed: timedelta = datetime.now() - self.start_time
            interval_ms: int = self.reminder_interval * 60000
            remaining_ms: int = interval_ms - (
                int(elapsed.total_seconds() * 1000) % interval_ms
            )
            remaining: timedelta = timedelta(milliseconds=remaining_ms)
            self.remaining_action.setText(
                f"До следующего: {str(remaining).split('.')[0]}"
            )
        else:
            self.status_action.setText("Статус: Не запущено")
            self.time_action.setText(
                f"Запущено: {self.start_time.strftime('%H:%M:%S')}"
            )
            self.toggle_action.setText("Запустить напоминания")
            self.remaining_action.setText("До следующего: Н/Д")

    def toggle_fullscreen(self) -> None:
        """Переключает окно между обычным и полноэкранным режимом."""
        if self.is_fullscreen:
            # Возврат в обычный режим
            self.setWindowState(Qt.WindowNoState)
            self.resize(self.normal_size)
            self.move(self.normal_pos)
            self.title_bar.fullscreen_button.setText("🗖")
            self.is_fullscreen = False
        else:
            # Сохраняем текущее состояние
            self.normal_size = self.size()
            self.normal_pos = self.pos()
            # Переход в fullscreen
            self.setWindowState(Qt.WindowFullScreen)
            self.title_bar.fullscreen_button.setText("🗗")
            self.is_fullscreen = True

    def change_interval_from_slider(self) -> None:
        """Изменяет интервал напоминаний на основе ползунка."""
        self.reminder_interval = self.interval_slider.value()
        self.settings.setValue("interval", self.reminder_interval)
        self.interval_spin.setValue(self.reminder_interval)
        if self.running:
            self.timer.stop()
            self.start_time = datetime.now()
            self.timer.start(self.reminder_interval * 60000)

    def change_interval_from_spin(self) -> None:
        """Изменяет интервал напоминаний на основе поля ввода."""
        self.reminder_interval = self.interval_spin.value()
        self.settings.setValue("interval", self.reminder_interval)
        self.interval_slider.setValue(self.reminder_interval)
        if self.running:
            self.timer.stop()
            self.start_time = datetime.now()
            self.timer.start(self.reminder_interval * 60000)

    def toggle_sound(self) -> None:
        """Переключает настройку звука."""
        self.play_sound = self.sound_check.isChecked()
        self.settings.setValue("play_sound", self.play_sound)

    def toggle_auto_dismiss(self) -> None:
        """Переключает настройку авто-закрытия."""
        self.auto_dismiss = self.auto_dismiss_check.isChecked()
        self.settings.setValue("auto_dismiss", self.auto_dismiss)

    def is_pycharm_running(self) -> bool:
        """Проверяет, запущен ли PyCharm."""
        for proc in psutil.process_iter(["name"]):
            if "pycharm" in proc.info["name"].lower():
                return True
        return False

    def setup_socket(self) -> None:
        """Настраивает UNIX-сокет для проверки single instance."""
        if os.path.exists(self.socket_path):
            try:
                client: socket.socket = socket.socket(
                    socket.AF_UNIX, socket.SOCK_STREAM
                )
                client.connect(self.socket_path)
                client.send(b"show")
                client.close()
                sys.exit(0)
            except socket.error:
                os.remove(self.socket_path)

        self.server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server_socket.bind(self.socket_path)
        self.server_socket.listen(1)
        atexit.register(self.cleanup_socket)
        self.server_socket.settimeout(1.0)
        QTimer.singleShot(100, self.check_socket)

    def cleanup_socket(self) -> None:
        """Очищает сокет при выходе."""
        if self.server_socket:
            self.server_socket.close()
        if os.path.exists(self.socket_path):
            os.remove(self.socket_path)

    def check_socket(self) -> None:
        """Проверяет команды через сокет."""
        try:
            conn, _ = self.server_socket.accept()
            data: bytes = conn.recv(1024)
            if data == b"show":
                self.show_window()
            conn.close()
        except socket.timeout:
            pass
        QTimer.singleShot(100, self.check_socket)

    def show_reminder(self) -> None:
        """Показывает системное уведомление о разминке, если PyCharm запущен."""
        if self.is_pycharm_running():
            if self.play_sound:
                with pulsectl.Pulse("reminder-app") as pulse:
                    for sink_input in pulse.sink_input_list():
                        pulse.volume_set_all_chans(sink_input, 0.2)
                self.sound.play()
            self.tray_icon.showMessage(
                "Напоминание",
                "Пора размяться! 🏃 Сделай перерыв!",
                QSystemTrayIcon.Information,
                2000 if self.auto_dismiss else 5000,
            )
            if self.play_sound:
                QTimer.singleShot(
                    2000 if self.auto_dismiss else 5000, self.restore_volume
                )

    def restore_volume(self) -> None:
        """Восстанавливает громкость системы после уведомления."""
        with pulsectl.Pulse("reminder-app") as pulse:
            for sink_input in pulse.sink_input_list():
                pulse.volume_set_all_chans(sink_input, 1.0)

    def start_reminders(self) -> None:
        """Запускает таймер напоминаний."""
        if not self.running:
            if self.reminder_interval <= 0:
                self.tray_icon.showMessage(
                    "Ошибка",
                    "Интервал должен быть положительным!",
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
                "Напоминания запущены!",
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
                "Напоминания остановлены.",
                QSystemTrayIcon.Information,
                3000,
            )

    def toggle_reminders(self) -> None:
        """Переключает напоминания из меню трея."""
        if self.running:
            self.stop_reminders()
        else:
            self.start_reminders()

    def show_window(self) -> None:
        """Показывает или поднимает окно приложения."""
        self.show()
        self.raise_()
        self.activateWindow()

    def quit_app(self) -> None:
        """Завершает приложение."""
        self.tray_icon.hide()
        self.cleanup_socket()
        QApplication.quit()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Обрабатывает событие закрытия окна."""
        if self.running:
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "Напоминания",
                "Программа свёрнута в трей. Используйте контекстное меню для управления.",
                QSystemTrayIcon.Information,
                3000,
            )
        else:
            event.accept()


if __name__ == "__main__":
    app: QApplication = QApplication(sys.argv)
    window: ReminderApp = ReminderApp()
    if "--show" in sys.argv:
        window.show_window()
    else:
        window.show()
    sys.exit(app.exec())
