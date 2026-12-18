# Команда и ответственность

| Участник | Роль из общих требований | Основная работа | Ревью |
|---|---|---|---|
| Рыбаченок Вадим, `@redlyaguha` | Application / доменная логика и интерфейс | CLI, профили, backup, dry-run, retention, валидация, архитектура, интеграция ошибок | Работы Ники |
| Лихачев Алексей, `@LikhachevAlexey` | Platform / DevOps | Astra-стенд, systemd, зависимости и права, `.deb`, локальная сборка, GitHub Actions и GitFlic CI, релизы | Работы Вадима |
| Ушакова Ника, `@Nikii-fnchek` | QA / integration | SHA-256 и verify, безопасный restore, unit/integration/acceptance, инструкции пользователя, demo | Работы Алексея |

Таблица отражает исходное распределение работы. У обоих участников есть Write в GitHub. Итоговую интеграцию, исправления, документацию и выпуск ведёт Вадим. Ника и Алексей совместно проверяют установленную сборку на Astra (#24) и повторяют демонстрацию по инструкции (#26). Для подтверждения вклада используйте реальные коммиты и ревью.

## Материалы для защиты

| Кто | Что показать в истории | Пример ревью чужой работы |
|---|---|---|
| Вадим | [Единые ошибки CLI](https://github.com/redlyaguha/backup-pilot/pull/39) и [исправления восстановления](https://github.com/redlyaguha/backup-pilot/commit/0ea2ebf) | [Первый пакет](https://github.com/redlyaguha/backup-pilot/pull/52) |
| Алексей | [Расписание](https://github.com/redlyaguha/backup-pilot/pull/43) и [пакет](https://github.com/redlyaguha/backup-pilot/pull/52) | [Ошибки CLI](https://github.com/redlyaguha/backup-pilot/pull/39) |
| Ника | [Проверка SHA-256](https://github.com/redlyaguha/backup-pilot/commit/70cd008) и [документация](https://github.com/redlyaguha/backup-pilot/pull/54) | [Расписание](https://github.com/redlyaguha/backup-pilot/pull/43) |

На репетиции каждый показывает свой коммит и конкретное замечание или решение по чужому PR. Объясните, когда копия считается завершённой, почему проверка SHA-256 нужна перед восстановлением и как таймер запускает тот же CLI. Исключения из обычного порядка одобрения отмечены в [#13](https://github.com/redlyaguha/backup-pilot/issues/13).
