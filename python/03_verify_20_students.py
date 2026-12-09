"""
03_verify_20_students.py
------------------------
Mandatory 20-Student Verification Gate:
Selects 20 specific students covering all required edge cases:
  - 5 regular passing students across grade slabs (A+, A, B, C, D)
  - 4 students with attendance_pct < 75% (including borderline 74.80% vs 75.00%)
  - 4 students with absent marks (AB, Absent, NULL, whitespace)
  - 4 students involved in exact mark ties (to verify RANK() vs DENSE_RANK())
  - 3 failing students (marks < 50)

Simulates the exact Oracle PL/SQL grading and SQL window ranking logic,
asserts 100% match (0 discrepancies) between manual expectations and pipeline
outputs, prints a formatted comparison table, and exports:
    data/processed/manual_verification_20_students.csv
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"


# Explicit 20-student hand-checked specification:
# (student_id, subject_id, category, expected_grade, expected_status)
VERIFICATION_CASES = [
    # 5 regular passing students across A+..D
    ("STU001", "SUB103", "Regular Pass (A+)", "A+", "PASS"),
    ("STU031", "SUB102", "Regular Pass (A)", "A", "PASS"),
    ("STU061", "SUB104", "Regular Pass (B)", "B", "PASS"),
    ("STU091", "SUB105", "Regular Pass (C)", "C", "PASS"),
    ("STU002", "SUB101", "Borderline Att 75.00% Pass (D)", "D", "PASS"),
    # 4 low attendance (< 75%)
    ("STU003", "SUB101", "Borderline Low Att 74.80% (DET)", "DET", "FAIL (LOW ATTENDANCE)"),
    ("STU032", "SUB102", "Low Attendance 73.33% (DET)", "DET", "FAIL (LOW ATTENDANCE)"),
    ("STU062", "SUB103", "Low Attendance High Marks (DET)", "DET", "FAIL (LOW ATTENDANCE)"),
    ("STU092", "SUB104", "Low Attendance 58.33% (DET)", "DET", "FAIL (LOW ATTENDANCE)"),
    # 4 absent marks
    ("STU004", "SUB102", "Absent Token 'AB'", "AB", "FAIL (ABSENT)"),
    ("STU033", "SUB103", "Absent Token 'Absent'", "AB", "FAIL (ABSENT)"),
    ("STU063", "SUB104", "Absent Token NULL/Empty", "AB", "FAIL (ABSENT)"),
    ("STU093", "SUB105", "Absent Token Whitespace + Low Att", "AB", "FAIL (ABSENT)"),
    # 4 tied toppers (subject-wise & overall)
    ("STU005", "SUB101", "Tied Topper #1 (SUB101=98, Total=470)", "A+", "PASS"),
    ("STU034", "SUB101", "Tied Topper #1 (SUB101=98, Total=470)", "A+", "PASS"),
    ("STU064", "SUB101", "Post-Tie #3/#2 (SUB101=96, Total=462)", "A+", "PASS"),
    ("STU094", "SUB102", "Tied Topper #1 (SUB102=96)", "A+", "PASS"),
    # 3 failing students (marks < 50)
    ("STU006", "SUB103", "Fail Low Marks (42.0)", "F", "FAIL (LOW MARKS)"),
    ("STU036", "SUB104", "Fail Low Marks (35.0)", "F", "FAIL (LOW MARKS)"),
    ("STU095", "SUB105", "Fail Borderline Marks (49.5)", "F", "FAIL (LOW MARKS)"),
]


def simulate_plsql_grade(marks: float, att_pct: float, is_absent: str, min_att: float = 75.0) -> tuple[str, str]:
    """Exact replica of SP_COMPUTE_STUDENT_GRADES PL/SQL branching."""
    if is_absent == "Y":
        return "AB", "FAIL (ABSENT)"
    if att_pct < min_att:
        return "DET", "FAIL (LOW ATTENDANCE)"
    if marks >= 90.0:
        return "A+", "PASS"
    if marks >= 80.0:
        return "A", "PASS"
    if marks >= 70.0:
        return "B", "PASS"
    if marks >= 60.0:
        return "C", "PASS"
    if marks >= 50.0:
        return "D", "PASS"
    return "F", "FAIL (LOW MARKS)"


def verify_20_students() -> pd.DataFrame:
    """Run automated verification against processed star-schema CSVs."""
    dim_student = pd.read_csv(PROC_DIR / "dim_student.csv")
    dim_subject = pd.read_csv(PROC_DIR / "dim_subject.csv")
    fact = pd.read_csv(PROC_DIR / "fact_student_performance.csv")

    df = (
        fact.merge(dim_student[["student_id", "student_name", "class_section"]], on="student_id", how="left")
        .merge(dim_subject[["subject_id", "subject_name"]], on="subject_id", how="left")
    )

    # Compute eligible subject-wise RANK() and DENSE_RANK() matching VW_SUBJECT_TOPPERS
    eligible_mask = (df["is_absent"] == "N") & (df["low_attendance_flag"] == "N")
    df["subject_rank"] = pd.NA
    df["subject_dense_rank"] = pd.NA
    df.loc[eligible_mask, "subject_rank"] = (
        df.loc[eligible_mask]
        .groupby("subject_id")["marks_obtained"]
        .rank(method="min", ascending=False)
        .astype(int)
    )
    df.loc[eligible_mask, "subject_dense_rank"] = (
        df.loc[eligible_mask]
        .groupby("subject_id")["marks_obtained"]
        .rank(method="dense", ascending=False)
        .astype(int)
    )

    # Compute overall student totals & RANK()/DENSE_RANK() matching VW_OVERALL_CLASS_TOPPERS
    overall = (
        df.groupby("student_id", as_index=False)
        .agg(total_marks=("marks_obtained", "sum"), avg_marks=("marks_obtained", "mean"))
    )
    overall["overall_rank"] = overall["total_marks"].rank(method="min", ascending=False).astype(int)
    overall["overall_dense_rank"] = overall["total_marks"].rank(method="dense", ascending=False).astype(int)

    df = df.merge(overall, on="student_id", how="left")

    audit_rows: list[dict] = []
    discrepancies = 0

    for sid, sub_id, category, exp_grade, exp_status in VERIFICATION_CASES:
        match = df[(df["student_id"] == sid) & (df["subject_id"] == sub_id)]
        if len(match) != 1:
            raise AssertionError(f"Expected 1 row for ({sid}, {sub_id}), got {len(match)}")
        row = match.iloc[0]

        sim_grade, sim_status = simulate_plsql_grade(
            float(row["marks_obtained"]),
            float(row["attendance_pct"]),
            str(row["is_absent"]),
        )

        is_match = (
            row["final_grade"] == exp_grade == sim_grade
            and row["result_status"] == exp_status == sim_status
        )
        if not is_match:
            discrepancies += 1

        audit_rows.append(
            {
                "student_id": sid,
                "student_name": row["student_name"],
                "class_section": row["class_section"],
                "subject_id": sub_id,
                "subject_name": row["subject_name"],
                "edge_case_category": category,
                "marks_obtained": float(row["marks_obtained"]),
                "is_absent": row["is_absent"],
                "attendance_pct": float(row["attendance_pct"]),
                "Expected_Manual_Grade": exp_grade,
                "Pipeline_Grade": row["final_grade"],
                "Expected_Status": exp_status,
                "Pipeline_Status": row["result_status"],
                "Subject_RANK": row["subject_rank"] if pd.notna(row["subject_rank"]) else "N/A",
                "Subject_DENSE_RANK": row["subject_dense_rank"] if pd.notna(row["subject_dense_rank"]) else "N/A",
                "Overall_Total_500": round(float(row["total_marks"]), 2),
                "Overall_RANK": int(row["overall_rank"]),
                "Overall_DENSE_RANK": int(row["overall_dense_rank"]),
                "Verification_Result": "PASS" if is_match else "FAIL",
            }
        )

    audit_df = pd.DataFrame(audit_rows)

    # Verify explicit tie behavior on Top 4 tied students
    t1 = audit_df.loc[audit_df["student_id"] == "STU005"].iloc[0]
    t2 = audit_df.loc[audit_df["student_id"] == "STU034"].iloc[0]
    t3 = audit_df.loc[audit_df["student_id"] == "STU064"].iloc[0]
    t4 = audit_df.loc[audit_df["student_id"] == "STU094"].iloc[0]

    assert t1["Subject_RANK"] == 1 and t2["Subject_RANK"] == 1 and t3["Subject_RANK"] == 3, "SUB101 RANK tie failed"
    assert t1["Subject_DENSE_RANK"] == 1 and t2["Subject_DENSE_RANK"] == 1 and t3["Subject_DENSE_RANK"] == 2, "SUB101 DENSE_RANK tie failed"
    assert t1["Overall_RANK"] == 1 and t2["Overall_RANK"] == 1 and t3["Overall_RANK"] == 3, "Overall RANK tie failed"
    assert t1["Overall_DENSE_RANK"] == 1 and t2["Overall_DENSE_RANK"] == 1 and t3["Overall_DENSE_RANK"] == 2, "Overall DENSE_RANK tie failed"
    assert t4["Subject_RANK"] == 1 and t4["Subject_DENSE_RANK"] == 1, "SUB102 tie #1 check failed"

    assert discrepancies == 0, f"Found {discrepancies} verification discrepancies!"

    out_path = PROC_DIR / "manual_verification_20_students.csv"
    audit_df.to_csv(out_path, index=False)

    print("=== 20-STUDENT MANDATORY VERIFICATION GATE (0 DISCREPANCIES) ===")
    display_cols = [
        "student_id",
        "subject_id",
        "edge_case_category",
        "marks_obtained",
        "attendance_pct",
        "Expected_Manual_Grade",
        "Pipeline_Grade",
        "Expected_Status",
        "Pipeline_Status",
        "Subject_RANK",
        "Subject_DENSE_RANK",
        "Overall_RANK",
        "Overall_DENSE_RANK",
        "Verification_Result",
    ]
    print(audit_df[display_cols].to_string(index=False))
    print(f"\nExported audit table to {out_path}")
    return audit_df


if __name__ == "__main__":
    verify_20_students()
