from fastapi import FastAPI , HTTPException , Path
import json 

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
    return {"message" : "learning the apis"}

@app.get('/view')
def view():
    data = load_data()
    return data

@app.get('/patients/{patient_id}')
def view_patient(patient_id : str  = Path(...,description="The id of the patient in the database",examples="PT1001")):
    patient_map = load_data()

    patient_info = patient_map.get(patient_id,None)
    if patient_info is  None:
        raise HTTPException(status_code=404,detail="Patient id not found")
    return patient_info