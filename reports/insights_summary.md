# Analytical Insights Summary — Student Performance & Attendance

**Dataset:** `data/processed/fact_student_performance.csv` (120 Students × 5 Subjects = 600 Records)  
**Academic Term:** `2025-26 Sem-4`

---

## 1. Executive Snapshot

| Metric | Value | Breakdown / Context |
| :--- | :---: | :--- |
| **Overall Pass Rate %** | **80.33%** | 482 `PASS` out of 600 evaluations |
| **Detention Rate % (`DET`)** | **14.33%** | 86 `FAIL (LOW ATTENDANCE)` out of 600 |
| **Absentee Rate (`AB`)** | **3.00%** | 18 `FAIL (ABSENT)` out of 600 |
| **Academic Failure Rate (`F`)** | **2.33%** | 14 `FAIL (LOW MARKS)` out of 600 |
| **Average Marks (All / Present)** | **70.21 / 72.38** | Present-only excludes 18 zeroed absent records (`n = 582`) |
| **Average Attendance %** | **84.12%** | 88 total records fell below the 75.00% cutoff |

---

## 2. Key Insight 1 — Attendance Compliance Is the #1 Driver of Non-Passing Outcomes

Out of **118 non-passing evaluations** (`600 - 482 = 118`), **72.88% (`86 / 118`) were caused by attendance detention (`DET`)**, compared to only **11.86% (`14 / 118`)** caused by low exam scores (`F`) and **15.25% (`18 / 118`)** caused by exam absence (`AB`).

More critically:
- **82 of the 86 detained records (`95.35%`) scored `>= 50.00` marks** and failed **purely because `attendance_pct < 75.00%`**.
- Those 82 pure-attendance detentions affect **45 distinct students** (37.5% of the 120-student cohort), including high-scoring cases such as `STU062` (`92.0` marks in Python Programming, `66.67%` attendance) and `STU003` (`88.0` marks in Mathematics, `74.80%` attendance).

**Actionable Recommendation:** Deploying an automated mid-semester early-warning trigger at `78%` attendance (for the 45 affected students) can recover up to **13.67 percentage points** in cohort pass rate without changing exam difficulty.

---

## 3. Key Insight 2 — Positive Correlation Between Attendance and Exam Scores

Across all present exam attempts (`n = 582`):
- **Pearson Correlation ($r$):** **+0.3716** between `attendance_pct` and `marks_obtained` (`+0.3174` across all 600 records including absentees).
- **Eligibility Performance Gap:** Students meeting the `>= 75.00%` attendance threshold averaged **73.30 marks**, compared to **67.10 marks** for present students below `75.00%`—a **+6.20 mark advantage**.

---

## 4. Key Insight 3 — Class Section Performance Comparison

| Class Section | Evaluated | Passed | Detained (`DET`) | Absent (`AB`) | Low Marks (`F`) | Avg Marks | Avg Attendance % | Pass Rate % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **IT-A** | 150 | 128 | 13 | 4 | 5 | 71.55 | 84.59% | **85.33%** |
| **CS-A** | 150 | 121 | 21 | 5 | 3 | **72.52** | **84.69%** | 80.67% |
| **IT-B** | 150 | 117 | 26 | 4 | 3 | 66.08 | 83.40% | 78.00% |
| **CS-B** | 150 | 116 | 26 | 5 | 3 | 70.69 | 83.80% | **77.33%** |

**Observation:** `CS-A` achieves the highest average marks (`72.52`) and highest average attendance (`84.69%`), yet ranks second in Pass Rate (`80.67%`) behind `IT-A` (`85.33%`) because `CS-A` has 21 detained records vs. `IT-A`'s 13. Meanwhile, `CS-B` (`77.33%`) and `IT-B` (`78.00%`) both suffer 26 detentions each.

---

## 5. Key Insight 4 — Subject-Level Difficulty & Bottlenecks

| Subject ID | Subject Name | Evaluated | Passed | Detained (`DET`) | Absent (`AB`) | Low Marks (`F`) | Avg Marks | Avg Attendance % | Pass Rate % |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `SUB103` | Python Programming | 120 | 100 | 15 | 4 | 1 | **72.53** | 84.32% | **83.33%** |
| `SUB101` | Mathematics | 120 | 98 | 16 | 3 | 3 | 68.67 | **84.59%** | 81.67% |
| `SUB102` | Database Systems | 120 | 97 | 18 | 4 | 1 | 72.02 | 84.03% | 80.83% |
| `SUB105` | Statistics | 120 | 96 | 17 | 4 | 3 | 69.62 | 84.07% | 80.00% |
| `SUB104` | Data Structures | 120 | 91 | 20 | 3 | **6** | **68.21** | **83.60%** | **75.83%** |

**Observation:**
- **Data Structures (`SUB104`)** is the primary academic bottleneck: lowest pass rate (`75.83%`), lowest average marks (`68.21`), lowest attendance (`83.60%`), and the highest count of low-mark failures (`6`).
- At the Class × Subject grain, **IT-A Statistics** and **IT-A Database Systems** lead at **90.00%** pass rate (`27/30`), whereas **IT-B Statistics** lags at **66.67%** (`20/30`, avg marks `61.54`).

---

## 6. Top Performers & Tie-Handling Highlights

| Student ID | Student Name | Class Section | Total Marks (500) | Overall Avg | Avg Attendance % | Subjects Passed | `RANK()` | `DENSE_RANK()` |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `STU005` | Rahul Rao | `CS-A` | **470.0** | 94.00 | 95.22% | 5 / 5 | **1** | **1** |
| `STU034` | Myra Rao | `CS-B` | **470.0** | 94.00 | 95.21% | 5 / 5 | **1** | **1** |
| `STU064` | Aarohi Sinha | `IT-A` | **462.0** | 92.40 | 95.22% | 5 / 5 | **3** | **2** |
| `STU094` | Diya Menon | `IT-B` | **454.0** | 90.80 | 95.21% | 5 / 5 | **4** | **3** |
| `STU050` | Pooja Agarwal | `CS-B` | **450.0** | 90.00 | 93.53% | 5 / 5 | **5** | **4** |

- **Mathematics (`SUB101`) Tie:** `STU005` and `STU034` tie at `98.0` (`RANK = 1`, `DENSE_RANK = 1`), followed by `STU064` at `96.0` (`RANK = 3`, `DENSE_RANK = 2`).
- **Database Systems (`SUB102`) Tie:** `STU005` and `STU094` tie at `96.0` (`RANK = 1`, `DENSE_RANK = 1`).

---

## 7. Grade Distribution Across 600 Evaluations

| Final Grade | Count | Share (%) | Result Status |
| :---: | :---: | :---: | :--- |
| `A+` | 56 | 9.33% | `PASS` |
| `A` | 100 | 16.67% | `PASS` |
| `B` | 146 | 24.33% | `PASS` |
| `C` | 134 | 22.33% | `PASS` |
| `D` | 46 | 7.67% | `PASS` |
| `DET` | 86 | 14.33% | `FAIL (LOW ATTENDANCE)` |
| `AB` | 18 | 3.00% | `FAIL (ABSENT)` |
| `F` | 14 | 2.33% | `FAIL (LOW MARKS)` |
