from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton, QHBoxLayout, QWidget

if TYPE_CHECKING:
    from reminder_app import ReminderApp
    from PySide6.QtGui import QMouseEvent


class TitleBar(QWidget):
    """Заголовок с поддержкой двойного клика."""

    def __init__(self, parent: "ReminderApp") -> None:
        """Инициализация заголовка.

        :param parent: Родительский виджет, который будет использовать это меню.
        """
        super().__init__(parent)
        self.parent = parent  # type: ignore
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

    def mouseDoubleClickEvent(self, event: "QMouseEvent") -> None:
        """Обрабатывает двойной клик на заголовке для переключения полноэкранного режима."""
        if event.button() == Qt.LeftButton:
            self.parent.toggle_fullscreen()
