from pydantic import BaseModel , Field , computed_field , EmailStr , model_validator
from enum import Enum
from datetime import date
from typing import Optional , List

class Contact(BaseModel):
    phone : str = Field(...,pattern=r"^\+\d{1,3}-\d{6,14}$", examples=["+91-9734036506"])
    email : EmailStr

class Address(BaseModel):
    city : str 
    state : str
    pincode : str = Field(pattern='^\d{6}$')

class Gender(str, Enum):
    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"


class BloodGroup(str, Enum):
    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    AB_POS = "AB+"
    AB_NEG = "AB-"
    O_POS = "O+"
    O_NEG = "O-"


class AdmissionStatus(str, Enum):
    CRITICAL = "Critical"
    STABLE = "Stable"
    RECOVERING = "Recovering"
    DISCHARGED = "Discharged"

class Admission(BaseModel):
    adm_date : date
    discharge_date : Optional[date] = None
    department: str
    doctor: str
    ward: str
    bed_no: int = Field(..., ge=1)
    status: AdmissionStatus

    @model_validator(mode="after")
    def check_discharge_date(self):
        if self.discharge_date  and  self.discharge_date < self.adm_date:
            raise ValueError("discharge_date cannot be greater than admission date")
        return self

class Vitals(BaseModel):
    heart_rate_bpm: int = Field(..., ge=20, le=250)
    bp_systolic: int = Field(..., ge=40, le=300)
    bp_diastolic: int = Field(..., ge=20, le=200)
    temperature_c: float = Field(..., ge=30.0, le=45.0)
    spo2_percent: int = Field(..., ge=0, le=100)

    @model_validator(mode="after")
    def check_bp(self):
        if self.bp_diastolic >= self.bp_systolic:
            raise ValueError("bp_diastolic must be lower than bp_systolic")
        return self

class Medication(BaseModel):
    name: str
    frequency: str


class Insurance(BaseModel):
    provider: str
    covered: bool


class Billing(BaseModel):
    total_inr: int = Field(..., ge=0)
    paid: bool

class Patient(BaseModel):
    patient_id : str = Field(...,pattern=r'^PT\d+$')
    name: str
    age : int = Field(...,ge=0,le=130)
    gender : Gender
    blood_group : BloodGroup
    contact: Contact
    address: Address
    admission: Admission
    diagnosis: str
    vitals: Vitals
    medications: List[Medication] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    insurance: Insurance
    billing: Billing


class PatientRecords(BaseModel):
    """List of all the patients"""
    patients :List[Patient]

# if __name__ == "__main__":
#     sample = {
#         "patients": [
#             {
#                 "patient_id": "PT1001",
#                 "name": "Aarav Reddy",
#                 "age": 35,
#                 "gender": "Male",
#                 "blood_group": "A-",
#                 "contact": {"phone": "+91-9734036506", "email": "aarav.reddy1@example.com"},
#                 "address": {"city": "Hyderabad", "state": "Telangana", "pincode": "510605"},
#                 "admission": {
#                     "adm_date": "2026-12-08",
#                     "discharge_date": None,
#                     "department": "Orthopedics",
#                     "doctor": "Dr. Sameer Khan",
#                     "ward": "ICU",
#                     "bed_no": 2,
#                     "status": "Critical",
#                 },
#                 "diagnosis": "Femur fracture",
#                 "vitals": {
#                     "heart_rate_bpm": 65,
#                     "bp_systolic": 113,
#                     "bp_diastolic": 79,
#                     "temperature_c": 38.0,
#                     "spo2_percent": 90,
#                 },
#                 "medications": [{"name": "Ibuprofen 400mg", "frequency": "Thrice daily"}],
#                 "allergies": [],
#                 "insurance": {"provider": "None", "covered": True},
#                 "billing": {"total_inr": 119000, "paid": False},
#             }
#         ]
#     }
# records = PatientRecords.model_validate(sample)
# print(records.patients[0].name, records.patients[0].admission.status.value)
# print(records.model_dump_json(indent=2)[:300])