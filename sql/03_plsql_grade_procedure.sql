-- =============================================================================
-- 03_plsql_grade_procedure.sql
-- Project : Student Performance and Attendance Dashboard (HR & Education)
-- Target  : Oracle Database 19c / 21c / 23ai
-- Purpose : Stored procedure SP_COMPUTE_STUDENT_GRADES that enforces absent
--           precedence, strict minimum attendance eligibility (<75% -> DET),
--           and numeric grade slabs, with DBMS_OUTPUT audit logging.
-- =============================================================================

CREATE OR REPLACE PROCEDURE SP_COMPUTE_STUDENT_GRADES (
    p_min_attendance IN NUMBER DEFAULT 75
) IS
    v_grade            FACT_STUDENT_PERFORMANCE.final_grade%TYPE;
    v_status           FACT_STUDENT_PERFORMANCE.result_status%TYPE;

    v_total_processed  PLS_INTEGER := 0;
    v_pass_count       PLS_INTEGER := 0;
    v_fail_marks_count PLS_INTEGER := 0;
    v_detained_count   PLS_INTEGER := 0;
    v_absent_count     PLS_INTEGER := 0;

    CURSOR cur_perf IS
        SELECT performance_id,
               marks_obtained,
               attendance_pct,
               is_absent
        FROM FACT_STUDENT_PERFORMANCE
        FOR UPDATE OF final_grade, result_status, low_attendance_flag, last_evaluated_at;
BEGIN
    IF p_min_attendance IS NULL OR p_min_attendance < 0 OR p_min_attendance > 100 THEN
        RAISE_APPLICATION_ERROR(
            -20001,
            'Invalid p_min_attendance threshold: must be between 0 and 100.'
        );
    END IF;

    FOR rec IN cur_perf LOOP
        v_total_processed := v_total_processed + 1;

        -- Rule 1: Absent check takes highest precedence
        IF rec.is_absent = 'Y' THEN
            v_grade  := 'AB';
            v_status := 'FAIL (ABSENT)';
            v_absent_count := v_absent_count + 1;

        -- Rule 2: Strict minimum attendance eligibility check
        ELSIF rec.attendance_pct < p_min_attendance THEN
            v_grade  := 'DET';
            v_status := 'FAIL (LOW ATTENDANCE)';
            v_detained_count := v_detained_count + 1;

        -- Rule 3: Numeric grading slabs (out of 100)
        ELSIF rec.marks_obtained >= 90 THEN
            v_grade  := 'A+';
            v_status := 'PASS';
            v_pass_count := v_pass_count + 1;
        ELSIF rec.marks_obtained >= 80 THEN
            v_grade  := 'A';
            v_status := 'PASS';
            v_pass_count := v_pass_count + 1;
        ELSIF rec.marks_obtained >= 70 THEN
            v_grade  := 'B';
            v_status := 'PASS';
            v_pass_count := v_pass_count + 1;
        ELSIF rec.marks_obtained >= 60 THEN
            v_grade  := 'C';
            v_status := 'PASS';
            v_pass_count := v_pass_count + 1;
        ELSIF rec.marks_obtained >= 50 THEN
            v_grade  := 'D';
            v_status := 'PASS';
            v_pass_count := v_pass_count + 1;
        ELSE
            v_grade  := 'F';
            v_status := 'FAIL (LOW MARKS)';
            v_fail_marks_count := v_fail_marks_count + 1;
        END IF;

        UPDATE FACT_STUDENT_PERFORMANCE
        SET final_grade         = v_grade,
            result_status       = v_status,
            low_attendance_flag = CASE WHEN rec.attendance_pct < p_min_attendance THEN 'Y' ELSE 'N' END,
            last_evaluated_at   = SYSTIMESTAMP
        WHERE CURRENT OF cur_perf;
    END LOOP;

    COMMIT;

    DBMS_OUTPUT.PUT_LINE('============================================================');
    DBMS_OUTPUT.PUT_LINE('SP_COMPUTE_STUDENT_GRADES Execution Audit Log');
    DBMS_OUTPUT.PUT_LINE('============================================================');
    DBMS_OUTPUT.PUT_LINE('Minimum Attendance Threshold : ' || TO_CHAR(p_min_attendance, '990.00') || '%');
    DBMS_OUTPUT.PUT_LINE('Total Records Evaluated      : ' || v_total_processed);
    DBMS_OUTPUT.PUT_LINE('PASS                         : ' || v_pass_count);
    DBMS_OUTPUT.PUT_LINE('FAIL (LOW ATTENDANCE / DET)  : ' || v_detained_count);
    DBMS_OUTPUT.PUT_LINE('FAIL (ABSENT / AB)           : ' || v_absent_count);
    DBMS_OUTPUT.PUT_LINE('FAIL (LOW MARKS / F)         : ' || v_fail_marks_count);
    DBMS_OUTPUT.PUT_LINE('Overall Pass Rate (%)        : ' ||
        ROUND((v_pass_count / NULLIF(v_total_processed, 0)) * 100, 2) || '%');
    DBMS_OUTPUT.PUT_LINE('============================================================');

EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('ERROR in SP_COMPUTE_STUDENT_GRADES: ' || SQLERRM);
        RAISE;
END SP_COMPUTE_STUDENT_GRADES;
/

-- Execute procedure with default 75% attendance eligibility threshold
SET SERVEROUTPUT ON SIZE UNLIMITED;
EXEC SP_COMPUTE_STUDENT_GRADES(75);
