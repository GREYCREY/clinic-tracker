import logging
from datetime import date
from pathlib import Path

from clinic.decorators import timed
from clinic.exceptions import DuplicatePatientError, PatientNotFoundError
from clinic.models import Patient, Prescription
from clinic.pipeline import ImportResult, parse_lines, read_lines
from clinic.storage import Storage

logger = logging.getLogger(__name__)

class ClinicService:
    def __init__(self, storage: Storage) -> None:
        self.storage = storage

    def add_patient(self, policy: str, name: str, birth_date: date) -> Patient:
        patients = self.storage.load()
        if policy in patients:
            raise DuplicatePatientError(policy)
        patient = Patient(policy, name, birth_date)
        patients[policy] = patient
        self.storage.save(patients)
        return patient

    def get_patient(self, policy: str) -> Patient:
        patients = self.storage.load()
        if policy not in patients:
            raise PatientNotFoundError(policy)
        return patients[policy]

    def list_patients(self) -> list[Patient]:
        patients_dict = self.storage.load()
        patients_list = list(patients_dict.values())
        patients_list_sorted = sorted(patients_list, key=lambda patient: patient.name)
        return patients_list_sorted

    def add_prescription(self, policy: str, drug: str, dose_mg: float) -> Prescription:
        patients = self.storage.load()
        if policy not in patients:
                raise PatientNotFoundError("Пациент с таким полисом отсутствует")
        prescription = Prescription(drug, dose_mg)
        patients[policy].add_prescription(prescription)
        self.storage.save(patients)
        return prescription

    @timed
    def import_prescriptions(self, path: Path) -> ImportResult:

        patients = self.storage.load()
        result = ImportResult()
        for policy, prescription in parse_lines(read_lines(path), result):
            if policy not in patients:
                logger.warning("Пациент отсутствует")
                result.skipped += 1
            else:
                patients[policy].add_prescription(prescription)
                result.imported += 1
        self.storage.save(patients)
        return result

    def find_over_dose(self, max_dose: float) -> list[tuple[Patient, Prescription]]:

        patients = self.storage.load()
        overdose = []
        for patient in patients.values():
            for prescription in patient.prescriptions:
                if prescription.dose_mg > max_dose:
                    overdose.append((patient, prescription))
        return overdose


