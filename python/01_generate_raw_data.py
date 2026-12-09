"""
01_generate_raw_data.py
-----------------------
Generates synthetic, realistic raw datasets for the "Student Performance and
Attendance Dashboard" portfolio project (Domain: HR & Education).

Outputs (under data/raw/):
    - student_marks_raw.csv       (600 base records + injected duplicates/anomalies)
    - student_attendance_raw.csv  (600 base records + injected duplicates/anomalies)

Injected Edge Cases & Data Quality Issues:
    1. 120 students across 4 sections (CS-A, CS-B, IT-A, IT-B) x 5 subjects = 600 core records.
    2. Absent marks (>= 15): 'AB', 'Absent', NULL (empty string), and whitespace strings.
    3. Low attendance (< 75%): >= 25 records strictly below 75.00%, including borderline 74.80% vs 75.00%.
    4. Exact score ties: Deliberate top-performer ties (both subject-wise and overall totals)
       to verify RANK() vs DENSE_RANK().
    5. Messy formatting: Leading/trailing whitespace, inconsistent casing, exact & near-duplicate
       rows (>= 4), and exactly 2 invalid out-of-range marks (-5 and 108).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import (
    ACADEMIC_YEAR,
    RAW_DIR,
    SECTIONS,
    SEMESTER,
    STUDENTS_PER_SECTION,
    SUBJECTS,
)


SEED = 2026

FIRST_NAMES_M = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Shaurya", "Atharv", "Kabir", "Rohan", "Karan",
    "Dev", "Nikhil", "Pranav", "Siddharth", "Rahul", "Manish", "Varun",
    "Harsh", "Yash", "Anirudh", "Kunal", "Tarun", "Deepak", "Suresh", "Gaurav",
]

FIRST_NAMES_F = [
    "Aadhya", "Ananya", "Diya", "Pari", "Saanvi", "Aarohi", "Myra", "Ira",
    "Kavya", "Navya", "Meera", "Priya", "Sneha", "Pooja", "Riya",
    "Neha", "Shreya", "Aditi", "Tanvi", "Ishita", "Nandini", "Kritika",
    "Swati", "Divya", "Bhavna", "Simran", "Rashmi", "Komal", "Aishwarya", "Lakshmi",
]

LAST_NAMES = [
    "Sharma", "Verma", "Iyer", "Nair", "Kulkarni", "Patel", "Reddy", "Gupta",
    "Mehta", "Joshi", "Rao", "Singh", "Kumar", "Das", "Chatterjee",
    "Banerjee", "Menon", "Desai", "Agarwal", "Malhotra", "Kapoor", "Bhat",
    "Saxena", "Tiwari", "Pandey", "Mishra", "Chopra", "Sinha", "Bose", "Pillai",
]


def build_student_roster(rng: np.random.Generator) -> list[dict]:
    """Create 120 unique students distributed evenly across 4 class sections."""
    students: list[dict] = []
    used_names: set[str] = set()
    idx = 1

    for sec in SECTIONS:
        for _ in range(STUDENTS_PER_SECTION):
            gender = "F" if (idx % 2 == 0) else "M"
            pool = FIRST_NAMES_F if gender == "F" else FIRST_NAMES_M
            while True:
                first = pool[int(rng.integers(0, len(pool)))]
                last = LAST_NAMES[int(rng.integers(0, len(LAST_NAMES)))]
                full_name = f"{first} {last}"
                if full_name not in used_names:
                    used_names.add(full_name)
                    break

            students.append(
                {
                    "student_id": f"STU{idx:03d}",
                    "student_name": full_name,
                    "class_section": sec,
                    "gender": gender,
                    "academic_year": ACADEMIC_YEAR,
                    "semester": SEMESTER,
                }
            )
            idx += 1

    return students


def generate_raw_datasets() -> None:
    """Generate raw marks and attendance CSVs with realistic signals and injected edge cases."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    students = build_student_roster(rng)

    # Section difficulty / engagement offsets to create realistic analytical variance
    section_ability_offset = {
        "CS-A": 4.0,
        "CS-B": 1.5,
        "IT-A": 0.0,
        "IT-B": -2.0,
    }
    subject_difficulty_offset = {
        "SUB101": -2.5,  # Mathematics slightly tougher
        "SUB102": 1.5,   # Database Systems
        "SUB103": 3.0,   # Python Programming highest average
        "SUB104": -1.5,  # Data Structures
        "SUB105": 0.5,   # Statistics
    }

    marks_rows: list[dict] = []
    attendance_rows: list[dict] = []

    # Generate correlated baseline data for all 120 x 5 = 600 records
    for stu in students:
        # Student latent engagement & aptitude
        base_attendance_rate = float(np.clip(rng.normal(0.86, 0.075), 0.62, 0.98))
        base_aptitude = float(np.clip(rng.normal(71.0, 10.5), 42.0, 90.0))

        for sub in SUBJECTS:
            total_classes = 60
            # Mathematics uses 127/128-session year-long lab+lecture scale for realistic 74.80% borderline
            if sub["subject_id"] == "SUB101":
                total_classes = 128 if stu["class_section"] in ("CS-A", "IT-A") else 127

            att_noise = float(rng.normal(0.0, 0.04))
            att_rate = float(np.clip(base_attendance_rate + att_noise, 0.56, 0.98))
            classes_attended = int(round(att_rate * total_classes))
            # Keep random baseline >= 75% except where explicitly targeted or naturally low
            actual_pct = (classes_attended / total_classes) * 100.0

            # Correlate marks positively with attendance rate and student aptitude
            mark_val = (
                base_aptitude
                + (actual_pct - 82.0) * 0.45
                + section_ability_offset[stu["class_section"]]
                + subject_difficulty_offset[sub["subject_id"]]
                + float(rng.normal(0.0, 5.5))
            )
            # Keep baseline non-verification marks <= 90.0 so intentional toppers stay undisputed
            mark_val = float(np.round(np.clip(mark_val, 28.0, 90.0), 1))

            marks_rows.append(
                {
                    "student_id": stu["student_id"],
                    "student_name": stu["student_name"],
                    "class_section": stu["class_section"],
                    "gender": stu["gender"],
                    "subject_id": sub["subject_id"],
                    "subject_name": sub["subject_name"],
                    "exam_type": "END_TERM",
                    "max_marks": 100,
                    "marks_obtained": mark_val,
                    "exam_date": "2026-04-15",
                }
            )
            attendance_rows.append(
                {
                    "student_id": stu["student_id"],
                    "class_section": stu["class_section"],
                    "subject_id": sub["subject_id"],
                    "subject_name": sub["subject_name"],
                    "total_classes": total_classes,
                    "classes_attended": classes_attended,
                    "term": f"{ACADEMIC_YEAR} {SEMESTER}",
                }
            )

    marks_df = pd.DataFrame(marks_rows)
    att_df = pd.DataFrame(attendance_rows)

    _UNSET = object()

    def set_record(
        stu_id: str,
        sub_id: str,
        mark: object = _UNSET,
        total_cls: int | None = None,
        attended_cls: int | None = None,
    ) -> None:
        mask_m = (marks_df["student_id"] == stu_id) & (marks_df["subject_id"] == sub_id)
        mask_a = (att_df["student_id"] == stu_id) & (att_df["subject_id"] == sub_id)
        if mark is not _UNSET:
            marks_df.loc[mask_m, "marks_obtained"] = "" if mark is None else mark
        if total_cls is not None:
            att_df.loc[mask_a, "total_classes"] = total_cls
        if attended_cls is not None:
            att_df.loc[mask_a, "classes_attended"] = attended_cls

    # Convert marks_obtained to object dtype so string/empty/absent tokens can be injected
    marks_df["marks_obtained"] = marks_df["marks_obtained"].astype(object)

    # -------------------------------------------------------------------------
    # 20-STUDENT MANDATORY VERIFICATION TEST CASES + DETERMINISTIC EDGE CASES
    # -------------------------------------------------------------------------

    # Group 1: 5 regular passing students across A+, A, B, C, D (attendance >= 75%)
    set_record("STU001", "SUB103", mark=95.0, total_cls=60, attended_cls=56)   # A+ (93.33%)
    set_record("STU031", "SUB102", mark=84.0, total_cls=60, attended_cls=52)   # A  (86.67%)
    set_record("STU061", "SUB104", mark=74.0, total_cls=60, attended_cls=50)   # B  (83.33%)
    set_record("STU091", "SUB105", mark=65.0, total_cls=60, attended_cls=48)   # C  (80.00%)
    set_record("STU002", "SUB101", mark=54.0, total_cls=128, attended_cls=96)  # D  (75.00% exact borderline pass)

    # Group 2: 4 students with attendance_pct < 75% (including borderline 74.80%)
    set_record("STU003", "SUB101", mark=88.0, total_cls=127, attended_cls=95)  # 74.80% DET (high marks 88)
    set_record("STU032", "SUB102", mark=76.0, total_cls=60, attended_cls=44)   # 73.33% DET
    set_record("STU062", "SUB103", mark=92.0, total_cls=60, attended_cls=40)   # 66.67% DET (would be A+)
    set_record("STU092", "SUB104", mark=58.0, total_cls=60, attended_cls=35)   # 58.33% DET

    # Group 3: 4 students with absent marks ('AB', 'Absent', NULL/empty, whitespace)
    set_record("STU004", "SUB102", mark="AB", total_cls=60, attended_cls=50)      # 83.33% -> AB
    set_record("STU033", "SUB103", mark="Absent", total_cls=60, attended_cls=48)  # 80.00% -> AB
    set_record("STU063", "SUB104", mark="", total_cls=60, attended_cls=46)        # 76.67% -> AB (NULL/empty)
    set_record("STU093", "SUB105", mark="   ", total_cls=60, attended_cls=42)     # 70.00% -> AB (precedence over DET)

    # Group 4: 4 students involved in exact mark ties (subject-wise AND overall totals)
    # STU005 and STU034 tie at #1 in SUB101 (98.0) AND tie overall at 470.0/500 (avg 94.00)
    # STU064 places #3 (RANK=3, DENSE_RANK=2) in SUB101 (96.0) and #3 overall at 462.0/500
    # STU094 ties at #1 in SUB102 (96.0) with STU005 (96.0)
    stu005_scores = {"SUB101": 98.0, "SUB102": 96.0, "SUB103": 94.0, "SUB104": 92.0, "SUB105": 90.0}  # Total 470
    stu034_scores = {"SUB101": 98.0, "SUB102": 93.0, "SUB103": 95.0, "SUB104": 93.0, "SUB105": 91.0}  # Total 470
    stu064_scores = {"SUB101": 96.0, "SUB102": 91.0, "SUB103": 93.0, "SUB104": 91.0, "SUB105": 91.0}  # Total 462
    stu094_scores = {"SUB101": 91.0, "SUB102": 96.0, "SUB103": 90.0, "SUB104": 89.0, "SUB105": 88.0}  # Total 454

    for sid, scores in [
        ("STU005", stu005_scores),
        ("STU034", stu034_scores),
        ("STU064", stu064_scores),
        ("STU094", stu094_scores),
    ]:
        for sub_id, sc in scores.items():
            tot = 128 if (sub_id == "SUB101" and sid in ("STU005", "STU064")) else (127 if sub_id == "SUB101" else 60)
            att = tot - 5 if sub_id == "SUB101" else 57
            set_record(sid, sub_id, mark=sc, total_cls=tot, attended_cls=att)

    # Ensure STU005/STU034/STU064/STU094 remain undisputed top performers in SUB101, SUB102, and overall
    # by capping any other student's SUB101/SUB102 score above 94 to 94 (already <=94 from clip above, except STU062 is DET).
    # Group 5: 3 failing students (marks < 50, attendance >= 75%)
    set_record("STU006", "SUB103", mark=42.0, total_cls=60, attended_cls=48)  # 80.00% -> F
    set_record("STU036", "SUB104", mark=35.0, total_cls=60, attended_cls=46)  # 76.67% -> F
    set_record("STU095", "SUB105", mark=49.5, total_cls=60, attended_cls=49)  # 81.67% -> F (borderline below 50)

    # -------------------------------------------------------------------------
    # ADDITIONAL INJECTED ANOMALIES ACROSS NON-VERIFICATION RECORDS
    # -------------------------------------------------------------------------

    # Additional absent records (14 more -> total 18 >= 15 required)
    extra_absents = [
        ("STU010", "SUB101", "AB"),
        ("STU014", "SUB103", "Absent"),
        ("STU018", "SUB105", ""),
        ("STU024", "SUB102", "  "),
        ("STU039", "SUB101", "ab"),
        ("STU044", "SUB104", "ABSENT"),
        ("STU049", "SUB105", None),
        ("STU055", "SUB102", "AB"),
        ("STU069", "SUB103", "Absent"),
        ("STU074", "SUB101", ""),
        ("STU081", "SUB104", "   "),
        ("STU099", "SUB102", "AB"),
        ("STU106", "SUB103", "Absent"),
        ("STU114", "SUB105", None),
    ]
    for sid, sub_id, token in extra_absents:
        set_record(sid, sub_id, mark=token)

    # Additional low attendance records (< 75%) to guarantee >= 25 records (target ~32 total)
    extra_low_att = [
        ("STU008", "SUB102", 60, 41),  # 68.33%
        ("STU011", "SUB104", 60, 39),  # 65.00%
        ("STU015", "SUB105", 60, 43),  # 71.67%
        ("STU020", "SUB101", 128, 88), # 68.75%
        ("STU022", "SUB103", 60, 42),  # 70.00%
        ("STU027", "SUB104", 60, 36),  # 60.00%
        ("STU037", "SUB101", 127, 92), # 72.44%
        ("STU041", "SUB103", 60, 44),  # 73.33%
        ("STU046", "SUB105", 60, 38),  # 63.33%
        ("STU051", "SUB102", 60, 40),  # 66.67%
        ("STU057", "SUB104", 60, 43),  # 71.67%
        ("STU066", "SUB102", 60, 42),  # 70.00%
        ("STU071", "SUB105", 60, 37),  # 61.67%
        ("STU075", "SUB101", 128, 94), # 73.44%
        ("STU080", "SUB103", 60, 44),  # 73.33%
        ("STU086", "SUB104", 60, 39),  # 65.00%
        ("STU096", "SUB101", 127, 89), # 70.08%
        ("STU101", "SUB102", 60, 41),  # 68.33%
        ("STU105", "SUB103", 60, 44),  # 73.33%
        ("STU110", "SUB104", 60, 35),  # 58.33%
        ("STU115", "SUB105", 60, 43),  # 71.67%
        ("STU118", "SUB102", 60, 42),  # 70.00%
    ]
    for sid, sub_id, tot, att in extra_low_att:
        set_record(sid, sub_id, total_cls=tot, attended_cls=att)

    # Ensure no verification student accidentally got extra low attendance on their tested subject
    # (Already set explicitly above; also keep STU005/034/064/094 high marks >= 88 on all 5 subjects)

    # Inject exactly 2 invalid out-of-range marks (< 0 and > 100) on non-tie subjects
    set_record("STU019", "SUB104", mark=-5.0, total_cls=60, attended_cls=50)
    set_record("STU077", "SUB105", mark=108.0, total_cls=60, attended_cls=52)

    # Inject messy formatting (whitespace & inconsistent casing) in marks_df
    messy_mark_indices = [12, 47, 89, 134, 178, 223, 267, 312, 356, 401, 445, 489, 534, 578]
    for i, ridx in enumerate(messy_mark_indices):
        sid = str(marks_df.at[ridx, "student_id"])
        sub_id = str(marks_df.at[ridx, "subject_id"])
        sec = str(marks_df.at[ridx, "class_section"])
        name = str(marks_df.at[ridx, "student_name"])
        if i % 3 == 0:
            marks_df.at[ridx, "student_id"] = f"  {sid.lower()} "
            marks_df.at[ridx, "class_section"] = sec.lower()
        elif i % 3 == 1:
            marks_df.at[ridx, "student_id"] = f" {sid}  "
            marks_df.at[ridx, "subject_id"] = f" {sub_id.lower()}"
            marks_df.at[ridx, "student_name"] = f"  {name.upper()}  "
        else:
            marks_df.at[ridx, "subject_id"] = f"{sub_id.title()} "
            marks_df.at[ridx, "class_section"] = f" {sec.title()} "

    # Inject messy formatting in att_df
    messy_att_indices = [15, 63, 118, 175, 232, 289, 344, 405, 462, 519, 566, 591]
    for i, ridx in enumerate(messy_att_indices):
        sid = str(att_df.at[ridx, "student_id"])
        sub_id = str(att_df.at[ridx, "subject_id"])
        sec = str(att_df.at[ridx, "class_section"])
        if i % 2 == 0:
            att_df.at[ridx, "student_id"] = f" {sid.lower()}  "
            att_df.at[ridx, "class_section"] = f" {sec.lower()}"
        else:
            att_df.at[ridx, "subject_id"] = f"  {sub_id.lower()} "

    # Inject duplicate rows in student_marks_raw.csv (6 duplicates: 3 exact + 3 near-duplicates)
    exact_dup_marks = marks_df.iloc[[25, 190, 410]].copy()
    near_dup_marks = marks_df.iloc[[52, 255, 502]].copy()
    near_dup_marks["student_id"] = near_dup_marks["student_id"].astype(str).str.strip().str.lower() + "  "
    near_dup_marks["subject_id"] = " " + near_dup_marks["subject_id"].astype(str).str.strip().str.lower()
    marks_raw = pd.concat([marks_df, exact_dup_marks, near_dup_marks], ignore_index=True)

    # Inject duplicate rows in student_attendance_raw.csv (4 duplicates: 2 exact + 2 near-duplicates)
    exact_dup_att = att_df.iloc[[40, 320]].copy()
    near_dup_att = att_df.iloc[[145, 480]].copy()
    near_dup_att["student_id"] = "  " + near_dup_att["student_id"].astype(str).str.strip().str.lower()
    near_dup_att["subject_id"] = near_dup_att["subject_id"].astype(str).str.strip().str.lower() + " "
    att_raw = pd.concat([att_df, exact_dup_att, near_dup_att], ignore_index=True)

    marks_out = RAW_DIR / "student_marks_raw.csv"
    att_out = RAW_DIR / "student_attendance_raw.csv"
    marks_raw.to_csv(marks_out, index=False)
    att_raw.to_csv(att_out, index=False)

    print(f"[01_generate_raw_data] Wrote {len(marks_raw)} rows to {marks_out}")
    print(f"[01_generate_raw_data] Wrote {len(att_raw)} rows to {att_out}")


if __name__ == "__main__":
    generate_raw_datasets()
