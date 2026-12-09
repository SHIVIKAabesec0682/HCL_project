# Problem Statement, Business Rules & KPI Definitions

**Project:** Student Performance and Attendance Dashboard  
**Domain:** HR & Education (Academic Workforce & Campus Analytics)  
**Scope:** 120 Students × 5 Core Technical Subjects = 600 Evaluations (`2025-26 Sem-4`)

---

## 1. Business Context & Problem Statement

University academic operations and Campus HR/L&D teams face three recurring reporting blind spots when exam marks and class attendance logs reside in separate operational spreadsheets:

1. **Fragmented Source Data:** Marks exports (`student_marks_raw.csv`) and attendance registers (`student_attendance_raw.csv`) suffer from inconsistent ID casing, leading/trailing whitespace, duplicate entries, mixed absent tokens (`'AB'`, `'Absent'`, `NULL`, blanks), and occasional out-of-range score entry errors (`< 0` or `> 100`).
2. **Unenforced Eligibility Compliance:** Without automated rule precedence, students scoring above 50% in final exams can slip through as "PASS" even when they violate institutional minimum attendance policy (`< 75.00%`).
3. **Ambiguous Leaderboard Ties:** Standard sorting without explicit `RANK()` vs. `DENSE_RANK()` handling leads to inconsistent scholarship and topper recognition when multiple students achieve identical scores.

**Objective:** Build an end-to-end analytical pipeline—Python ETL cleaning -> Oracle Database Star Schema & PL/SQL grading engine -> Power BI Executive Dashboard—that guarantees 100% deterministic rule enforcement, full auditability, and actionable intervention insights.

---

## 2. Core KPI Definitions & Formulas

| KPI Name | Formula | Business Interpretation |
| :--- | :--- | :--- |
| **Attendance %** | $\text{ROUND}\left(\frac{\text{classes\_attended}}{\text{total\_classes}} \times 100,\ 2\right)$ | Percentage of scheduled sessions attended by a student in a given subject. |
| **Pass Rate %** | $\frac{\text{Count of records with result\_status = 'PASS'}}{\text{Total Evaluated Records}} \times 100$ | Overall institutional/section/subject success rate after applying absent and attendance eligibility gates. |
| **Average Score (All)** | $\frac{\sum \text{marks\_obtained}}{\text{Total Evaluated Records}}$ | Mean numeric score across all 600 records (absent records contribute `0`). |
| **Average Score (Present)** | $\frac{\sum \text{marks\_obtained (where is\_absent = 'N')}}{\text{Count where is\_absent = 'N'}}$ | Mean exam score among students who sat for the examination (`n = 582`). |
| **Detention Rate %** | $\frac{\text{Count of records with final\_grade = 'DET'}}{\text{Total Evaluated Records}} \times 100$ | Share of evaluations disqualified strictly due to `< 75.00%` attendance. |
| **Low Attendance Count** | $\text{Count of records where attendance\_pct} < 75.00$ | Total attendance policy breaches (`low_attendance_flag = 'Y'`), including records also marked absent. |
| **Topper Rank (Standard vs. Dense)** | `RANK() OVER (ORDER BY score DESC)` vs. `DENSE_RANK() OVER (ORDER BY score DESC)` | `RANK()` leaves a gap after ties (`1, 1, 3`), whereas `DENSE_RANK()` assigns consecutive ranks (`1, 1, 2`). |

---

## 3. Grading Slabs & Precedence Rules

Enforced identically in Python (`02_clean_and_merge.py`), Oracle PL/SQL (`SP_COMPUTE_STUDENT_GRADES`), and Power BI:

### Evaluation Precedence Order
1. **Absent Gate (Highest Priority):**  
   If `is_absent = 'Y'` (raw mark was `'AB'`, `'Absent'`, `NULL`/empty, or whitespace), set `marks_obtained = 0`, `final_grade = 'AB'`, and `result_status = 'FAIL (ABSENT)'`—even if attendance is also below 75%.
2. **Attendance Eligibility Gate:**  
   Else if `attendance_pct < 75.00`, set `final_grade = 'DET'` and `result_status = 'FAIL (LOW ATTENDANCE)'`—even if `marks_obtained >= 50`.
3. **Numeric Grading Slabs (Eligible & Present Students):**

| Marks Range (out of 100) | `final_grade` | `result_status` |
| :--- | :--- | :--- |
| `>= 90.00` | `A+` | `PASS` |
| `80.00 – 89.99` | `A` | `PASS` |
| `70.00 – 79.99` | `B` | `PASS` |
| `60.00 – 69.99` | `C` | `PASS` |
| `50.00 – 59.99` | `D` | `PASS` |
| `< 50.00` | `F` | `FAIL (LOW MARKS)` |

---

## 4. Data Hygiene & Edge-Case Rules

- **Key Standardization:** Trim leading/trailing whitespace and convert `student_id`, `subject_id`, and `class_section` to uppercase; normalize `student_name` to collapsed Title Case.
- **Deduplication:** Deduplicate on composite natural key `(student_id, subject_id)` after key standardization so formatting-variant duplicates are collapsed deterministically.
- **Out-of-Range Marks:** Any numeric mark `< 0` or `> 100` is flagged (`marks_anomaly_flag = 'Y'`), logged in the Data Quality audit, and clamped to `[0.00, 100.00]` (`-5 -> 0`, `108 -> 100`) to preserve 600-row cohort completeness and satisfy Oracle `CHECK (marks_obtained BETWEEN 0 AND 100)`.
- **Rounding Parity:** Python ETL uses half-away-from-zero (`ROUND_HALF_UP`) to match Oracle SQL `ROUND(expr, 2)` across all 600 rows.
