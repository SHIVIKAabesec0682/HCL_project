"""
02_clean_and_merge.py
---------------------
ETL cleaning, standardization, deduplication, anomaly handling, and star-schema
modeling for the "Student Performance and Attendance Dashboard" project.

Inputs (data/raw/):
    - student_marks_raw.csv
    - student_attendance_raw.csv

Outputs (data/processed/):
    - dim_student.csv
    - dim_subject.csv
    - fact_student_performance.csv
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import numpy as np
import pandas as pd

from config import (
    ACADEMIC_YEAR,
    MIN_ATTENDANCE_PCT,
    PROC_DIR,
    RAW_DIR,
    SEMESTER,
    SQL_DIR,
    SUBJECT_METADATA,
)

ABSENT_TOKENS = {"AB", "ABSENT", "NAN", "NONE", "NULL", ""}


def round_half_up(value: float, decimals: int = 2) -> float:
    """Match Oracle SQL ROUND(val, 2) half-away-from-zero semantics."""
    quant = Decimal("1." + "0" * decimals) if decimals > 0 else Decimal("1")
    return float(Decimal(str(value)).quantize(quant, rounding=ROUND_HALF_UP))


def standardize_key(series: pd.Series) -> pd.Series:
    """Trim whitespace and convert identifier keys to uppercase."""
    return series.astype(str).str.strip().str.upper()


def standardize_name(series: pd.Series) -> pd.Series:
    """Collapse internal whitespace, trim, and normalize student names to Title Case."""
    return (
        series.astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
    )


def compute_grade_and_status(
    marks_obtained: float,
    attendance_pct: float,
    is_absent: str,
    min_attendance: float = MIN_ATTENDANCE_PCT,
) -> tuple[str, str]:
    """
    Replicate Oracle SP_COMPUTE_STUDENT_GRADES business logic exactly:
      1. If is_absent == 'Y' -> ('AB', 'FAIL (ABSENT)')
      2. Else if attendance_pct < min_attendance -> ('DET', 'FAIL (LOW ATTENDANCE)')
      3. Else grade slabs on marks_obtained:
         >=90: A+, 80-89.99: A, 70-79.99: B, 60-69.99: C, 50-59.99: D, <50: F
    """
    if is_absent == "Y":
        return "AB", "FAIL (ABSENT)"
    if attendance_pct < min_attendance:
        return "DET", "FAIL (LOW ATTENDANCE)"
    if marks_obtained >= 90.0:
        return "A+", "PASS"
    if marks_obtained >= 80.0:
        return "A", "PASS"
    if marks_obtained >= 70.0:
        return "B", "PASS"
    if marks_obtained >= 60.0:
        return "C", "PASS"
    if marks_obtained >= 50.0:
        return "D", "PASS"
    return "F", "FAIL (LOW MARKS)"


def deduplicate_records(df: pd.DataFrame, subset: list[str], value_cols: list[str], label: str) -> tuple[pd.DataFrame, int]:
    """Deduplicate on natural composite key and guard against conflicting duplicate payloads."""
    before_count = len(df)
    dup_mask = df.duplicated(subset=subset, keep=False)
    if dup_mask.any():
        dup_groups = df.loc[dup_mask].groupby(subset, sort=False)
        conflicts = [
            key
            for key, grp in dup_groups
            if grp[value_cols].drop_duplicates().shape[0] > 1
        ]
        if conflicts:
            raise ValueError(f"Conflicting duplicate records in {label} for keys: {conflicts[:5]}")
    deduped = df.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)
    return deduped, before_count - len(deduped)


def sql_quote(value: object) -> str:
    """Escape single quotes for Oracle SQL string literals."""
    return "'" + str(value).replace("'", "''") + "'"


def export_load_sql(
    dim_student: pd.DataFrame,
    dim_subject: pd.DataFrame,
    fact_df: pd.DataFrame,
    out_path: Path,
) -> None:
    """Generate idempotent Oracle INSERT script from processed Star Schema DataFrames."""
    lines = [
        "-- =============================================================================",
        "-- 02_load_data.sql",
        "-- Project : Student Performance and Attendance Dashboard (HR & Education)",
        "-- Target  : Oracle Database 19c / 21c / 23ai",
        f"-- Purpose : Load {len(dim_student)} DIM_STUDENT rows, {len(dim_subject)} DIM_SUBJECT rows, and {len(fact_df)}",
        "--           FACT_STUDENT_PERFORMANCE rows generated from data/processed/*.csv.",
        "--           Note: final_grade and result_status are intentionally left NULL",
        "--           on load so SP_COMPUTE_STUDENT_GRADES computes them in Oracle.",
        "-- =============================================================================",
        "",
        "SET DEFINE OFF;",
        "",
        "-- -----------------------------------------------------------------------------",
        f"-- Load DIM_STUDENT ({len(dim_student)} rows)",
        "-- -----------------------------------------------------------------------------",
    ]

    for r in dim_student.itertuples(index=False):
        lines.append(
            "INSERT INTO DIM_STUDENT "
            "(student_id, student_name, class_section, gender, academic_year, semester, enrollment_status) "
            f"VALUES ({sql_quote(r.student_id)}, {sql_quote(r.student_name)}, {sql_quote(r.class_section)}, "
            f"{sql_quote(r.gender)}, {sql_quote(r.academic_year)}, {sql_quote(r.semester)}, {sql_quote(r.enrollment_status)});"
        )

    lines.extend([
        "",
        "COMMIT;",
        "",
        "-- -----------------------------------------------------------------------------",
        f"-- Load DIM_SUBJECT ({len(dim_subject)} rows)",
        "-- -----------------------------------------------------------------------------",
    ])

    for r in dim_subject.itertuples(index=False):
        lines.append(
            "INSERT INTO DIM_SUBJECT "
            "(subject_id, subject_name, credits, max_marks, faculty_name) "
            f"VALUES ({sql_quote(r.subject_id)}, {sql_quote(r.subject_name)}, "
            f"{int(r.credits)}, {int(r.max_marks)}, {sql_quote(r.faculty_name)});"
        )

    lines.extend([
        "",
        "COMMIT;",
        "",
        "-- -----------------------------------------------------------------------------",
        f"-- Load FACT_STUDENT_PERFORMANCE ({len(fact_df)} rows)",
        "-- -----------------------------------------------------------------------------",
    ])

    for r in fact_df.itertuples(index=False):
        lines.append(
            "INSERT INTO FACT_STUDENT_PERFORMANCE "
            "(performance_id, student_id, subject_id, exam_type, exam_date, marks_obtained, "
            "is_absent, marks_anomaly_flag, total_classes, classes_attended, attendance_pct, "
            "low_attendance_flag, final_grade, result_status) "
            f"VALUES ({sql_quote(r.performance_id)}, {sql_quote(r.student_id)}, {sql_quote(r.subject_id)}, "
            f"{sql_quote(r.exam_type)}, TO_DATE({sql_quote(r.exam_date)}, 'YYYY-MM-DD'), "
            f"{float(r.marks_obtained):.2f}, {sql_quote(r.is_absent)}, {sql_quote(r.marks_anomaly_flag)}, "
            f"{int(r.total_classes)}, {int(r.classes_attended)}, {float(r.attendance_pct):.2f}, "
            f"{sql_quote(r.low_attendance_flag)}, NULL, NULL);"
        )

    lines.extend([
        "",
        "COMMIT;",
        "",
        "-- Verify loaded row counts",
        "SELECT 'DIM_STUDENT' AS table_name, COUNT(*) AS row_count FROM DIM_STUDENT",
        "UNION ALL",
        "SELECT 'DIM_SUBJECT' AS table_name, COUNT(*) AS row_count FROM DIM_SUBJECT",
        "UNION ALL",
        "SELECT 'FACT_STUDENT_PERFORMANCE' AS table_name, COUNT(*) AS row_count FROM FACT_STUDENT_PERFORMANCE;",
        "",
    ])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")


def clean_and_merge() -> dict:
    """Run the full ETL pipeline and return audit metrics."""
    PROC_DIR.mkdir(parents=True, exist_ok=True)

    marks_raw = pd.read_csv(RAW_DIR / "student_marks_raw.csv", dtype=str, keep_default_na=False)
    att_raw = pd.read_csv(RAW_DIR / "student_attendance_raw.csv", dtype=str, keep_default_na=False)

    raw_marks_count = len(marks_raw)
    raw_att_count = len(att_raw)

    # Track formatting corrections before standardization
    marks_id_messy = (
        (marks_raw["student_id"] != marks_raw["student_id"].str.strip().str.upper())
        | (marks_raw["subject_id"] != marks_raw["subject_id"].str.strip().str.upper())
        | (marks_raw["class_section"] != marks_raw["class_section"].str.strip().str.upper())
        | (marks_raw["student_name"] != standardize_name(marks_raw["student_name"]))
    ).sum()

    att_id_messy = (
        (att_raw["student_id"] != att_raw["student_id"].str.strip().str.upper())
        | (att_raw["subject_id"] != att_raw["subject_id"].str.strip().str.upper())
        | (att_raw["class_section"] != att_raw["class_section"].str.strip().str.upper())
    ).sum()

    # Standardize keys & text attributes
    marks = marks_raw.copy()
    marks["student_id"] = standardize_key(marks["student_id"])
    marks["subject_id"] = standardize_key(marks["subject_id"])
    marks["class_section"] = standardize_key(marks["class_section"])
    marks["student_name"] = standardize_name(marks["student_name"])
    marks["subject_name"] = marks["subject_name"].str.strip()
    marks["gender"] = standardize_key(marks["gender"])
    marks["exam_type"] = standardize_key(marks["exam_type"])
    marks["exam_date"] = marks["exam_date"].str.strip()

    att = att_raw.copy()
    att["student_id"] = standardize_key(att["student_id"])
    att["subject_id"] = standardize_key(att["subject_id"])
    att["class_section"] = standardize_key(att["class_section"])
    att["subject_name"] = att["subject_name"].str.strip()
    att["total_classes"] = pd.to_numeric(att["total_classes"], errors="raise").astype(int)
    att["classes_attended"] = pd.to_numeric(att["classes_attended"], errors="raise").astype(int)

    # Deduplicate on natural composite key (student_id, subject_id)
    marks, marks_dups_dropped = deduplicate_records(
        marks, ["student_id", "subject_id"], ["marks_obtained", "exam_type", "exam_date"], "marks"
    )
    att, att_dups_dropped = deduplicate_records(
        att, ["student_id", "subject_id"], ["total_classes", "classes_attended"], "attendance"
    )

    # Clean marks_obtained: detect absents and out-of-range anomalies
    absent_count = 0
    out_of_range_records: list[dict] = []
    cleaned_marks: list[float] = []
    is_absent_flags: list[str] = []
    anomaly_flags: list[str] = []
    raw_tokens: list[str] = []

    for _, row in marks.iterrows():
        raw_val = str(row["marks_obtained"]).strip()
        raw_tokens.append(raw_val if raw_val != "" else "NULL")
        if raw_val.upper() in ABSENT_TOKENS:
            absent_count += 1
            is_absent_flags.append("Y")
            cleaned_marks.append(0.0)
            anomaly_flags.append("N")
        else:
            numeric_val = float(raw_val)
            is_absent_flags.append("N")
            if numeric_val < 0.0 or numeric_val > 100.0:
                capped = float(np.clip(numeric_val, 0.0, 100.0))
                out_of_range_records.append(
                    {
                        "student_id": row["student_id"],
                        "subject_id": row["subject_id"],
                        "raw_marks": numeric_val,
                        "cleaned_marks": capped,
                    }
                )
                cleaned_marks.append(round_half_up(capped, 2))
                anomaly_flags.append("Y")
            else:
                cleaned_marks.append(round_half_up(numeric_val, 2))
                anomaly_flags.append("N")

    marks["raw_marks_text"] = raw_tokens
    marks["marks_obtained"] = cleaned_marks
    marks["is_absent"] = is_absent_flags
    marks["marks_anomaly_flag"] = anomaly_flags

    # Merge standardized marks and attendance on (student_id, subject_id)
    merged = pd.merge(
        marks,
        att[["student_id", "subject_id", "total_classes", "classes_attended"]],
        on=["student_id", "subject_id"],
        how="inner",
        validate="one_to_one",
    )

    expected_rows = marks["student_id"].nunique() * marks["subject_id"].nunique()
    if len(merged) != expected_rows:
        raise ValueError(f"Expected {expected_rows} merged student-subject records, found {len(merged)}")

    # Compute attendance_pct = ROUND((classes_attended / total_classes) * 100, 2)
    merged["attendance_pct"] = [
        round_half_up((att_cls / tot_cls) * 100.0, 2)
        for att_cls, tot_cls in zip(merged["classes_attended"], merged["total_classes"])
    ]
    merged["low_attendance_flag"] = np.where(merged["attendance_pct"] < MIN_ATTENDANCE_PCT, "Y", "N")

    # Compute final_grade & result_status
    grades_statuses = [
        compute_grade_and_status(m, a, ab, MIN_ATTENDANCE_PCT)
        for m, a, ab in zip(merged["marks_obtained"], merged["attendance_pct"], merged["is_absent"])
    ]
    merged["final_grade"] = [gs[0] for gs in grades_statuses]
    merged["result_status"] = [gs[1] for gs in grades_statuses]

    # Sort deterministically
    merged = merged.sort_values(["student_id", "subject_id"]).reset_index(drop=True)
    merged.insert(0, "performance_id", [f"PERF{i:04d}" for i in range(1, len(merged) + 1)])

    # Build DIM_STUDENT
    dim_student = (
        merged[["student_id", "student_name", "class_section", "gender"]]
        .drop_duplicates(subset=["student_id"])
        .sort_values("student_id")
        .reset_index(drop=True)
    )
    dim_student["academic_year"] = ACADEMIC_YEAR
    dim_student["semester"] = SEMESTER
    dim_student["enrollment_status"] = "ACTIVE"

    # Build DIM_SUBJECT
    dim_subject = (
        merged[["subject_id", "subject_name"]]
        .drop_duplicates(subset=["subject_id"])
        .sort_values("subject_id")
        .reset_index(drop=True)
    )
    dim_subject["credits"] = dim_subject["subject_id"].map(lambda s: SUBJECT_METADATA[s]["credits"])
    dim_subject["max_marks"] = dim_subject["subject_id"].map(lambda s: SUBJECT_METADATA[s]["max_marks"])
    dim_subject["faculty_name"] = dim_subject["subject_id"].map(lambda s: SUBJECT_METADATA[s]["faculty_name"])

    # Build FACT_STUDENT_PERFORMANCE
    fact_cols = [
        "performance_id",
        "student_id",
        "subject_id",
        "exam_type",
        "exam_date",
        "marks_obtained",
        "is_absent",
        "marks_anomaly_flag",
        "total_classes",
        "classes_attended",
        "attendance_pct",
        "low_attendance_flag",
        "final_grade",
        "result_status",
    ]
    fact_df = merged[fact_cols].copy()

    # Save normalized star-schema CSVs and Oracle load script
    dim_student.to_csv(PROC_DIR / "dim_student.csv", index=False)
    dim_subject.to_csv(PROC_DIR / "dim_subject.csv", index=False)
    fact_df.to_csv(PROC_DIR / "fact_student_performance.csv", index=False)
    export_load_sql(dim_student, dim_subject, fact_df, SQL_DIR / "02_load_data.sql")

    low_att_count = int((fact_df["low_attendance_flag"] == "Y").sum())
    detained_count = int((fact_df["final_grade"] == "DET").sum())
    pass_count = int((fact_df["result_status"] == "PASS").sum())
    fail_low_marks_count = int((fact_df["result_status"] == "FAIL (LOW MARKS)").sum())

    audit = {
        "raw_marks_rows": raw_marks_count,
        "raw_attendance_rows": raw_att_count,
        "marks_duplicates_dropped": int(marks_dups_dropped),
        "attendance_duplicates_dropped": int(att_dups_dropped),
        "marks_messy_rows_standardized": int(marks_id_messy),
        "attendance_messy_rows_standardized": int(att_id_messy),
        "absent_records_flagged": int(absent_count),
        "out_of_range_marks_cleaned": out_of_range_records,
        "low_attendance_records": low_att_count,
        "detained_records": detained_count,
        "pass_records": pass_count,
        "fail_low_marks_records": fail_low_marks_count,
        "clean_dim_student_rows": len(dim_student),
        "clean_dim_subject_rows": len(dim_subject),
        "clean_fact_rows": len(fact_df),
    }

    print("=== ETL CLEANING & STAR-SCHEMA AUDIT SUMMARY ===")
    for k, v in audit.items():
        print(f"  {k}: {v}")
    return audit


if __name__ == "__main__":
    clean_and_merge()
