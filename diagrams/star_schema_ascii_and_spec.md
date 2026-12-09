# Star Schema Architecture & Data Dictionary

## 1. ASCII Star-Schema Diagram

```text
+---------------------------------------+          +---------------------------------------+
|              DIM_STUDENT              |          |              DIM_SUBJECT              |
+---------------------------------------+          +---------------------------------------+
| PK  student_id        VARCHAR2(20)    |          | PK  subject_id        VARCHAR2(20)    |
|     student_name      VARCHAR2(100)   |          |     subject_name      VARCHAR2(100)   |
|     class_section     VARCHAR2(20)    |          |     credits           NUMBER(2)       |
|     gender            CHAR(1)         |          |     max_marks         NUMBER(5,2)     |
|     academic_year     VARCHAR2(15)    |          |     faculty_name      VARCHAR2(100)   |
|     semester          VARCHAR2(20)    |          |     created_at        TIMESTAMP       |
|     enrollment_status VARCHAR2(20)    |          +-------------------+-------------------+
|     created_at        TIMESTAMP       |                              |
+-------------------+-------------------+                              |
                    | 1                                                | 1
                    |                                                  |
                    | N                                                | N
                    +------------------------+-------------------------+
                                             |
                                             v
                    +-------------------------------------------------+
                    |            FACT_STUDENT_PERFORMANCE             |
                    +-------------------------------------------------+
                    | PK  performance_id       VARCHAR2(20)           |
                    | FK  student_id           VARCHAR2(20)           |
                    | FK  subject_id           VARCHAR2(20)           |
                    |     exam_type            VARCHAR2(30)           |
                    |     exam_date            DATE                   |
                    |     marks_obtained       NUMBER(5,2) [0..100]   |
                    |     is_absent            CHAR(1)     [Y/N]      |
                    |     marks_anomaly_flag   CHAR(1)     [Y/N]      |
                    |     total_classes        NUMBER(4)              |
                    |     classes_attended     NUMBER(4)              |
                    |     attendance_pct       NUMBER(5,2) [0..100]   |
                    |     low_attendance_flag  CHAR(1)     [Y/N]      |
                    |     final_grade          VARCHAR2(5)            |
                    |     result_status        VARCHAR2(30)           |
                    |     last_evaluated_at    TIMESTAMP              |
                    +-------------------------------------------------+
                     Grain: 1 row per Student x Subject (600 total rows)
                     Unique Key: (student_id, subject_id)
```

---

## 2. Cardinality & Join Relationships

| Parent Table | Child Table | Join Key | Cardinality | Cross-Filter (Power BI) | Referential Integrity |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `DIM_STUDENT` | `FACT_STUDENT_PERFORMANCE` | `student_id` | `1 : N` (120 students × 5 subjects) | Single (`DIM_STUDENT` -> `FACT`) | `fk_perf_student` |
| `DIM_SUBJECT` | `FACT_STUDENT_PERFORMANCE` | `subject_id` | `1 : N` (5 subjects × 120 students) | Single (`DIM_SUBJECT` -> `FACT`) | `fk_perf_subject` |

---

## 3. Data Dictionary & Constraints

### `DIM_STUDENT` (120 rows)
| Column | Oracle Type | Nullable | Constraint / Business Rule |
| :--- | :--- | :--- | :--- |
| `student_id` | `VARCHAR2(20)` | No | Primary Key (`STU001`–`STU120`), trimmed & uppercased |
| `student_name` | `VARCHAR2(100)` | No | Standardized Title Case full name |
| `class_section` | `VARCHAR2(20)` | No | One of `CS-A`, `CS-B`, `IT-A`, `IT-B` (30 students each) |
| `gender` | `CHAR(1)` | No | `CHECK (gender IN ('M', 'F', 'O'))` |
| `academic_year` | `VARCHAR2(15)` | No | `'2025-26'` |
| `semester` | `VARCHAR2(20)` | No | `'Sem-4'` |
| `enrollment_status` | `VARCHAR2(20)` | No | Default `'ACTIVE'` |
| `created_at` | `TIMESTAMP` | No | Default `SYSTIMESTAMP` |

### `DIM_SUBJECT` (5 rows)
| Column | Oracle Type | Nullable | Constraint / Business Rule |
| :--- | :--- | :--- | :--- |
| `subject_id` | `VARCHAR2(20)` | No | Primary Key (`SUB101`–`SUB105`) |
| `subject_name` | `VARCHAR2(100)` | No | `Mathematics`, `Database Systems`, `Python Programming`, `Data Structures`, `Statistics` |
| `credits` | `NUMBER(2)` | No | `CHECK (credits > 0)` (4 credits for SUB101–104; 3 for SUB105) |
| `max_marks` | `NUMBER(5,2)` | No | `100.00`, `CHECK (max_marks > 0)` |
| `faculty_name` | `VARCHAR2(100)` | No | Assigned course instructor |
| `created_at` | `TIMESTAMP` | No | Default `SYSTIMESTAMP` |

### `FACT_STUDENT_PERFORMANCE` (600 rows)
| Column | Oracle Type | Nullable | Constraint / Business Rule |
| :--- | :--- | :--- | :--- |
| `performance_id` | `VARCHAR2(20)` | No | Primary Key (`PERF0001`–`PERF0600`) |
| `student_id` | `VARCHAR2(20)` | No | Foreign Key -> `DIM_STUDENT(student_id)` |
| `subject_id` | `VARCHAR2(20)` | No | Foreign Key -> `DIM_SUBJECT(subject_id)`; `(student_id, subject_id)` is `UNIQUE` |
| `exam_type` | `VARCHAR2(30)` | No | `'END_TERM'` |
| `exam_date` | `DATE` | No | `2026-04-15` |
| `marks_obtained` | `NUMBER(5,2)` | No | `CHECK (marks_obtained BETWEEN 0 AND 100)`; `0` if `is_absent = 'Y'` |
| `is_absent` | `CHAR(1)` | No | `'Y'` or `'N'` |
| `marks_anomaly_flag` | `CHAR(1)` | No | `'Y'` if raw mark was `<0` or `>100` and capped to `[0, 100]`, else `'N'` |
| `total_classes` | `NUMBER(4)` | No | `CHECK (total_classes > 0)` |
| `classes_attended` | `NUMBER(4)` | No | `CHECK (classes_attended >= 0 AND classes_attended <= total_classes)` |
| `attendance_pct` | `NUMBER(5,2)` | No | `ROUND((classes_attended / total_classes) * 100, 2)` |
| `low_attendance_flag` | `CHAR(1)` | No | `'Y'` if `attendance_pct < 75.00`, else `'N'` |
| `final_grade` | `VARCHAR2(5)` | Yes | Populated by `SP_COMPUTE_STUDENT_GRADES`: `A+`, `A`, `B`, `C`, `D`, `F`, `DET`, `AB` |
| `result_status` | `VARCHAR2(30)` | Yes | `PASS`, `FAIL (LOW MARKS)`, `FAIL (LOW ATTENDANCE)`, `FAIL (ABSENT)` |
| `last_evaluated_at` | `TIMESTAMP` | Yes | Updated by `SP_COMPUTE_STUDENT_GRADES` |

---

## 4. Exporting `star_schema.mmd` to PNG / SVG

You can render [star_schema.mmd](star_schema.mmd) into high-resolution PNG or SVG using either method:

1. **Mermaid CLI (`@mermaid-js/mermaid-cli`)**:
   ```bash
   npx -p @mermaid-js/mermaid-cli mmdc -i diagrams/star_schema.mmd -o diagrams/star_schema.png -b transparent -s 2
   npx -p @mermaid-js/mermaid-cli mmdc -i diagrams/star_schema.mmd -o diagrams/star_schema.svg
   ```
2. **Mermaid Live Editor**:
   Open `https://mermaid.live`, paste the contents of `diagrams/star_schema.mmd`, and click **Actions -> PNG / SVG**.
3. **VS Code**:
   Install the *Markdown Preview Mermaid Support* extension to preview `star_schema.mmd` directly inside the IDE.
