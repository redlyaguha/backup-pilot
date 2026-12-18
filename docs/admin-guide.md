# Установка, расписание и откат

Работайте на чистой учебной Astra SE 1.8 x86-64. Сохраните снимок ВМ. Запишите версию ОС, режим защиты, `python3 -V` и `systemctl --version`. Для чистой установки следуйте [README](../README.md). Для обновления сначала проверьте SHA256SUMS из [комплекта приёмки](https://github.com/redlyaguha/backup-pilot/releases/tag/v1.0.0-rc.1) и выполните `sudo apt install ./backup-pilot_0.1.1_amd64.deb`, затем выполните те же команды установки кандидата. Сверьте версии через `dpkg-query -W backup-pilot`. Сохраните тестовый профиль, копию и состояние включённого таймера между установками.

## Расписание systemd

Пакет устанавливает шаблоны и создаёт непривилегированную учётную запись `backup-pilot`. Следующий пример предназначен для чистой ВМ без существующего профиля `bptest`. Для проверки обновления его можно выполнить до установки кандидата.

```sh
sudo install -d -o root -g root -m 0755 /var/lib/backup-pilot/bptest
sudo install -d -o backup-pilot -g backup-pilot -m 0700 /var/lib/backup-pilot/bptest/source /var/lib/backup-pilot/bptest/backups
sudo -u backup-pilot sh -c 'echo demo > /var/lib/backup-pilot/bptest/source/example'
sudo install -m 0644 -o root -g root /dev/stdin /etc/backup-pilot/profiles.d/bptest.toml <<'EOF'
name = "bptest"
source = "/var/lib/backup-pilot/bptest/source"
destination = "/var/lib/backup-pilot/bptest/backups"
exclude = ["*.tmp"]
keep_last = 2
schedule = "*-*-* *:*:00"
EOF
sudo -u backup-pilot backup-pilot run bptest --dry-run
sudo backup-pilot schedule bptest enable --dry-run
sudo backup-pilot schedule bptest enable
backup-pilot schedule bptest status
```

В Bash дождитесь ближайшей полной минуты и завершения службы. Проверьте появление нового ID и успешный запуск в журнале. После проверки отключите расписание.

```sh
sudo journalctl -u backup-pilot@bptest.service -n 30 --no-pager
sudo -u backup-pilot backup-pilot snapshots bptest
sudo backup-pilot schedule bptest disable --dry-run
sudo backup-pilot schedule bptest disable
backup-pilot schedule bptest status
```

Настройки сохраняются в `/etc/systemd/system/backup-pilot@bptest.timer.d/50-backup-pilot-schedule.conf`. Повторный enable применяет новый OnCalendar. При сбое CLI пытается вернуть старую конфигурацию и состояние. Если откат не завершился, остановите таймер, проверьте журнал и вернитесь к снимку ВМ. Не разрешайте другим пользователям изменять профили, копии или родительские каталоги.

## Удаление и возврат

На отдельном проходе оставьте таймер включённым перед удалением. Дождитесь окончания копирования. Выполните по очереди

```sh
sudo apt remove backup-pilot
systemctl is-active backup-pilot@bptest.timer
sudo apt purge backup-pilot
sudo test -f /etc/backup-pilot/profiles.d/bptest.toml
sudo ls /var/lib/backup-pilot/bptest/backups/bptest
```

Ожидается неактивный или отсутствующий таймер и сохранение профиля и данных. Пользователь службы остаётся владельцем копий. Для возврата к 0.1.1 восстановите снимок ВМ либо после удаления установите сохранённый `sudo apt install ./backup-pilot_0.1.1_amd64.deb`. Старая программа не поддерживает все команды кандидата. До возврата сохраните новые данные отдельно.
