import logging

from PySide6.QtCore import QThread, QUrl, QEventLoop, QTimer
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


logger = logging.getLogger(__name__)


class PlayAudioWorker(QThread):
    """Отдельный поток для воспроизведения звука в фоне.

    Запускается в отдельном потоке, чтобы не блокировать основной GUI-поток
    во время воспроизведения звукового файла. Использует ``QMediaPlayer``
    и ``QAudioOutput`` для управления аудио.

    """

    player: QMediaPlayer = QMediaPlayer()
    audio_output: QAudioOutput = QAudioOutput()
    loop: QEventLoop = QEventLoop()

    def __init__(self, sound_path: str, volume: float = 0.8) -> None:
        """ Инициализирует экземпляр класса.

        :param sound_path: Путь к звуковому файлу в формате WAV.
        :param volume: Громкость воспроизведения (от 0.0 до 1.0).
        :param player: Объект :class:`~PySide6.QtMultimedia.QMediaPlayer` для управления воспроизведением.
        :param audio_output: Объект :class:`~PySide6.QtMultimedia.QAudioOutput` для настройки звукового вывода.
        :param loop: Цикл событий для ожидания завершения воспроизведения
        """
        super().__init__()
        self.sound_path: str = sound_path
        self.volume: float = volume

    def _on_media_status_changed(self, status: QMediaPlayer.MediaStatus) -> None:
        """Обработчик изменения статуса медиа.

        Вызывает выход из :class:`~PySide6.QtCore.QEventLoop` при достижении статуса ``EndOfMedia``.

        :param status: Новый статус воспроизведения.
        :type status: QMediaPlayer.MediaStatus
        """
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            logger.debug("Media playback reached end of media")
            if self.loop:
                self.loop.quit()

    def _on_playback_timeout(self) -> None:
        """Обработчик таймаута воспроизведения.

        Завершает :class:`~PySide6.QtCore.QEventLoop` и выводит предупреждение,
        если воспроизведение не было завершено в течение 3 секунд.
        """
        logger.warning("Playback timeout reached (3s)")
        if self.loop:
            self.loop.quit()

    def _setup_media_objects(self) -> None:
        """Инициализирует медиа-объекты.

        Устанавливает :class:`~PySide6.QtMultimedia.QAudioOutput`, задает источник (URL)
        и устанавливает громкость.
        """
        self.player.setAudioOutput(self.audio_output)
        self.player.setSource(QUrl.fromLocalFile(self.sound_path))
        self.audio_output.setVolume(self.volume)

    def _connect_signals(self) -> None:
        """Подключает сигналы медиаплеера к слотам рабочего потока."""
        if self.player:
            self.player.mediaStatusChanged.connect(self._on_media_status_changed)


    def run(self) -> None:
        """Основной метод потока.

        Настраивает медиа-объекты, подключает сигналы и запускает воспроизведение.
        Блокирует поток с помощью :class:`~PySide6.QtCore.QEventLoop`, который
        завершается по окончании воспроизведения или по таймауту.
        """
        logger.info("PlayAudioWorker started for path: %s", self.sound_path)

        try:
            self._setup_media_objects()
            self._connect_signals()

            timeout_timer = QTimer()
            timeout_timer.setSingleShot(True)
            timeout_timer.timeout.connect(self._on_playback_timeout)

            self.player.play()
            logger.debug("Playback started.")

            timeout_timer.start(3000)

            self.loop.exec()

            if (self.player and
                    self.player.mediaStatus() != QMediaPlayer.MediaStatus.EndOfMedia):
                logger.warning("Playback finished due to timeout or unexpected stop")

            logger.info("Playback finished normally")

        except Exception as e:
            logger.error("Error during audio playback: %s", e, exc_info=True)