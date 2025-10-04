import atexit
import os
import socket
import sys

from datetime import datetime, timedelta
from typing import Optional
from PySide6.QtCore import QTimer, QSettings
from PySide6.QtGui import QIcon, QFont, QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
    QComboBox,
    QCheckBox,
)
import pygame
import pulsectl
import psutil


class ReminderApp(QMainWindow):
    """Класс приложения для напоминаний о разминке."""
    
    def __init__(self) -> None:
        """
        Инициализация приложения напоминаний.
        Настраивает интерфейс, системный трей и сокет для single instance.
        """
        super().__init__()
        self.start_time: datetime = datetime.now()
        self.settings: QSettings = QSettings("xAI", "ReminderApp")
        self.reminder_interval: int = int(self.settings.value("interval", 3600000))  # По умолчанию: 1 час
        self.play_sound: bool = bool(self.settings.value("play_sound", False))
        self.auto_dismiss: bool = bool(self.settings.value("auto_dismiss", False))
        
        # Инициализация pygame для звука
        pygame.mixer.init()
        self.sound: pygame.mixer.Sound = pygame.mixer.Sound(os.path.join(os.path.dirname(__file__), "notification.wav"))

        self.setWindowTitle("Напоминание о разминке")
        self.setFixedSize(600, 400)
        self.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))

        # Настройка интерфейса
        self.setup_ui()

        # Таймер для напоминаний
        self.timer: QTimer = QTimer(self)
        self.timer.timeout.connect(self.show_reminder)
        self.running: bool = False

        # Системный трей
        self.tray_icon: QSystemTrayIcon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))
        self.tray_icon.setToolTip("Напоминание о разминке")
        self.setup_tray_menu()
        self.tray_icon.show()

        # UNIX-сокет для single instance
        self.socket_path: str = "/tmp/reminder_app_socket"
        self.server_socket: Optional[socket.socket] = None
        self.setup_socket()

        # Таймер для обновления меню трея
        self.menu_timer: QTimer = QTimer(self)
        self.menu_timer.timeout.connect(self.update_tray_menu)
        self.menu_timer.start(1000)  # Обновление каждую секунду

    def setup_ui(self) -> None:
        """Настраивает современный пользовательский интерфейс с дополнительными элементами управления."""
        layout: QVBoxLayout = QVBoxLayout()
        
        # Заголовок
        self.label: QLabel = QLabel("Напоминание о разминке", self)
        self.label.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        self.label.setStyleSheet("color: #2c3e50; margin: 20px; text-align: center;")
        layout.addWidget(self.label)

        # Выбор интервала
        interval_label: QLabel = QLabel("Интервал напоминаний:", self)
        interval_label.setStyleSheet("color: #34495e; margin: 5px;")
        layout.addWidget(interval_label)

        self.interval_combo: QComboBox = QComboBox(self)
        intervals: list[tuple[str, int]] = [
            ("Каждые 10 секунд", 10000),
            ("Каждые 30 минут", 1800000),
            ("Каждый час", 3600000),
            ("Каждые 2 часа", 7200000),
            ("Каждые 3 часа", 10800000)
        ]
        for text, _ in intervals:
            self.interval_combo.addItem(text)
        self.interval_combo.setCurrentIndex([i[1] for i in intervals].index(self.reminder_interval))
        self.interval_combo.currentIndexChanged.connect(self.change_interval)
        self.interval_combo.setStyleSheet("""
            QComboBox {
                padding: 8px;
                border-radius: 5px;
                background-color: #ecf0f1;
                color: #2c3e50;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)
        layout.addWidget(self.interval_combo)

        # Флажок звука
        self.sound_check: QCheckBox = QCheckBox("Воспроизводить звук уведомления", self)
        self.sound_check.setChecked(self.play_sound)
        self.sound_check.stateChanged.connect(self.toggle_sound)
        self.sound_check.setStyleSheet("color: #34495e; margin: 10px;")
        layout.addWidget(self.sound_check)

        # Флажок авто-закрытия
        self.auto_dismiss_check: QCheckBox = QCheckBox("Авто-закрытие через 2 секунды", self)
        self.auto_dismiss_check.setChecked(self.auto_dismiss)
        self.auto_dismiss_check.stateChanged.connect(self.toggle_auto_dismiss)
        self.auto_dismiss_check.setStyleSheet("color: #34495e; margin: 10px;")
        layout.addWidget(self.auto_dismiss_check)

        # Кнопки
        self.start_button: QPushButton = QPushButton("Запустить напоминания", self)
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                font-size: 14px;
                padding: 10px;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover { background-color: #2980b9; }
            QPushButton:disabled { background-color: #bdc3c7; }
        """)
        self.start_button.clicked.connect(self.start_reminders)
        layout.addWidget(self.start_button)

        self.stop_button: QPushButton = QPushButton("Остановить напоминания", self)
        self.stop_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                font-size: 14px;
                padding: 10px;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover { background-color: #c0392b; }
            QPushButton:disabled { background-color: #bdc3c7; }
        """)
        self.stop_button.clicked.connect(self.stop_reminders)
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)

        container: QWidget = QWidget()
        container.setStyleSheet("background-color: #ffffff; border-radius: 10px; padding: 10px;")
        container.setLayout(layout)
        self.setCentralWidget(container)
        self.setStyleSheet("background-color: #f0f2f5;")

    def setup_tray_menu(self) -> None:
        """Настраивает современное меню системного трея с дополнительной информацией."""
        self.tray_menu: QMenu = QMenu()
        self.tray_menu.setStyleSheet("""
            QMenu {
                background-color: #ffffff;
                border: 1px solid #dfe6e9;
                border-radius: 5px;
                padding: 5px;
            }
            QMenu::item {
                padding: 8px 20px;
                color: #2c3e50;
            }
            QMenu::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)

        self.show_action: QAction = self.tray_menu.addAction("Показать окно")
        self.show_action.triggered.connect(self.show_window)
        
        self.status_action: QAction = self.tray_menu.addAction("Статус: Не запущено")
        self.time_action: QAction = self.tray_menu.addAction(f"Запущено: {self.start_time.strftime('%H:%M:%S')}")
        self.remaining_action: QAction = self.tray_menu.addAction("До следующего: Н/Д")
        
        self.toggle_action: QAction = self.tray_menu.addAction("Запустить напоминания")
        self.toggle_action.triggered.connect(self.toggle_reminders)
        
        self.quit_action: QAction = self.tray_menu.addAction("Выход")
        self.quit_action.triggered.connect(self.quit_app)
        
        self.tray_icon.setContextMenu(self.tray_menu)

    def update_tray_menu(self) -> None:
        """Обновляет меню трея с текущим статусом и временем."""
        if self.running:
            self.status_action.setText("Статус: Запущено")
            self.toggle_action.setText("Остановить напоминания")
            elapsed: timedelta = datetime.now() - self.start_time
            remaining_ms: int = self.reminder_interval - (elapsed.seconds * 1000 % self.reminder_interval)
            remaining: timedelta = timedelta(milliseconds=remaining_ms)
            self.remaining_action.setText(f"До следующего: {str(remaining).split('.')[0]}")
        else:
            self.status_action.setText("Статус: Не запущено")
            self.toggle_action.setText("Запустить напоминания")
            self.remaining_action.setText("До следующего: Н/Д")

    def change_interval(self) -> None:
        """Изменяет интервал напоминаний."""
        intervals: list[int] = [1800000, 3600000, 7200000, 10800000]
        self.reminder_interval = intervals[self.interval_combo.currentIndex()]
        self.settings.setValue("interval", self.reminder_interval)
        if self.running:
            self.timer.stop()
            self.timer.start(self.reminder_interval)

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
        for proc in psutil.process_iter(['name']):
            if 'pycharm' in proc.info['name'].lower() or 'code' in proc.info['name'].lower():
                return True
        return False

    def setup_socket(self) -> None:
        """Настраивает UNIX-сокет для проверки single instance."""
        if os.path.exists(self.socket_path):
            try:
                client: socket.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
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
        """Показывает уведомление о разминке, если PyCharm запущен."""
        if self.is_pycharm_running():
            # Приглушение звука системы, если включен звук уведомления
            if self.play_sound:
                with pulsectl.Pulse('reminder-app') as pulse:
                    for sink_input in pulse.sink_input_list():
                        pulse.volume_set_all_chans(sink_input, 0.2)  # Уменьшение громкости до 20%
                self.sound.play()
            
            # Создание диалога уведомления
            dialog: QMessageBox = QMessageBox(self)
            dialog.setWindowTitle("Напоминание")
            dialog.setText("Пора размяться! 🏃 Сделай перерыв!")
            dialog.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                    border-radius: 10px;
                }
                QLabel {
                    color: #2c3e50;
                    font-size: 16px;
                }
            """)
            
            if self.auto_dismiss:
                QTimer.singleShot(2000, dialog.accept)  # Авто-закрытие через 2 секунды
            
            dialog.exec_()
            
            # Восстановление громкости системы
            if self.play_sound:
                with pulsectl.Pulse('reminder-app') as pulse:
                    for sink_input in pulse.sink_input_list():
                        pulse.volume_set_all_chans(sink_input, 1.0)  # Восстановление полной громкости

    def start_reminders(self) -> None:
        """Запускает таймер напоминаний."""
        if not self.running:
            self.running = True
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.timer.start(self.reminder_interval)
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
        if not self.is_pycharm_running() or not self.running:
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