# Проверка копии и восстановление

Команды выполняются последовательно в одном терминале без sudo. Каждый запуск получает отдельный учебный каталог.

```sh
umask 077
work=$(mktemp -d /tmp/bp-user.XXXXXXXX) && cd "$work" || exit 1
mkdir source profiles
printf 'данные\n' > source/keep.txt
echo skip > source/skip.tmp
cat > profiles/demo.toml <<EOF
name = "demo"
source = "$work/source"
destination = "$work/backups"
exclude = ["*.tmp"]
keep_last = 2
schedule = "daily"
EOF
bp() { backup-pilot --profiles-dir "$work/profiles" "$@"; }
bp profiles list
bp profiles validate --config profiles/demo.toml
bp run demo --dry-run
test ! -e backups
```

Ожидаются имя `demo`, `Профиль demo: OK` и план с `keep.txt`. Путь назначения и источник должны быть раздельными. Маски применяются к относительному пути, `*.tmp` действует и во вложенных каталогах.

```sh
for i in 1 2 3; do echo "$i" >> source/keep.txt; bp run demo || break; done
bp snapshots demo
id=$(bp snapshots demo | tail -n 1)
bp verify demo "$id"
bp restore demo "$id" --dry-run
bp restore demo "$id" --to "$work/recovered"
cmp source/keep.txt recovered/keep.txt
test ! -e recovered/skip.tmp
bp prune demo
bp prune demo --apply
bp snapshots demo
```

После трёх запусков видно три ID. Проверка печатает `Snapshot: OK`, успешный `cmp` молчит. План очистки показывает старейший ID, после применения остаётся две копии. Без `--to` создаётся `./restored/demo-ID`. Список, проверка и восстановление работают при утраченном источнике. Для записи нужен доступ к блокировке в хранилище.

## Отказной сценарий

Только в созданном выше учебном каталоге повторите восстановление в занятую цель и испортите учебную копию.

```sh
bp restore demo "$id" --to "$work/recovered"
echo "$?"
printf X | dd of="$work/backups/demo/$id/data/keep.txt" bs=1 count=1 conv=notrunc status=none
bp verify demo "$id"
echo "$?"
bp restore demo "$id" --to "$work/refused"
echo "$?"
test ! -e "$work/refused"
cmp source/keep.txt recovered/keep.txt
```

Первый код равен 2, затем verify и restore возвращают 5. Каталог refused не появляется. Уже восстановленный файл сохраняется. Коды 3, 4 и 6 означают соответственно отказ доступа, ошибку ввода-вывода или внешней команды и занятую операцию. Проверьте права, свободное место или дождитесь завершения процесса. При ошибке целостности выберите другую проверенную версию.
