import pandas as pd
from sqlalchemy import create_engine
from testing.db_config import DB_URI

engine = create_engine(DB_URI)

def show_teacher_dashboard(employee_code: str):
    print("\n===== TEACHER DASHBOARD =====\n")

    query = f"""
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
    FROM teacher_report_card
    WHERE employee_code = '{employee_code}';
    """

    df = pd.read_sql(query, engine)

    if df.empty:
        print("❌ No data found for this teacher")
        return

    print(df.to_string(index=False))


if __name__ == "__main__":
    emp_code = input("Enter Employee Code: ").strip().upper()
    show_teacher_dashboard(emp_code)
