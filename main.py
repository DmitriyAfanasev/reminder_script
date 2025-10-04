import atexit
import os
import socket
import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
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
)

# TODO сделать автоматизированый скрипт, чтобы на любой машине убунте ставить демона 
# TODO расширить меню, добавив там время, когда запущена программа и сколько времени осталось до истечения часа
# TODO добавить проверку, что если напоминание уже работает, а пайчарм не включен, и его открывают после запуска напоминалки, то окрывать окно напоминалки не нужно.
# TODO сделать проверку в баре меню, что если напоминалка не запущена, то выводитить строку запустить напоминание, а не остановить напоминания даже когда они не запущены
# TODO добавить менюшку чтобы настраивать время, когда пускать напоминалку, например каждый час или каждые пол часа и т.д
# TODO добавить (какое доп меню чтобы сделать возможным сделать звуковой эффект)

class ReminderApp(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Напоминание о разминке")
        self.setFixedSize(600, 400)
        self.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))

        # Настройка интерфейса
        layout = QVBoxLayout()
        self.label = QLabel("Напоминания каждый час", self)
        self.label.setStyleSheet(
            "font-size: 16pt; font-weight: bold; color: #333; margin: 10px;"
        )
        layout.addWidget(self.label)

        self.start_button = QPushButton("Запустить напоминания", self)
        self.start_button.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; font-size: 12pt; padding: 8px; border-radius: 5px; }"
            "QPushButton:hover { background-color: #45a049; }"
            "QPushButton:disabled { background-color: #cccccc; }"
        )
        self.start_button.clicked.connect(self.start_reminders)
        layout.addWidget(self.start_button)

        self.stop_button = QPushButton("Остановить напоминания", self)
        self.stop_button.setStyleSheet(
            "QPushButton { background-color: #f44336; color: white; font-size: 12pt; padding: 8px; border-radius: 5px; }"
            "QPushButton:hover { background-color: #da190b; }"
            "QPushButton:disabled { background-color: #cccccc; }"
        )
        self.stop_button.clicked.connect(self.stop_reminders)
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)

        container = QWidget()
        container.setStyleSheet("background-color: #f5f5f5;")
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Таймер для напоминаний
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.show_reminder)
        self.running = False

        # Системный трей
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(
            QIcon(os.path.join(os.path.dirname(__file__), "icon.png"))
        )
        self.tray_icon.setToolTip("Напоминание о разминке")
        tray_menu = QMenu()
        show_action = tray_menu.addAction("Показать окно")
        show_action.triggered.connect(self.show_window)
        stop_action = tray_menu.addAction("Остановить напоминания")
        stop_action.triggered.connect(self.stop_reminders)
        quit_action = tray_menu.addAction("Выход")
        quit_action.triggered.connect(self.quit_app)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

        # UNIX-сокет для single instance
        self.socket_path = "/tmp/reminder_app_socket"
        self.server_socket = None
        self.setup_socket()

    def setup_socket(self):
        """Настраивает UNIX-сокет для проверки single instance."""
        # Проверяем, существует ли процесс
        if os.path.exists(self.socket_path):
            try:
                client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                client.connect(self.socket_path)
                client.send(b"show")
                client.close()
                print("Another instance is running, sending show command")
                sys.exit(0)
            except socket.error:
                os.remove(self.socket_path)  # Удаляем старый сокет, если процесс мёртв

        # Создаём серверный сокет
        self.server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server_socket.bind(self.socket_path)
        self.server_socket.listen(1)
        atexit.register(self.cleanup_socket)
        # Запускаем поток для обработки команд
        self.server_socket.settimeout(1.0)
        QTimer.singleShot(100, self.check_socket)

    def cleanup_socket(self):
        """Очищает сокет при выходе."""
        if self.server_socket:
            self.server_socket.close()
        if os.path.exists(self.socket_path):
            os.remove(self.socket_path)

    def check_socket(self):
        """Проверяет команды через сокет."""
        try:
            conn, _ = self.server_socket.accept()
            data = conn.recv(1024)
            if data == b"show":
                self.show_window()
            conn.close()
        except socket.timeout:
            pass
        except Exception as e:
            print(f"Socket error: {e}")
        QTimer.singleShot(100, self.check_socket)  # Продолжаем проверять

    def show_reminder(self):
        """Показывает напоминание о разминке."""
        QMessageBox.information(
            self, "Напоминание", "Прошёл час! Встань, разомнись! 🏃"
        )

    def start_reminders(self):
        """Запускает таймер напоминаний."""
        if not self.running:
            self.running = True
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.timer.start(3600000)  # 1 час
            self.tray_icon.showMessage(
                "Напоминания",
                "Напоминания запущены!",
                QSystemTrayIcon.Information,
                3000,
            )

    def stop_reminders(self):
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

    def show_window(self):
        """Показывает или поднимает окно приложения."""
        self.show()
        self.raise_()
        self.activateWindow()

    def quit_app(self):
        """Завершает приложение."""
        self.tray_icon.hide()
        self.cleanup_socket()
        QApplication.quit()

    def closeEvent(self, event):
        """Перехватывает закрытие окна, минимизируя в трей."""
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
    app = QApplication(sys.argv)
    window = ReminderApp()
    if "--show" in sys.argv:
        window.show_window()
    else:
        window.show()
    sys.exit(app.exec())
