import pandas as pd
from sqlalchemy import create_engine
from testing.db_config import DB_URI

engine = create_engine(DB_URI)

def show_student_report(roll_no: str):
    print("\n===== STUDENT REPORT CARD =====\n")

    query = f"""
    SELECT
        course_code,
        course_name,
        total_marks_out_of_100,
        final_grade,
        attendance_percentage,
        cgpa
    FROM student_report_card
    WHERE roll_no = '{roll_no}'
    ORDER BY year, semester, course_code;
    """

    df = pd.read_sql(query, engine)

    if df.empty:
        print("❌ No data found for this roll number")
        return

    print(df.to_string(index=False))

def show_hall_ticket_status(roll_no: str):
    print("\n===== HALL TICKET STATUS =====\n")

    query = f"""
    SELECT
        midsem_hall_ticket_status,
        endsem_hall_ticket_status
    FROM admin_hall_ticket_status
    WHERE roll_no = '{roll_no}';
    """

    df = pd.read_sql(query, engine)
    print(df.to_string(index=False))

def show_risk_status(roll_no: str):
    print("\n===== RISK STATUS =====\n")

    query = f"""
    SELECT risk_category
    FROM admin_student_risk_category
    WHERE roll_no = '{roll_no}';
    """

    df = pd.read_sql(query, engine)
    print(df.to_string(index=False))

if __name__ == "__main__":
    roll = input("Enter Roll Number: ").strip().upper()

    show_student_report(roll)
    show_hall_ticket_status(roll)
    show_risk_status(roll)
