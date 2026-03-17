import pandas as pd
from sqlalchemy import create_engine, text
from testing.db_config import DB_URI

engine = create_engine(DB_URI)

# =====================================================
# STUDENT IDENTITY
# =====================================================

def get_student_by_user(user_id: int) -> dict | None:
    query = text("""
        SELECT student_id, roll_no
        FROM students
        WHERE user_id = :user_id
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"user_id": user_id}).fetchone()
    return dict(row._mapping) if row else None


# =====================================================
# REAL-TIME MARKS
# =====================================================

def get_student_visible_marks(student_id: int):
    query = """
        SELECT
            c.course_code,
            a.assessment_type,
            sm.raw_marks,
            sm.scaled_marks
        FROM student_marks sm
        JOIN assessments a ON sm.assessment_id = a.assessment_id
        JOIN courses c ON a.course_id = c.course_id
        WHERE sm.student_id = %(student_id)s
        ORDER BY c.course_code, a.assessment_type
    """
    return pd.read_sql(query, engine, params={"student_id": student_id})


# =====================================================
# FINAL REPORT CARD
# =====================================================

def get_student_report_card(student_id: int) -> pd.DataFrame:
    query = text("""
        SELECT
            course_code,
            course_name,
            year,
            semester,
            total_marks_out_of_100,
            final_grade,
            attendance_percentage
        FROM student_subject_final_result
        WHERE student_id = :student_id
        ORDER BY year, semester, course_code
    """)
    return pd.read_sql(query, engine, params={"student_id": student_id})


def get_student_cgpa(student_id: int) -> float | None:
    query = text("""
        SELECT cgpa
        FROM student_cgpa
        WHERE student_id = :student_id
    """)
    with engine.connect() as conn:
        return conn.execute(query, {"student_id": student_id}).scalar()


# =====================================================
# ATTENDANCE
# =====================================================

def get_student_attendance(student_id: int):
    query = """
        SELECT
            c.course_code,
            c.course_name,
            sc.attendance_percentage
        FROM student_course_attendance_percent sc
        JOIN courses c ON c.course_id = sc.course_id
        WHERE sc.student_id = %(student_id)s
    """
    return pd.read_sql(query, engine, params={"student_id": student_id})
def get_active_lectures_for_student(student_id: int):

    query = """
        SELECT
            ls.session_id,
            t.timetable_id,
            c.course_code,
            ls.start_time,
            ls.end_time
        FROM lecture_sessions ls
        JOIN timetable t ON ls.timetable_id = t.timetable_id
        JOIN courses c ON ls.course_id = c.course_id
        JOIN student_course_enrollment sce
            ON sce.course_id = ls.course_id
        WHERE sce.student_id = %(student_id)s
          AND ls.lecture_date = CURRENT_DATE
          AND ls.is_active = TRUE
        ORDER BY ls.start_time
    """

    return pd.read_sql(query, engine, params={"student_id": student_id})
def mark_student_attendance(student_id: int, timetable_id: int) -> bool:
    """
    Marks student as PRESENT for the active lecture session.
    Converts existing ABSENT → PRESENT.
    """

    with engine.begin() as conn:

        # 1️⃣ Get active session
        session = conn.execute(text("""
            SELECT session_id, course_id, lecture_date
            FROM lecture_sessions
            WHERE timetable_id = :timetable_id
              AND is_active = TRUE
        """), {"timetable_id": timetable_id}).fetchone()

        if not session:
            print("❌ No active lecture session")
            return False

        # 2️⃣ Update attendance (A → P)
        result = conn.execute(text("""
            UPDATE student_attendance
            SET status = 'P',
                marked_at = NOW()
            WHERE student_id = :student_id
              AND session_id = :session_id
              AND status = 'A'
        """), {
            "student_id": student_id,
            "session_id": session.session_id
        })

        if result.rowcount == 1:
            print("✅ Attendance marked PRESENT")
            return True

        print("⚠️ Attendance already marked or not eligible")
        return False
# =====================================================
# FEEDBACK
# =====================================================

def has_completed_feedback(student_id: int, phase: str) -> bool:
    submitted_q = text("""
        SELECT COUNT(DISTINCT course_id)
        FROM student_teacher_feedback
        WHERE student_id = :student_id
          AND feedback_phase = :phase
    """)

    required_q = text("""
        SELECT COUNT(DISTINCT course_id)
        FROM student_course_enrollment
        WHERE student_id = :student_id
    """)

    with engine.connect() as conn:
        submitted = conn.execute(submitted_q, {
            "student_id": student_id,
            "phase": phase
        }).scalar()
        required = conn.execute(required_q, {
            "student_id": student_id
        }).scalar()

    return submitted == required and required > 0


def submit_teacher_feedback(
    student_id: int,
    teacher_id: int,
    course_id: int,
    rating: int,
    phase: str,
    remarks: str = ""
) -> dict:

    if phase not in ("MIDSEM", "ENDSEM"):
        return {
            "success": False,
            "message": "Invalid feedback phase"
        }

    query = text("""
        INSERT INTO student_teacher_feedback
        (student_id, teacher_id, course_id, rating, remarks, feedback_phase)
        SELECT
            :student_id, :teacher_id, :course_id, :rating, :remarks, :phase
        WHERE EXISTS (
            SELECT 1
            FROM student_course_enrollment sce
            JOIN teacher_course_allocation tca
                ON tca.course_id = sce.course_id
            WHERE sce.student_id = :student_id
              AND tca.teacher_id = :teacher_id
              AND sce.course_id = :course_id
        )
        RETURNING student_id
    """)

    with engine.begin() as conn:
        result = conn.execute(query, {
            "student_id": student_id,
            "teacher_id": teacher_id,
            "course_id": course_id,
            "rating": rating,
            "remarks": remarks,
            "phase": phase
        }).fetchone()

    if result is None:
        return {
            "success": False,
            "message": (
                "Feedback not submitted.\n"
                "Possible reasons:\n"
                "• You are not enrolled in this course\n"
                "• Teacher is not assigned to this course\n"
                "• Invalid course selection"
            )
        }

    return {
        "success": True,
        "message": "Feedback submitted successfully."
    }


# =====================================================
# HALL TICKET
# =====================================================

def get_hall_ticket_status(student_id: int) -> dict:
    if not has_completed_feedback(student_id, "MIDSEM"):
        return {"midsem": "BLOCKED (Feedback Pending)", "endsem": "BLOCKED"}

    endsem_allowed = has_completed_feedback(student_id, "ENDSEM")

    query = text("""
        SELECT midsem_hall_ticket_status, endsem_hall_ticket_status
        FROM admin_hall_ticket_status
        WHERE roll_no = (
            SELECT roll_no FROM students WHERE student_id = :student_id
        )
    """)

    with engine.connect() as conn:
        row = conn.execute(query, {"student_id": student_id}).fetchone()

    if not row:
        return {"midsem": "NOT AVAILABLE", "endsem": "NOT AVAILABLE"}

    return {
        "midsem": row.midsem_hall_ticket_status,
        "endsem": row.endsem_hall_ticket_status if endsem_allowed else "BLOCKED (Feedback Pending)"
    }


# =====================================================
# STUDY PLANNER  ✅ FULL FEATURED
# =====================================================

def add_study_plan(student_id: int, course_id: int, task: str, target_date: str):
    query = text("""
        INSERT INTO study_planner
        (student_id, course_id, task, target_date, created_at, is_done)
        VALUES
        (:student_id, :course_id, :task, :target_date, NOW(), FALSE)
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "student_id": student_id,
            "course_id": course_id,
            "task": task,
            "target_date": target_date
        })


def get_study_plan(student_id: int) -> pd.DataFrame:
    query = text("""
        SELECT
            planner_id,
            course_id,
            task,
            target_date,
            is_done
        FROM study_planner
        WHERE student_id = :student_id
        ORDER BY is_done, target_date
    """)
    return pd.read_sql(query, engine, params={"student_id": student_id})


def mark_study_plan_done(planner_id: int):
    query = text("""
        UPDATE study_planner
        SET is_done = TRUE
        WHERE planner_id = :planner_id
    """)
    with engine.begin() as conn:
        conn.execute(query, {"planner_id": planner_id})


def update_study_plan(planner_id: int, course_id: int, task: str, target_date: str):
    query = text("""
        UPDATE study_planner
        SET course_id = :course_id,
            task = :task,
            target_date = :target_date
        WHERE planner_id = :planner_id
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "planner_id": planner_id,
            "course_id": course_id,
            "task": task,
            "target_date": target_date
        })


def delete_study_plan(planner_id: int):
    query = text("""
        DELETE FROM study_planner
        WHERE planner_id = :planner_id
    """)
    with engine.begin() as conn:
        conn.execute(query, {"planner_id": planner_id})


def get_study_plan_completion(student_id: int) -> int:
    query = text("""
        SELECT
            CASE
                WHEN COUNT(*) = 0 THEN 0
                ELSE ROUND(
                    (SUM(CASE WHEN is_done THEN 1 ELSE 0 END)::decimal
                    / COUNT(*)) * 100
                )
            END
        FROM study_planner
        WHERE student_id = :student_id
    """)
    with engine.connect() as conn:
        return conn.execute(query, {"student_id": student_id}).scalar()


# =====================================================
# RISK ANALYTICS
# =====================================================

def get_student_risk(student_id: int) -> dict:
    query = text("""
        SELECT r.risk_category, s.risk_score
        FROM admin_student_risk_category r
        JOIN admin_student_risk_score s
          ON r.student_id = s.student_id
        WHERE r.student_id = :student_id
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"student_id": student_id}).fetchone()

    if not row:
        return {"category": "UNKNOWN", "score": None}

    return {"category": row.risk_category, "score": row.risk_score}


# =====================================================
# ONE-CALL DASHBOARD
# =====================================================

def get_full_student_dashboard(user_id: int) -> dict:
    student = get_student_by_user(user_id)
    if not student:
        return {}

    sid = student["student_id"]

    return {
        "profile": student,
        "marks_live": get_student_visible_marks(sid),
        "report_card": get_student_report_card(sid),
        "attendance": get_student_attendance(sid),
        "cgpa": get_student_cgpa(sid),
        "hall_ticket": get_hall_ticket_status(sid),
        "risk": get_student_risk(sid),
        "study_plan": get_study_plan(sid),
        "study_completion": get_study_plan_completion(sid),
        "feedback": {
            "midsem": has_completed_feedback(sid, "MIDSEM"),
            "endsem": has_completed_feedback(sid, "ENDSEM")
        }
    }