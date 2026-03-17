from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton, MDFlatButton
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.card import MDCard
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.navigationrail import MDNavigationRail, MDNavigationRailItem
from kivy.metrics import dp
from kivy.app import App

from services.student_service import (
    get_student_by_user,
    get_student_visible_marks,
    get_student_attendance,
    get_active_lectures_for_student,
    mark_student_attendance,
    submit_teacher_feedback,
    add_study_plan,
    get_study_plan,
    mark_study_plan_done,
    delete_study_plan,
    update_study_plan,
    get_study_plan_completion,
    get_hall_ticket_status,
    get_student_risk
)

from gui.charts.student_charts import attendance_chart, marks_progress_chart


class StudentScreen(MDScreen):

    # ==================================================
    # ENTRY
    # ==================================================

    def on_enter(self):
        self.build_ui()
        app = App.get_running_app()
        student = get_student_by_user(app.user_id)

        if not student:
            self.show_dialog("Error", "Student record not found")
            return

        self.student_id = student["student_id"]
        self.header.title = f"Welcome, {student['roll_no']}"
        self.load_dashboard()

    # ==================================================
    # UI STRUCTURE
    # ==================================================

    def build_ui(self):
        self.clear_widgets()

        root = MDBoxLayout(orientation="vertical")

        self.header = MDTopAppBar(
            title="Student Dashboard",
            elevation=4,
            right_action_items=[["logout", lambda x: App.get_running_app().logout()]]
        )
        root.add_widget(self.header)

        body = MDBoxLayout()

        rail = MDNavigationRail()
        rail.add_widget(MDNavigationRailItem(icon="view-dashboard", text="Dashboard",
                                             on_release=lambda x: self.load_dashboard()))
        rail.add_widget(MDNavigationRailItem(icon="calendar-check", text="Attendance",
                                             on_release=lambda x: self.mark_attendance_ui()))
        rail.add_widget(MDNavigationRailItem(icon="clipboard-text", text="Marks",
                                             on_release=lambda x: self.show_marks()))
        rail.add_widget(MDNavigationRailItem(icon="calendar-edit", text="Planner",
                                             on_release=lambda x: self.show_study_plan()))
        rail.add_widget(MDNavigationRailItem(icon="comment-text", text="Feedback",
                                             on_release=lambda x: self.feedback_dialog()))
        rail.add_widget(MDNavigationRailItem(icon="card-account-details", text="Hall Ticket",
                                             on_release=lambda x: self.show_hall_ticket()))

        body.add_widget(rail)

        self.scroll = MDScrollView()
        self.content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=dp(16),
            size_hint_y=None
        )
        self.content.bind(minimum_height=self.content.setter("height"))
        self.scroll.add_widget(self.content)

        body.add_widget(self.scroll)
        root.add_widget(body)
        self.add_widget(root)

    # ==================================================
    # DASHBOARD
    # ==================================================

    def load_dashboard(self, *_):
        self.content.clear_widgets()
        self.section("Overview")

        risk = get_student_risk(self.student_id)
        self.info_card("Risk Status", f"{risk['category']} (Score: {risk['score']})")

        df = get_student_attendance(self.student_id)
        if not df.empty:
            self.chart_card("Attendance Overview", attendance_chart(df))

        df = get_student_visible_marks(self.student_id)
        if not df.empty:
            self.chart_card("Marks Progress", marks_progress_chart(df))

    # ==================================================
    # ATTENDANCE
    # ==================================================

    def mark_attendance_ui(self, *_):
        self.content.clear_widgets()
        self.section("Active Lectures")

        lectures = get_active_lectures_for_student(self.student_id)
        if lectures.empty:
            self.content.add_widget(MDLabel(
                text="No active lectures",
                size_hint_y=None,
                height=dp(28)
            ))
            return

        for _, l in lectures.iterrows():
            self.content.add_widget(MDRaisedButton(
                text=f"{l.course_code} ({l.start_time})",
                size_hint_y=None,
                height=dp(48),
                on_release=lambda x, tid=l.timetable_id: self.confirm_attendance(tid)
            ))

    def confirm_attendance(self, timetable_id):
        ok = mark_student_attendance(self.student_id, timetable_id)
        self.show_dialog(
            "Attendance",
            "Attendance marked successfully" if ok else "Already marked / lecture closed"
        )

    # ==================================================
    # MARKS
    # ==================================================

    def show_marks(self, *_):
        self.content.clear_widgets()
        self.section("Marks")

        df = get_student_visible_marks(self.student_id)
        if df.empty:
            self.content.add_widget(MDLabel(
                text="No marks available",
                size_hint_y=None,
                height=dp(28)
            ))
            return

        for _, r in df.iterrows():
            self.info_card(r.course_code, f"{r.assessment_type}: {r.scaled_marks}")

    # ==================================================
    # STUDY PLANNER (LAYOUT FIXED, LOGIC UNTOUCHED)
    # ==================================================

    def show_study_plan(self, *_):
        self.content.clear_widgets()
        self.section("Study Planner")

        completion = get_study_plan_completion(self.student_id)
        self.content.add_widget(MDLabel(
            text=f"Completion: {completion}%",
            theme_text_color="Secondary",
            size_hint_y=None,
            height=dp(28)
        ))

        # Add Study Plan button (isolated row)
        btn_row = MDBoxLayout(
            size_hint_y=None,
            height=dp(56),
            padding=(0, dp(8), 0, dp(8))
        )
        btn_row.add_widget(
            MDRaisedButton(
                text="➕ Add Study Plan",
                size_hint_x=None,
                width=dp(200),
                pos_hint={"center_y": 0.5},
                on_release=lambda x: self.add_study_plan_dialog()
            )
        )
        self.content.add_widget(btn_row)

        # Spacer
        self.content.add_widget(MDBoxLayout(size_hint_y=None, height=dp(12)))

        df = get_study_plan(self.student_id)
        if df.empty:
            self.content.add_widget(MDLabel(
                text="No study plan added yet",
                theme_text_color="Secondary",
                size_hint_y=None,
                height=dp(28)
            ))
            return

        for _, r in df.iterrows():

            # Spacer between cards
            self.content.add_widget(MDBoxLayout(size_hint_y=None, height=dp(12)))

            card = MDCard(
                orientation="vertical",
                padding=dp(16),
                radius=[12],
                elevation=3,
                size_hint_x=1,
                size_hint_y=None
            )

            # 🔥 THIS IS THE FIX
            card.bind(minimum_height=card.setter("height"))

            text_block = MDBoxLayout(
                orientation="vertical",
                spacing=dp(4),
                size_hint_y=None
            )
            text_block.bind(minimum_height=text_block.setter("height"))

            status = "Completed" if r.is_done else "Pending"
            status_icon = "✅" if r.is_done else "⏳"

            for text in [
                f"Course {r.course_id}",
                r.task,
                f"Target: {r.target_date}",
                f"Status: {status_icon} {status}"
            ]:
                text_block.add_widget(MDLabel(
                    text=text,
                    size_hint_y=None,
                    height=dp(24),
                    theme_text_color="Primary" if text.startswith("Course") else "Secondary"
                ))

            card.add_widget(text_block)

            btn_row = MDBoxLayout(
                spacing=dp(12),
                size_hint_y=None,
                height=dp(48)
            )

            if not r.is_done:
                btn_row.add_widget(MDRaisedButton(
                    text="Mark Done",
                    on_release=lambda x, pid=r.planner_id: self.complete_study_plan(pid)
                ))

            btn_row.add_widget(MDFlatButton(
                text="Edit",
                disabled=r.is_done,
                on_release=lambda x, row=r: self.edit_study_plan_dialog(row)
            ))

            btn_row.add_widget(MDFlatButton(
                text="Delete",
                text_color=(1, 0, 0, 1),
                on_release=lambda x, pid=r.planner_id: self.delete_study_plan(pid)
            ))

            card.add_widget(btn_row)
            self.content.add_widget(card)

    def complete_study_plan(self, planner_id):
        mark_study_plan_done(planner_id)
        self.show_study_plan()

    def delete_study_plan(self, planner_id):
        delete_study_plan(planner_id)
        self.show_study_plan()

    def add_study_plan_dialog(self):
        self._aligned_dialog(
            "Add Study Plan",
            ["Course ID", "Task", "Target Date (YYYY-MM-DD)"],
            lambda v: add_study_plan(self.student_id, int(v[0]), v[1], v[2])
        )

    def edit_study_plan_dialog(self, row):
        self._aligned_dialog(
            "Edit Study Plan",
            ["Course ID", "Task", "Target Date (YYYY-MM-DD)"],
            lambda v: update_study_plan(row.planner_id, int(v[0]), v[1], v[2]),
            defaults=[str(row.course_id), row.task, str(row.target_date)]
        )

    # ==================================================
    # FEEDBACK
    # ==================================================
    def handle_feedback_submit(self, values):
        result = submit_teacher_feedback(
            self.student_id,
            int(values[0]),        # teacher_id
            int(values[1]),        # course_id
            int(values[2]),        # rating
            values[3].strip().upper(),  # phase
            values[4].strip()      # remarks
        )

        self.show_dialog(
            "Feedback",
            result["message"]
        )
    def feedback_dialog(self):
        self._aligned_dialog(
            "Teacher Feedback",
            ["Teacher ID", "Course ID", "Rating (1–5)", "MIDSEM / ENDSEM", "Remarks"],
            lambda v: self.handle_feedback_submit(v)
        )
    # ==================================================
    # HALL TICKET
    # ==================================================

    def show_hall_ticket(self, *_):
        status = get_hall_ticket_status(self.student_id)
        self.show_dialog(
            "Hall Ticket Status",
            f"Midsem: {status['midsem']}\nEndsem: {status['endsem']}"
        )

    # ==================================================
    # DIALOG HELPER
    # ==================================================

    def _aligned_dialog(self, title, fields, action, defaults=None):
        inputs = []

        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=dp(24),
            size_hint_y=None
        )
        content.bind(minimum_height=content.setter("height"))

        content.add_widget(MDLabel(
            text=title,
            font_style="H6",
            size_hint_y=None,
            height=dp(36)
        ))

        for i, f in enumerate(fields):
            ti = MDTextField(
                hint_text=f,
                text=defaults[i] if defaults else "",
                mode="rectangle",
                size_hint_y=None,
                height=dp(56)
            )
            inputs.append(ti)
            content.add_widget(ti)

        scroll = MDScrollView(size_hint=(1, None), height=dp(320))
        scroll.add_widget(content)

        dialog = MDDialog(
            type="custom",
            content_cls=scroll,
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="SUBMIT",
                    on_release=lambda x: (
                        action([i.text for i in inputs]),
                        dialog.dismiss()
                    )
                )
            ]
        )
        dialog.open()

    # ==================================================
    # UI HELPERS
    # ==================================================

    def section(self, title):
        self.content.add_widget(MDLabel(
            text=title,
            font_style="H6",
            size_hint_y=None,
            height=dp(36)
        ))

    def info_card(self, title, text):
        card = MDCard(
            padding=dp(12),
            radius=[12],
            elevation=3,
            size_hint_y=None
        )
        card.add_widget(MDLabel(text=title, bold=True, size_hint_y=None, height=dp(24)))
        card.add_widget(MDLabel(text=text, size_hint_y=None, height=dp(24)))
        self.content.add_widget(card)

    def chart_card(self, title, widget):
        card = MDCard(
            padding=dp(12),
            radius=[12],
            elevation=3,
            size_hint_y=None,
            height=dp(380)
        )
        card.add_widget(MDLabel(
            text=title,
            font_style="Subtitle1",
            size_hint_y=None,
            height=dp(32)
        ))
        container = MDBoxLayout(size_hint_y=None, height=dp(320))
        container.add_widget(widget)
        card.add_widget(container)
        self.content.add_widget(card)

    def show_dialog(self, title, text):
        dialog = MDDialog(
            title=title,
            text=text,
            buttons=[MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())]
        )
        dialog.open()