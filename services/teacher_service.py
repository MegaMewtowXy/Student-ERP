import pandas as pd
from sqlalchemy import create_engine, text
from testing.db_config import DB_URI

engine = create_engine(DB_URI)

# =====================================================
# TEACHER IDENTITY
# =====================================================

def get_teacher_by_user(user_id: int) -> dict | None:
    query = text("""
        SELECT teacher_id, employee_code, first_name, last_name
        FROM teachers
        WHERE user_id = :user_id
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"user_id": user_id}).fetchone()
    return dict(row._mapping) if row else None


# =====================================================
# COURSE ALLOCATION
# =====================================================

def get_teacher_courses(teacher_id: int) -> pd.DataFrame:
    query = text("""
        SELECT
            c.course_id,
            c.course_code,
            c.course_name,
            c.year,
            c.semester,
            c.lectures_per_week
        FROM teacher_course_allocation tca
        JOIN courses c ON tca.course_id = c.course_id
        WHERE tca.teacher_id = :teacher_id
        ORDER BY c.year, c.semester
    """)
    return pd.read_sql(query, engine, params={"teacher_id": teacher_id})


# =====================================================
# STUDENTS PER COURSE
# =====================================================

def get_students_for_course(course_id: int) -> pd.DataFrame:
    query = text("""
        SELECT s.student_id, s.roll_no, s.first_name, s.last_name
        FROM student_course_enrollment sce
        JOIN students s ON sce.student_id = s.student_id
        WHERE sce.course_id = :course_id
        ORDER BY s.roll_no
    """)
    return pd.read_sql(query, engine, params={"course_id": course_id})


# =====================================================
# COURSE PLANNER
# =====================================================
# =====================================================
# COURSE PLANNER  ✅ FULL (LIKE STUDENT PLANNER)
# =====================================================

def add_course_plan(
    teacher_id: int,
    course_id: int,
    week_no: int,
    topic: str
) -> None:
    query = text("""
        INSERT INTO teacher_course_planner
        (teacher_id, course_id, week_no, topic, completed)
        VALUES (:teacher_id, :course_id, :week_no, :topic, FALSE)
        ON CONFLICT (course_id, week_no) DO NOTHING
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "teacher_id": teacher_id,
            "course_id": course_id,
            "week_no": week_no,
            "topic": topic
        })


def get_course_plan(course_id: int) -> pd.DataFrame:
    query = text("""
        SELECT
            planner_id,
            week_no,
            topic,
            completed,
            completed_on
        FROM teacher_course_planner
        WHERE course_id = :course_id
        ORDER BY week_no
    """)
    return pd.read_sql(query, engine, params={"course_id": course_id})


def mark_topic_completed(course_id: int, week_no: int) -> bool:
    query = text("""
        UPDATE teacher_course_planner
        SET completed = TRUE,
            completed_on = CURRENT_DATE
        WHERE course_id = :course_id
          AND week_no = :week_no
          AND completed = FALSE
    """)
    with engine.begin() as conn:
        result = conn.execute(query, {
            "course_id": course_id,
            "week_no": week_no
        })
    return result.rowcount == 1



# =====================================================
# COURSE PROGRESS & STATISTICS
# =====================================================

def get_course_progress(course_id: int) -> dict:
    query = text("""
        SELECT
            COUNT(*) FILTER (WHERE completed) AS completed_topics,
            COUNT(*) AS total_topics
        FROM teacher_course_planner
        WHERE course_id = :course_id
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"course_id": course_id}).fetchone()

    if not row or row.total_topics == 0:
        return {"progress_percent": 0}

    progress = (row.completed_topics / row.total_topics) * 100
    return {"progress_percent": round(progress, 2)}


def get_course_statistics(course_id: int) -> dict:
    query = text("""
        SELECT
            COUNT(*) AS total_students,
            AVG(total_marks_out_of_100) AS avg_score,
            SUM(CASE WHEN total_marks_out_of_100 >= 40 THEN 1 ELSE 0 END)
                ::float / COUNT(*) * 100 AS pass_percentage
        FROM student_subject_final_result
        WHERE course_id = :course_id
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"course_id": course_id}).fetchone()

    return dict(row._mapping) if row else {}


def get_course_risk_summary(course_id: int) -> pd.DataFrame:
    query = text("""
        SELECT
            s.roll_no,
            r.risk_category,
            r.risk_score
        FROM admin_student_risk_category r
        JOIN students s ON r.student_id = s.student_id
        JOIN student_course_enrollment sce
          ON s.student_id = sce.student_id
        WHERE sce.course_id = :course_id
        ORDER BY r.risk_score DESC
    """)
    return pd.read_sql(query, engine, params={"course_id": course_id})


# =====================================================
# TIMETABLE (LECTURE CONTROL)
# =====================================================

def get_today_timetable_for_teacher(teacher_id: int) -> pd.DataFrame:
    """
    Returns today's timetable slots for lecture control.
    """
    query = text("""
        SELECT
            t.timetable_id,
            c.course_code,
            c.course_name,
            t.start_time,
            t.end_time,
            t.lecture_active
        FROM timetable t
        JOIN courses c ON t.course_id = c.course_id
        WHERE t.teacher_id = :teacher_id
          AND t.day_of_week = EXTRACT(DOW FROM CURRENT_DATE)
        ORDER BY t.start_time
    """)
    return pd.read_sql(query, engine, params={"teacher_id": teacher_id})


def start_lecture(timetable_id: int) -> int | None:
    """
    Starts a lecture.
    - Creates lecture session (only if none active)
    - Marks ALL students ABSENT initially
    """

    with engine.begin() as conn:

        # 1️⃣ Create session if none active
        session = conn.execute(text("""
            INSERT INTO lecture_sessions (
                timetable_id,
                course_id,
                lecture_date,
                start_time,
                is_active
            )
            SELECT
                t.timetable_id,
                t.course_id,
                CURRENT_DATE,
                NOW(),
                TRUE
            FROM timetable t
            WHERE t.timetable_id = :timetable_id
              AND NOT EXISTS (
                  SELECT 1
                  FROM lecture_sessions ls
                  WHERE ls.timetable_id = t.timetable_id
                    AND ls.is_active = TRUE
              )
            RETURNING session_id, course_id, lecture_date
        """), {"timetable_id": timetable_id}).fetchone()

        if not session:
            print("⚠️ START_LECTURE ignored — session already active")
            return None

        session_id = session.session_id
        course_id = session.course_id
        lecture_date = session.lecture_date

        print(f"🔥 START_LECTURE created session_id={session_id}, course_id={course_id}")

        # 2️⃣ Insert ABSENT rows
        result = conn.execute(text("""
            INSERT INTO student_attendance (
                student_id,
                course_id,
                timetable_id,
                session_id,
                lecture_date,
                status
            )
            SELECT
                sce.student_id,
                :course_id,
                :timetable_id,
                :session_id,
                :lecture_date,
                'A'
            FROM student_course_enrollment sce
            WHERE sce.course_id = :course_id
        """), {
            "course_id": course_id,
            "timetable_id": timetable_id,
            "session_id": session_id,
            "lecture_date": lecture_date
        })

        # 🔥 DEBUG: how many rows inserted
        print(f"🟡 Attendance rows inserted: {result.rowcount}")

        # 🔥 EXTRA DEBUG: verify from DB immediately
        verify = conn.execute(text("""
            SELECT COUNT(*) 
            FROM student_attendance
            WHERE session_id = :session_id
        """), {"session_id": session_id}).scalar()

        print(f"🟢 Attendance rows present in DB for session {session_id}: {verify}")

        return session_id
def end_lecture(timetable_id: int) -> bool:
    """
    Ends the currently active lecture session.
    Attendance is NOT modified here.
    """

    with engine.begin() as conn:

        # 1️⃣ Lock & fetch active session (FOR UPDATE avoids race conditions)
        session = conn.execute(text("""
            SELECT session_id
            FROM lecture_sessions
            WHERE timetable_id = :timetable_id
              AND is_active = TRUE
            ORDER BY start_time DESC
            LIMIT 1
            FOR UPDATE
        """), {"timetable_id": timetable_id}).fetchone()

        if not session:
            print("❌ No active session found")
            return False

        session_id = session.session_id

        # 2️⃣ Close lecture session
        conn.execute(text("""
            UPDATE lecture_sessions
            SET end_time = NOW(),
                is_active = FALSE
            WHERE session_id = :session_id
        """), {"session_id": session_id})

        # 3️⃣ Legacy flag (safe to keep for now)
        conn.execute(text("""
            UPDATE timetable
            SET lecture_active = FALSE
            WHERE timetable_id = :timetable_id
        """), {"timetable_id": timetable_id})

        print(f"✅ Lecture ended. Session {session_id} closed.")
        return True
def get_lecture_attendance(timetable_id: int) -> pd.DataFrame:
    query = text("""
        SELECT
            s.roll_no,
            s.first_name,
            s.last_name,
            sa.marked_at
        FROM student_attendance sa
        JOIN students s ON sa.student_id = s.student_id
        WHERE sa.timetable_id = :timetable_id
        ORDER BY s.roll_no
    """)
    return pd.read_sql(query, engine, params={"timetable_id": timetable_id})


# =====================================================
# MARKS UPLOAD (REAL-TIME)
# =====================================================

def upload_student_marks(student_id, teacher_id, assessment_id, raw_marks):

    query = text("""
        INSERT INTO student_marks (student_id, assessment_id, raw_marks)
        SELECT :student_id, :assessment_id, :raw_marks
        WHERE EXISTS (
            SELECT 1
            FROM assessments a
            JOIN teacher_course_allocation tca
                ON tca.course_id = a.course_id
            JOIN student_course_enrollment sce
                ON sce.course_id = a.course_id
            WHERE tca.teacher_id = :teacher_id
              AND sce.student_id = :student_id
              AND a.assessment_id = :assessment_id
        )
        RETURNING student_id
    """)

    with engine.begin() as conn:
        result = conn.execute(query, {
            "student_id": student_id,
            "teacher_id": teacher_id,
            "assessment_id": assessment_id,
            "raw_marks": raw_marks
        }).fetchone()

    if result is None:
        return {
            "success": False,
            "message": (
                "Marks not uploaded.\n"
                "Possible reasons:\n"
                "• Invalid Assessment ID\n"
                "• You are not assigned to this course\n"
                "• Student is not enrolled in this course"
            )
        }

    return {
        "success": True,
        "message": "Marks uploaded successfully."
    }
def update_course_plan(
    planner_id: int,
    week_no: int,
    topic: str
) -> None:
    query = text("""
        UPDATE teacher_course_planner
        SET week_no = :week_no,
            topic = :topic
        WHERE planner_id = :planner_id
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "planner_id": planner_id,
            "week_no": week_no,
            "topic": topic
        })
def delete_course_plan(planner_id: int) -> None:
    query = text("""
        DELETE FROM teacher_course_planner
        WHERE planner_id = :planner_id
    """)
    with engine.begin() as conn:
        conn.execute(query, {"planner_id": planner_id})
def get_course_planner_completion(course_id: int) -> int:
    query = text("""
        SELECT
            CASE
                WHEN COUNT(*) = 0 THEN 0
                ELSE ROUND(
                    (SUM(CASE WHEN completed THEN 1 ELSE 0 END)::decimal
                    / COUNT(*)) * 100
                )
            END
        FROM teacher_course_planner
        WHERE course_id = :course_id
    """)
    with engine.connect() as conn:
        return conn.execute(query, {"course_id": course_id}).scalar()
def get_students_for_teacher_context(teacher_id: int) -> pd.DataFrame:

    query = text("""
        SELECT DISTINCT
            s.student_id,
            s.roll_no,
            s.first_name,
            s.last_name
        FROM teacher_course_allocation tca
        JOIN student_course_enrollment sce
            ON tca.course_id = sce.course_id
        JOIN students s
            ON s.student_id = sce.student_id
        WHERE tca.teacher_id = :teacher_id
        ORDER BY s.roll_no
    """)

    return pd.read_sql(query, engine, params={"teacher_id": teacher_id})
def get_absent_students_for_lecture(timetable_id: int) -> pd.DataFrame:

    query = text("""
        SELECT
            s.student_id,
            s.roll_no,
            s.first_name,
            s.last_name
        FROM lecture_sessions ls
        JOIN student_course_enrollment sce
            ON sce.course_id = ls.course_id
        JOIN students s
            ON s.student_id = sce.student_id
        WHERE ls.timetable_id = :timetable_id
          AND ls.is_active = TRUE
          AND NOT EXISTS (
              SELECT 1
              FROM student_attendance sa
              WHERE sa.session_id = ls.session_id
                AND sa.student_id = s.student_id
                AND sa.status = 'P'
          )
        ORDER BY s.roll_no
    """)

    return pd.read_sql(query, engine, params={"timetable_id": timetable_id})