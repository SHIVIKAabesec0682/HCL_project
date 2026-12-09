-- =============================================================================
-- 01_ddl_schema.sql
-- Project : Student Performance and Attendance Dashboard (HR & Education)
-- Target  : Oracle Database 19c / 21c / 23ai
-- Purpose : Create normalized Star Schema (DIM_STUDENT, DIM_SUBJECT,
--           FACT_STUDENT_PERFORMANCE) with PK, FK, CHECK, UNIQUE constraints,
--           and analytical indexes.
-- =============================================================================

-- Safe drop of existing views and tables for idempotent re-execution
BEGIN
    FOR v_rec IN (
        SELECT view_name
        FROM user_views
        WHERE view_name IN (
            'VW_LOW_ATTENDANCE_STUDENTS',
            'VW_SUBJECT_TOPPERS',
            'VW_OVERALL_CLASS_TOPPERS',
            'VW_CLASS_SUBJECT_PASS_RATE'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP VIEW ' || v_rec.view_name;
    END LOOP;
END;
/

BEGIN
    FOR t_rec IN (
        SELECT table_name
        FROM user_tables
        WHERE table_name IN (
            'FACT_STUDENT_PERFORMANCE',
            'DIM_STUDENT',
            'DIM_SUBJECT'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t_rec.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- -----------------------------------------------------------------------------
-- Dimension Table 1: DIM_STUDENT
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_STUDENT (
    student_id         VARCHAR2(20)  CONSTRAINT pk_dim_student PRIMARY KEY,
    student_name       VARCHAR2(100) NOT NULL,
    class_section      VARCHAR2(20)  NOT NULL,
    gender             CHAR(1)       NOT NULL
                                     CONSTRAINT chk_stu_gender CHECK (gender IN ('M', 'F', 'O')),
    academic_year      VARCHAR2(15)  NOT NULL,
    semester           VARCHAR2(20)  NOT NULL,
    enrollment_status  VARCHAR2(20)  DEFAULT 'ACTIVE' NOT NULL
                                     CONSTRAINT chk_stu_status CHECK (enrollment_status IN ('ACTIVE', 'INACTIVE', 'GRADUATED')),
    created_at         TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
);

-- -----------------------------------------------------------------------------
-- Dimension Table 2: DIM_SUBJECT
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_SUBJECT (
    subject_id         VARCHAR2(20)  CONSTRAINT pk_dim_subject PRIMARY KEY,
    subject_name       VARCHAR2(100) NOT NULL,
    credits            NUMBER(2)     NOT NULL
                                     CONSTRAINT chk_sub_credits CHECK (credits > 0),
    max_marks          NUMBER(5,2)   DEFAULT 100 NOT NULL
                                     CONSTRAINT chk_sub_max_marks CHECK (max_marks > 0),
    faculty_name       VARCHAR2(100) NOT NULL,
    created_at         TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
);

-- -----------------------------------------------------------------------------
-- Fact Table: FACT_STUDENT_PERFORMANCE
-- Grain: One record per Student x Subject x Exam Type
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_STUDENT_PERFORMANCE (
    performance_id      VARCHAR2(20)  CONSTRAINT pk_fact_perf PRIMARY KEY,
    student_id          VARCHAR2(20)  NOT NULL
                                      CONSTRAINT fk_perf_student REFERENCES DIM_STUDENT(student_id),
    subject_id          VARCHAR2(20)  NOT NULL
                                      CONSTRAINT fk_perf_subject REFERENCES DIM_SUBJECT(subject_id),
    exam_type           VARCHAR2(30)  DEFAULT 'END_TERM' NOT NULL,
    exam_date           DATE          NOT NULL,
    marks_obtained      NUMBER(5,2)   DEFAULT 0 NOT NULL
                                      CONSTRAINT chk_perf_marks CHECK (marks_obtained BETWEEN 0 AND 100),
    is_absent           CHAR(1)       DEFAULT 'N' NOT NULL
                                      CONSTRAINT chk_perf_absent CHECK (is_absent IN ('Y', 'N')),
    marks_anomaly_flag  CHAR(1)       DEFAULT 'N' NOT NULL
                                      CONSTRAINT chk_perf_anomaly CHECK (marks_anomaly_flag IN ('Y', 'N')),
    total_classes       NUMBER(4)     NOT NULL
                                      CONSTRAINT chk_perf_tot_cls CHECK (total_classes > 0),
    classes_attended    NUMBER(4)     NOT NULL
                                      CONSTRAINT chk_perf_att_cls CHECK (classes_attended >= 0),
    attendance_pct      NUMBER(5,2)   NOT NULL
                                      CONSTRAINT chk_perf_att_pct CHECK (attendance_pct BETWEEN 0 AND 100),
    low_attendance_flag CHAR(1)       DEFAULT 'N' NOT NULL
                                      CONSTRAINT chk_perf_low_att CHECK (low_attendance_flag IN ('Y', 'N')),
    final_grade         VARCHAR2(5)
                                      CONSTRAINT chk_perf_grade CHECK (final_grade IN ('A+', 'A', 'B', 'C', 'D', 'F', 'DET', 'AB')),
    result_status       VARCHAR2(30)
                                      CONSTRAINT chk_perf_status CHECK (
                                          result_status IN (
                                              'PASS',
                                              'FAIL (LOW MARKS)',
                                              'FAIL (LOW ATTENDANCE)',
                                              'FAIL (ABSENT)'
                                          )
                                      ),
    last_evaluated_at   TIMESTAMP,
    CONSTRAINT uq_perf_stu_sub        UNIQUE (student_id, subject_id),
    CONSTRAINT chk_perf_att_le_tot    CHECK (classes_attended <= total_classes)
);

-- -----------------------------------------------------------------------------
-- Analytical Indexes for Join & Filter Performance
-- -----------------------------------------------------------------------------
CREATE INDEX idx_dim_stu_section     ON DIM_STUDENT(class_section);
CREATE INDEX idx_fact_perf_student   ON FACT_STUDENT_PERFORMANCE(student_id);
CREATE INDEX idx_fact_perf_subject   ON FACT_STUDENT_PERFORMANCE(subject_id);
CREATE INDEX idx_fact_perf_grade_st  ON FACT_STUDENT_PERFORMANCE(final_grade, result_status);
CREATE INDEX idx_fact_perf_low_att   ON FACT_STUDENT_PERFORMANCE(low_attendance_flag, attendance_pct);
