import pandas as pd
from sqlalchemy import create_engine

engine = create_engine(
    "postgresql+psycopg://postgres:root@localhost:5432/academic_tracker"
)

query = """
SELECT roll_no, course_code, total_marks_out_of_100
FROM student_subject_final_result
LIMIT 5;
"""

df = pd.read_sql(query, engine)
print(df)
