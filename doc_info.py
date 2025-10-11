DOC: str = """
    Класс `ReminderApp` реализует приложение для напоминаний о разминке, которое:
    - Показывает уведомления через заданные интервалы.
    - Поддерживает звуковые оповещения.
    - Сворачивается в системный трей.
    - Предотвращает множественные запуски через UNIX-сокет.
    - Сохраняет настройки (интервал, звук, авто-закрытие) в `QSettings`.

    ## Атрибуты класса
    - `SOCKET_PATH: str`: Путь к UNIX-сокету для предотвращения множественных запусков.
    - `show_window_signal: Signal`: Сигнал для отображения главного окна.

    ## Атрибуты экземпляра
    - `settings: QSettings`: Хранит настройки приложения (интервал, звук, авто-закрытие).
    - `reminder_interval: int`: Интервал напоминаний в минутах.
    - `play_sound: bool`: Включён ли звук уведомлений.
    - `auto_dismiss: bool`: Включено ли автоматическое закрытие уведомлений.
    - `running: bool`: Состояние напоминаний (запущены/остановлены).
    - `is_fullscreen: bool`: Состояние полноэкранного режима.
    - `start_time: datetime`: Время начала напоминаний.
    - `last_time: datetime`: Время последнего обновления.
    - `title_bar: TitleBar`: Кастомная панель заголовка.
    - `interval_slider: QSlider`: Ползунок для настройки интервала.
    - `interval_spin: FocusSpinBox`: Поле ввода интервала.
    - `sound_check: QCheckBox`: Чекбокс для включения звука.
    - `auto_dismiss_check: QCheckBox`: Чекбокс для авто-закрытия.
    - `start_button: QPushButton`: Кнопка запуска напоминаний.
    - `stop_button: QPushButton`: Кнопка остановки напоминаний.
    - `tray_icon: QSystemTrayIcon`: Иконка в системном трее.
    - `tray_menu: QMenu`: Меню трея.
    - `show_action, status_action, time_action, remaining_action, toggle_action, quit_action: QAction`: Действия меню трея.
    - `server_socket: socket_type`: UNIX-сокет для предотвращения множественных запусков.
    - `icon_path: str`: Путь к иконке приложения.
    - `timer: QTimer`: Таймер для напоминаний.
    - `time_update_timer: QTimer`: Таймер для обновления времени.
    - `menu_update_timer: QTimer`: Таймер для обновления меню трея.
    - `normal_size: QSize`: Размер окна в нормальном режиме.
    - `normal_pos: QPoint`: Позиция окна в нормальном режиме.
     
    # Создаются вне init, но нужно знать о них
    - `reminder_dialog_thread: QThread`: Поток (`ShowDialogWorker`) отображения для диалогового окна ReminderDialog.
    - `play_sound_thread: QThread`: Поток (`PlayAudioWorker`) для воспроизведения звука.

    ## Методы

    - `__init__()`: Инициализирует приложение, UI, трей, сокет и настройки.
    - `_get_bool_setting(key, default)`: Преобразует значение `QSettings` в `bool`.
    - `_load_styles(widget, style_path)`: Загружает стили из `styles.qss`.
    - `_setup_ui()`: Настраивает интерфейс (заголовок, содержимое).
    - `_build_content()`: Создаёт содержимое окна (заголовок, ползунок, чекбоксы, кнопки).
    - `_create_interval_controls()`: Создаёт элементы управления интервалом.
    - `_create_checkboxes()`: Создаёт чекбоксы для звука и авто-закрытия.
    - `_create_buttons()`: Создаёт кнопки запуска/остановки.
    - `_update_time()`: Обновляет время последнего напоминания.
    - `_on_slider_change()`: Обновляет интервал при изменении ползунка.
    - `_on_spin_change()`: Обновляет интервал при изменении поля ввода.
    - `_save_interval()`: Сохраняет интервал и перезапускает таймер.
    - `_toggle_sound()`: Переключает настройку звука.
    - `_toggle_auto_dismiss()`: Переключает авто-закрытие.
    - `_setup_tray()`: Настраивает системный трей и меню.
    - `update_tray_menu()`: Обновляет содержимое меню трея.
    - `toggle_fullscreen()`: Переключает полноэкранный режим.
    - `show_reminder()`: Показывает уведомление и воспроизводит звук.
    - `_setup_socket()`: Настраивает UNIX-сокет.
    - `cleanup_socket()`: Очищает сокет при закрытии.
    - `start_reminders()`: Запускает напоминания.
    - `stop_reminders()`: Останавливает напоминания.
    - `toggle_reminders()`: Переключает состояние напоминаний.
    - `show_window()`: Показывает главное окно.
    - `quit_app()`: Завершает приложение.
    - `closeEvent(event)`: Обрабатывает закрытие окна с выбором действия.
    """
