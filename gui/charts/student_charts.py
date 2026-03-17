import matplotlib.pyplot as plt
from io import BytesIO

from kivy.uix.image import Image
from kivy.core.image import Image as CoreImage
from kivy.metrics import dp


# =====================================================
# INTERNAL: Convert matplotlib figure → Kivy Image
# =====================================================

def fig_to_kivy_image(fig):
    """
    Converts a matplotlib figure into a Kivy Image widget.
    FIX: Explicit height is mandatory or Kivy renders nothing.
    """

    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    buf.seek(0)

    img = CoreImage(buf, ext="png")
    plt.close(fig)

    kivy_img = Image(texture=img.texture)

    # 🔥 CRITICAL FIX (this was missing)
    kivy_img.size_hint = (1, None)
    kivy_img.height = dp(300)

    # Optional but recommended
    kivy_img.allow_stretch = True
    kivy_img.keep_ratio = True

    return kivy_img


# =====================================================
# ATTENDANCE BAR CHART
# =====================================================

def attendance_chart(attendance_df):
    """
    attendance_df columns:
    - course_code
    - attendance_percentage
    """

    courses = attendance_df["course_code"]
    attendance = attendance_df["attendance_percentage"]

    fig, ax = plt.subplots(figsize=(6, 4))

    bars = ax.bar(courses, attendance)

    # 80% eligibility line
    ax.axhline(80, linestyle="--")

    ax.set_ylim(0, 100)
    ax.set_title("Attendance per Subject")
    ax.set_ylabel("Attendance (%)")
    ax.set_xlabel("Course")

    # Fade bars below 80%
    for bar, value in zip(bars, attendance):
        if value < 80:
            bar.set_alpha(0.5)

    return fig_to_kivy_image(fig)


# =====================================================
# MARKS PROGRESSION LINE CHART
# =====================================================

def marks_progress_chart(marks_df):
    """
    marks_df columns:
    - course_code
    - assessment_type
    - scaled_marks
    """

    fig, ax = plt.subplots(figsize=(6, 4))

    for course in marks_df["course_code"].unique():
        data = marks_df[marks_df["course_code"] == course]

        ax.plot(
            data["assessment_type"],
            data["scaled_marks"],
            marker="o",
            label=course
        )

    ax.set_title("Marks Progression")
    ax.set_ylabel("Scaled Marks")
    ax.set_xlabel("Assessment")
    ax.legend()

    return fig_to_kivy_image(fig)