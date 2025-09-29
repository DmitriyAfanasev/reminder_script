from PySide6.QtWidgets import QApplication, QMainWindow, QPushButton, QLabel, QVBoxLayout, QWidget, QMessageBox
from PySide6.QtCore import QTimer
import sys


class ReminderApp(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Напоминание о разминке")
        self.setFixedSize(300, 150)

        # Настройка интерфейса
        layout = QVBoxLayout()
        
        self.label = QLabel("Напоминания каждый час", self)
        self.label.setStyleSheet("font-size: 14pt;")
        layout.addWidget(self.label)
        
        self.start_button = QPushButton("Запустить напоминания", self)
        self.start_button.clicked.connect(self.start_reminders)
        layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("Остановить напоминания", self)
        self.stop_button.clicked.connect(self.stop_reminders)
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)
        
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        
        # Таймер для напоминаний
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.show_reminder)
        
        self.running = False

    def show_reminder(self):
        QMessageBox.information(self, "Напоминание", "Прошёл час! Встань, разомнись!")
    
    def start_reminders(self):
        if not self.running:
            self.running = True
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.timer.start(5000)  # 1 час в миллисекундах
    
    def stop_reminders(self):
        if self.running:
            self.running = False
            self.timer.stop()
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ReminderApp()
    window.show()
    sys.exit(app.exec())
