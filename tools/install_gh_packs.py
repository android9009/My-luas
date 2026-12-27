#!/usr/bin/env python3
"""
Установка клауд-локаций как паков для NadeHelper (Luas/nl/gh.lua).

gh.lua грузит пак из папки:
    nl\\scripts\\grenade helper\\packs\\<name>.json
Формат файла: { "<map>": [ {weapon, position, viewangles, name, ...}, ... ] }

Скрипт:
  * проверяет каждый выбранный JSON (парсится, это объект карт);
  * копирует его в папку packs под именем <name>.json;
  * печатает строки для списка NadeHelper.PACKS в gh.lua (если нужно подключить).

Примеры (Windows, из папки репозитория):
  python tools\\install_gh_packs.py "gh location\\cloud\\73-Macallan-kitty.json" --name kitty2 ^
      --dest "%USERPROFILE%\\AppData\\Roaming\\neverlose\\scripts\\grenade helper\\packs"

  python tools\\install_gh_packs.py "gh location\\cloud\\*.json" --dry-run

Без --dest скрипт ничего не копирует, только проверяет.
Для большого количества файлов НЕ ставьте всё сразу: весь набор ~620 МБ
и загрузчик держит паки в памяти.
"""
import argparse
import glob
import json
import os
import shutil
import sys


def load_pack(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or not data:
        raise ValueError("корень JSON должен быть объектом карт")
    for map_name, lineups in data.items():
        if not isinstance(lineups, list):
            raise ValueError(f"карта {map_name!r}: ожидается список")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="JSON-файлы (можно маской)")
    ap.add_argument("--name", help="имя пака (только для одного файла); по умолчанию — имя файла")
    ap.add_argument("--dest", help="папка packs для копирования")
    ap.add_argument("--dry-run", action="store_true", help="только проверка, без копирования")
    ap.add_argument("--max-mb", type=float, default=20.0,
                    help="предупреждать, если один пак больше этого размера (МБ)")
    args = ap.parse_args()

    files = []
    for pattern in args.inputs:
        matched = sorted(glob.glob(pattern)) or [pattern]
        files.extend(matched)
    if args.name and len(files) != 1:
        ap.error("--name можно использовать только с одним файлом")

    ok_names, failed = [], []
    for path in files:
        if not os.path.isfile(path):
            failed.append((path, "файл не найден"))
            continue
        name = args.name or os.path.splitext(os.path.basename(path))[0]
        size_mb = os.path.getsize(path) / 1e6
        try:
            data = load_pack(path)
        except Exception as e:  # noqa: BLE001
            failed.append((path, str(e)))
            continue
        total = sum(len(v) for v in data.values())
        warn = "  [БОЛЬШОЙ]" if size_mb > args.max_mb else ""
        print(f"OK {name:<28} карт={len(data):<3} гранат={total:<6} {size_mb:7.1f} МБ{warn}  <- {os.path.basename(path)}")
        if args.dest and not args.dry_run:
            os.makedirs(args.dest, exist_ok=True)
            shutil.copyfile(path, os.path.join(args.dest, name + ".json"))
        ok_names.append(name)

    if failed:
        print("\nОшибки:")
        for p, why in failed:
            print(f"  {p}: {why}")

    if ok_names:
        print("\nЕсли хотите, чтобы gh.lua подгружал эти паки, добавьте в NadeHelper.PACKS:")
        for n in ok_names:
            print(f'    "{n}",')
    return 1 if failed and not ok_names else 0


if __name__ == "__main__":
    sys.exit(main())
