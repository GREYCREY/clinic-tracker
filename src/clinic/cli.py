
import argparse
import logging
import sys
from datetime import date
from pathlib import Path

from clinic.exceptions import ClinicError
from clinic.services import ClinicService
from clinic.storage import JsonStorage

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    logging.basicConfig(
        filename="clinic.log",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Система учёта пациентов и назначений"
    )

    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data.json"),
        help="Путь к файлу с данными",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    # Добавление пациента
    add_patient_parser = subparsers.add_parser(
        "add-patient",
        help="Добавить пациента",
    )
    add_patient_parser.add_argument("--policy", required=True)
    add_patient_parser.add_argument("--name", required=True)
    add_patient_parser.add_argument(
        "--birth",
        type=date.fromisoformat,
        required=True,
        help="Дата рождения в формате YYYY-MM-DD",
    )

    # Добавление назначения
    add_rx_parser = subparsers.add_parser(
        "add-rx",
        help="Добавить назначение пациенту",
    )
    add_rx_parser.add_argument("--policy", required=True)
    add_rx_parser.add_argument("--drug", required=True)
    add_rx_parser.add_argument("--dose", type=float, required=True)

    # Список пациентов
    subparsers.add_parser(
        "list",
        help="Показать список пациентов",
    )

    # Информация о пациенте
    show_parser = subparsers.add_parser(
        "show",
        help="Показать информацию о пациенте",
    )
    show_parser.add_argument("--policy", required=True)

    # Импорт назначений
    import_parser = subparsers.add_parser(
        "import",
        help="Импортировать назначения из файла",
    )
    import_parser.add_argument(
        "file",
        type=Path,
        help="Путь к файлу для импорта",
    )

    # Отчёт о превышении дозировки
    report_parser = subparsers.add_parser(
        "report",
        help="Найти назначения с превышением дозировки",
    )
    report_parser.add_argument(
        "--max-dose",
        type=float,
        required=True,
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    setup_logging()

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        storage = JsonStorage(args.data)
        service = ClinicService(storage)

        if args.command == "add-patient":
            patient = service.add_patient(
                policy=args.policy,
                name=args.name,
                birth_date=args.birth,
            )
            print(f"Пациент {patient.name} успешно добавлен.")

        elif args.command == "add-rx":
            prescription = service.add_prescription(
                policy=args.policy,
                drug=args.drug,
                dose_mg=args.dose,
            )
            print(
                f"Назначение {prescription.drug} "
                f"({prescription.dose_mg} мг) успешно добавлено."
            )

        elif args.command == "list":
            patients = service.list_patients()

            if not patients:
                print("Список пациентов пуст.")
            else:
                today = date.today()

                for patient in patients:
                    age = today.year - patient.birth_date.year

                    if (
                        today.month,
                        today.day,
                    ) < (
                        patient.birth_date.month,
                        patient.birth_date.day,
                    ):
                        age -= 1

                    print(
                        f"Полис: {patient.policy} | "
                        f"Имя: {patient.name} | "
                        f"Возраст: {age}"
                    )

        elif args.command == "show":
            patient = service.get_patient(args.policy)

            print(f"Полис: {patient.policy}")
            print(f"Имя: {patient.name}")
            print(f"Дата рождения: {patient.birth_date}")
            print("Назначения:")

            if not patient.prescriptions:
                print("  Назначений нет.")
            else:
                for prescription in patient.prescriptions:
                    print(
                        f"  {prescription.drug} — "
                        f"{prescription.dose_mg} мг"
                    )

        elif args.command == "import":
            result = service.import_prescriptions(args.file)

            print(
                f"Импортировано: {result.imported}, "
                f"пропущено: {result.skipped}"
            )

        elif args.command == "report":
            results = service.find_over_dose(args.max_dose)

            if not results:
                print("Назначений с превышением дозировки не найдено.")
            else:
                for patient, prescription in results:
                    print(
                        f"Пациент: {patient.name} | "
                        f"Полис: {patient.policy} | "
                        f"Препарат: {prescription.drug} | "
                        f"Доза: {prescription.dose_mg} мг"
                    )

        return 0

    except ClinicError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1

    except Exception:
        logger.exception("Непредвиденная ошибка при выполнении команды")
        print(
            "Внутренняя ошибка, подробности в clinic.log",
            file=sys.stderr,
        )
        return 2
