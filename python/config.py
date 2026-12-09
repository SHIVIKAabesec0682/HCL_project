"""Shared domain constants and metadata for the Student Performance & Attendance pipeline."""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"
SQL_DIR = BASE_DIR / "sql"

SECTIONS = ["CS-A", "CS-B", "IT-A", "IT-B"]
STUDENTS_PER_SECTION = 30
ACADEMIC_YEAR = "2025-26"
SEMESTER = "Sem-4"
MIN_ATTENDANCE_PCT = 75.00

SUBJECTS = [
    {"subject_id": "SUB101", "subject_name": "Mathematics", "credits": 4, "max_marks": 100, "faculty_name": "Dr. Ananya Verma"},
    {"subject_id": "SUB102", "subject_name": "Database Systems", "credits": 4, "max_marks": 100, "faculty_name": "Prof. Rajesh Iyer"},
    {"subject_id": "SUB103", "subject_name": "Python Programming", "credits": 4, "max_marks": 100, "faculty_name": "Dr. Meera Kulkarni"},
    {"subject_id": "SUB104", "subject_name": "Data Structures", "credits": 4, "max_marks": 100, "faculty_name": "Prof. Vikram Nair"},
    {"subject_id": "SUB105", "subject_name": "Statistics", "credits": 3, "max_marks": 100, "faculty_name": "Dr. Kavita Rao"},
]

SUBJECT_METADATA = {sub["subject_id"]: sub for sub in SUBJECTS}
