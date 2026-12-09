-- =============================================================================
-- 04_analytical_queries_and_views.sql
-- Project : Student Performance and Attendance Dashboard (HR & Education)
-- Target  : Oracle Database 19c / 21c / 23ai
-- Purpose : Analytical views and verification queries for low-attendance alerts,
--           subject toppers (RANK vs DENSE_RANK), overall class toppers, and
--           class-subject pass rate KPIs.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- View 1: VW_LOW_ATTENDANCE_STUDENTS
-- Lists all student-subject records below the 75.00% attendance threshold for
-- proactive academic intervention. Order results in downstream queries.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_LOW_ATTENDANCE_STUDENTS AS
SELECT
    f.performance_id,
    s.student_id,
    s.student_name,
    s.class_section,
    sub.subject_id,
    sub.subject_name,
    f.total_classes,
    f.classes_attended,
    f.attendance_pct,
    ROUND(75.00 - f.attendance_pct, 2) AS attendance_shortfall_pct,
    f.marks_obtained,
    f.is_absent,
    f.final_grade,
    f.result_status
FROM FACT_STUDENT_PERFORMANCE f
JOIN DIM_STUDENT s   ON f.student_id = s.student_id
JOIN DIM_SUBJECT sub ON f.subject_id = sub.subject_id
WHERE f.attendance_pct < 75.00;

-- -----------------------------------------------------------------------------
-- View 2: VW_SUBJECT_TOPPERS
-- Ranks eligible (non-absent, attendance >= 75%) students per subject using
-- both RANK() and DENSE_RANK() to demonstrate tie-handling behavior.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_SUBJECT_TOPPERS AS
SELECT
    sub.subject_id,
    sub.subject_name,
    s.student_id,
    s.student_name,
    s.class_section,
    f.marks_obtained,
    f.attendance_pct,
    f.final_grade,
    RANK() OVER (
        PARTITION BY f.subject_id
        ORDER BY f.marks_obtained DESC
    ) AS subject_rank,
    DENSE_RANK() OVER (
        PARTITION BY f.subject_id
        ORDER BY f.marks_obtained DESC
    ) AS subject_dense_rank
FROM FACT_STUDENT_PERFORMANCE f
JOIN DIM_STUDENT s   ON f.student_id = s.student_id
JOIN DIM_SUBJECT sub ON f.subject_id = sub.subject_id
WHERE f.is_absent = 'N'
  AND f.low_attendance_flag = 'N';

-- -----------------------------------------------------------------------------
-- View 3: VW_OVERALL_CLASS_TOPPERS
-- Aggregates all 5 subjects per student and computes cohort-wide and
-- section-level RANK() / DENSE_RANK() on total_marks_500. Also exposes
-- all_subjects_passed_flag ('Y'/'N') so consumers can filter for full
-- eligibility alongside raw cohort ranking.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_OVERALL_CLASS_TOPPERS AS
SELECT
    s.student_id,
    s.student_name,
    s.class_section,
    COUNT(f.subject_id)                                        AS subjects_enrolled,
    SUM(CASE WHEN f.result_status = 'PASS' THEN 1 ELSE 0 END)  AS subjects_passed,
    CASE
        WHEN SUM(CASE WHEN f.result_status = 'PASS' THEN 1 ELSE 0 END) = COUNT(f.subject_id)
        THEN 'Y'
        ELSE 'N'
    END                                                        AS all_subjects_passed_flag,
    SUM(f.marks_obtained)                                      AS total_marks_500,
    ROUND(AVG(f.marks_obtained), 2)                            AS overall_avg_marks,
    ROUND(AVG(f.attendance_pct), 2)                            AS overall_avg_attendance_pct,
    RANK() OVER (ORDER BY SUM(f.marks_obtained) DESC)          AS overall_rank,
    DENSE_RANK() OVER (ORDER BY SUM(f.marks_obtained) DESC)    AS overall_dense_rank,
    RANK() OVER (
        PARTITION BY s.class_section
        ORDER BY SUM(f.marks_obtained) DESC
    )                                                          AS section_rank,
    DENSE_RANK() OVER (
        PARTITION BY s.class_section
        ORDER BY SUM(f.marks_obtained) DESC
    )                                                          AS section_dense_rank
FROM FACT_STUDENT_PERFORMANCE f
JOIN DIM_STUDENT s ON f.student_id = s.student_id
GROUP BY s.student_id, s.student_name, s.class_section;

-- -----------------------------------------------------------------------------
-- View 4: VW_CLASS_SUBJECT_PASS_RATE
-- Breakdown of evaluated, passed, failed (low marks), absent, detained counts,
-- and pass_rate_pct grouped by class_section and subject_name.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_CLASS_SUBJECT_PASS_RATE AS
SELECT
    s.class_section,
    sub.subject_id,
    sub.subject_name,
    COUNT(*)                                                              AS total_evaluated,
    SUM(CASE WHEN f.result_status = 'PASS' THEN 1 ELSE 0 END)             AS passed_count,
    SUM(CASE WHEN f.result_status = 'FAIL (LOW MARKS)' THEN 1 ELSE 0 END) AS failed_low_marks_count,
    SUM(CASE WHEN f.result_status = 'FAIL (ABSENT)' THEN 1 ELSE 0 END)    AS absent_count,
    SUM(CASE WHEN f.result_status = 'FAIL (LOW ATTENDANCE)' THEN 1 ELSE 0 END) AS detained_count,
    SUM(CASE WHEN f.result_status <> 'PASS' THEN 1 ELSE 0 END)            AS total_failed_count,
    ROUND(
        (SUM(CASE WHEN f.result_status = 'PASS' THEN 1 ELSE 0 END) / COUNT(*)) * 100,
        2
    )                                                                     AS pass_rate_pct,
    ROUND(AVG(f.marks_obtained), 2)                                       AS avg_marks,
    ROUND(AVG(f.attendance_pct), 2)                                       AS avg_attendance_pct
FROM FACT_STUDENT_PERFORMANCE f
JOIN DIM_STUDENT s   ON f.student_id = s.student_id
JOIN DIM_SUBJECT sub ON f.subject_id = sub.subject_id
GROUP BY s.class_section, sub.subject_id, sub.subject_name;

-- =============================================================================
-- Analytical Verification Queries
-- =============================================================================

-- Query 1: Top 3 eligible performers per subject (demonstrates RANK vs DENSE_RANK ties)
SELECT subject_id, subject_name, student_id, student_name, class_section,
       marks_obtained, subject_rank, subject_dense_rank
FROM VW_SUBJECT_TOPPERS
WHERE subject_dense_rank <= 3
ORDER BY subject_id ASC, subject_rank ASC, student_id ASC;

-- Query 2: Top 10 overall cohort toppers (with eligibility flag)
SELECT student_id, student_name, class_section, total_marks_500,
       overall_avg_marks, overall_avg_attendance_pct, subjects_passed,
       all_subjects_passed_flag, overall_rank, overall_dense_rank
FROM VW_OVERALL_CLASS_TOPPERS
WHERE overall_rank <= 10
ORDER BY overall_rank ASC, student_id ASC;

-- Query 2b: Low-attendance intervention list ordered from lowest attendance upward
SELECT student_id, student_name, class_section, subject_name,
       attendance_pct, attendance_shortfall_pct, marks_obtained, final_grade, result_status
FROM VW_LOW_ATTENDANCE_STUDENTS
ORDER BY attendance_pct ASC, student_id ASC, subject_id ASC;

-- Query 3: Pure attendance detainees (scored >= 50 marks, not absent, failed ONLY due to <75% attendance)
SELECT s.student_id, s.student_name, s.class_section,
       sub.subject_name, f.marks_obtained, f.attendance_pct,
       f.final_grade, f.result_status
FROM FACT_STUDENT_PERFORMANCE f
JOIN DIM_STUDENT s   ON f.student_id = s.student_id
JOIN DIM_SUBJECT sub ON f.subject_id = sub.subject_id
WHERE f.is_absent = 'N'
  AND f.attendance_pct < 75.00
  AND f.marks_obtained >= 50.00
ORDER BY f.marks_obtained DESC, f.attendance_pct ASC;

-- Query 4: Section-level executive KPI summary
SELECT
    s.class_section,
    COUNT(DISTINCT s.student_id)                                               AS student_count,
    COUNT(*)                                                                   AS total_records,
    SUM(CASE WHEN f.result_status = 'PASS' THEN 1 ELSE 0 END)                  AS pass_count,
    SUM(CASE WHEN f.final_grade = 'DET' THEN 1 ELSE 0 END)                     AS detained_count,
    SUM(CASE WHEN f.is_absent = 'Y' THEN 1 ELSE 0 END)                         AS absent_count,
    ROUND(
        (SUM(CASE WHEN f.result_status = 'PASS' THEN 1 ELSE 0 END) / COUNT(*)) * 100,
        2
    )                                                                          AS pass_rate_pct,
    ROUND(AVG(f.marks_obtained), 2)                                            AS avg_marks,
    ROUND(AVG(f.attendance_pct), 2)                                            AS avg_attendance_pct
FROM FACT_STUDENT_PERFORMANCE f
JOIN DIM_STUDENT s ON f.student_id = s.student_id
GROUP BY s.class_section
ORDER BY pass_rate_pct DESC;
