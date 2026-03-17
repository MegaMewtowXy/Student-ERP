import matplotlib.pyplot as plt
from io import BytesIO
from kivy.uix.image import Image
from kivy.core.image import Image as CoreImage
from kivy.metrics import dp


# =====================================================
# INTERNAL: Matplotlib → Kivy Image
# =====================================================

def fig_to_kivy_image(fig, height=260):
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    buf.seek(0)

    img = CoreImage(buf, ext="png")

    kivy_img = Image(
        texture=img.texture,
        size_hint_y=None,      # ✅ CRITICAL
        height=dp(height),    # ✅ CRITICAL
        allow_stretch=True,
        keep_ratio=True
    )

    plt.close(fig)
    return kivy_img



def empty_chart(title="No data available"):
    """
    Graceful fallback chart when data is missing
    """
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.text(0.5, 0.5, title, ha="center", va="center", fontsize=12)
    ax.axis("off")
    return fig_to_kivy_image(fig)


# =====================================================
# 1️⃣ AVG MARKS PER ASSESSMENT
# =====================================================

def avg_marks_per_assessment(df):
    """
    df columns expected:
    - assessment_type
    - avg_marks
    """

    if df is None or df.empty:
        return empty_chart("No assessment data")

    if "assessment_type" not in df.columns or "avg_marks" not in df.columns:
        return empty_chart("Invalid assessment data")

    # Replace NULL marks with 0
    df["avg_marks"] = df["avg_marks"].fillna(0)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(df["assessment_type"], df["avg_marks"])
    ax.set_title("Average Marks per Assessment")
    ax.set_ylabel("Marks")
    ax.set_xlabel("Assessment")

    return fig_to_kivy_image(fig)


# =====================================================
# 2️⃣ PASS VS FAIL DISTRIBUTION
# =====================================================

def pass_fail_pie(stats: dict):
    """
    stats keys expected:
    - pass_percentage
    """

    if not stats or "pass_percentage" not in stats:
        return empty_chart("No pass/fail data")

    pass_pct = stats.get("pass_percentage")

    # ✅ CRITICAL FIX: handle NULL / None
    if pass_pct is None:
        pass_pct = 0

    # Clamp value safely
    pass_pct = max(0, min(100, float(pass_pct)))
    fail_pct = 100 - pass_pct

    fig, ax = plt.subplots(figsize=(4, 4))
    ax.pie(
        [pass_pct, fail_pct],
        labels=["Pass", "Fail"],
        autopct="%1.1f%%",
        startangle=90,
        colors=["#4CAF50", "#F44336"]
    )
    ax.set_title("Pass / Fail Ratio")

    return fig_to_kivy_image(fig)


# =====================================================
# 3️⃣ SYLLABUS PROGRESS
# =====================================================

def syllabus_progress_chart(progress: dict):
    """
    progress keys expected:
    - progress_percent
    """

    if not progress or "progress_percent" not in progress:
        return empty_chart("No syllabus data")

    value = progress.get("progress_percent")

    if value is None:
        value = 0

    value = max(0, min(100, float(value)))

    fig, ax = plt.subplots(figsize=(6, 2))
    ax.barh(["Syllabus"], [value], color="#2196F3")
    ax.set_xlim(0, 100)
    ax.set_title("Syllabus Completion (%)")

    return fig_to_kivy_image(fig)


# =====================================================
# 4️⃣ STUDENT RISK DISTRIBUTION
# =====================================================

def risk_distribution(df):
    """
    df column expected:
    - risk_category
    """

    if df is None or df.empty:
        return empty_chart("No risk data")

    if "risk_category" not in df.columns:
        return empty_chart("Invalid risk data")

    counts = df["risk_category"].value_counts()

    fig, ax = plt.subplots(figsize=(5, 4))
    ax.bar(counts.index, counts.values, color="#FF9800")
    ax.set_title("Student Risk Distribution")
    ax.set_ylabel("Number of Students")

    return fig_to_kivy_image(fig)
