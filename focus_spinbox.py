from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer

from PySide6.QtWidgets import QSpinBox

if TYPE_CHECKING:
    from PySide6.QtGui import QMouseEvent, QFocusEvent
    from reminder_app import ReminderApp


class FocusSpinBox(QSpinBox):
    """QSpinBox с обработкой курсора.

    Этот класс переопределяет поведение QSpinBox для установки курсора в конец текста
    при клике или фокусе, чтобы упростить редактирование значения.
    """

    def __init__(self, parent: "ReminderApp") -> None:
        """Инициализирует FocusSpinBox.

        :param parent: Родительский виджет.
        """
        super().__init__(parent)

    def mousePressEvent(self, event: "QMouseEvent") -> None:
        """Обрабатывает событие клика мышью, устанавливая курсор в конец текста.

        :param event: Событие клика мышью.
        """
        super().mousePressEvent(event)
        cursor_pos = len(self.cleanText())
        self.lineEdit().setCursorPosition(cursor_pos)

    def focusInEvent(self, event: "QFocusEvent") -> None:
        """Обрабатывает событие получения фокуса, устанавливая курсор в конец текста.

        :param event: Событие получения фокуса.
        """
        super().focusInEvent(event)
        QTimer.singleShot(10, self._set_cursor_position)

    def _set_cursor_position(self) -> None:
        """Получает позицию курсора и устанавливает ее в конец текста
        в зависимости от текущего размера текста.
        """
        cursor_pos = len(self.cleanText())
        self.lineEdit().setCursorPosition(cursor_pos)
