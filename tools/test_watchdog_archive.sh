#!/usr/bin/env bash
# Проверка правила сторожа: семейство книг в архиве не запускается.
#
# Берётся сам код сторожа (функция `dca_family_live` вырезается из
# `watchdog_book.sh`), а ответ даёт настоящий модуль правил: состав
# архива 28.12 объявлен там, и вторая копия списка здесь разошлась бы.
#
#     bash tools/test_watchdog_archive.sh
set -u
cd "$(dirname "$0")/.."
tmp=$(mktemp -d /tmp/wdarch-XXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -n '/^dca_family_live() {/,/^}/p' tools/watchdog_book.sh > "$tmp/fn.sh"
grep -q "dca_family_live" "$tmp/fn.sh" || { echo "ПАДЕНИЕ: функция сторожа не вырезалась"; exit 1; }
# shellcheck disable=SC1090
. "$tmp/fn.sh"
fail=0
check() { if eval "$2"; then echo "  ok   $1"; else echo "  ПАДЕНИЕ $1"; fail=1; fi; }

check "длинные книги в архиве — прогон не нужен" '! dca_family_live sit'
check "общий счёт в архиве — прогон не нужен" '! dca_family_live pair'
check "короткие книги живы — прогон идёт" 'dca_family_live h24'
# Отказ проверки не вправе остановить книги: правил нет — семейство живое.
check "правила не читаются — семейство считается живым" '(cd "$tmp" && dca_family_live sit)'
# Каждый из трёх блоков запуска стоит под проверкой своего семейства.
check "блок коротких книг под проверкой" 'grep -q "^if dca_family_live h24 && ! pgrep -f \"dca_paper/run_short.py\"" tools/watchdog_book.sh'
check "блок длинных книг под проверкой" 'grep -q "^if dca_family_live sit && ! pgrep -f \"dca_paper/run_paper.py\"" tools/watchdog_book.sh'
check "блок общего счёта под проверкой" 'grep -q "^if dca_family_live pair " tools/watchdog_book.sh'
# Выключатели судьи и AI lab: файл один на питон и на сторожа.
check "ветки судьи кассой под выключателем" 'grep -A1 "^if \[ ! -f research/ai_gate/JUDGE_OFF \]" tools/watchdog_book.sh | grep -q "ai_gate/gate_books.py"'
check "разбор путей под выключателем" 'grep -A1 "^if \[ ! -f research/ai_gate/JUDGE_OFF \]" tools/watchdog_book.sh | grep -q "ai_gate/path_review.py"'
check "недельная цепочка уроков под выключателем" 'grep -A1 "^if \[ ! -f research/ai_gate/LAB_OFF \]" tools/watchdog_book.sh | grep -q "ai_gate/lessons.py"'
check "проход правил книг-фильтров выключателем НЕ закрыт" '! grep -B1 "ai_gate/gate_run.py\" >/dev/null" tools/watchdog_book.sh | grep -q "JUDGE_OFF"'
check "выключатели лежат там, где их читает питон" '[ -f research/ai_gate/JUDGE_OFF ] && [ -f research/ai_gate/LAB_OFF ] && .venv/bin/python -c "
import sys; sys.path.insert(0, \"research/ai_gate\"); import switches as SW
sys.exit(0 if SW.judge_off() and SW.lab_off() else 1)"'
# Контроль: подставная функция «всегда живо» обязана уронить первую проверку.
dca_family_live() { return 0; }
check "подставное «всегда живо» кусается (контроль)" 'dca_family_live sit'

if [ "$fail" -ne 0 ]; then echo "есть падения"; exit 1; fi
echo "все проверки сторожа прошли"
