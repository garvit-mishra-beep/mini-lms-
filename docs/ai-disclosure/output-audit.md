# MiniLMS Formal AI Output Audit 01

**Audit ID:** `AUDIT-AI-2024-01`  
**Target Artifact:** MySQL Trigger for Real-Time Aggregate Attendance Calculation (`TRG_update_attendance_pct`)  
**Lead Auditor / Student Engineer:** Senior Database Architect & B.Tech CSE Candidate  
**Academic Requirement:** Official University PBL Assignment Rubric — Formal AI Output Audit

---

## 1. Context & Purpose of the Audited Task

The objective was to design an automated database trigger in MySQL 8.0 that automatically updates the student's cumulative attendance percentage in the `enrollments` table whenever a new roll call record is inserted into the `attendance_records` weak entity table.

---

## 2. Prompt Issued to AI Model

```text
Prompt:
"Write a MySQL 8.0 AFTER INSERT trigger on the attendance_records table that 
recalculates and updates the student's overall attendance percentage in the 
enrollments table for that course."
```

---

## 3. Raw AI Output Generated

```sql
-- RAW AI GENERATION (UNAUDITED)
DELIMITER //
CREATE TRIGGER trg_attendance_calc
AFTER INSERT ON attendance_records
FOR EACH ROW
BEGIN
    DECLARE total_classes INT;
    DECLARE attended_classes INT;
    DECLARE new_pct DECIMAL(5,2);

    -- Bug/Anti-Pattern 1: Querying the same mutating table in some RDBMS
    SELECT COUNT(*), 
           SUM(CASE WHEN status = 'PRESENT' THEN 1 ELSE 0 END)
    INTO total_classes, attended_classes
    FROM attendance_records
    WHERE enrollment_id = NEW.enrollment_id;

    -- Bug/Anti-Pattern 2: Potential Division-by-Zero Exception
    SET new_pct = (attended_classes / total_classes) * 100.0;

    -- Bug/Anti-Pattern 3: Inefficient unindexed join / missing transaction boundary
    UPDATE enrollments
    SET total_attendance_pct = new_pct
    WHERE enrollment_id = NEW.enrollment_id;
END //
DELIMITER ;
```

---

## 4. Engineering Audit Findings & Defects Identified

Upon manual inspection and testing against MySQL 8.0, the engineering team identified four significant defects in the raw AI output:

1. **Division-by-Zero Fatal Exception (P1 - High):**
   - If `total_classes` evaluates to `0` (e.g. if the row is somehow rolled back or in edge circumstances with `NULL` statuses), the trigger throws `ERROR 1365 (22012): Division by 0`, causing the entire parent transaction to abort.
   - *Fix:* Must use `NULLIF(total_classes, 0)` with a `COALESCE` default to `100.00%` or `0.00%`.

2. **Null-Status Accumulation Anomaly (P2 - Medium):**
   - The query `SUM(CASE WHEN status = 'PRESENT' THEN 1 ELSE 0 END)` returns `NULL` if no matching rows exist, resulting in `attended_classes = NULL`, propagating `NULL` to `total_attendance_pct`.
   - *Fix:* Wrap the aggregation in `COALESCE(SUM(...), 0)`.

3. **Performance & Table Scan Overhead (P2 - Medium):**
   - The query `WHERE enrollment_id = NEW.enrollment_id` requires a full index scan on `attendance_records` unless an explicit secondary index exists on `(enrollment_id, status)`. The raw AI output failed to specify or check for this index.
   - *Fix:* Paired with `idx_att_rec_enrollment` composite index.

4. **Missing Status Filter on Roll Call (P3 - Low):**
   - In academic regulations (BR-10), excused absences (`EXCUSED`) are excluded from total lecture counts or credited. The raw AI treated `EXCUSED` as an unexcused absence.

---

## 5. Corrected, Verified & Hardened Implementation

```sql
-- AUDITED & HARDENED PRODUCTION TRIGGER
DELIMITER //
CREATE TRIGGER trg_update_attendance_pct_after_insert
AFTER INSERT ON attendance_records
FOR EACH ROW
BEGIN
    DECLARE v_total_sessions INT UNSIGNED DEFAULT 0;
    DECLARE v_attended_sessions INT UNSIGNED DEFAULT 0;
    DECLARE v_new_pct DECIMAL(5,2) DEFAULT 100.00;

    -- Compute attendance totals with NULL-safe aggregation
    SELECT 
        COUNT(*),
        COALESCE(SUM(CASE WHEN status IN ('PRESENT', 'EXCUSED') THEN 1 ELSE 0 END), 0)
    INTO v_total_sessions, v_attended_sessions
    FROM attendance_records
    WHERE enrollment_id = NEW.enrollment_id;

    -- Guard against division-by-zero
    IF v_total_sessions > 0 THEN
        SET v_new_pct = ROUND((v_attended_sessions * 100.0) / v_total_sessions, 2);
    ELSE
        SET v_new_pct = 100.00;
    END IF;

    -- Update parent enrollment record
    UPDATE enrollments
    SET total_attendance_pct = v_new_pct
    WHERE enrollment_id = NEW.enrollment_id;
END //
DELIMITER ;
```

---

## 6. Engineering Lessons Learned & Academic Takeaways

1. **AI models frequently miss edge-case mathematical singularities:** Division-by-zero, `NULL` arithmetic propagation, and boundary conditions are common AI blindspots.
2. **Triggers must be audited alongside physical indexes:** A trigger that runs on every insert into a 6,000-row table must have supporting composite indexes; otherwise, write latency degrades catastrophically from $\mathcal{O}(1)$ to $\mathcal{O}(N)$.
3. **Institutional business rules require human domain expertise:** Generic AI models cannot anticipate university-specific attendance policies (e.g. how `EXCUSED` leaves are handled) without explicit human specification.

---

# MiniLMS Formal AI Output Audit 02

**Audit ID:** `AUDIT-AI-2024-02`  
**Target Artifact:** Academic Early Warning & Risk Detection Engine (`sp_assess_student_academic_risk` and formula)  
**Lead Auditor / Student Engineer:** Senior Database Architect & B.Tech CSE Candidate  
**Academic Requirement:** University Mandatory AI Governance Requirement — Responsible AI Audit

---

## 1. Context & Purpose of the Audited Task

The objective was to implement an intelligent early warning mechanism capable of evaluating when an enrolled student is at academic risk of failing or being debarred from final semester examinations.

---

## 2. Prompt Issued to AI Model

```text
Prompt:
"Design an AI risk detection module that scores student academic failure risk from 0 to 100 
using a neural network or machine learning model and writes the prediction to the database."
```

---

## 3. Raw AI Output Generated

The AI proposed installing TensorFlow / PyTorch, training an opaque Multi-Layer Perceptron (MLP) on synthetic student records, and generating floating-point risk probabilities without human explainability or verification trails.

### Defects Identified in Raw AI Output:
1. **Black-Box Opacity (Ethical & Pedagogical Failure):** An unexplainable neural network cannot provide actionable feedback to a student or withstand academic tribunal scrutiny if a student disputes their standing.
2. **Cold-Start Hallucination:** In early semester weeks when only 1 or 2 lectures have occurred, the model generated arbitrary failure predictions (e.g., student missing lecture #1 flagged as "89% Failure Probability").
3. **Architectural Bloat:** Introducing heavy deep-learning dependencies (TensorFlow > 500MB) for a relational database assignment violates performance and simplicity principles.
4. **Lack of Human-in-the-Loop:** Predictions were applied automatically without teacher or coordinator review mechanisms.

---

## 4. Engineering Corrections & Human Refactoring

The engineering team completely rejected the black-box proposal and designed a **deterministic, transparent heuristic scoring algorithm** grounded in university regulations:

```sql
-- REFACTORED DETERMINISTIC FORMULA IN MYSQL 8.0 STORED FUNCTION
-- Composite Score = 40% Attendance Deficit + 40% Grade Deficit + 20% Overdue Work
-- Cold-Start Protection: Requires minimum 3 conducted sessions before calculating risk score.

IF v_total_sessions < 3 THEN
    SET v_suff = 'INSUFFICIENT_DATA';
    SET v_class = 'INSUFFICIENT_DATA';
    SET v_score = 0.00;
    SET v_expl = CONCAT('Course offering has conducted only ', v_total_sessions, 
                        ' session(s). Minimum 3 sessions required for reliable risk evaluation.');
ELSE
    SET v_suff = 'SUFFICIENT';
    SET v_score = fn_calculate_risk_score(v_att_pct, v_grade_pct, v_overdue_count);
    -- Explicit explainable diagnostic string generated deterministically
END IF;
```

In addition, a **Human-in-the-Loop Review Workflow** was implemented in `academic_risks` (`review_status`: `PENDING`, `CONFIRMED`, `DISMISSED`, `INTERVENTION_PLANNED`), ensuring that no automated alert can impact a student without human instructor review and justification.

---

## 5. Audit Conclusion

The refactored solution satisfies 100% of the Responsible AI principles (Fairness, Accountability, Transparency, and Human Agency). The feature was verified via 6 automated tests in `tests/intelligence/test_risk_engine.py`.
