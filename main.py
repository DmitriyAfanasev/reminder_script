import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from setup_config_logging import setup_logger
from reminder_app import ReminderApp, BASEDIR


def main() -> None:
    """Запускает приложение напоминаний о разминке."""
    setup_logger()
    app = QApplication(sys.argv)
    app.setApplicationName("ReminderApp")
    app.setApplicationDisplayName("Напоминание о разминке")
    icon_path = str(BASEDIR / "icons/icon.png")
    app.setWindowIcon(QIcon(icon_path))
    window = ReminderApp()
    if "--show" in sys.argv:
        window.show_window()
    else:
        window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

# TODO: сделать вывод меню трея не при нажатии на иконку, а при наведении курсора на иконку в трее
# TODO: сделать readme
# TODO: подумать об ускорении отклика в меню ReminderApp
# TODO: убрать баг с всплывабюищм окно, если не поствить галочку с автоматичесмим исчезновением, и  добавить крестик на диалоговое окно, для закрытия его
# TODO: если закрыть окно через трей, то напоминание не пропадает
