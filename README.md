# Student Performance and Attendance Dashboard

**Domain:** HR & Education (Academic Operations & Campus Analytics)  
**Tech Stack:** Python (`pandas`, `numpy`) · Oracle SQL & PL/SQL (19c/21c/23ai) · Star-Schema Data Modeling · Power BI Desktop (DAX) · Mermaid ER Diagrams

An end-to-end, audit-verified Data Analytics portfolio project that ingests messy student exam marks and attendance logs, cleans and models them into a normalized Star Schema, enforces strict attendance eligibility (`>= 75.00%`) and grading precedence inside an Oracle PL/SQL stored procedure, validates 20 edge-case students with zero discrepancies, and delivers an executive Power BI dashboard blueprint.

---

## Architecture Overview

```text
  [Raw Operational CSVs]
   ├── student_marks_raw.csv       (606 rows: duplicates, whitespace, AB/NULL, -5 & 108)
   └── student_attendance_raw.csv  (604 rows: duplicates, mixed case, <75% edge cases)
            │
            ▼
  [Python ETL & Verification]
   ├── python/01_generate_raw_data.py   -> Reproducible synthetic data + anomaly injection
   ├── python/02_clean_and_merge.py     -> Key standardization, dedup, capping, Star Schema
   └── python/03_verify_20_students.py  -> 20-student hand-check gate (0 discrepancies)
            │
            ▼
  [Processed Star Schema CSVs]          [Oracle Database 19c/21c/23ai]
   ├── dim_student.csv (120)     ───►   ├── sql/01_ddl_schema.sql
   ├── dim_subject.csv (5)       ───►   ├── sql/02_load_data.sql (725 INSERTs)
   └── fact_student_performance  ───►   ├── sql/03_plsql_grade_procedure.sql
       (600 rows)                       └── sql/04_analytical_queries_and_views.sql
            │                                      │
            └──────────────────┬───────────────────┘
                               ▼
                 [Power BI Executive Dashboard]
                  ├── powerbi/POWERBI_BUILD_GUIDE.md
                  └── powerbi/dax_measures_and_model.txt
```

---

## Key Analytical Insights

| Metric | Result | Business Takeaway |
| :--- | :---: | :--- |
| **Overall Pass Rate** | **80.33%** (`482 / 600`) | `IT-A` leads sections at **85.33%**, while `CS-B` trails at **77.33%**. |
| **Attendance Detention Rate (`DET`)** | **14.33%** (`86 / 600`) | **82 of 86 detained records (`95.35%`)** scored `>= 50` marks and failed *purely* due to `< 75.00%` attendance (45 distinct students). |
| **Attendance–Marks Correlation** | **r = +0.3716** (`n = 582`) | Present students with `>= 75%` attendance averaged **73.30** vs. **67.10** below `75%` (**+6.20 marks**). |
| **Subject Bottleneck** | **Data Structures (`SUB104`)** | Lowest pass rate (**75.83%**) and highest low-mark failure count (`6`). |
| **Topper Tie Handling** | **470 / 500** (`RANK=1`, `DENSE_RANK=1`) | `STU005` (Rahul Rao) & `STU034` (Myra Rao) tie at #1; `STU064` (462) gets `RANK=3` / `DENSE_RANK=2`. |

---

## Repository Structure

```text
student-performance-attendance-dashboard/
├── README.md
├── requirements.txt
├── data/
│   ├── raw/
│   │   ├── student_marks_raw.csv
│   │   └── student_attendance_raw.csv
│   └── processed/
│       ├── dim_student.csv
│       ├── dim_subject.csv
│       ├── fact_student_performance.csv
│       └── manual_verification_20_students.csv
├── diagrams/
│   ├── star_schema.mmd
│   └── star_schema_ascii_and_spec.md
├── python/
│   ├── 01_generate_raw_data.py
│   ├── 02_clean_and_merge.py
│   └── 03_verify_20_students.py
├── sql/
│   ├── 01_ddl_schema.sql
│   ├── 02_load_data.sql
│   ├── 03_plsql_grade_procedure.sql
│   └── 04_analytical_queries_and_views.sql
├── powerbi/
│   ├── POWERBI_BUILD_GUIDE.md
│   └── dax_measures_and_model.txt
└── reports/
    ├── problem_statement_and_kpis.md
    ├── data_quality_report.md
    ├── insights_summary.md
    └── demo_video_script.md
```

---

## Quick Start & Reproducibility

### 1. Run the Python ETL & Verification Pipeline
```powershell
cd student-performance-attendance-dashboard
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

.\.venv\Scripts\python.exe python\01_generate_raw_data.py
.\.venv\Scripts\python.exe python\02_clean_and_merge.py
.\.venv\Scripts\python.exe python\03_verify_20_students.py
```

### 2. Deploy to Oracle Database (19c / 21c / 23ai)
Run the SQL scripts in sequence using **SQLcl**, **SQL*Plus**, or **Oracle SQL Developer**:
```sql
@sql/01_ddl_schema.sql
@sql/02_load_data.sql
@sql/03_plsql_grade_procedure.sql
@sql/04_analytical_queries_and_views.sql
```

### 3. Build the Power BI Dashboard
Follow [powerbi/POWERBI_BUILD_GUIDE.md](powerbi/POWERBI_BUILD_GUIDE.md) and paste the DAX measures from [powerbi/dax_measures_and_model.txt](powerbi/dax_measures_and_model.txt) against `data/processed/*.csv` (or the Oracle views).

---

## Documentation Index

- **KPI & Grading Rules:** [reports/problem_statement_and_kpis.md](reports/problem_statement_and_kpis.md)
- **Data Quality Audit & 20-Student Gate:** [reports/data_quality_report.md](reports/data_quality_report.md)
- **Executive Insights:** [reports/insights_summary.md](reports/insights_summary.md)
- **Star Schema & Data Dictionary:** [diagrams/star_schema_ascii_and_spec.md](diagrams/star_schema_ascii_and_spec.md) · [diagrams/star_schema.mmd](diagrams/star_schema.mmd)
- **3-Minute Demo Script:** [reports/demo_video_script.md](reports/demo_video_script.md)
