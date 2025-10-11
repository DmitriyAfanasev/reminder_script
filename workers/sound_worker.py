import logging

from PySide6.QtCore import QThread, Signal, QUrl, QEventLoop, QTimer
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


logger = logging.getLogger(__name__)


class PlayAudioWorker(QThread):
    finished_signal = Signal(object)
    """Воспроизводит звук в отдельном потоке и завершается."""

    def __init__(self, sound_path: str, volume: float = 0.8) -> None:
        super().__init__()
        self.sound_path = sound_path
        self.volume = volume

    def run(self) -> None:
        logger.info(
            "PlayAudioWorker started for path: %s", self.sound_path
        )  # <-- ЛОГ ЗАПУСКА

        try:
            player = QMediaPlayer()
            audio_output = QAudioOutput()
            player.setAudioOutput(audio_output)
            player.setSource(QUrl.fromLocalFile(self.sound_path))
            audio_output.setVolume(self.volume)

            loop = QEventLoop()

            # Подключение, которое завершит цикл, когда звук закончится
            player.mediaStatusChanged.connect(
                lambda status: (
                    loop.quit()
                    if status == QMediaPlayer.MediaStatus.EndOfMedia
                    else None
                )
            )

            player.play()
            logger.debug("Playback started.")  # <-- ЛОГ НАЧАЛА ВОСПРОИЗВЕДЕНИЯ

            # Устанавливаем максимальное время ожидания
            QTimer.singleShot(5000, loop.quit)
            # Блокируем поток и ждем завершения звука или таймаута
            loop.exec()
            # Проверяем, был ли выход из-за таймаута или из-за завершения звука
            if player.mediaStatus() != QMediaPlayer.MediaStatus.EndOfMedia:
                logger.warning(
                    "Playback finished due to timeout (5s) or unexpected stop."
                )
            else:
                logger.info("Playback finished normally.")

        except Exception as e:
            logger.error(
                "An error occurred during audio playback: %s", e, exc_info=True
            )  # <-- ЛОГ ОШИБКИ
            player = None
            audio_output = None

        finally:
            self.finished_signal.emit(self)
            if player:
                del player
            if audio_output:
                del audio_output

        logger.info("PlayAudioWorker finished and objects cleaned up.")
