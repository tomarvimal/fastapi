from fastapi import FastAPI , HTTPException , Path ,Query
from fastapi.responses import JSONResponse
import json 
from typing import Optional ,List
from patients import Patient
app = FastAPI()


def load_data():
    with open('patients.json','r') as f:
        data = json.load(f)

    patient_map = {p["patient_id"]:p for p in data["patients"]}
    return patient_map


@app.get('/') 
def hello():
    return {"message" : "Hello world!"}

@app.get("/about")
def about():
    return {"message" : "Patient information"}

@app.get('/patients')
def list_patients():
    return list(load_data().values())

@app.get('/patients/{patient_id}')
def view_patient(patient_id : str  = Path(...,description="The id of the patient in the database",examples=["PT1001"])):
    patient_map = load_data()

    patient_info = patient_map.get(patient_id,None)
    if patient_info is  None:
        raise HTTPException(status_code=404,detail="Patient id not found")
    return patient_info

#get all the patients sorted by age
@app.get('/sort')
def sort_patients(
    sort_by : str = Query('age' , description='age or billing'),
    order : str = Query('asc',description="ascending or descending")
):
    valid = {'age': lambda p :p['age'],
             'billing' : lambda p :p['billing']['total_inr']}
    if sort_by not in valid:
        raise HTTPException(status_code=400,detail='sort nby age or billing')
    if order not in ['asc' , 'desc']:
        raise HTTPException(status_code=400,detail='order must be asc or desc')

    patient_map = load_data()
    patients = list(patient_map.values())

    sorted_patients = sorted(
        patients,
        key = valid[sort_by],
        reverse=(order == 'desc')
    )
    return sorted_patients

@app.get('/filter_by')
def filter_by(
    paid :Optional[bool] = Query(default=None,description="true = Bill paid  , False = Unpaid"),
    status :Optional[str] = Query(None,description='e.g critical , stable '),
    department : Optional[str] =Query(None),
    min_age: Optional[int] = Query(None, ge=0),
    max_age: Optional[int] = Query(None, ge=0),
):
    patients = list(load_data().values())

    if paid is not None:
        patients = [p for p in patients if p["billing"]["paid"] == paid]

    if status is not None:
        patients = [p for p in patients if p["admission"]["status"].lower() == status.lower()]

    if department is not None:
        patients = [p for p in patients if p["admission"]["department"].lower() == department.lower()]

    if min_age is not None:
        patients = [p for p in patients if p["age"] >= min_age]

    if max_age is not None:
        patients = [p for p in patients if p["age"] <= max_age]

    return patients


def save_data(patient_map):
    with open('patients.json' , 'w') as f:
        json.dump({"patients":list(patient_map.values())},f,indent=2)

@app.post('/create')
def create_patient(patient : Patient):
    patient_map = load_data()

    if patient.patient_id in patient_map:
        raise HTTPException(status_code=400 , detail="patient id already in the DB")

    patient_map[patient.patient_id] = patient.model_dump(mode = "json")

    save_data(patient_map)
    return JSONResponse(status_code=201,content={"message": "Patient created successfully"})