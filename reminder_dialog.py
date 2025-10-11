import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QPropertyAnimation, QTimer
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel
from PySide6.QtGui import QGuiApplication

if TYPE_CHECKING:
    from reminder_app import ReminderApp

logger = logging.getLogger(__name__)


class ReminderDialog(QDialog):
    """Диалог для отображения всплывающего уведомления.

    Показывает уведомление с заданным текстом в правом нижнем углу экрана
    с анимацией появления/исчезновения.
    """

    def __init__(
        self,
        message: str,
        auto_dismiss: bool,
        timeout: int,
        parent: "ReminderApp",
    ) -> None:
        """Конструктор диалогового окна ReminderDialog.

        :param message: Текст уведомления.
        :param auto_dismiss: Включает автоматическое закрытие через timeout.
        :param timeout: Время в миллисекундах до закрытия (если auto_dismiss=True).
        :param parent: Родительский виджет.
        """
        logger.debug("Initializing ReminderDialog")

        super().__init__(parent)
        self.setObjectName("reminderDialog")
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        label = QLabel(message, self)
        label.setObjectName("reminderLabel")
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        self.setFixedSize(300, 80)

        # Позиционирование в правом нижнем углу (всплывающее окно)
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.move(
            screen.width() - self.width() - 20, screen.height() - self.height() - 20
        )

        # Анимация появления
        self.opacity_animation = QPropertyAnimation(self, b"windowOpacity")
        self.opacity_animation.setDuration(300)
        self.opacity_animation.setStartValue(0.0)
        self.opacity_animation.setEndValue(1.0)
        if auto_dismiss:
            logger.debug("Starting auto-dismiss timer")
            QTimer.singleShot(timeout, self.close_with_animation)

        self.opacity_animation.start()

        logger.debug("ReminderDialog: Opacity animation initialized")

    def close_with_animation(self) -> None:
        """Закрывает диалог с анимацией исчезновения."""
        logger.debug("ReminderDialog: Start of animation to close")
        self.opacity_animation.setDirection(QPropertyAnimation.Backward)
        self.opacity_animation.finished.connect(self.close)
        self.opacity_animation.start()
        logger.debug("ReminderDialog: Opacity animation closed")
