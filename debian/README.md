# Debian-пакет

Первый `.deb` собирается в BP-17 без debhelper, через `dpkg-deb`.

## Файлы

- `control` — метаданные пакета (Package/Version/Architecture/Depends/Description).
- `postinst` — идемпотентное создание системного пользователя `backup-pilot`.
- `prerm` — на `remove` останавливает и отключает timer-экземпляры профилей.
- `postrm` — `systemctl daemon-reload` после удаления; на `purge` данные пользователя сохраняются.
- `changelog` — Debian changelog, устанавливается в `/usr/share/doc/backup-pilot/`.
- `backup-pilot` — launcher, устанавливается как `/usr/bin/backup-pilot`.

## Сборка

```sh
sh scripts/package.sh
```

Скрипт собирает staging-дерево и кладёт результат в `dist/backup-pilot_<version>_amd64.deb`.
Версия читается из `src/backup_pilot/__init__.py` и сверяется с `control`.

## Состав пакета

- `/usr/bin/backup-pilot` — запускатель.
- `/usr/lib/backup-pilot/backup_pilot/` — код приложения.
- `/lib/systemd/system/backup-pilot@.service` и `backup-pilot@.timer` — шаблоны systemd.
- `/etc/backup-pilot/profiles.d/` — каталог именных TOML-профилей.
- `/var/lib/backup-pilot/` — служебные данные.

## Политика обновления и удаления

- **Обновление** (`apt install` поверх предыдущей версии): `postinst` идемпотентен,
  `prerm` на upgrade ничего не делает — расписание и данные переживают обновление.
- **Remove** (`apt remove`): `prerm` останавливает и отключает активные
  `backup-pilot@*.timer`; `postrm` делает `systemctl daemon-reload`.
  Пользовательские снапшоты и профили сохраняются (они не принадлежат пакету).
- **Purge** (`apt purge`): дополнительно не удаляет `/var/lib/backup-pilot`
  (резервные копии) и `/etc/backup-pilot/profiles.d/*.toml` (профили). Системный
  пользователь `backup-pilot` намеренно не удаляется, чтобы не осиротить права
  на сохранённые данные.
- **Conffiles**: пакет не поставляет файлов-конфигов (профили создаёт пользователь),
  поэтому списка `conffiles` нет; политика сохранения пользовательских копий
  обеспечивается стандартным поведением dpkg.
