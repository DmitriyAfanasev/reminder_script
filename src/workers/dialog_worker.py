import logging
import socket
from typing import TYPE_CHECKING

from PySide6.QtCore import QThread


if TYPE_CHECKING:
    from src.reminder_app import ReminderApp

logger = logging.getLogger(__name__)


class ShowDialogWorker(QThread):
    """Отдельный поток для обработки сокет-сигнала "показать окно".

    Этот поток не блокирует основной поток GUI и предназначен для прослушивания
    UNIX-сокета. При получении команды ``'show'`` он эмитирует сигнал
    для отображения главного окна приложения.
    """

    def __init__(
        self,
        server_socket: socket.socket,
        parent: "ReminderApp",
    ) -> None:
        """
        :param server_socket: сокет для приема данных от главного потока (в котором происходит обновление GUI)
        и отправки данных в главный поток с отображением окна уведомления.
        :param parent: Главное приложение в котором происходит обновление GUI.
        """
        super().__init__(parent)
        self.server_socket = server_socket
        self.parent = parent  # type: ignore

    def run(self) -> None:
        """
        Основной цикл потока.

        В цикле ``while`` ожидает подключения к сокету с таймаутом.
        При получении данных ``b"show"`` эмитирует сигнал ``show_window_signal``.
        Включает проверку ``isInterruptionRequested()`` для безопасного завершения.
        """
        while not self.isInterruptionRequested():
            # Ожидание подключения с таймаутом (блокирующая операция, но в отдельном потоке)
            try:
                conn, _ = self.server_socket.accept()
                data = conn.recv(1024)
                logger.debug("Received data from socket: %s", data)
                if data == b"show":
                    self.parent.show_window_signal.emit()
                conn.close()
                logger.debug("Successfully processed socket data")
            except socket.timeout as error:
                logger.debug(
                    "Socket timed out while waiting for data.\n Excepted : %s", error
                )
                continue
            except Exception as error:
                logger.error(
                    "Error occurred while receiving data from socket: %s",
                    error,
                    exc_info=True,
                )

                # Добавление небольшой задержки для предотвращения загрузки CPU при повторяющихся ошибках
                self.msleep(500)
                continue

        logger.debug("ShowDialogWorker thread exiting normally.")
