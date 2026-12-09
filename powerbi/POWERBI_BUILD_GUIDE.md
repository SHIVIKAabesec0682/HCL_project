# Power BI Desktop Build Guide — Student Performance & Attendance Dashboard

> **Note on `.pbix` Delivery:** `.pbix` is a proprietary Power BI Desktop binary format built interactively in the Windows Power BI Desktop GUI. This guide provides the exact step-by-step configuration, Star-Schema relationships, copy-paste DAX measures (also stored in [dax_measures_and_model.txt](dax_measures_and_model.txt)), slicer setup, drill-down hierarchy, and visual-by-visual layout to reproduce the dashboard in under 15 minutes.

---

## 1. Data Ingestion & Power Query Setup

1. Open **Power BI Desktop** -> **Home -> Get data -> Text/CSV** (or **Oracle Database** pointing to the four views in `sql/04_analytical_queries_and_views.sql`).
2. Load the three normalized Star-Schema files from `data/processed/`:
   - `dim_student.csv` (120 rows)
   - `dim_subject.csv` (5 rows)
   - `fact_student_performance.csv` (600 rows)
3. **Fix `dim_student` Unpromoted Headers (`Column1`–`Column7`):**
   - In **Transform Data (Power Query)**, select `dim_student` -> **Home -> Use First Row as Headers**.
   - Verify the 7 columns become `student_id`, `student_name`, `class_section`, `gender`, `academic_year`, `semester`, `enrollment_status` (all **Text**). Exact M snippet is in [dax_measures_and_model.txt](dax_measures_and_model.txt).
4. Verify remaining data types in **Transform Data (Power Query)**:
   - `marks_obtained`, `attendance_pct` -> **Decimal Number**
   - `total_classes`, `classes_attended` -> **Whole Number**
   - `exam_date` -> **Date**
   - `student_id`, `subject_id`, `performance_id`, `exam_type`, `final_grade`, `result_status`, `is_absent`, `low_attendance_flag`, `marks_anomaly_flag` -> **Text**
   - `dim_subject[credits]`, `dim_subject[max_marks]` -> **Whole Number**
5. Click **Close & Apply**.

---

## 2. Star-Schema Model & Relationships

Open **Model View** and verify/configure the following two active relationships:

| From (Fact) | To (Dimension) | Cardinality | Cross-Filter Direction | Status |
| :--- | :--- | :--- | :--- | :--- |
| `fact_student_performance[student_id]` | `dim_student[student_id]` | Many-to-One (`*:1`) | Single (`dim_student` -> `fact`) | Active |
| `fact_student_performance[subject_id]` | `dim_subject[subject_id]` | Many-to-One (`*:1`) | Single (`dim_subject` -> `fact`) | Active |

Create a dedicated measures table via **Home -> Enter Data** named `_Measures`, paste each formula from [dax_measures_and_model.txt](dax_measures_and_model.txt), and hide the placeholder `Column1`.

---

## 3. Slicer Panel Configuration (Left / Top Filter Bar)

Add 4 synchronized slicers across all report pages (enable **Sync Slicers** under **View**):

1. **Class Section** (`dim_student[class_section]`) — Horizontal Tile / Chiclet style (`CS-A`, `CS-B`, `IT-A`, `IT-B`)
2. **Subject** (`dim_subject[subject_name]`) — Dropdown with *Select All* enabled
3. **Result Status** (`fact_student_performance[result_status]`) — Dropdown (`PASS`, `FAIL (LOW ATTENDANCE)`, `FAIL (ABSENT)`, `FAIL (LOW MARKS)`)
4. **Grade** (`fact_student_performance[final_grade]`) — Tile / List (`A+`, `A`, `B`, `C`, `D`, `F`, `DET`, `AB`)

---

## 4. Visual-by-Visual Layout Blueprint (2-Page Executive Report)

### Page 1: Executive Performance & Eligibility Overview

| Region | Visual Type | Fields & Measures | Formatting & Purpose |
| :--- | :--- | :--- | :--- |
| **Top KPI Strip (5 Cards)** | **Card (New)** | `Pass Rate %` (`80.33%`), `Avg Marks` (`70.21`), `Avg Attendance %` (`84.12%`), `Low Attendance Count` (`88`), `Detention Rate %` (`14.33%`) | Callout value 28pt bold; subtitle showing `Pure Attendance Detainees: 82` |
| **Middle Left (45% width)** | **Clustered Bar / Column Chart** | **X-axis:** `dim_subject[subject_name]`, **Y-axis:** `[Pass Rate %]`, **Legend:** `dim_student[class_section]` | Data labels ON (2 decimals); shows IT-A leading at `85.33%` vs CS-B at `77.33%` |
| **Middle Right (55% width)** | **100% Stacked Bar Chart** | **Y-axis:** `dim_student[class_section]`, **X-axis:** `[Total Evaluated]`, **Legend:** `fact_student_performance[result_status]` | Color coding: `PASS` = Teal (`#0D9488`), `FAIL (LOW ATTENDANCE)` = Amber (`#F59E0B`), `FAIL (ABSENT)` = Slate (`#64748B`), `FAIL (LOW MARKS)` = Red (`#DC2626`) |
| **Bottom Left (50% width)** | **Matrix (Drill-Down Hierarchy)** | **Rows:** `dim_student[class_section]` -> `dim_subject[subject_name]` -> `dim_student[student_name]`; **Values:** `[Total Evaluated]`, `[Passed Count]`, `[Pass Rate %]`, `[Avg Marks]`, `[Avg Attendance %]` | Enable `+ / -` row icons and **Expand all down one level** to demonstrate the 3-level hierarchy (`Class Section -> Subject -> Student Name`) |
| **Bottom Right (50% width)** | **Scatter Chart (Attendance vs. Marks)** | **Values:** `fact_student_performance[performance_id]`; **X-axis:** `fact_student_performance[attendance_pct]`; **Y-axis:** `fact_student_performance[marks_obtained]`; **Legend:** `fact_student_performance[result_status]` | Add **Analytics -> X-Axis Constant Line = 75** (dashed red, "75% Eligibility Cutoff") and **Y-Axis Constant Line = 50** (dashed grey, "50 Pass Mark"). Immediately highlights the **82 Pure Attendance Detainees** in the upper-left quadrant (`attendance < 75%`, `marks >= 50`). |

### Page 2: Topper Leaderboard (Tie Handling) & Low-Attendance Intervention

| Region | Visual Type | Fields & Measures | Formatting & Purpose |
| :--- | :--- | :--- | :--- |
| **Left Half (55% width)** | **Matrix / Table — Topper Matrix with Ties** | **Rows:** `dim_student[student_id]`, `dim_student[student_name]`, `dim_student[class_section]`; **Values:** `[Total Marks]`, `[Avg Marks]`, `[Avg Attendance %]`, `[Topper Rank]`, `[Topper Dense Rank]` | Sort ascending by `[Topper Rank]`. Top rows immediately display `STU005 (Rahul Rao)` and `STU034 (Myra Rao)` tied at `470.00` (`Rank = 1`, `Dense Rank = 1`), followed by `STU064 (Aarohi Sinha)` at `462.00` (`Rank = 3`, `Dense Rank = 2`). Add a toggle/bookmark or second table for `[Subject Topper Rank]` vs `[Subject Topper Dense Rank]`. |
| **Right Half (45% width)** | **Table — Low-Attendance Alert List** | **Columns:** `dim_student[student_id]`, `dim_student[student_name]`, `dim_student[class_section]`, `dim_subject[subject_name]`, `attendance_pct`, `marks_obtained`, `final_grade`, `result_status` | Visual-level filter: `attendance_pct < 75`. Sort ascending by `attendance_pct` (`58.33%` at top). Apply **Conditional Formatting -> Background Color** on `attendance_pct` (`< 65%` soft red, `65%–74.99%` soft amber) to flag urgent counselor outreach. |

### Single-Page Executive Layout (16:9 / `1920 × 1080` Canvas)

| Region (Coordinates) | Visual Type | Fields & Measures | Formatting & Purpose |
| :--- | :--- | :--- | :--- |
| **Header & Slicers** (`y: 16..112`) | **Text Box + 4 Dropdown Slicers** | Title banner (`x: 24, w: 680`) + slicers for `fact_student_performance[exam_type]`, `dim_subject[subject_name]`, `dim_subject[faculty_name]`, `fact_student_performance[exam_date]` | Dropdown / Between style across top bar |
| **KPI Cards Row** (`y: 132..252`) | **5 Cards (New)** | `Overall Marks %` (`70.21%`), `Average Attendance %` (`84.12%`), `Pass Rate %` (`80.33%`), `Absent Count` (`18`, label `Absenteeism Rate % = 3.00%`), `Marks Anomaly Count` (`2`, label `Low Attendance Count = 88`) | 28pt bold callout; `#E2E8F0` border |
| **Middle Left** (`x: 24, y: 268, w: 610, h: 370`) | **Line and Clustered Column Chart** | **X:** `dim_subject[subject_name]`; **Column Y:** `[Overall Marks %]`; **Line Y:** `[Avg Attendance %]` | Sort descending by `[Overall Marks %]`; data labels ON (2 decimals) |
| **Middle Center** (`x: 650, y: 268, w: 500, h: 370`) | **Stacked Bar Chart** | **Y:** `fact_student_performance[final_grade]`; **X:** `[Total Evaluated]`; **Legend:** `final_grade` | Custom colors for `A+`..`D` (teal/blue), `F` (red), `DET` (amber), `AB` (slate) |
| **Middle Right** (`x: 1166, y: 268, w: 730, h: 370`) | **Scatter Chart** | **Values:** `performance_id`; **X:** `attendance_pct`; **Y:** `marks_obtained`; **Legend:** `Risk Status` | X-Axis Constant Line = `75`, Y-Axis Constant Line = `50`; highlights `<75%` attendance & `marks_anomaly_flag` outliers |
| **Bottom Left** (`x: 24, y: 654, w: 610, h: 402`) | **Line Chart** | **X:** `fact_student_performance[exam_date]`; **Y:** `[Overall Marks %]`; **Legend:** `exam_type` | Markers ON (shows single baseline point for `2026-04-15` `END_TERM`, scales with future exam dates) |
| **Bottom Right** (`x: 650, y: 654, w: 1246, h: 402`) | **Table (Student Risk List)** | `student_id`, `student_name`, `class_section`, `subject_name`, `marks_obtained`, `attendance_pct`, `final_grade`, `low_attendance_flag`, `marks_anomaly_flag` | Filter `final_grade IN {DET, F, AB}` or `marks_anomaly_flag = "Y"`; sort `attendance_pct` ASC; conditional background rules on `<65%` red, `65–74.99%` amber, anomaly purple |

---

## 5. Verification Checklist Before Publishing

Confirm these exact baseline numbers in Power BI with **no slicers selected**:
- `Total Students` = **120** | `Total Evaluated` = **600**
- `Passed Count` = **482** | `Pass Rate %` = **80.33%**
- `Avg Marks` = **70.21** | `Overall Marks %` = **70.21%** | `Avg Marks (Present Only)` = **72.38**
- `Avg Attendance %` = **84.12%**
- `Low Attendance Count` = **88** | `Detained Count` = **86** | `Detention Rate %` = **14.33%**
- `Pure Attendance Detainees` = **82** | `Absent Count` = **18** (`3.00%`) | `Marks Anomaly Count` = **2**
