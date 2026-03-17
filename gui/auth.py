from sqlalchemy import create_engine, text
from testing.db_config import DB_URI
import bcrypt
import getpass

engine = create_engine(DB_URI)

# =====================================================
# PASSWORD HASHING (USED BY ADMIN GUI + CLI)
# =====================================================

def hash_password(password: str) -> str:
    """
    Hash password before storing in DB.
    Used by Admin GUI and CLI tools.
    """
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    return hashed.decode()


# =====================================================
# INTERNAL AUTH LOGIC (SINGLE SOURCE OF TRUTH)
# =====================================================

def _authenticate(username: str, password: str):
    """
    Core authentication logic.
    Used by CLI, GUI, and future FastAPI.
    """

    username = username.strip().lower()

    query = text("""
        SELECT user_id, user_type, password_hash, is_active
        FROM users
        WHERE username = :username
    """)

    with engine.connect() as conn:
        result = conn.execute(query, {"username": username}).fetchone()

    if result is None:
        return None

    user_id, user_type, password_hash, is_active = result

    if not is_active:
        return None

    if not bcrypt.checkpw(password.encode(), password_hash.encode()):
        return None

    return {
        "user_id": user_id,
        "user_type": user_type
    }


# =====================================================
# CLI AUTH (FOR TESTING / DEBUG)
# =====================================================

def authenticate_user():
    print("\n===== LOGIN =====\n")

    username = input("Username: ").strip()
    password = getpass.getpass("Password: ").strip()

    user = _authenticate(username, password)

    if not user:
        print("❌ Invalid credentials or inactive account")
        return None

    print(f"✅ Login successful ({user['user_type']})")
    return user


# =====================================================
# GUI / FASTAPI AUTH
# =====================================================

def authenticate_user_gui(username: str, password: str):
    """
    Used by Kivy GUI and FastAPI.
    Returns:
    {
        "user_id": int,
        "user_type": "STUDENT" | "TEACHER" | "ADMIN"
    }
    """
    return _authenticate(username, password)
