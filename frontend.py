import datetime as dt

import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Patients Dashboard", page_icon="🏥", layout="wide")

GENDERS = ["Male", "Female", "Other"]
BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
STATUSES = ["Critical", "Stable", "Recovering", "Discharged"]


# ---------- API helpers ----------
def api(method, path, **kwargs):
    """Returns (ok, status_code, data). Never raises."""
    url = st.session_state.base_url.rstrip("/") + path
    try:
        r = requests.request(method, url, timeout=10, **kwargs)
        try:
            data = r.json()
        except ValueError:
            data = r.text
        return r.ok, r.status_code, data
    except requests.RequestException as e:
        return False, 0, str(e)


def as_list(data):
    return list(data.values()) if isinstance(data, dict) else data


def flatten(patients):
    rows = []
    for p in patients:
        rows.append({
            "ID": p["patient_id"],
            "Name": p["name"],
            "Age": p["age"],
            "Gender": p["gender"],
            "Blood": p["blood_group"],
            "Department": p["admission"]["department"],
            "Doctor": p["admission"]["doctor"],
            "Ward": p["admission"]["ward"],
            "Status": p["admission"]["status"],
            "Diagnosis": p["diagnosis"],
            "Total (INR)": p["billing"]["total_inr"],
            "Paid": p["billing"]["paid"],
        })
    return pd.DataFrame(rows)


def show_error(code, data):
    if code == 422 and isinstance(data, dict):
        st.error("Validation failed")
        for err in data.get("detail", []):
            loc = " → ".join(str(x) for x in err["loc"] if x != "body")
            st.write(f"- **{loc}**: {err['msg']}")
    elif code == 0:
        st.error(f"Cannot reach the API: {data}")
    else:
        detail = data.get("detail") if isinstance(data, dict) else data
        st.error(f"{code}: {detail}")


# ---------- Sidebar ----------
st.session_state.setdefault("base_url", "http://127.0.0.1:8000")
with st.sidebar:
    st.title("🏥 Patients")
    st.text_input("API base URL", key="base_url")
    ok, code, _ = api("GET", "/")
    if ok:
        st.success("API connected")
    else:
        st.error("API not reachable")
        st.caption("Start it with: `uvicorn patients:app --reload`")
    if st.button("Refresh data", use_container_width=True):
        st.rerun()

ok, code, raw = api("GET", "/patients")
all_patients = as_list(raw) if ok else []

tab_dash, tab_list, tab_detail, tab_add = st.tabs(
    ["📊 Dashboard", "📋 Patients", "🔍 Patient detail", "➕ Add patient"]
)

# ---------- Dashboard ----------
with tab_dash:
    if not all_patients:
        st.info("No data yet. Connect the API or add a patient.")
    else:
        df = flatten(all_patients)
        unpaid = df[~df["Paid"]]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total patients", len(df))
        c2.metric("Critical", int((df["Status"] == "Critical").sum()))
        c3.metric("Unpaid bills", len(unpaid))
        c4.metric("Outstanding (INR)", f"{int(unpaid['Total (INR)'].sum()):,}")

        left, right = st.columns(2)
        with left:
            st.subheader("By status")
            st.bar_chart(df["Status"].value_counts())
        with right:
            st.subheader("By department")
            st.bar_chart(df["Department"].value_counts())

        st.subheader("Age distribution")
        bins = pd.cut(df["Age"], bins=[0, 18, 30, 45, 60, 130],
                      labels=["0-18", "19-30", "31-45", "46-60", "60+"])
        st.bar_chart(bins.value_counts().sort_index())

# ---------- Patients list ----------
with tab_list:
    f1, f2, f3, f4 = st.columns(4)
    paid = f1.selectbox("Bill", ["Any", "Paid", "Unpaid"])
    status = f2.selectbox("Status", ["Any"] + STATUSES)
    dept = f3.text_input("Department contains")
    age_range = f4.slider("Age range", 0, 120, (0, 120))

    s1, s2, _ = st.columns([1, 1, 2])
    sort_by = s1.selectbox("Sort by", ["None", "Age", "Billing"])
    order = s2.radio("Order", ["Ascending", "Descending"], horizontal=True)

    params = {}
    if paid != "Any":
        params["paid"] = str(paid == "Paid").lower()
    if status != "Any":
        params["status"] = status
    if dept.strip():
        params["department"] = dept.strip()
    if age_range[0] > 0:
        params["min_age"] = age_range[0]
    if age_range[1] < 120:
        params["max_age"] = age_range[1]

    ok, code, data = api("GET", "/filter_by", params=params)
    if not ok:
        show_error(code, data)
    else:
        patients = as_list(data)
        df = flatten(patients)
        if not df.empty and sort_by != "None":
            col = "Age" if sort_by == "Age" else "Total (INR)"
            df = df.sort_values(col, ascending=(order == "Ascending"))

        st.caption(f"{len(df)} patient(s) match")
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Paid": st.column_config.CheckboxColumn("Paid"),
                "Total (INR)": st.column_config.NumberColumn("Total (INR)", format="₹ %d"),
                "Age": st.column_config.NumberColumn("Age", format="%d"),
            },
        )
        if not df.empty:
            st.download_button("Download CSV", df.to_csv(index=False),
                               "patients.csv", "text/csv")

# ---------- Detail ----------
with tab_detail:
    ids = [p["patient_id"] for p in all_patients]
    if not ids:
        st.info("No patients available.")
    else:
        pid = st.selectbox("Select patient", ids)
        ok, code, p = api("GET", f"/patients/{pid}")
        if not ok or not isinstance(p, dict):
            show_error(code, p)
        else:
            adm, v, b = p["admission"], p["vitals"], p["billing"]
            st.header(f"{p['name']}  ·  {p['patient_id']}")
            st.caption(f"{p['age']} y · {p['gender']} · Blood group {p['blood_group']} · "
                       f"{adm['department']} · {adm['doctor']}")

            st.subheader("Vitals")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Heart rate", f"{v['heart_rate_bpm']} bpm")
            m2.metric("Blood pressure", f"{v['bp_systolic']}/{v['bp_diastolic']}")
            m3.metric("Temperature", f"{v['temperature_c']} °C",
                      "Fever" if v["temperature_c"] >= 37.5 else None, delta_color="inverse")
            m4.metric("SpO₂", f"{v['spo2_percent']} %",
                      "Low" if v["spo2_percent"] < 94 else None, delta_color="inverse")

            a, b_col = st.columns(2)
            with a:
                st.subheader("Admission")
                st.write(f"**Status:** {adm['status']}")
                st.write(f"**Ward / Bed:** {adm['ward']} / {adm['bed_no']}")
                st.write(f"**Admitted:** {adm['date']}")
                st.write(f"**Discharged:** {adm['discharge_date'] or 'Still admitted'}")
                st.write(f"**Diagnosis:** {p['diagnosis']}")
                st.subheader("Medications")
                if p["medications"]:
                    st.table(pd.DataFrame(p["medications"]))
                else:
                    st.caption("None")
                st.write("**Allergies:** " + (", ".join(p["allergies"]) or "None"))
            with b_col:
                st.subheader("Contact")
                st.write(f"📞 {p['contact']['phone']}")
                st.write(f"✉️ {p['contact']['email']}")
                ad = p["address"]
                st.write(f"📍 {ad['city']}, {ad['state']} - {ad['pincode']}")
                st.subheader("Billing")
                st.metric("Total", f"₹ {b['total_inr']:,}")
                st.write("✅ Paid" if b["paid"] else "❌ Unpaid")
                st.write(f"**Insurance:** {p['insurance']['provider']} "
                         f"({'covered' if p['insurance']['covered'] else 'not covered'})")

            with st.expander("Raw JSON"):
                st.json(p)

# ---------- Add patient ----------
with tab_add:
    with st.form("new_patient", clear_on_submit=False):
        st.subheader("Basic info")
        c1, c2, c3, c4, c5 = st.columns(5)
        patient_id = c1.text_input("Patient ID", placeholder="PT1002")
        name = c2.text_input("Name")
        age = c3.number_input("Age", 0, 130, 30)
        gender = c4.selectbox("Gender", GENDERS)
        blood = c5.selectbox("Blood group", BLOOD_GROUPS)

        st.subheader("Contact and address")
        c1, c2, c3, c4, c5 = st.columns(5)
        phone = c1.text_input("Phone", placeholder="+91-9812345678")
        email = c2.text_input("Email")
        city = c3.text_input("City")
        state = c4.text_input("State")
        pincode = c5.text_input("Pincode", max_chars=6)

        st.subheader("Admission")
        c1, c2, c3, c4 = st.columns(4)
        adm_date = c1.date_input("Admission date", dt.date.today())
        department = c2.text_input("Department")
        doctor = c3.text_input("Doctor")
        status = c4.selectbox("Status", STATUSES)
        c1, c2, c3 = st.columns(3)
        ward = c1.text_input("Ward")
        bed_no = c2.number_input("Bed no", 1, 999, 1)
        diagnosis = c3.text_input("Diagnosis")

        st.subheader("Vitals")
        c1, c2, c3, c4, c5 = st.columns(5)
        hr = c1.number_input("Heart rate (bpm)", 20, 250, 75)
        sys_bp = c2.number_input("BP systolic", 40, 300, 120)
        dia_bp = c3.number_input("BP diastolic", 20, 200, 80)
        temp = c4.number_input("Temp (°C)", 30.0, 45.0, 36.8, step=0.1)
        spo2 = c5.number_input("SpO₂ (%)", 0, 100, 98)

        st.subheader("Medications, insurance, billing")
        meds_text = st.text_area("Medications (one per line: name | frequency)",
                                 placeholder="Ibuprofen 400mg | Thrice daily", height=80)
        allergies_text = st.text_input("Allergies (comma separated)")
        c1, c2, c3, c4 = st.columns(4)
        ins_provider = c1.text_input("Insurance provider", value="None")
        ins_covered = c2.checkbox("Insurance covered")
        total = c3.number_input("Total bill (INR)", 0, step=500)
        bill_paid = c4.checkbox("Bill paid")

        submitted = st.form_submit_button("Create patient", type="primary")

    if submitted:
        meds = []
        for line in meds_text.splitlines():
            if "|" in line:
                n, f = line.split("|", 1)
                meds.append({"name": n.strip(), "frequency": f.strip()})

        payload = {
            "patient_id": patient_id.strip(),
            "name": name.strip(),
            "age": int(age),
            "gender": gender,
            "blood_group": blood,
            "contact": {"phone": phone.strip(), "email": email.strip()},
            "address": {"city": city.strip(), "state": state.strip(), "pincode": pincode.strip()},
            "admission": {
                "date": adm_date.isoformat(), "discharge_date": None,
                "department": department.strip(), "doctor": doctor.strip(),
                "ward": ward.strip(), "bed_no": int(bed_no), "status": status,
            },
            "diagnosis": diagnosis.strip(),
            "vitals": {
                "heart_rate_bpm": int(hr), "bp_systolic": int(sys_bp),
                "bp_diastolic": int(dia_bp), "temperature_c": float(temp),
                "spo2_percent": int(spo2),
            },
            "medications": meds,
            "allergies": [a.strip() for a in allergies_text.split(",") if a.strip()],
            "insurance": {"provider": ins_provider.strip(), "covered": ins_covered},
            "billing": {"total_inr": int(total), "paid": bill_paid},
        }
        ok, code, data = api("POST", "/create", json=payload)
        if ok:
            st.success(f"Patient {payload['patient_id']} created")
            st.balloons()
        else:
            show_error(code, data)
        with st.expander("Request payload"):
            st.json(payload)