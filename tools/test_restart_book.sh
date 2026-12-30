#!/usr/bin/env bash
# Проверка `tools/restart_book.sh --keep-cycle`: перезапуск сборщика по
# памяти НЕ трогает циклы обучения, обычный перезапуск — трогает,
# неизвестный аргумент — отказ. Защита обучения (30.12): признак — флаг
# цикла с pid живого цикла, а не память; рычаг — аргумент `--force-cycle`,
# переменная окружения `FORCE_CYCLE` не читается и сборщику не достаётся.
# Гоняется сам скрипт во временном дереве с подставными
# pgrep/pkill/ps/git/sleep; подставной «питон» отмечает подъём сборщика
# файлом и записывает, что ему досталось в окружении.
#
#     bash tools/test_restart_book.sh
set -u
SRC="$(cd "$(dirname "$0")" && pwd)"
tmp=$(mktemp -d /tmp/rbook-XXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/tools" "$tmp/stubs" "$tmp/.venv/bin" "$tmp/research/b1_book/out" "$tmp/research/s8_loop/out"
FLAG="$tmp/research/s8_loop/out/train_wait.flag"
cp "$SRC/restart_book.sh" "$tmp/tools/restart_book.sh"
: > "$tmp/research/b1_book/out/collect.log"
# pgrep: сборщик жив, пока есть файл up; цикл жив, пока его не убили,
# и называет свой pid 4242. ps отдаёт память цикла из файла rss_kb.
cat > "$tmp/stubs/pgrep" <<'S'
#!/bin/sh
case "$*" in
  *collect.py*) [ -f "$TESTDIR/up" ] ;;
  *pretest*)    exit 1 ;;                       # предпросмотра давно нет
  *train.py*)   [ ! -f "$TESTDIR/killed_train" ] || exit 1
                case "$*" in *-d*) echo 4242 ;; esac ;;
  *) exit 1 ;;
esac
S
printf '#!/bin/sh\ncat "$TESTDIR/rss_kb" 2>/dev/null\nexit 0\n' > "$tmp/stubs/ps"
cat > "$tmp/stubs/pkill" <<'S'
#!/bin/sh
echo "pkill $*" >> "$TESTDIR/calls.log"
case "$*" in
  *collect.py*) rm -f "$TESTDIR/up" ;;
  *train.py*)   touch "$TESTDIR/killed_train" ;;
esac
exit 0
S
printf '#!/bin/sh\necho "git $*" >> "$TESTDIR/calls.log"\nexit 0\n' > "$tmp/stubs/git"
# Подставной sleep не нулевой: подъём идёт фоном (nohup … &), и нулевое
# ожидание спрашивало бы pgrep раньше, чем «питон» отметил подъём.
printf '#!/bin/sh\n/bin/sleep 0.3\n' > "$tmp/stubs/sleep"
printf '#!/bin/sh\ntouch "$TESTDIR/up"\necho "python $* ARENA=${MALLOC_ARENA_MAX:-} FORCE=${FORCE_CYCLE:-нет}" >> "$TESTDIR/calls.log"\nexit 0\n' \
    > "$tmp/.venv/bin/python"
chmod +x "$tmp/stubs/"* "$tmp/.venv/bin/python" "$tmp/tools/restart_book.sh"

fail=0
check() { if eval "$2"; then echo "  ok   $1"; else echo "  ПАДЕНИЕ $1"; fail=1; fi; }
ENVFORCE=""   # непусто — скрипт получает FORCE_CYCLE в окружении, как от отравленного сборщика
run() {   # $@ — аргументы скрипта; вывод в out.log, код в rc
    rm -f "$tmp/calls.log" "$tmp/killed_train"; touch "$tmp/up"
    if [ -n "$ENVFORCE" ]; then
        ( cd "$tmp" && TESTDIR="$tmp" PATH="$tmp/stubs:$PATH" FORCE_CYCLE="$ENVFORCE" \
            bash tools/restart_book.sh "$@" > "$tmp/out.log" 2>&1 ); rc=$?
    else
        ( cd "$tmp" && unset FORCE_CYCLE && TESTDIR="$tmp" PATH="$tmp/stubs:$PATH" \
            bash tools/restart_book.sh "$@" > "$tmp/out.log" 2>&1 ); rc=$?
    fi
}
killed() { grep -qF 'pkill -f s8_loop/train.py$' "$tmp/calls.log" 2>/dev/null; }
# цикл между часами: 1.6 ГБ, флага нет
echo 1626000 > "$tmp/rss_kb"; rm -f "$FLAG"

run
check "обычный перезапуск: сборщик остановлен и поднят" \
      '[ "$rc" = 0 ] && grep -q "pkill -f b1_book/collect.py" "$tmp/calls.log" && grep -q "python research/b1_book/collect.py --http 8765" "$tmp/calls.log"'
check "обычный перезапуск подтягивает код (деплой)" 'grep -q "git pull --rebase --autostash" "$tmp/calls.log"'
check "сборщик поднимается с MALLOC_ARENA_MAX=2" 'grep -q "collect.py --http 8765 ARENA=2" "$tmp/calls.log"'
check "обычный перезапуск останавливает цикл обучения (деплой)" \
      'grep -qF "pkill -f s8_loop/train.py\$" "$tmp/calls.log" && grep -q "перезапускаю циклы обучения" "$tmp/out.log"'

run --keep-cycle
check "--keep-cycle: сборщик остановлен и поднят" \
      '[ "$rc" = 0 ] && grep -q "pkill -f b1_book/collect.py" "$tmp/calls.log" && [ -f "$tmp/up" ]'
check "--keep-cycle: цикл обучения НЕ тронут" \
      '! grep -q "train.py" "$tmp/calls.log" && [ ! -f "$tmp/killed_train" ]'
check "--keep-cycle: причина названа в выводе" 'grep -q "не трогаю" "$tmp/out.log"'
check "--keep-cycle: код НЕ подтягивается (не деплой)" \
      '! grep -q "git pull" "$tmp/calls.log" && grep -q "код не подтягиваю" "$tmp/out.log"'

run --deploy-all
check "неизвестный аргумент — отказ, ничего не остановлено" \
      '[ "$rc" = 2 ] && [ ! -f "$tmp/calls.log" ]'

# --- защита обучения ------------------------------------------------------
# Идёт обучение: флаг с pid живого цикла, память 4.3 ГБ.
echo 4398000 > "$tmp/rss_kb"; printf '4242\n2026-12-29T20:19:32+00:00\n' > "$FLAG"
run
check "обучение идёт (флаг с pid цикла): цикл НЕ тронут, причина названа" \
      '[ "$rc" = 0 ] && ! killed && grep -q "НЕ трогаю: идёт обучение (флаг train_wait.flag, pid 4242, RSS 4294 МБ)" "$tmp/out.log"'
check "обучение идёт: сборщик всё равно перезапущен (деплой страниц)" \
      'grep -q "python research/b1_book/collect.py --http 8765" "$tmp/calls.log"'

# Случай 29.12: тот же деплой, но в окружении наследство FORCE_CYCLE=1.
ENVFORCE=1; run; ENVFORCE=""
check "FORCE_CYCLE=1 в окружении при обучении: цикл НЕ тронут (случай 29.12)" '[ "$rc" = 0 ] && ! killed'
check "FORCE_CYCLE в окружении назван в логе как проигнорированный" \
      'grep -q "FORCE_CYCLE=1 в окружении ПРОИГНОРИРОВАН" "$tmp/out.log"'
check "сборщик рождается БЕЗ FORCE_CYCLE: наследство обрывается" \
      'grep -q "collect.py --http 8765 ARENA=2 FORCE=нет" "$tmp/calls.log"'

run --force-cycle
check "--force-cycle при обучении: цикл остановлен, и это сказано громко" \
      '[ "$rc" = 0 ] && killed && grep -q "идёт обучение (pid 4242, RSS 4294 МБ) — останавливаю ПРИНУДИТЕЛЬНО" "$tmp/out.log"'
check "--force-cycle: сборщик и тут рождается без FORCE_CYCLE" \
      'grep -q "collect.py --http 8765 ARENA=2 FORCE=нет" "$tmp/calls.log"'

# Случай 28.12 22:24: матрица часа, 2.7–4.2 ГБ, обучения нет.
echo 4321000 > "$tmp/rss_kb"; rm -f "$FLAG"
run
check "тяжёлый цикл БЕЗ флага (матрица часа, 4.2 ГБ): деплой цикл перезапускает" \
      '[ "$rc" = 0 ] && killed && grep -q "обучения нет: флага train_wait.flag нет (RSS цикла 4219 МБ)" "$tmp/out.log"'

# Флаг упавшего цикла: pid не тот, что у живого.
printf '777\n2026-12-30T00:07:59+00:00\n' > "$FLAG"
run
check "флаг с чужим pid — мусор: цикл перезапущен, причина названа" \
      '[ "$rc" = 0 ] && killed && grep -q "назван pid 777, а это не живой цикл" "$tmp/out.log"'
: > "$FLAG"
run
check "пустой флаг обучением не считается" '[ "$rc" = 0 ] && killed'

printf '4242\n2026-12-29T20:19:32+00:00\n' > "$FLAG"
run --keep-cycle --force-cycle
check "--keep-cycle вместе с --force-cycle — отказ, ничего не остановлено" \
      '[ "$rc" = 2 ] && [ ! -f "$tmp/calls.log" ]'

# Отрицательные контроли защиты: каждая подделка обязана уронить свою проверку.
cp "$tmp/tools/restart_book.sh" "$tmp/tools/restart_book.good"
# (1) прежний рычаг: переменная окружения снова принуждает.
sed -i 's/^unset FORCE_CYCLE$/[ "${FORCE_CYCLE:-0}" = 1 ] \&\& FORCE=1/' "$tmp/tools/restart_book.sh"
grep -q '^\[ "${FORCE_CYCLE:-0}" = 1 \] && FORCE=1$' "$tmp/tools/restart_book.sh" || { echo "ПАДЕНИЕ: подделка 1 не легла"; exit 1; }
ENVFORCE=1; run; ENVFORCE=""
check "подделка «рычаг из окружения» кусается (контроль): обучение убито" 'killed'
check "та же подделка отдаёт FORCE_CYCLE сборщику (контроль)" \
      'grep -q "collect.py --http 8765 ARENA=2 FORCE=1" "$tmp/calls.log"'
cp "$tmp/tools/restart_book.good" "$tmp/tools/restart_book.sh"
# (2) прежний признак: память вместо флага.
sed -i 's/^training=0$/training=0; [ "$train_rss_mb" -gt 2000 ] \&\& flag_pid=4242/' "$tmp/tools/restart_book.sh"
grep -q 'training=0; \[ "$train_rss_mb" -gt 2000 \] && flag_pid=4242' "$tmp/tools/restart_book.sh" || { echo "ПАДЕНИЕ: подделка 2 не легла"; exit 1; }
echo 4321000 > "$tmp/rss_kb"; rm -f "$FLAG"
run
check "подделка «признак по памяти» кусается (контроль): матрица часа принята за обучение" '! killed'
cp "$tmp/tools/restart_book.good" "$tmp/tools/restart_book.sh"
cmp -s "$tmp/tools/restart_book.sh" "$SRC/restart_book.sh" || { echo "ПАДЕНИЕ: скрипт после контролей не тот"; exit 1; }
echo 1626000 > "$tmp/rss_kb"; rm -f "$FLAG"

# Отрицательный контроль: подделка без проверки флага обязана уронить
# «цикл не тронут». Сперва доказываем, что подделка легла.
sed -i '/^if \[ "\$KEEP_CYCLE" = 1 \]; then$/,/^fi$/d' "$tmp/tools/restart_book.sh"
grep -q '^if \[ "$KEEP_CYCLE" = 1 \]; then$' "$tmp/tools/restart_book.sh" && { echo "ПАДЕНИЕ: подделка не легла"; exit 1; }
run --keep-cycle
check "подделка без флага кусается (контроль): цикл убит" \
      'grep -qF "pkill -f s8_loop/train.py\$" "$tmp/calls.log"'
cp "$tmp/tools/restart_book.good" "$tmp/tools/restart_book.sh"

if [ "$fail" -ne 0 ]; then echo "есть падения"; exit 1; fi
echo "все проверки перезапуска сборщика прошли"
