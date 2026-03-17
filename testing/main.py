from GUI.auth import authenticate_user
from testing.student_dashboard import show_student_report, show_hall_ticket_status, show_risk_status
from testing.teacher_dashboard import show_teacher_dashboard
from testing.admin_dashboard import (
    show_department_performance,
    show_teacher_performance,
    show_at_risk_students,
    show_hall_ticket_status,
    show_risk_distribution
)


def student_flow(user_id):
    roll_no = input("\nEnter your Roll Number: ").strip().upper()
    show_student_report(roll_no)
    show_hall_ticket_status(roll_no)
    show_risk_status(roll_no)


def teacher_flow(user_id):
    emp_code = input("\nEnter your Employee Code: ").strip().upper()
    show_teacher_dashboard(emp_code)


def admin_flow():
    show_department_performance()
    show_teacher_performance()
    show_at_risk_students()
    show_hall_ticket_status()
    show_risk_distribution()


if __name__ == "__main__":
    auth = authenticate_user()

    if not auth:
        print("\n❌ Exiting application")
        exit()

    user_type = auth["user_type"]

    if user_type == "STUDENT":
        student_flow(auth["user_id"])

    elif user_type == "TEACHER":
        teacher_flow(auth["user_id"])

    elif user_type == "ADMIN":
        admin_flow()

    else:
        print("❌ Unknown user type")
