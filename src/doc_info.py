DOC: str = """
    Класс ReminderApp
    =================

    Класс `ReminderApp` реализует приложение для напоминаний о разминке, которое:

    * Показывает уведомления через заданные интервалы.
    * Поддерживает звуковые оповещения.
    * Сворачивается в системный трей.
    * Предотвращает множественные запуски через UNIX-сокет.
    * Сохраняет настройки (интервал, звук, авто-закрытие) в ``QSettings``.

    Атрибуты класса
    ----------------

    * :py:attr:`~ReminderApp.SOCKET_PATH` (str): Путь к UNIX-сокету для предотвращения множественных запусков.
    * :py:attr:`~ReminderApp.show_window_signal` (Signal): Сигнал для отображения главного окна.

    Атрибуты экземпляра
    ---------------------

    * :py:attr:`~ReminderApp.settings` (QSettings): Хранит настройки приложения (интервал, звук, авто-закрытие).
    * :py:attr:`~ReminderApp.reminder_interval` (int): Интервал напоминаний в минутах.
    * :py:attr:`~ReminderApp.play_sound` (bool): Включён ли звук уведомлений.
    * :py:attr:`~ReminderApp.auto_dismiss` (bool): Включено ли автоматическое закрытие уведомлений.
    * :py:attr:`~ReminderApp.running` (bool): Состояние напоминаний (запущены/остановлены).
    * :py:attr:`~ReminderApp.is_fullscreen` (bool): Состояние полноэкранного режима.
    * :py:attr:`~ReminderApp.start_time` (datetime): Время начала напоминаний.
    * :py:attr:`~ReminderApp.last_time` (datetime): Время последнего обновления.

    .. note::
       Атрибуты, связанные с виджетами (``title_bar``, ``interval_slider`` и т.д.), 
       а также с потоками (``reminder_dialog_thread``, ``play_sound_thread``), 
       также доступны для интроспекции через Sphinx.

    Методы
    ------

    * :py:meth:`~ReminderApp.__init__`: Инициализирует приложение, UI, трей, сокет и настройки.
    * :py:meth:`~ReminderApp._get_bool_setting`: Преобразует значение ``QSettings`` в ``bool``.
    * :py:meth:`~ReminderApp._load_styles`: Загружает стили из ``styles.qss``.
    * :py:meth:`~ReminderApp._setup_ui`: Настраивает интерфейс (заголовок, содержимое).
    * :py:meth:`~ReminderApp.show_reminder`: Показывает уведомление и воспроизводит звук.
    * :py:meth:`~ReminderApp.start_reminders`: Запускает напоминания.
    * :py:meth:`~ReminderApp.stop_reminders`: Останавливает напоминания.
    * :py:meth:`~ReminderApp.toggle_reminders`: Переключает состояние напоминаний.
    * :py:meth:`~ReminderApp.closeEvent`: Обрабатывает закрытие окна с выбором действия.
"""