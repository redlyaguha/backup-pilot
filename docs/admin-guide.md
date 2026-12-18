# Установка, расписание и откат

Используйте два чистых снимка Astra SE 1.8 x86-64. Сохраните сведения об ОС, режиме защиты, `python3 -V` и `systemctl --version`. Если команда завершилась неожиданной ошибкой, остановитесь и запишите её. Примеры используют только учебный профиль `bptest`. Выполняйте их из каталога скачанных пакетов в одном терминале. Для [ручного примера](user-guide.md) откройте другой терминал.

## Выберите один из двух проходов

1. **Чистая установка.** Установите кандидат по [README](../README.md), убедитесь, что таймер сам не запустился. Создайте профиль и включите таймер по инструкции ниже. Перейдите к разделу «Проверка и отключение».
2. **Обновление.** На втором чистом снимке скачайте оба пакета и SHA256SUMS из [выпуска](https://github.com/redlyaguha/backup-pilot/releases/tag/v1.0.0-rc.3). Сначала установите предыдущую учебную версию.

```sh
sha256sum -c SHA256SUMS && sudo apt install ./backup-pilot_0.1.1_amd64.deb
dpkg-query -W backup-pilot
```

## Профиль и таймер для обоих проходов

Убедитесь, что `/var/lib/backup-pilot/bptest` и `/etc/backup-pilot/profiles.d/bptest.toml` ещё не существуют. Значение `is-active` до включения должно быть `inactive` или `unknown`. Для неактивного таймера нормален ненулевой код.

```sh
systemctl is-active backup-pilot@bptest.timer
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

Дождитесь ближайшей полной минуты и завершения службы. В журнале должна появиться запись успешного копирования, в списке — ID новой копии.

```sh
sudo journalctl -u backup-pilot@bptest.service -n 30 --no-pager
sudo -u backup-pilot backup-pilot snapshots bptest
```

## Только для обновления

Оставьте таймер включённым. Запомните ID, сравните данные и выполните обновление. Для пакета из GitHub Release имя файла содержит точку перед rc.

```sh
old=$(sudo -u backup-pilot backup-pilot snapshots bptest | tail -n 1)
base=/var/lib/backup-pilot/bptest
test -n "$old" &&
sudo cmp "$base/source/example" "$base/backups/bptest/$old/data/example" &&
sudo apt install ./backup-pilot_1.0.0.rc.3_amd64.deb
dpkg-query -W backup-pilot
systemctl is-enabled backup-pilot@bptest.timer
systemctl is-active backup-pilot@bptest.timer
sudo cmp "$base/source/example" "$base/backups/bptest/$old/data/example"
sudo -u backup-pilot backup-pilot verify bptest "$old"
echo "$?"
```

Ожидаются версия `1.0.0~rc.3`, `enabled`, `active` и успешный cmp. В 0.1.1 нет манифеста SHA-256. Старая копия остаётся на диске, её verify и restore возвращают 5. Не удаляйте её. Дождитесь следующего запуска на новой версии и проверьте новую копию.

```sh
new=$(sudo -u backup-pilot backup-pilot snapshots bptest | tail -n 1)
test -n "$new" && test "$new" != "$old" &&
sudo -u backup-pilot backup-pilot verify bptest "$new"
sh /usr/lib/backup-pilot/accept-installed.sh
```

Ожидается `Snapshot: OK` и десять PASS (A1–A5, TOML, ACCESS, WRITE, LOCK, APPLY). Если ID ещё не изменился, проверьте журнал и состояние службы.

## Проверка и отключение

На чистой установке проверьте отключение через CLI. **В проходе с обновлением пропустите этот блок**, чтобы проверить остановку активного таймера при удалении пакета.

```sh
sudo backup-pilot schedule bptest disable --dry-run
sudo backup-pilot schedule bptest disable
backup-pilot schedule bptest status
```

Ожидаются `inactive` и `disabled`. Файл расписания остаётся в `/etc/systemd/system/backup-pilot@bptest.timer.d/50-backup-pilot-schedule.conf`. Повторный enable применяет новый OnCalendar. При сбое CLI пытается вернуть старую конфигурацию и состояние. Если откат не завершился, остановите таймер, проверьте журнал и вернитесь к снимку ВМ.

## Удаление и возврат

Дождитесь завершения активного копирования. Запомните ID копии до удаления. После remove проверьте таймер, сохранность данных и профиля. Повторите проверки после purge.

```sh
saved=$(sudo -u backup-pilot backup-pilot snapshots bptest | tail -n 1)
base=/var/lib/backup-pilot/bptest
test -n "$saved" && sudo apt remove backup-pilot
systemctl is-active backup-pilot@bptest.timer
sudo test -f /etc/backup-pilot/profiles.d/bptest.toml
sudo cmp "$base/source/example" "$base/backups/bptest/$saved/data/example"
sudo apt purge backup-pilot
sudo test -f /etc/backup-pilot/profiles.d/bptest.toml
sudo cmp "$base/source/example" "$base/backups/bptest/$saved/data/example"
```

Ожидается неактивный или отсутствующий таймер. Обе проверки test и cmp должны завершиться с кодом 0. При ошибке остановки или отключения проверьте systemctl и повторите удаление. Пользователь службы остаётся владельцем копий. Для возврата к 0.1.1 восстановите снимок ВМ. Если снимка нет, сохраните новые данные отдельно и после удаления установите `sudo apt install ./backup-pilot_0.1.1_amd64.deb`. Старая программа не поддерживает все команды кандидата.
