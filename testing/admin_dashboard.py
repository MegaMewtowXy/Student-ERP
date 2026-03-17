import pandas as pd
from sqlalchemy import create_engine
from testing.db_config import DB_URI

engine = create_engine(DB_URI)


def show_department_performance():
    print("\n===== DEPARTMENT PERFORMANCE =====\n")

    query = """
    SELECT
        department_name,
        avg_cgpa,
        total_students
    FROM admin_department_performance
    ORDER BY department_name;
    """

    df = pd.read_sql(query, engine)
    print(df.to_string(index=False))


def show_teacher_performance():
    print("\n===== TEACHER PERFORMANCE =====\n")

    query = """
    SELECT
        employee_code,
        first_name,
        last_name,
        department_name,
        courses_taught,
        students_handled,
        avg_student_marks,
        pass_percentage,
        avg_feedback_rating,
        attendance_percentage
    FROM admin_teacher_performance
    ORDER BY department_name, employee_code;
    """

    df = pd.read_sql(query, engine)
    print(df.to_string(index=False))


def show_at_risk_students():
    print("\n===== AT-RISK STUDENTS =====\n")

    query = """
    SELECT
        roll_no,
        first_name,
        last_name,
        cgpa,
        attendance_percentage
    FROM admin_at_risk_students
    ORDER BY cgpa, attendance_percentage;
    """

    df = pd.read_sql(query, engine)
    print(df.to_string(index=False))


def show_hall_ticket_status():
    print("\n===== HALL TICKET STATUS =====\n")

    query = """
    SELECT
        roll_no,
        first_name,
        last_name,
        midsem_hall_ticket_status,
        endsem_hall_ticket_status
    FROM admin_hall_ticket_status
    ORDER BY roll_no;
    """

    df = pd.read_sql(query, engine)
    print(df.to_string(index=False))


def show_risk_distribution():
    print("\n===== STUDENT RISK DISTRIBUTION =====\n")

    query = """
    SELECT
        risk_category,
        COUNT(*) AS student_count
    FROM admin_student_risk_category
    GROUP BY risk_category;
    """

    df = pd.read_sql(query, engine)
    print(df.to_string(index=False))


if __name__ == "__main__":
    print("\n========== ADMIN DASHBOARD ==========\n")

    show_department_performance()
    show_teacher_performance()
    show_at_risk_students()
    show_hall_ticket_status()
    show_risk_distribution()
