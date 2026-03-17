import bcrypt
from sqlalchemy import create_engine, text
from testing.db_config import DB_URI
import getpass

engine = create_engine(DB_URI)


def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    return hashed.decode()


def create_user():
    print("\n===== CREATE USER (ADMIN) =====\n")

    username = input("Username: ").strip()
    password = getpass.getpass("Password: ").strip()
    user_type = input("User type (STUDENT / TEACHER / ADMIN): ").strip().upper()

    if user_type not in ("STUDENT", "TEACHER", "ADMIN"):
        print("❌ Invalid user type")
        return

    password_hash = hash_password(password)

    query = text("""
        INSERT INTO users (username, password_hash, user_type)
        VALUES (:username, :password_hash, :user_type)
        RETURNING user_id;
    """)

    with engine.begin() as conn:
        user_id = conn.execute(
            query,
            {
                "username": username,
                "password_hash": password_hash,
                "user_type": user_type
            }
        ).scalar()

    print(f"✅ User created with user_id = {user_id}")

    if user_type == "STUDENT":
        roll_no = input("Enter student roll number: ").strip().upper()
        link_query = text("""
            UPDATE students
            SET user_id = :user_id
            WHERE roll_no = :roll_no;
        """)
        with engine.begin() as conn:
            conn.execute(link_query, {"user_id": user_id, "roll_no": roll_no})

    elif user_type == "TEACHER":
        emp_code = input("Enter teacher employee code: ").strip().upper()
        link_query = text("""
            UPDATE teachers
            SET user_id = :user_id
            WHERE employee_code = :emp_code;
        """)
        with engine.begin() as conn:
            conn.execute(link_query, {"user_id": user_id, "emp_code": emp_code})

    print("✅ User linked successfully")


if __name__ == "__main__":
    create_user()
