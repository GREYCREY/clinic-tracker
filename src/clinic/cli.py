import argparse
import logging
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path

from clinic.exceptions import ClinicError
from clinic.services import ClinicService
from clinic.storage import JsonStorage

logger = logging.getLogger(__name__)

Handler = Callable[[ClinicService, argparse.Namespace], None]


def setup_logging() -> None:
    """Настроить запись логов в файл (вызывается один раз при запуске)."""
    logging.basicConfig(
        filename="clinic.log",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def build_parser() -> argparse.ArgumentParser:
    """Собрать парсер аргументов командной строки с подкомандами."""
    parser = argparse.ArgumentParser(description="Система учёта пациентов и назначений")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data.json"),
        help="Путь к файлу с данными (указывается до команды)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    add_patient = subparsers.add_parser("add-patient", help="Добавить пациента")
    add_patient.add_argument("--policy", required=True)
    add_patient.add_argument("--name", required=True)
    add_patient.add_argument(
        "--birth",
        type=date.fromisoformat,
        required=True,
        help="Дата рождения в формате YYYY-MM-DD",
    )

    add_rx = subparsers.add_parser("add-rx", help="Добавить назначение пациенту")
    add_rx.add_argument("--policy", required=True)
    add_rx.add_argument("--drug", required=True)
    add_rx.add_argument("--dose", type=float, required=True, help="Доза в мг")

    subparsers.add_parser("list", help="Показать список пациентов")

    show = subparsers.add_parser("show", help="Показать информацию о пациенте")
    show.add_argument("--policy", required=True)

    import_cmd = subparsers.add_parser(
        "import", help="Импортировать назначения из файла"
    )
    import_cmd.add_argument("file", type=Path, help="Путь к файлу для импорта")

    report = subparsers.add_parser(
        "report", help="Найти назначения с превышением дозировки"
    )
    report.add_argument("--max-dose", type=float, required=True, help="Порог в мг")

    return parser


def cmd_add_patient(service: ClinicService, args: argparse.Namespace) -> None:
    """Добавить пациента."""
    patient = service.add_patient(args.policy, args.name, args.birth)
    print(f"Пациент {patient.name} успешно добавлен.")


def cmd_add_rx(service: ClinicService, args: argparse.Namespace) -> None:
    """Добавить назначение пациенту."""
    prescription = service.add_prescription(args.policy, args.drug, args.dose)
    print(
        f"Назначение {prescription.drug} ({prescription.dose_mg:g} мг) "
        "успешно добавлено."
    )


def cmd_list(service: ClinicService, args: argparse.Namespace) -> None:
    """Показать всех пациентов."""
    patients = service.list_patients()
    if not patients:
        print("Список пациентов пуст.")
        return
    for patient in patients:
        print(
            f"Полис: {patient.policy} | "
            f"Имя: {patient.name} | "
            f"Возраст: {patient.age}"
        )


def cmd_show(service: ClinicService, args: argparse.Namespace) -> None:
    """Показать карточку пациента."""
    patient = service.get_patient(args.policy)
    print(f"Полис: {patient.policy}")
    print(f"Имя: {patient.name}")
    print(f"Дата рождения: {patient.birth_date}")
    print("Назначения:")
    if not patient.prescriptions:
        print("  Назначений нет.")
        return
    for prescription in patient.prescriptions:
        print(
            f"  {prescription.drug} — {prescription.dose_mg:g} мг "
            f"({prescription.prescribed_at})"
        )


def cmd_import(service: ClinicService, args: argparse.Namespace) -> None:
    """Импортировать назначения из файла."""
    result = service.import_prescriptions(args.file)
    print(f"Импортировано: {result.imported}, пропущено: {result.skipped}")


def cmd_report(service: ClinicService, args: argparse.Namespace) -> None:
    """Показать назначения с дозой выше порога."""
    results = service.find_over_dose(args.max_dose)
    if not results:
        print("Назначений с превышением дозировки не найдено.")
        return
    for patient, prescription in results:
        print(
            f"Пациент: {patient.name} | "
            f"Полис: {patient.policy} | "
            f"Препарат: {prescription.drug} | "
            f"Доза: {prescription.dose_mg:g} мг"
        )


HANDLERS: dict[str, Handler] = {
    "add-patient": cmd_add_patient,
    "add-rx": cmd_add_rx,
    "list": cmd_list,
    "show": cmd_show,
    "import": cmd_import,
    "report": cmd_report,
}


def main(argv: list[str] | None = None) -> int:
    """Точка входа: выполнить команду и вернуть код выхода (0, 1 или 2)."""
    setup_logging()
    args = build_parser().parse_args(argv)

    try:
        service = ClinicService(JsonStorage(args.data))
        HANDLERS[args.command](service, args)
        return 0
    except ClinicError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    except Exception:
        logger.exception("Непредвиденная ошибка при выполнении команды")
        print("Внутренняя ошибка, подробности в clinic.log", file=sys.stderr)
        return 2