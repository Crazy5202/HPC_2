#!/usr/bin/env python3
"""
MPI benchmark for mpi_complex_main.

Expected project layout:
    hpc_2/
      mpi_complex_main
      results/
        benchmark.py
        plot_benchmark.py

Run from the project root or from results/:
    python3 results/benchmark.py

The test matrix follows slide 10:
    N = 1000
    d = 10, 100, 1000, 2500, 5000, 7500, 10000
    MPI processes = 1, 2, 4
"""

import argparse
import csv
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

N = 1000
DIMENSIONS = [10, 100, 1000, 2500, 5000, 7500, 10000]
PROCESS_COUNTS = [1, 2, 4]
TIME_RE = re.compile(r"Time\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*sec", re.IGNORECASE)


def project_root() -> Path:
    here = Path(__file__).resolve().parent
    return here.parent if here.name == "results" else here


def run_once(mpirun: str, executable: Path, n: int, d: int,
             processes: int, timeout: float) -> tuple[float, str]:
    command = [
        mpirun, "-np", str(processes), str(executable),
        str(n), str(d)
    ]
    completed = subprocess.run(
        command,
        cwd=executable.parent,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
    )
    output = completed.stdout

    if completed.returncode != 0:
        raise RuntimeError(
            f"Команда завершилась с кодом {completed.returncode}:\n"
            f"{' '.join(command)}\n\nВывод:\n{output}"
        )

    match = TIME_RE.search(output)
    if not match:
        raise RuntimeError(
            "Не удалось найти строку 'Time = ... sec' в выводе программы.\n"
            f"Команда: {' '.join(command)}\nВывод:\n{output}"
        )

    return float(match.group(1)), output


def main() -> int:
    root = project_root()
    parser = argparse.ArgumentParser(
        description="Измерение времени MPI-программы по тестовому плану слайда 10."
    )
    parser.add_argument(
        "--exe", default=str(root / "mpi_complex_main"),
        help="Путь к исполняемому файлу (по умолчанию ./mpi_complex_main)."
    )
    parser.add_argument("--mpirun", default="mpirun", help="Команда mpirun.")
    parser.add_argument("--repeats", type=int, default=7,
                        help="Число учитываемых запусков для каждой конфигурации.")
    parser.add_argument("--warmups", type=int, default=1,
                        help="Число предварительных запусков, не попадающих в CSV.")
    parser.add_argument("--timeout", type=float, default=180.0,
                        help="Тайм-аут одного запуска в секундах.")
    parser.add_argument("--n", type=int, default=N, help="Число точек N.")
    args = parser.parse_args()

    executable = Path(args.exe).expanduser().resolve()
    if not executable.is_file():
        print(f"Не найден исполняемый файл: {executable}", file=sys.stderr)
        print("Сначала соберите программу: Ctrl+Shift+B", file=sys.stderr)
        return 2
    if args.repeats < 1 or args.warmups < 0 or args.n <= 0:
        parser.error("--repeats должен быть >= 1, --warmups >= 0, --n > 0")

    results_dir = root / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    raw_path = results_dir / "benchmark_raw.csv"
    summary_path = results_dir / "benchmark_summary.csv"

    raw_rows = []
    summary_rows = []
    total = len(DIMENSIONS) * len(PROCESS_COUNTS)

    print(f"Исполняемый файл: {executable}")
    print(f"N={args.n}; процессы={PROCESS_COUNTS}; размерности={DIMENSIONS}")
    print(f"Повторов: {args.repeats}; предварительных запусков: {args.warmups}")
    print("Время берётся из MPI_Wtime, напечатанного самой программой.\n")

    config_index = 0
    for d in DIMENSIONS:
        for processes in PROCESS_COUNTS:
            config_index += 1
            print(f"[{config_index}/{total}] d={d}, процессов={processes}")

            for warmup in range(args.warmups):
                run_once(args.mpirun, executable, args.n, d,
                         processes, args.timeout)

            times = []
            for repetition in range(1, args.repeats + 1):
                elapsed, output = run_once(
                    args.mpirun, executable, args.n, d,
                    processes, args.timeout
                )
                times.append(elapsed)
                raw_rows.append({
                    "N": args.n,
                    "d": d,
                    "processes": processes,
                    "repetition": repetition,
                    "time_sec": f"{elapsed:.9f}",
                })
                print(f"  запуск {repetition}: {elapsed:.6f} с")

            median_time = statistics.median(times)
            mean_time = statistics.mean(times)
            stdev_time = statistics.stdev(times) if len(times) > 1 else 0.0
            summary_rows.append({
                "N": args.n,
                "d": d,
                "processes": processes,
                "repeats": args.repeats,
                "mean_time_sec": f"{mean_time:.9f}",
                "median_time_sec": f"{median_time:.9f}",
                "stdev_time_sec": f"{stdev_time:.9f}",
            })
            print(f"  медиана: {median_time:.6f} с\n")

    with raw_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "N", "d", "processes", "repetition", "time_sec"
        ])
        writer.writeheader()
        writer.writerows(raw_rows)

    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "N", "d", "processes", "repeats", "mean_time_sec",
            "median_time_sec", "stdev_time_sec"
        ])
        writer.writeheader()
        writer.writerows(summary_rows)

    print("Бенчмарк завершён.")
    print(f"Все измерения: {raw_path}")
    print(f"Сводная таблица: {summary_path}")
    print("Для построения графиков выполните: python3 results/plot_benchmark.py")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.TimeoutExpired as exc:
        print(f"Тайм-аут запуска: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except (RuntimeError, OSError) as exc:
        print(f"Ошибка бенчмарка: {exc}", file=sys.stderr)
        raise SystemExit(1)
