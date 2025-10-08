# ReminderApp

Приложение для напоминаний о разминке, которое помогает делать перерывы во время работы. Оно отображает уведомления через заданные интервалы, поддерживает звуковые оповещения и сворачивается в системный трей. Написано на Python с использованием PySide6.

## Требования

- **Python**: 3.12
- **Операционная система**: Linux (тестировалось на Ubuntu), Windows или macOS
- **Зависимости**:
  - PySide6
  - psutil
  - pyside6-stubs (для проверки типов с `mypy`)

## Установка

1. **Клонируйте репозиторий** (если применимо):
   ```bash
   git clone <URL_репозитория>
   cd reminder_script
   ```

2. **Создайте виртуальное окружение**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Для Linux/macOS
   .venv\Scripts\activate  # Для Windows
   ```

3. **Установите зависимости**:
   ```bash
   pip install PySide6 psutil pyside6-stubs
   ```

4. **Проверьте наличие файлов ресурсов**:
   Убедитесь, что в папке проекта находятся:
   - `icons/icon.png` (иконка приложения)
   - `notification.wav` (звуковой файл для уведомлений)
   - `styles.qss` (файл стилей Qt)

5. **Скомпилируйте ресурсы Qt**:
   Перед запуском приложения необходимо скомпилировать файл ресурсов `resources.qrc` в `resources_rc.py`:
   ```bash
   pyside6-rcc resources.qrc -o resources_rc.py
   ```
   Эта команда создаёт Python-модуль `resources_rc.py`, содержащий иконки, звук и стили. Повторяйте эту команду, если изменяете `resources.qrc` или добавляете новые файлы.

## Структура проекта

- `main.py`: Точка входа приложения.
- `reminder_app.py`: Основная логика приложения (UI, таймер, трей, звук).
- `focus_spinbox.py`: Кастомный виджет для ввода интервала.
- `reminder_dialog.py`: Диалог для уведомлений.
- `title_bar.py`: Кастомная панель заголовка окна.
- `title_bar.pyi`: Заглушка для `mypy` (для типизации `TitleBar`).
- `resources.qrc`: Файл ресурсов Qt (иконки, звук, стили).
- `resources_rc.py`: Скомпилированный файл ресурсов (генерируется из `resources.qrc`).
- `icons/icon.png`: Иконка приложения.
- `notification.wav`: Звуковой файл для уведомлений.
- `styles.qss`: Файл стилей Qt.
- `mypy.ini`: Конфигурация для проверки типов с `mypy`.

## Запуск приложения

1. **Убедитесь, что `resources_rc.py` создан**:
   Если вы ещё не скомпилировали ресурсы, выполните:
   ```bash
   pyside6-rcc resources.qrc -o resources_rc.py
   ```

2. **Запустите приложение**:
   ```bash
   python main.py
   ```
   Или, если вы в виртуальном окружении:
   ```bash
   /home/mister/PycharmProjects/reminder_script/.venv/bin/python main.py
   ```

3. **Опционально: запуск с отображением окна**:
   Чтобы показать окно при запуске (вместо сворачивания в трей):
   ```bash
   python main.py --show
   ```

## Проверка типов с mypy

Для проверки типов используется `mypy` с конфигурацией из `mypy.ini`. Убедитесь, что установлены заглушки для PySide6:
```bash
pip install pyside6-stubs
```

Запустите проверку типов:
```bash
mypy --config-file mypy.ini main.py reminder_app.py focus_spinbox.py reminder_dialog.py
```

Конфигурация `mypy.ini` настроена для строгой типизации с игнорированием ошибок `[attr-defined]` для PySide6, psutil и `title_bar`, чтобы избежать проблем с динамическими атрибутами (например, сигналами Qt).

## Устранение проблем

### 1. Вывод FFmpeg в консоли
Если вы видите сообщения вроде:
```
qt.multimedia.ffmpeg: Using Qt multimedia with FFmpeg version 7.1.1 LGPL version 2.1 or later
Input #0, wav, from ':/notification.wav':
  Duration: 00:00:01.96, bitrate: 1411 kb/s
  ...
```
Это отладочный вывод FFmpeg, используемого PySide6 для обработки звука. Он подавляется автоматически в `main.py` с помощью:
```python
os.environ["QT_LOGGING_RULES"] = "qt.multimedia.ffmpeg=false"
```
Если вывод всё ещё появляется, проверьте:
- Версию PySide6:
  ```bash
  pip show PySide6
  ```
  Рекомендуется версия 6.7.0 или новее:
  ```bash
  pip install --upgrade PySide6
  ```
- Формат файла `notification.wav`. Попробуйте заменить его на другой WAV-файл (PCM, 44100 Hz, 16-bit, стерео).

### 2. Ошибки mypy `[attr-defined]`
Если `mypy` выдаёт ошибки вроде:
```
error: "QTimer" has no attribute "timeout" [attr-defined]
```
Убедитесь, что:
- В `mypy.ini` настроены игнорирования для `PySide6.*`, `psutil.*` и `title_bar`:
  ```toml
  [[tool.mypy.overrides]]
  module = ["PySide6.*", "psutil.*", "title_bar"]
  ignore_errors = true
  ```
- Файл `title_bar.pyi` существует и содержит:
  ```python
  from PySide6.QtWidgets import QWidget, QPushButton
  class TitleBar(QWidget):
      fullscreen_button: QPushButton
  ```
- Установлены `pyside6-stubs`:
  ```bash
  pip install --upgrade pyside6-stubs
  ```

### 3. Отсутствие уведомлений
Если уведомления (`ReminderDialog`) не отображаются:
- Проверьте консоль на сообщения:
  ```
  show_reminder вызван
  ReminderDialog.show() вызван
  ```
- Убедитесь, что `reminder_dialog.py` использует флаги `Qt.Tool | Qt.WindowStaysOnTopHint`.
- Попробуйте убрать `Qt.FramelessWindowHint` в `reminder_dialog.py`:
  ```python
  self.setWindowFlags(Qt.Tool | Qt.WindowStaysOnTopHint)
  ```

### 4. Ошибка с ресурсами
Если приложение не находит `:/icons/icon.png`, `:/notification.wav` или `:/styles.qss`:
- Убедитесь, что `resources.qrc` содержит:
  ```xml
  <!DOCTYPE RCC><RCC version="1.0">
  <qresource prefix="/">
      <file>icons/icon.png</file>
      <file>notification.wav</file>
      <file>styles.qss</file>
  </qresource>
  </RCC>
  ```
- Пересоберите `resources_rc.py`:
  ```bash
  pyside6-rcc resources.qrc -o resources_rc.py
  ```

## Планы по развитию
В будущем планируется создание скрипта `install_daemon.sh`, который настроит приложение как системный демон или добавит другую автоматизацию (например, автозапуск при включении компьютера). Это упростит использование приложения в фоновом режиме.