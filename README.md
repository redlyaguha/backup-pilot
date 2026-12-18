# Backup Pilot

Локальные резервные копии для Astra Linux Special Edition 1.8 x86-64. Кейс 04, проектный практикум МТУСИ.

**Кандидат v1.0.0-rc.2** · версия Debian `1.0.0~rc.2`. Для окончательной приёмки нужны [проверка на чистой Astra](https://github.com/redlyaguha/backup-pilot/issues/24) и [повторение по инструкции](https://github.com/redlyaguha/backup-pilot/issues/26).

## Установка без исходников

Скачайте **оба пакета и SHA256SUMS** из [выпуска v1.0.0-rc.2](https://github.com/redlyaguha/backup-pilot/releases/tag/v1.0.0-rc.2) в пустой каталог. Откройте в нём терминал. Нужны Python 3.11+, systemd и adduser из репозитория ОС. Для проверки обновления используйте [отдельный снимок ВМ и порядок обновления](docs/admin-guide.md). Для чистой установки выполните

```sh
sha256sum -c SHA256SUMS &&
sudo apt install ./backup-pilot_1.0.0.rc.2_amd64.deb
backup-pilot --version
backup-pilot --help
dpkg -L backup-pilot
```

Если проверка суммы или установка завершилась ошибкой, остановитесь. GitHub заменяет тильду в имени вложения на точку. Версия внутри пакета — `1.0.0~rc.2`. При чистой установке таймеры выключены. Для проверки от обычного пользователя запустите

```sh
sh /usr/lib/backup-pilot/accept-installed.sh
```

Должно быть по одной строке PASS для A1–A5 и код выхода 0. Проверка создаёт свой каталог в `/tmp`, меняет один байт учебной копии и намеренно вызывает отказ повторного восстановления и две ошибки целостности. Каталог остаётся для осмотра. [Критерии A2/A3 и форма отчёта](docs/test-plan.md).

## Где взять сборку и результаты CI

Предыдущая версия `rc.1` собрана из `ee9cc07`. [GitHub Actions](https://github.com/redlyaguha/backup-pilot/actions/runs/50206150540) и [конвейер GitFlic № 1](https://gitflic.ru/project/redlyaguha/backup-pilot/ci-cd/pipeline/1) прошли lint, 72 теста и сборку на этом коммите. Для `rc.2` сверяйте SHA и прогоны из [карточки приёмки](https://github.com/redlyaguha/backup-pilot/issues/24). [Зеркало GitFlic](https://gitflic.ru/project/redlyaguha/backup-pilot) · [все конвейеры](https://gitflic.ru/project/redlyaguha/backup-pilot/ci-cd).

В архивах CI имя пакета содержит тильду. Используйте один архив и его собственный `SHA256SUMS`. В Actions откройте распакованный каталог с пакетом, в GitFlic — его подкаталог `dist`. Выполните `sha256sum -c SHA256SUMS && sudo apt install ./backup-pilot_1.0.0~rc.2_amd64.deb`. [Сверка пакетов rc.1](https://github.com/redlyaguha/backup-pilot/issues/27).

## Как повторить вручную

Выполните [пример с новым профилем](docs/user-guide.md), затем [проверьте таймер и удаление](docs/admin-guide.md). Запишите результаты в [протокол](docs/test-plan.md). Для защиты есть [сценарий на 9 минут](docs/demo.md), [архитектура](docs/architecture.md), [чек-лист](CHECKLIST.md) и [история изменений](CHANGELOG.md).

## Сборка из репозитория

На Debian 12 с Python 3.11, coreutils и dpkg-deb выполните от обычного пользователя

```sh
sh scripts/lint.sh && sh scripts/test.sh && sh scripts/package.sh
(cd dist && sha256sum -c SHA256SUMS)
```

Результат находится в `dist/`. Для локального запуска есть `python3 -B backup-pilot --help`. Зависимостей из PyPI нет. [GitFlic и проверка зеркала](docs/gitflic.md) · [Команда](docs/team.md) · [Задачи](docs/backlog.md) · [Требования](docs/requirements/case-04.md) · [Правила PR](CONTRIBUTING.md).
