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
    QComboBox,
    QCheckBox,
    QSlider,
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
        self.settings: QSettings = QSettings("xAI", "ReminderApp")
        self.reminder_interval: int = int(self.settings.value("interval", 60))  # По умолчанию: 60 минут
        self.play_sound: bool = bool(self.settings.value("play_sound", False))
        self.auto_dismiss: bool = bool(self.settings.value("auto_dismiss", False))
        self.interval_mode: str = self.settings.value("interval_mode", "default")  # default or custom
        self.running: bool = False  # Инициализация running
        self.start_time: datetime = datetime.now()  # Инициализация start_time

        # Инициализация pygame для звука
        pygame.mixer.init()
        self.sound: pygame.mixer.Sound = pygame.mixer.Sound(os.path.join(os.path.dirname(__file__), "notification.wav"))

        self.setWindowTitle("Напоминание о разминке")
        self.setFixedSize(1300, 1100)  # Увеличенный размер окна
        self.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))

        # Настройка интерфейса
        self.setup_ui()

        # Таймер для напоминаний
        self.timer: QTimer = QTimer(self)
        self.timer.timeout.connect(self.show_reminder)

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

        # Вызов toggle_interval_mode после полной инициализации
        self.toggle_interval_mode()

    def setup_ui(self) -> None:
        """Настраивает современный пользовательский интерфейс с дополнительными элементами управления."""
        layout: QVBoxLayout = QVBoxLayout()

        # Заголовок
        self.label: QLabel = QLabel("Напоминание о разминке", self)
        self.label.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        self.label.setStyleSheet("color: #2c3e50; margin: 40px; text-align: center;")
        layout.addWidget(self.label)

        # Переключатель режима интервала (toggle switch)
        toggle_label: QLabel = QLabel("Режим интервала:", self)
        toggle_label.setStyleSheet("color: #34495e; margin: 15px; font-size: 16px;")
        layout.addWidget(toggle_label)

        self.toggle_button: QPushButton = QPushButton("Дефолт" if self.interval_mode == "default" else "Кастом", self)
        self.toggle_button.setCheckable(True)
        self.toggle_button.setChecked(self.interval_mode == "custom")
        self.toggle_button.clicked.connect(self.toggle_interval_mode)
        self.toggle_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                font-size: 16px;
                padding: 10px 20px;
                border-radius: 20px;
                border: 1px solid #2980b9;
            }
            QPushButton:checked {
                background-color: #2ecc71;
                border: 1px solid #27ae60;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:checked:hover {
                background-color: #27ae60;
            }
        """)
        layout.addWidget(self.toggle_button)

        # Выбор интервала из списка (дефолтный)
        interval_label: QLabel = QLabel("Выберите интервал:", self)
        interval_label.setStyleSheet("color: #34495e; margin: 15px; font-size: 16px;")
        layout.addWidget(interval_label)

        self.interval_combo: QComboBox = QComboBox(self)
        self.intervals: dict[str, int] = {
            "Каждые 30 минут": 30,
            "Каждый час": 60,
            "Каждые 2 часа": 120,
            "Каждые 3 часа": 180,
        }
        for text in self.intervals:
            self.interval_combo.addItem(text)
        # Установить текущий индекс на основе сохраненного интервала
        current_index: int = 0
        for i, val in enumerate(self.intervals.values()):
            if val == self.reminder_interval:
                current_index = i
                break
        self.interval_combo.setCurrentIndex(current_index)
        self.interval_combo.currentIndexChanged.connect(self.change_interval_from_combo)
        self.interval_combo.setStyleSheet("""
            QComboBox {
                padding: 12px;
                border-radius: 10px;
                background-color: #ecf0f1;
                color: #2c3e50;
                font-size: 16px;
            }
            QComboBox::drop-down {
                border: none;
                width: 40px;
            }
            QComboBox:disabled {
                background-color: #bdc3c7;
                color: #7f8c8d;
            }
        """)
        layout.addWidget(self.interval_combo)

        # Кастомный интервал (ползунок)
        custom_label: QLabel = QLabel("Кастомный интервал (минуты):", self)
        custom_label.setStyleSheet("color: #34495e; margin: 15px; font-size: 16px;")
        layout.addWidget(custom_label)

        self.interval_slider: QSlider = QSlider(Qt.Orientation.Horizontal, self)
        self.interval_slider.setMinimum(1)
        self.interval_slider.setMaximum(1440)  # 24 часа в минутах
        self.interval_slider.setValue(self.reminder_interval)
        self.interval_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.interval_slider.setTickInterval(60)  # Деления каждые 60 минут
        self.interval_slider.valueChanged.connect(self.change_interval_from_slider)
        self.interval_slider.setStyleSheet("""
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
            QSlider:disabled {
                opacity: 0.5;
            }
        """)
        layout.addWidget(self.interval_slider)

        # Метка для отображения текущего значения ползунка
        self.slider_value_label: QLabel = QLabel(f"Текущий интервал: {self.interval_slider.value()} мин", self)
        self.slider_value_label.setStyleSheet("color: #34495e; margin: 15px; font-size: 16px;")
        layout.addWidget(self.slider_value_label)

        # Флажок звука
        self.sound_check: QCheckBox = QCheckBox("Воспроизводить звук уведомления", self)
        self.sound_check.setChecked(self.play_sound)
        self.sound_check.stateChanged.connect(self.toggle_sound)
        self.sound_check.setStyleSheet("color: #34495e; margin: 20px; font-size: 16px;")
        layout.addWidget(self.sound_check)

        # Флажок авто-закрытия
        self.auto_dismiss_check: QCheckBox = QCheckBox("Авто-закрытие через 2 секунды", self)
        self.auto_dismiss_check.setChecked(self.auto_dismiss)
        self.auto_dismiss_check.stateChanged.connect(self.toggle_auto_dismiss)
        self.auto_dismiss_check.setStyleSheet("color: #34495e; margin: 20px; font-size: 16px;")
        layout.addWidget(self.auto_dismiss_check)

        # Кнопки
        self.start_button: QPushButton = QPushButton("Запустить напоминания", self)
        self.start_button.setStyleSheet("""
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
        """)
        self.start_button.clicked.connect(self.start_reminders)
        layout.addWidget(self.start_button)

        self.stop_button: QPushButton = QPushButton("Остановить напоминания", self)
        self.stop_button.setStyleSheet("""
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
        """)
        self.stop_button.clicked.connect(self.stop_reminders)
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)

        container: QWidget = QWidget()
        container.setStyleSheet("background-color: #ffffff; border-radius: 15px; padding: 20px;")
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
                border-radius: 10px;
                padding: 10px;
            }
            QMenu::item {
                padding: 12px 30px;
                color: #2c3e50;
                font-size: 16px;
            }
            QMenu::item:selected {
                background-color: #3498db;
                color: white;
                border-radius: 5px;
            }
        """)

        self.show_action: QAction = self.tray_menu.addAction("Показать окно")
        self.show_action.triggered.connect(self.show_window)

        self.status_action: QAction = self.tray_menu.addAction("Статус: Не запущено")
        self.status_action.setEnabled(False)

        self.time_action: QAction = self.tray_menu.addAction(f"Запущено: {self.start_time.strftime('%H:%M:%S')}")
        self.time_action.setEnabled(False)

        self.remaining_action: QAction = self.tray_menu.addAction("До следующего: Н/Д")
        self.remaining_action.setEnabled(False)

        self.toggle_action: QAction = self.tray_menu.addAction("Запустить напоминания")
        self.toggle_action.triggered.connect(self.toggle_reminders)

        self.quit_action: QAction = self.tray_menu.addAction("Выход")
        self.quit_action.triggered.connect(self.quit_app)

        # Обновление меню перед показом для мгновенного отклика
        self.tray_menu.aboutToShow.connect(self.update_tray_menu)

        # Таймер для реал-тайм обновления меню, пока оно открыто
        self.menu_update_timer: QTimer = QTimer(self)
        self.menu_update_timer.timeout.connect(self.update_tray_menu)

        self.tray_menu.aboutToShow.connect(lambda: self.menu_update_timer.start(1000))  # Обновление каждую секунду
        self.tray_menu.aboutToHide.connect(self.menu_update_timer.stop)

        self.tray_icon.setContextMenu(self.tray_menu)

    def update_tray_menu(self) -> None:
        """Обновляет меню трея с текущим статусом и временем."""
        if self.running:
            self.status_action.setText("Статус: Запущено")
            self.toggle_action.setText("Остановить напоминания")
            elapsed: timedelta = datetime.now() - self.start_time
            interval_ms: int = self.reminder_interval * 60000
            remaining_ms: int = interval_ms - (int(elapsed.total_seconds() * 1000) % interval_ms)
            remaining: timedelta = timedelta(milliseconds=remaining_ms)
            self.remaining_action.setText(f"До следующего: {str(remaining).split('.')[0]}")
        else:
            self.status_action.setText("Статус: Не запущено")
            self.toggle_action.setText("Запустить напоминания")
            self.remaining_action.setText("До следующего: Н/Д")

    def toggle_interval_mode(self) -> None:
        """Переключает режим выбора интервала и обновляет интерфейс."""
        self.interval_mode = "custom" if self.toggle_button.isChecked() else "default"
        self.toggle_button.setText("Кастом" if self.interval_mode == "custom" else "Дефолт")
        self.interval_combo.setEnabled(self.interval_mode == "default")
        self.interval_slider.setEnabled(self.interval_mode == "custom")
        self.slider_value_label.setEnabled(self.interval_mode == "custom")
        self.settings.setValue("interval_mode", self.interval_mode)
        if self.interval_mode == "default":
            self.change_interval_from_combo()
        else:
            self.change_interval_from_slider()

    def change_interval_from_combo(self) -> None:
        """Изменяет интервал напоминаний на основе выбора из комбо-бокса."""
        selected_text: str = self.interval_combo.currentText()
        interval_minutes: int = self.intervals.get(selected_text, 60)
        self.reminder_interval = interval_minutes
        self.settings.setValue("interval", self.reminder_interval)
        self.interval_slider.setValue(interval_minutes)  # Обновить ползунок
        self.slider_value_label.setText(f"Текущий интервал: {interval_minutes} мин")
        if self.running:
            self.timer.stop()
            self.start_time = datetime.now()  # Сброс времени запуска
            self.timer.start(self.reminder_interval * 60000)  # Перевод в миллисекунды

    def change_interval_from_slider(self) -> None:
        """Изменяет интервал напоминаний на основе ползунка."""
        self.reminder_interval = self.interval_slider.value()
        self.settings.setValue("interval", self.reminder_interval)
        self.slider_value_label.setText(f"Текущий интервал: {self.reminder_interval} мин")
        if self.running:
            self.timer.stop()
            self.start_time = datetime.now()  # Сброс времени запуска
            self.timer.start(self.reminder_interval * 60000)  # Перевод в миллисекунды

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
            if 'code' in proc.info['name'].lower():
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
        """Показывает системное уведомление о разминке, если PyCharm запущен."""
        if self.is_pycharm_running():
            # Приглушение звука системы, если включен звук уведомления
            if self.play_sound:
                with pulsectl.Pulse('reminder-app') as pulse:
                    for sink_input in pulse.sink_input_list():
                        pulse.volume_set_all_chans(sink_input, 0.2)  # Уменьшение громкости до 20%
                self.sound.play()

            # Показ системного уведомления
            self.tray_icon.showMessage(
                "Напоминание",
                "Пора размяться! 🏃 Сделай перерыв!",
                QSystemTrayIcon.Information,
                2000 if self.auto_dismiss else 5000  # 2 секунды при авто-закрытии, иначе 5 секунд
            )

            # Восстановление громкости системы
            if self.play_sound:
                QTimer.singleShot(2000 if self.auto_dismiss else 5000, self.restore_volume)

    def restore_volume(self) -> None:
        """Восстанавливает громкость системы после уведомления."""
        with pulsectl.Pulse('reminder-app') as pulse:
            for sink_input in pulse.sink_input_list():
                pulse.volume_set_all_chans(sink_input, 1.0)  # Восстановление полной громкости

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
            self.start_time = datetime.now()  # Сброс времени запуска
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.timer.start(self.reminder_interval * 60000)  # Перевод в миллисекунды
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
