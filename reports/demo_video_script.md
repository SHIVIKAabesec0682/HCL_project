# 3-Minute Demo Video Script — Student Performance and Attendance Dashboard

**Target Duration:** 3:00 (180 seconds)  
**Audience:** Hiring Managers, Analytics Leads, HR/Education Stakeholders  
**Screen Setup:** VS Code / Terminal (left), Oracle SQL Developer / SQL script (center), Power BI Desktop (right)

---

### [0:00 – 0:25] Hook & Problem Statement
- **Visual:** Show `README.md` architecture diagram and `reports/problem_statement_and_kpis.md`.
- **Narration:**  
  "Hi, I'm presenting my end-to-end Data Analyst portfolio project: the **Student Performance and Attendance Dashboard**. In universities and campus L&D programs, exam scores and attendance logs often live in messy, disconnected files—making it easy for students below the 75% attendance cutoff to slip through or for ranking ties to break leaderboards. I built an automated pipeline spanning **Python ETL**, an **Oracle SQL/PL-SQL Star Schema**, and a **Power BI executive dashboard** across 120 students, 5 subjects, and 600 evaluations."

---

### [0:25 – 1:10] Python ETL, Anomaly Cleaning & 20-Student Verification Gate
- **Visual:** Open `python/01_generate_raw_data.py`, `02_clean_and_merge.py`, and run `03_verify_20_students.py` in the terminal.
- **Narration:**  
  "First, `01_generate_raw_data.py` builds a realistic dataset with deliberate real-world data issues: 606 raw mark rows and 604 attendance rows containing duplicate entries, mixed casing, leading whitespace, 18 absent tokens like `'AB'`, `'Absent'`, `NULL`, and blanks, plus 2 out-of-range scores (`-5` and `108`) and 88 sub-75% attendance records.  
  Running `02_clean_and_merge.py` standardizes keys, drops the 10 duplicates, flags absents, caps out-of-range marks while logging them, computes `attendance_pct` using Oracle-matching half-up rounding, and outputs a clean Star Schema: `dim_student`, `dim_subject`, and `fact_student_performance` with 600 rows.  
  Before touching BI, `03_verify_20_students.py` runs a mandatory 20-student hand-check across every edge case—including borderline `74.80%` vs `75.00%` attendance, absent precedence over detention, and exact topper ties—achieving **20/20 pass with zero discrepancies**."

---

### [1:10 – 1:55] Oracle Star Schema, PL/SQL Grading Procedure & Views
- **Visual:** Show `diagrams/star_schema.mmd`, `sql/01_ddl_schema.sql`, `sql/03_plsql_grade_procedure.sql`, and `sql/04_analytical_queries_and_views.sql`.
- **Narration:**  
  "Next, in Oracle Database, `01_ddl_schema.sql` enforces primary keys, foreign keys, and `CHECK` constraints across `DIM_STUDENT`, `DIM_SUBJECT`, and `FACT_STUDENT_PERFORMANCE`. After loading the 600 rows via `02_load_data.sql`, I run the PL/SQL stored procedure `SP_COMPUTE_STUDENT_GRADES(75)`. It enforces strict precedence—absent (`AB`) first, then attendance `< 75%` (`DET`), then numeric slabs `A+` through `F`—and prints a full `DBMS_OUTPUT` audit log.  
  Finally, `04_analytical_queries_and_views.sql` exposes four production views, including `VW_SUBJECT_TOPPERS` and `VW_OVERALL_CLASS_TOPPERS`, using both `RANK()` and `DENSE_RANK()` so tied toppers like Rahul Rao and Myra Rao at 470/500 both rank #1 while the next student correctly receives Rank 3 / Dense Rank 2."

---

### [1:55 – 2:45] Power BI Dashboard Walkthrough & Key Insights
- **Visual:** Walk through Page 1 and Page 2 of the Power BI Dashboard (built from `powerbi/POWERBI_BUILD_GUIDE.md`), toggling the `Class Section` and `Subject` slicers, drilling down `Class Section -> Subject -> Student Name`, and hovering on the scatter plot.
- **Narration:**  
  "In Power BI, the Star Schema powers copy-paste DAX measures for `Pass Rate %`, `Avg Marks`, `Avg Attendance %`, `Low Attendance Count`, and `Topper Rank`.  
  Here are the headline findings from the dashboard:
  1. Overall Pass Rate is **80.33%** (`482/600`), while **14.33%** (`86` records) are detained.
  2. Looking at the Attendance vs. Marks scatter plot, **82 of those 86 detentions** scored `>= 50` marks—affecting **45 distinct students** who failed *purely* due to `< 75%` attendance.
  3. Attendance shows a **+0.3716 Pearson correlation** with marks among present students, with eligible students scoring **+6.20 marks higher** on average (`73.30` vs `67.10`).
  4. Across sections, **IT-A leads at 85.33%**, while **Data Structures (`SUB104`)** is the top subject bottleneck at **75.83%**."

---

### [2:45 – 3:00] Closing & Call to Action
- **Visual:** Return to `README.md` project tree.
- **Narration:**  
  "Everything—from synthetic data generation and automated edge-case testing to Oracle PL/SQL procedures and Power BI DAX blueprints—is fully reproducible in this repository. Thank you for watching!"
