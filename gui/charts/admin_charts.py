# gui/charts/admin_charts.py

import matplotlib.pyplot as plt
import pandas as pd
import io

from io import BytesIO
from kivy.uix.image import Image
from kivy.core.image import Image as CoreImage
from kivy.metrics import dp

# =====================================================
# INTERNAL: matplotlib → Kivy Image (SAFE & STABLE)
# =====================================================

def fig_to_kivy_image(fig, height=dp(260)):
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)

    return Image(
        texture=CoreImage(buf, ext="png").texture,
        size_hint=(1, None),
        height=height,
        allow_stretch=True,
        keep_ratio=True
    )

# =====================================================
# 1️⃣ DEPARTMENT-WISE AVG CGPA
# =====================================================

def department_cgpa_chart(df):
    """
    Expected columns:
    - department_name
    - avg_cgpa
    """

    if df.empty:
        raise ValueError("No department CGPA data available")

    if not {"department_name", "avg_cgpa"} <= set(df.columns):
        raise ValueError(f"Unexpected columns: {list(df.columns)}")

    df = df.copy()
    df["avg_cgpa"] = pd.to_numeric(df["avg_cgpa"], errors="coerce").fillna(0)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(df["department_name"], df["avg_cgpa"])

    ax.set_title("Average CGPA by Department")
    ax.set_ylabel("CGPA")
    ax.set_xlabel("Department")
    ax.set_ylim(0, 10)

    plt.xticks(rotation=30, ha="right")

    return fig_to_kivy_image(fig)

# =====================================================
# 2️⃣ COLLEGE PERFORMANCE OVERVIEW (FIXED 🔥)
# =====================================================

def college_performance_chart(df):
    """
    Supports multiple schemas:
    1) metric | value
    2) department_name | avg_cgpa
    3) college_name | avg_cgpa | pass_percentage
    """

    if df.empty:
        raise ValueError("No college performance data available")

    df = df.copy()

    # -------------------------------
    # CASE 1: Generic metric-value
    # -------------------------------
    if {"metric", "value"} <= set(df.columns):
        plot_df = df[["metric", "value"]].copy()
        plot_df["value"] = pd.to_numeric(plot_df["value"], errors="coerce").fillna(0)

        fig, ax = plt.subplots(figsize=(6, 4))
        ax.bar(plot_df["metric"], plot_df["value"])
        ax.set_title("College Performance")
        ax.set_ylabel("Value")

        plt.xticks(rotation=30, ha="right")
        return fig_to_kivy_image(fig)

    # -------------------------------
    # CASE 2: Department CGPA
    # -------------------------------
    if {"department_name", "avg_cgpa"} <= set(df.columns):
        df["avg_cgpa"] = pd.to_numeric(df["avg_cgpa"], errors="coerce").fillna(0)

        fig, ax = plt.subplots(figsize=(6, 4))
        ax.bar(df["department_name"], df["avg_cgpa"])
        ax.set_title("Department-wise Average CGPA")
        ax.set_ylabel("CGPA")
        ax.set_ylim(0, 10)

        plt.xticks(rotation=30, ha="right")
        return fig_to_kivy_image(fig)

    # -------------------------------
    # CASE 3: College-level analytics ✅ YOUR DATA
    # -------------------------------
    if {"college_name", "avg_cgpa"} <= set(df.columns):
        df["avg_cgpa"] = pd.to_numeric(df["avg_cgpa"], errors="coerce").fillna(0)

        fig, ax = plt.subplots(figsize=(6, 4))
        bars = ax.bar(df["college_name"], df["avg_cgpa"])

        ax.set_title("College Performance Overview")
        ax.set_ylabel("Average CGPA")
        ax.set_ylim(0, 10)

        # Optional: annotate pass %
        if "pass_percentage" in df.columns:
            for bar, pct in zip(bars, df["pass_percentage"]):
                if pd.notna(pct):
                    ax.text(
                        bar.get_x() + bar.get_width() / 2,
                        bar.get_height() + 0.1,
                        f"{pct:.1f}%",
                        ha="center",
                        va="bottom",
                        fontsize=9
                    )

        plt.xticks(rotation=20, ha="right")
        return fig_to_kivy_image(fig)

    # -------------------------------
    # Unsupported schema (defensive)
    # -------------------------------
    raise ValueError(
        f"college_performance_chart: unsupported columns {list(df.columns)}"
    )

# =====================================================
# 3️⃣ AT-RISK STUDENT DISTRIBUTION
# =====================================================

def risk_distribution_pie(df):
    """
    Expected column:
    - risk_category
    """

    if df.empty:
        raise ValueError("No risk data available")

    if "risk_category" not in df.columns:
        raise ValueError(f"Missing risk_category column: {list(df.columns)}")

    counts = df["risk_category"].value_counts()

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.pie(
        counts.values,
        labels=counts.index,
        autopct="%1.1f%%",
        startangle=90
    )

    ax.set_title("Student Risk Distribution")

    return fig_to_kivy_image(fig, height=dp(300))

# =====================================================
# 4️⃣ TEACHER PERFORMANCE COMPARISON (FULLY FIXED)
# =====================================================

def teacher_performance_chart(df):
    """
    Supports:
    - first_name + last_name
    - teacher_name
    - avg_student_marks / avg_marks
    """

    if df.empty:
        raise ValueError("No teacher performance data available")

    df = df.copy()

    # ---- Teacher name ----
    if "teacher_name" not in df.columns:
        if {"first_name", "last_name"} <= set(df.columns):
            df["teacher_name"] = df["first_name"] + " " + df["last_name"]
        else:
            raise ValueError(
                f"Teacher name columns missing: {list(df.columns)}"
            )

    # ---- Marks column ----
    marks_col = None
    for col in ("avg_student_marks", "avg_marks"):
        if col in df.columns:
            marks_col = col
            break

    if not marks_col:
        raise ValueError(
            f"No marks column found in {list(df.columns)}"
        )

    df[marks_col] = pd.to_numeric(df[marks_col], errors="coerce").fillna(0)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(df["teacher_name"], df[marks_col])

    ax.set_title("Teacher Performance Comparison")
    ax.set_ylabel("Average Student Marks")
    ax.set_ylim(0, max(10, df[marks_col].max() + 5))

    plt.xticks(rotation=30, ha="right")

    return fig_to_kivy_image(fig)