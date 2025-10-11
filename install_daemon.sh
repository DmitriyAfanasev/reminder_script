#!/bin/bash
# Установка демона для ReminderApp на Ubuntu

# Проверка запуска от root
if [ "$EUID" -ne 0 ]; then
    echo "Пожалуйста, запустите с правами root (используйте sudo)"
    exit 1
fi

# Установка зависимостей
apt-get update
apt-get install -y python3 python3-pip python3-venv libpulse-dev

# Создание виртуального окружения
VENV_DIR="/opt/reminder_app/venv"
mkdir -p /opt/reminder_app
python3 -m venv $VENV_DIR
source $VENV_DIR/bin/activate

# Установка необходимых пакетов
pip install PySide6 psutil pygame pulsectl

# Копирование файлов приложения (предполагается, что reminder_app.py, icon.png и notification.wav находятся в текущей директории)
cp src/reminder_app.py /opt/reminder_app/
cp icons/icon.png /opt/reminder_app/
cp notification.wav /opt/reminder_app/

# Создание файла службы systemd
cat > /etc/systemd/system/reminder-app.service << EOF
[Unit]
Description=Reminder App Daemon
After=graphical.target

[Service]
ExecStart=$VENV_DIR/bin/python /opt/reminder_app/reminder_app.py
Restart=always
User=$SUDO_USER
WorkingDirectory=/opt/reminder_app
Environment=DISPLAY=:0

[Install]
WantedBy=multi-user.target
EOF

# Установка прав доступа
chown -R $SUDO_USER:$SUDO_USER /opt/reminder_app
chmod 644 /etc/systemd/system/reminder-app.service

# Активация и запуск службы
systemctl daemon-reload
systemctl enable reminder-app.service
systemctl start reminder-app.service

echo "Демон Reminder App установлен и запущен!"