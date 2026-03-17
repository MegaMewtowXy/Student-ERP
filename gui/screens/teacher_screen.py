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
from kivymd.uix.gridlayout import MDGridLayout
from kivy.metrics import dp
from kivy.app import App

from services.teacher_service import (
    get_teacher_by_user,
    get_teacher_courses,
    get_students_for_course,
    get_absent_students_for_lecture,
    get_today_timetable_for_teacher,
    start_lecture,
    end_lecture,
    get_lecture_attendance,
    upload_student_marks,
    get_students_for_teacher_context,
    # COURSE PLANNER
    add_course_plan,
    get_course_plan,
    update_course_plan,
    delete_course_plan,
    mark_topic_completed,
    get_course_planner_completion,

    # DASHBOARD
    get_course_progress,
    get_course_statistics,
    get_course_risk_summary
)

from gui.charts.teacher_charts import (
    pass_fail_pie,
    syllabus_progress_chart,
    risk_distribution
)


class TeacherScreen(MDScreen):

    # ==================================================
    # ENTRY
    # ==================================================

    def on_enter(self):
        self.current_course_id = None
        self.current_timetable_id = None

        self.build_ui()

        app = App.get_running_app()
        teacher = get_teacher_by_user(app.user_id)

        if not teacher:
            self.show_dialog("Error", "Teacher record not found")
            return

        self.teacher_id = teacher["teacher_id"]
        self.header.title = f"{teacher['first_name']} {teacher['last_name']}"
        self.load_dashboard()

    # ==================================================
    # UI STRUCTURE
    # ==================================================

    def build_ui(self):
        self.clear_widgets()

        root = MDBoxLayout(orientation="vertical")

        self.header = MDTopAppBar(
            title="Teacher Dashboard",
            elevation=4,
            right_action_items=[["logout", lambda x: App.get_running_app().logout()]]
        )
        root.add_widget(self.header)

        body = MDBoxLayout()

        rail = MDNavigationRail()
        rail.add_widget(MDNavigationRailItem(
            icon="view-dashboard", text="Dashboard",
            on_release=lambda x: self.load_dashboard()
        ))
        rail.add_widget(MDNavigationRailItem(
            icon="book-open-page-variant", text="Courses",
            on_release=lambda x: self.show_courses()
        ))
        rail.add_widget(MDNavigationRailItem(
            icon="account-group", text="Students",
            on_release=lambda x: self.show_students()
        ))
        rail.add_widget(MDNavigationRailItem(
            icon="calendar-clock", text="Timetable",
            on_release=lambda x: self.show_today_timetable()
        ))
        rail.add_widget(MDNavigationRailItem(
            icon="clipboard-text", text="Marks",
            on_release=lambda x: self.marks_popup()
        ))
        rail.add_widget(MDNavigationRailItem(
            icon="calendar-edit", text="Add Planner",
            on_release=lambda x: self.planner_popup()
        ))
        rail.add_widget(MDNavigationRailItem(
            icon="calendar-check-outline", text="View Planner",
            on_release=lambda x: self.show_course_planner()
        ))

        body.add_widget(rail)

        self.scroll = MDScrollView()
        self.content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=dp(16),
            adaptive_height=True
        )
        self.scroll.add_widget(self.content)
        body.add_widget(self.scroll)

        root.add_widget(body)
        self.add_widget(root)

    # ==================================================
    # DASHBOARD
    # ==================================================

    def load_dashboard(self, *_):
        self.content.clear_widgets()
        self.section("Teaching Overview")

        dashboard = MDGridLayout(cols=2, spacing=dp(16), padding=dp(8),adaptive_height=True)
        self.content.add_widget(dashboard)

        courses = get_teacher_courses(self.teacher_id)
        if courses.empty:
            dashboard.add_widget(self.info_card("No Courses", "No courses assigned"))
            return

        self.current_course_id = courses.iloc[0]["course_id"]

        stats = get_course_statistics(self.current_course_id)
        dashboard.add_widget(
            self.chart_card("Pass / Fail", pass_fail_pie(stats))
            if stats else self.info_card("Pass / Fail", "No data")
        )

        progress = get_course_progress(self.current_course_id)
        dashboard.add_widget(
            self.chart_card("Syllabus Progress", syllabus_progress_chart(progress))
            if progress else self.info_card("Syllabus Progress", "No plan")
        )

        risk_df = get_course_risk_summary(self.current_course_id)
        if not risk_df.empty:
            dashboard.add_widget(self.chart_card(
                "Risk Distribution",
                risk_distribution(risk_df)
            ))

    # ==================================================
    # COURSES / STUDENTS
    # ==================================================

    def show_courses(self, *_):
        self.content.clear_widgets()
        self.section("My Courses")

        for _, c in get_teacher_courses(self.teacher_id).iterrows():
            self.content.add_widget(MDRaisedButton(
                text=f"{c.course_code} - {c.course_name}",
                on_release=lambda x, cid=c.course_id: self.select_course(cid)
            ))

    def select_course(self, cid):
        self.current_course_id = cid
        self.show_dialog("Course Selected", f"Course ID {cid}")

    def show_students(self, *_):
        self.content.clear_widgets()
        self.section("Enrolled Students")

        df = get_students_for_teacher_context(self.teacher_id)

        if df.empty:
            self.content.add_widget(
                self.info_card("No Students", "No students found for your classes")
            )
            return

        for _, s in df.iterrows():
            self.content.add_widget(
                self.info_card(
                    s.roll_no,
                    f"{s.first_name} {s.last_name}"
                )
            )

    # ==================================================
    # TIMETABLE
    # ==================================================

    def show_today_timetable(self, *_):
        self.content.clear_widgets()
        self.section("Today's Timetable")

        for _, r in get_today_timetable_for_teacher(self.teacher_id).iterrows():
            self.content.add_widget(MDRaisedButton(
                text=f"{r.course_code} | {r.start_time}-{r.end_time}",
                on_release=lambda x, tid=r.timetable_id: self.timetable_actions(tid)
            ))

    def timetable_actions(self, tid):
        self.current_timetable_id = tid
        dialog = MDDialog(
            title="Lecture Control",
            buttons=[
                MDRaisedButton(text="Start",
                               on_release=lambda x: self._lecture(start_lecture, dialog)),
                MDRaisedButton(text="End",
                               on_release=lambda x: self._lecture(end_lecture, dialog)),
                MDFlatButton(text="Attendance",
                             on_release=lambda x: (dialog.dismiss(),
                                                   self.view_lecture_attendance())),
                MDFlatButton(text="Absentees",
                             on_release=lambda x: (dialog.dismiss(),
                                                    self.view_absent_students()))
            ]
        )
        dialog.open()

    def _lecture(self, fn, dialog):
        fn(self.current_timetable_id)
        dialog.dismiss()
        self.show_dialog("Lecture", "Action completed")

    def view_lecture_attendance(self):
        self.content.clear_widgets()
        self.section("Lecture Attendance")

        for _, s in get_lecture_attendance(self.current_timetable_id).iterrows():
            self.content.add_widget(self.info_card(
                s.roll_no, f"{s.first_name} {s.last_name}"
            ))

    # ==================================================
    # MARKS
    # ==================================================

    def marks_popup(self, *_):
        if not self.current_course_id:
            self.show_dialog("Error", "Select a course first")
            return

        self.form_dialog(
            "Upload Marks",
            ["Student ID", "Assessment ID", "Marks"],
            lambda v: self.handle_marks_upload(v)
        )
    def handle_marks_upload(self, v):
        result = upload_student_marks(
            student_id=int(v[0]),
            teacher_id=self.teacher_id,
            assessment_id=int(v[1]),
            raw_marks=float(v[2])
        )

        if result["success"]:
            self.show_dialog("Success", result["message"])
        else:
            self.show_dialog("Error", result["message"])

    # ==================================================
    # COURSE PLANNER (FULL)
    # ==================================================

    def planner_popup(self, *_):
        if not self.current_course_id:
            self.show_dialog("Error", "Select a course first")
            return

        self.form_dialog(
            "Add Course Plan",
            ["Week No", "Topic"],
            lambda v: add_course_plan(
                self.teacher_id, self.current_course_id, int(v[0]), v[1]
            )
        )

    def show_course_planner(self, *_):

        # Clear previous content
        self.content.clear_widgets()

        # Section title
        self.section("Course Planner")

        # -----------------------------
        # Week completion
        # -----------------------------
        completion = get_course_planner_completion(self.current_course_id)
        self.content.add_widget(
            MDLabel(
                text=f"Week Completion: {completion}%",
                theme_text_color="Secondary",
                size_hint_y=None,
                height=dp(28)
            )
        )

        # Spacer
        self.content.add_widget(
            MDBoxLayout(size_hint_y=None, height=dp(12))
        )

        # -----------------------------
        # Fetch planner data
        # -----------------------------
        df = get_course_plan(self.current_course_id)

        if df.empty:
            self.content.add_widget(
                MDLabel(
                    text="No course plan added yet",
                    theme_text_color="Secondary",
                    size_hint_y=None,
                    height=dp(28)
                )
            )
            return

        # -----------------------------
        # Planner cards
        # -----------------------------
        for _, r in df.iterrows():

            # Space between cards
            self.content.add_widget(
                MDBoxLayout(size_hint_y=None, height=dp(12))
            )

            # Card
            card = MDCard(
                orientation="vertical",
                padding=dp(16),
                radius=[12],
                elevation=3,
                size_hint_x=1,
                size_hint_y=None
            )
            # 🔥 CRITICAL FIX — card must grow with content
            card.bind(minimum_height=card.setter("height"))

            # -------------------------
            # Text block
            # -------------------------
            text_block = MDBoxLayout(
                orientation="vertical",
                spacing=dp(6),
                size_hint_y=None
            )
            text_block.bind(minimum_height=text_block.setter("height"))

            status = "Completed" if r.completed else "Pending"
            icon = "✅" if r.completed else "⏳"

            labels = [
                f"Week {r.week_no}",
                r.topic,
                f"Status: {icon} {status}"
            ]

            for txt in labels:
                text_block.add_widget(
                    MDLabel(
                        text=txt,
                        size_hint_y=None,
                        height=dp(24),
                        theme_text_color="Primary"
                        if txt.startswith("Week")
                        else "Secondary"
                    )
                )

            card.add_widget(text_block)

            # -------------------------
            # Button row
            # -------------------------
            btn_row = MDBoxLayout(
                spacing=dp(12),
                size_hint_y=None,
                height=dp(48)
            )

            if not r.completed:
                btn_row.add_widget(
                    MDRaisedButton(
                        text="Mark Done",
                        on_release=lambda x, pid=r.planner_id:
                            self.mark_course_plan_done(pid)
                    )
                )

            btn_row.add_widget(
                MDFlatButton(
                    text="Edit",
                    disabled=r.completed,
                    on_release=lambda x, row=r:
                        self.edit_course_plan_dialog(row)
                )
            )

            btn_row.add_widget(
                MDFlatButton(
                    text="Delete",
                    text_color=(1, 0, 0, 1),
                    on_release=lambda x, pid=r.planner_id:
                        self.delete_course_plan(pid)
                )
            )

            card.add_widget(btn_row)

            # Add card to layout
            self.content.add_widget(card)

    def _mark_topic_done(self, course_id, week_no):
        mark_topic_completed(course_id, week_no)
        self.show_course_planner()

    def _delete_course_plan(self, planner_id):
        delete_course_plan(planner_id)
        self.show_course_planner()

    def edit_course_plan_dialog(self, row):
        self.form_dialog(
            "Edit Course Plan",
            ["Week No", "Topic"],
            lambda v: (
                update_course_plan(row.planner_id, int(v[0]), v[1]),
                self.show_course_planner()
            )
        )

    # ==================================================
    # UI HELPERS
    # ==================================================

    def section(self, title):
        self.content.add_widget(
            MDLabel(
                text=title,
                font_style="H6",
                size_hint_y=None,
                height=dp(40),
                padding=(dp(8), 0),
                halign="left",
                valign="middle"
            )
        )

    def info_card(self, title, text):
        card = MDCard(padding=dp(12), radius=[12], elevation=3)
        card.add_widget(MDLabel(text=title, bold=True))
        card.add_widget(MDLabel(text=text))
        return card

    def chart_card(self, title, widget):
        card = MDCard(
            padding=dp(16),
            radius=[12],
            elevation=3,
            size_hint_x=1,
            adaptive_height=True
        )

        title_lbl = MDLabel(
            text=title,
            font_style="Subtitle1",
            size_hint_y=None,
            height=dp(32),
            halign="left",
            valign="middle"
        )

        widget.size_hint_y = None
        widget.height = dp(220)

        card.add_widget(title_lbl)
        card.add_widget(widget)

        return card
    def show_dialog(self, title, text):
        dialog = MDDialog(
            title=title,
            text=text,
            buttons=[MDFlatButton(text="OK",
                                  on_release=lambda x: dialog.dismiss())]
        )
        dialog.open()

    def form_dialog(self, title, fields, action):
        inputs = []
        box = MDBoxLayout(orientation="vertical", spacing=dp(12), adaptive_height=True)

        for f in fields:
            ti = MDTextField(hint_text=f)
            inputs.append(ti)
            box.add_widget(ti)

        dialog = MDDialog(
            title=title,
            type="custom",
            content_cls=MDScrollView(do_scroll_x=False, do_scroll_y=True, size_hint_y=None, height=dp(260)),
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(text="SUBMIT",
                               on_release=lambda x: (action([i.text for i in inputs]),
                                                     dialog.dismiss()))
            ]
        )
        dialog.content_cls.add_widget(box)
        dialog.open()
    def view_absent_students(self):
        self.content.clear_widgets()
        self.section("Absent Students")

        df = get_absent_students_for_lecture(self.current_timetable_id)

        if df.empty:
            self.content.add_widget(
                MDLabel(text="No absentees 🎉", theme_text_color="Secondary")
            )
            return

        for _, s in df.iterrows():
            self.content.add_widget(
                self.info_card(
                    s.roll_no,
                    f"{s.first_name} {s.last_name}"
                )
            )