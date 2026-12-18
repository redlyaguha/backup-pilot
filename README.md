# Backup Pilot

Локальные резервные копии для Astra Linux Special Edition 1.8 x86-64. Кейс 04, проектный практикум МТУСИ.

**Кандидат v1.0.0-rc.1** · версия Debian `1.0.0~rc.1`. Для окончательной приёмки нужны [проверка на чистой Astra](https://github.com/redlyaguha/backup-pilot/issues/24) и [повторение по инструкции](https://github.com/redlyaguha/backup-pilot/issues/26).

## Установка без исходников

В [Product checks](https://github.com/redlyaguha/backup-pilot/actions/workflows/product.yml?query=branch%3Adev) выберите успешную сборку `dev` по SHA из задачи приёмки. Скачайте артефакт `backup-pilot-1.0.0~rc.1-…`, распакуйте в отдельный каталог. Откройте в нём терминал. Потребуются Python 3.11+, systemd и adduser из репозитория ОС. Для проверки обновления сначала выполните [шаги администратора](docs/admin-guide.md).

```sh
sha256sum -c SHA256SUMS &&
sudo apt install ./backup-pilot_1.0.0~rc.1_amd64.deb
backup-pilot --version
backup-pilot --help
dpkg -L backup-pilot
```

Сразу после установки таймеры выключены. Для проверки от обычного пользователя запустите

```sh
sh /usr/lib/backup-pilot/accept-installed.sh
```

Должны появиться пять строк `A1 PASS` … `A5 PASS`. Проверка создаёт свой каталог в `/tmp`, меняет один байт учебной копии и намеренно вызывает отказ повторного восстановления и две ошибки целостности. Код завершения всего сценария должен быть 0. Каталог остаётся для осмотра.

## Как повторить вручную

Выполните [пример с новым профилем](docs/user-guide.md), затем [проверьте таймер и удаление](docs/admin-guide.md). Запишите результаты в [протокол](docs/test-plan.md). Для защиты есть [сценарий на 9 минут](docs/demo.md), [архитектура](docs/architecture.md), [чек-лист](CHECKLIST.md) и [история изменений](CHANGELOG.md).

## Сборка из репозитория

На Debian 12 с Python 3.11, coreutils и dpkg-deb выполните от обычного пользователя

```sh
sh scripts/lint.sh && sh scripts/test.sh && sh scripts/package.sh
(cd dist && sha256sum -c SHA256SUMS)
```

Результат находится в `dist/`. Для локального запуска есть `python3 -B backup-pilot --help`. Зависимостей из PyPI нет. [GitFlic и проверка зеркала](docs/gitflic.md) · [Команда](docs/team.md) · [Задачи](docs/backlog.md) · [Требования](docs/requirements/case-04.md) · [Правила PR](CONTRIBUTING.md).
