import pandas as pd
from sqlalchemy import create_engine, text
from testing.db_config import DB_URI

engine = create_engine(DB_URI)

# =====================================================
# ORGANIZATION MASTER
# =====================================================

def create_university(name: str) -> int:
    query = text("""
        INSERT INTO universities (university_name)
        VALUES (:name)
        RETURNING university_id
    """)
    with engine.begin() as conn:
        return conn.execute(query, {"name": name}).scalar()


def create_college(university_id: int, name: str) -> int:
    query = text("""
        INSERT INTO colleges (university_id, college_name)
        VALUES (:uid, :name)
        RETURNING college_id
    """)
    with engine.begin() as conn:
        return conn.execute(query, {"uid": university_id, "name": name}).scalar()


# =====================================================
# ACADEMIC MASTER
# =====================================================

def create_department(college_id: int, name: str) -> int:
    query = text("""
        INSERT INTO departments (college_id, department_name)
        VALUES (:cid, :name)
        RETURNING department_id
    """)
    with engine.begin() as conn:
        return conn.execute(query, {"cid": college_id, "name": name}).scalar()


def create_branch(department_id: int, name: str) -> int:
    query = text("""
        INSERT INTO branches (department_id, branch_name)
        VALUES (:did, :name)
        RETURNING branch_id
    """)
    with engine.begin() as conn:
        return conn.execute(query, {"did": department_id, "name": name}).scalar()


def create_course(
    branch_id: int,
    course_code: str,
    course_name: str,
    credits: int,
    year: int,
    semester: int,
    lectures_per_week: int
) -> int:
    query = text("""
        INSERT INTO courses
        (branch_id, course_code, course_name, credits, year, semester, lectures_per_week)
        VALUES
        (:bid, :code, :name, :credits, :year, :sem, :lpw)
        RETURNING course_id
    """)
    with engine.begin() as conn:
        return conn.execute(query, {
            "bid": branch_id,
            "code": course_code,
            "name": course_name,
            "credits": credits,
            "year": year,
            "sem": semester,
            "lpw": lectures_per_week
        }).scalar()


def create_assessment(
    course_id: int,
    assessment_type: str,
    max_marks: int,
    scaled_to: int
) -> int:
    query = text("""
        INSERT INTO assessments
        (course_id, assessment_type, max_marks, scaled_to)
        VALUES
        (:cid, :atype, :max, :scaled)
        RETURNING assessment_id
    """)
    with engine.begin() as conn:
        return conn.execute(query, {
            "cid": course_id,
            "atype": assessment_type,
            "max": max_marks,
            "scaled": scaled_to
        }).scalar()


# =====================================================
# USER & ROLE MANAGEMENT
# =====================================================

def create_user(username: str, password_hash: str, user_type: str) -> int:
    query = text("""
        INSERT INTO users (username, password_hash, user_type)
        VALUES (:u, :p, :t)
        RETURNING user_id
    """)
    with engine.begin() as conn:
        return conn.execute(query, {
            "u": username,
            "p": password_hash,
            "t": user_type
        }).scalar()


def activate_user(user_id: int):
    query = text("""
        UPDATE users
        SET is_active = TRUE
        WHERE user_id = :uid
    """)
    with engine.begin() as conn:
        conn.execute(query, {"uid": user_id})


def deactivate_user(user_id: int):
    query = text("""
        UPDATE users
        SET is_active = FALSE
        WHERE user_id = :uid
    """)
    with engine.begin() as conn:
        conn.execute(query, {"uid": user_id})


# =====================================================
# HARD DELETE (ERRONEOUS DATA ONLY)
# =====================================================

def hard_delete_user(user_id: int):
    """
    Permanently deletes user and ALL dependent data.
    Use ONLY for erroneous / test data.
    """
    query = text("""
        DELETE FROM users
        WHERE user_id = :uid
    """)
    with engine.begin() as conn:
        conn.execute(query, {"uid": user_id})


def hard_delete_student(student_id: int):
    query = text("""
        DELETE FROM students
        WHERE student_id = :sid
    """)
    with engine.begin() as conn:
        conn.execute(query, {"sid": student_id})


def hard_delete_teacher(teacher_id: int):
    query = text("""
        DELETE FROM teachers
        WHERE teacher_id = :tid
    """)
    with engine.begin() as conn:
        conn.execute(query, {"tid": teacher_id})


# =====================================================
# STUDENT / TEACHER CREATION
# =====================================================

def create_teacher(
    user_id: int,
    employee_code: str,
    first_name: str,
    last_name: str,
    department_id: int,
    designation: str, 
    qualification: str,
    email: str
):
    query = text("""
        INSERT INTO teachers
        (
            user_id,
            employee_code,
            first_name,
            last_name,
            department_id,
            designation,
            qualification,
            email,     
            joining_date,
            status
        )
        VALUES
        (
            :uid,
            :ecode,
            :fn,
            :ln,
            :did,
            :desig,
            :qual,
            :email,
            CURRENT_DATE,
            'ACTIVE'
        )
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "uid": user_id,
            "ecode": employee_code,
            "fn": first_name,
            "ln": last_name,
            "did": department_id,
            "desig": designation,
            "qual": qualification,
            "email": email
        })

def create_student(
    user_id: int,
    roll_no: str,
    first_name: str,
    last_name: str,
    branch_id: int,
    admission_year: int | None = None
):
    query = text("""
        INSERT INTO students
        (
            user_id,
            roll_no,
            first_name,
            last_name,
            branch_id,
            admission_year
        )
        VALUES
        (
            :uid,
            :roll,
            :fn,
            :ln,
            :bid,
            COALESCE(:ay, EXTRACT(YEAR FROM CURRENT_DATE))
        )
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "uid": user_id,
            "roll": roll_no,
            "fn": first_name,
            "ln": last_name,
            "bid": branch_id,
            "ay": admission_year
        })


# =====================================================
# ACADEMIC OPERATIONS
# =====================================================

def assign_teacher_to_course(
    teacher_id: int,
    course_id: int,
    academic_year: str = "2025-26",
    semester: int = 2
):
    query = text("""
        INSERT INTO teacher_course_allocation
        (teacher_id, course_id, academic_year, semester)
        VALUES (:tid, :cid, :ay, :sem)
        ON CONFLICT DO NOTHING
    """)

    with engine.begin() as conn:
        conn.execute(query, {
            "tid": teacher_id,
            "cid": course_id,
            "ay": academic_year,
            "sem": semester
        })

def enroll_student_to_course(student_id: int, course_id: int):
    query = text("""
        INSERT INTO student_course_enrollment (student_id, course_id)
        VALUES (:sid, :cid)
        ON CONFLICT DO NOTHING
    """)
    with engine.begin() as conn:
        conn.execute(query, {"sid": student_id, "cid": course_id})


def create_timetable_entry(
    course_id: int,
    teacher_id: int,
    day_of_week: int,
    start_time: str,
    end_time: str
):
    query = text("""
        INSERT INTO timetable
        (course_id, teacher_id, day_of_week, start_time, end_time)
        VALUES
        (:cid, :tid, :day, :start, :end)
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "cid": course_id,
            "tid": teacher_id,
            "day": day_of_week,
            "start": start_time,
            "end": end_time
        })


# =====================================================
# ADMIN ANALYTICS
# =====================================================

def get_college_performance() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM admin_college_performance", engine)


def get_department_performance() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM admin_department_performance", engine)


def get_teacher_performance() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM teacher_report_card", engine)


def get_at_risk_students() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM admin_at_risk_students", engine)


# =====================================================
# AI / RISK MANAGEMENT
# =====================================================

def get_student_risk_features() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM ai_student_features", engine)
def assign_course_to_student(
    student_id: int,
    course_id: int,
    year: str
) -> bool:
    """
    Manually assigns a course to a student.
    Safe to call multiple times (idempotent).
    """

    query = text("""
        INSERT INTO student_course_enrollment (
            student_id,
            course_id,
            year,
            semester
        )
        SELECT
            :student_id,
            c.course_id,
            :year,
            c.semester
        FROM courses c
        WHERE c.course_id = :course_id
        ON CONFLICT DO NOTHING
    """)

    with engine.begin() as conn:
        result = conn.execute(query, {
            "student_id": student_id,
            "course_id": course_id,
            "year": year
        })

    return result.rowcount == 1