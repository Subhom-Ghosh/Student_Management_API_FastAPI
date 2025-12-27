from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Annotated, Literal, Optional
import json
import os

app = FastAPI()

DATA_FILE = "students.json"


# -------------------- MODELS --------------------

class Student(BaseModel):
    id: Annotated[str, Field(..., description="Student ID", examples=["S001"])]
    name: Annotated[str, Field(..., description="Name of the student")]
    roll: Annotated[int, Field(..., description="Roll number")]
    gender: Annotated[Literal["male", "female"], Field(...)]
    semester: Annotated[int, Field(..., gt=0, lt=9)]


class StudentUpdate(BaseModel):
    name: Optional[str] = None
    roll: Optional[int] = None
    gender: Optional[Literal["male", "female"]] = None
    semester: Optional[int] = None


# -------------------- DATA HELPERS --------------------

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)


# -------------------- BUSINESS RULE HELPERS --------------------

def roll_exist_in_semester(data, roll, semester):
    for student in data.values():
        if student["roll"] == roll and student["semester"] == semester:
            return True
    return False


def roll_exist_in_semester_for_update(data, roll, semester, current_id):
    for sid, student in data.items():
        if sid == current_id:
            continue
        if student["roll"] == roll and student["semester"] == semester:
            return True
    return False


# -------------------- ROUTES --------------------

@app.get("/")
def home():
    return {"message": "Student Management API"}


@app.get("/view")
def view_students():
    data = load_data()
    if not data:
        return {"message": "No students found"}
    return data


@app.post("/create")
def create_student(student: Student):
    data = load_data()

    # ID conflict
    if student.id in data:
        raise HTTPException(
            status_code=409,
            detail="Student already exists"
        )

    # Roll + semester conflict
    if roll_exist_in_semester(data, student.roll, student.semester):
        raise HTTPException(
            status_code=409,
            detail=f"Roll {student.roll} already exists in semester {student.semester}"
        )

    data[student.id] = student.model_dump(exclude=["id"])
    save_data(data)

    return JSONResponse(
        status_code=201,
        content={"message": "Student created successfully"}
    )


@app.put("/edit/{student_id}")
def update_student(student_id: str, student_update: StudentUpdate):
    data = load_data()

    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    existing_student = data[student_id]
    updates = student_update.model_dump(exclude_unset=True)

    # Final roll & semester after update
    new_roll = updates.get("roll", existing_student["roll"])
    new_semester = updates.get("semester", existing_student["semester"])

    # Roll + semester conflict check
    if roll_exist_in_semester_for_update(
        data, new_roll, new_semester, student_id
    ):
        raise HTTPException(
            status_code=409,
            detail=f"Roll {new_roll} already exists in semester {new_semester}"
        )

    # Apply updates
    for key, value in updates.items():
        existing_student[key] = value

    # Validate final data
    validated_student = Student(
        id=student_id,
        **existing_student
    )

    data[student_id] = validated_student.model_dump(exclude=["id"])
    save_data(data)

    return {"message": "Student updated successfully"}


@app.delete('/delete/{student_id}')
def delete_student(student_id:str):
    data = load_data()

    if student_id not in data:
        raise HTTPException(status_code=404,detail='Student Not Found')
    
    del data[student_id]

    save_data(data)

    return JSONResponse(status_code=200, content={'message':'Student Deleted'})