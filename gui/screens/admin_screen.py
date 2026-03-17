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

from gui.auth import hash_password

from services.admin_service import (
    # ANALYTICS
    get_department_performance,
    get_college_performance,
    get_at_risk_students,
    get_teacher_performance,

    # USER MANAGEMENT
    create_user,
    activate_user,
    deactivate_user,
    hard_delete_user,

    # MASTER DATA
    create_department,
    create_course,
    create_assessment,
    assign_teacher_to_course,

    # ENTITY RECORDS
    create_student,
    create_teacher,
    hard_delete_student,
    hard_delete_teacher,

    # ✅ NEW
    assign_course_to_student
)

from gui.charts.admin_charts import (
    department_cgpa_chart,
    college_performance_chart,
    risk_distribution_pie,
    teacher_performance_chart
)


class AdminScreen(MDScreen):

    def on_enter(self):
        self.build_ui()
        self.load_dashboard()

    # ==================================================
    # UI STRUCTURE
    # ==================================================

    def build_ui(self):
        self.clear_widgets()

        root = MDBoxLayout(orientation="vertical")

        self.header = MDTopAppBar(
            title="Admin Control Panel",
            elevation=4,
            right_action_items=[["logout", lambda x: self.logout()]]
        )
        root.add_widget(self.header)

        body = MDBoxLayout()

        self.rail = MDNavigationRail()

        self.rail_items = {
            "Overview": self.load_dashboard,
            "Departments": self.show_departments,
            "Teachers": self.show_teachers,
            "Risk": self.show_risk,
            "Controls": self.show_controls,
        }

        icons = {
            "Overview": "view-dashboard",
            "Departments": "domain",
            "Teachers": "account-tie",
            "Risk": "alert",
            "Controls": "shield-account"
        }

        for text, fn in self.rail_items.items():
            self.rail.add_widget(
                MDNavigationRailItem(
                    text=text,
                    icon=icons[text],
                    on_release=lambda x, f=fn: f()
                )
            )

        body.add_widget(self.rail)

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
        self.section("Institution Overview")

        df = get_department_performance()
        if not df.empty:
            self.card("Department CGPA", department_cgpa_chart(df))

        df = get_college_performance()
        if not df.empty:
            self.card("College Performance", college_performance_chart(df))

        df = get_at_risk_students()
        if not df.empty:
            self.card("Risk Distribution", risk_distribution_pie(df))

        df = get_teacher_performance()
        if not df.empty:
            try:
                self.card("Teacher Performance", teacher_performance_chart(df))
            except Exception as e:
                self.content.add_widget(MDLabel(text=str(e)))

    # ==================================================
    # ANALYTICS
    # ==================================================

    def show_departments(self):
        self.content.clear_widgets()
        self.section("Department Performance")

        for _, r in get_department_performance().iterrows():
            self.row(r.department_name, f"Avg CGPA: {r.avg_cgpa:.2f}")

    def show_teachers(self):
        self.content.clear_widgets()
        self.section("Teacher Performance")

        for _, r in get_teacher_performance().iterrows():
            self.row(
                f"{r.first_name} {r.last_name}",
                f"Pass %: {r.pass_percentage or 0:.1f} | Avg Marks: {r.avg_student_marks or 0:.1f}"
            )

    def show_risk(self):
        self.content.clear_widgets()
        self.section("At-Risk Students")

        for _, r in get_at_risk_students().iterrows():
            self.row(r.roll_no, f"{r.risk_category} ({r.risk_score})")

    # ==================================================
    # ADMIN CONTROLS
    # ==================================================

    def show_controls(self):
        self.content.clear_widgets()
        self.section("Administrative Controls")

        actions = [

            ("Create User",
             ["Username", "Password", "Role (ADMIN / TEACHER / STUDENT)"],
             self.create_user_action),

            ("Activate User", ["User ID"], lambda v: activate_user(int(v[0]))),
            ("Deactivate User", ["User ID"], lambda v: deactivate_user(int(v[0]))),
            ("Hard Delete User (Danger)", ["User ID"], lambda v: hard_delete_user(int(v[0]))),

            ("Create Student",
             ["User ID", "Roll No", "First Name", "Last Name", "Branch ID"],
             lambda v: create_student(int(v[0]), v[1], v[2], v[3], int(v[4]))),

            ("Hard Delete Student", ["Student ID"], lambda v: hard_delete_student(int(v[0]))),

            ("Create Teacher",
             ["User ID", "Emp Code", "First Name", "Last Name",
              "Department ID", "Designation", "Qualification", "Email"],
             lambda v: create_teacher(
                 int(v[0]), v[1], v[2], v[3],
                 int(v[4]), v[5], v[6], v[7]
             )),

            ("Hard Delete Teacher", ["Teacher ID"], lambda v: hard_delete_teacher(int(v[0]))),

            ("Create Department", ["College ID", "Department Name"],
             lambda v: create_department(int(v[0]), v[1])),

            ("Create Course",
             ["Branch ID", "Code", "Name", "Credits", "Year", "Semester", "LPW"],
             lambda v: create_course(
                 int(v[0]), v[1], v[2],
                 int(v[3]), int(v[4]), int(v[5]), int(v[6])
             )),

            ("Create Assessment",
             ["Course ID", "Type", "Max Marks", "Scale To"],
             lambda v: create_assessment(
                 int(v[0]), v[1], int(v[2]), int(v[3])
             )),

            ("Assign Teacher to Course",
             ["Teacher ID", "Course ID", "Academic Year", "Semester"],
             lambda v: assign_teacher_to_course(
                 int(v[0]), int(v[1]), v[2], int(v[3])
             )),

            # ✅ NEW FEATURE
            ("Assign Course to Student",
             ["Student ID", "Course ID", "Academic Year"],
             lambda v: assign_course_to_student(
                 int(v[0]), int(v[1]), int(v[2])
             )),
        ]

        for title, fields, action in actions:
            self.content.add_widget(
                MDRaisedButton(
                    text=title,
                    size_hint_x=1,
                    on_release=lambda x, t=title, f=fields, a=action:
                        self.dialog(t, f, a)
                )
            )

    # ==================================================
    # UI HELPERS
    # ==================================================

    def section(self, text):
        self.content.add_widget(
            MDLabel(
                text=text,
                font_style="H6",
                size_hint_y=None,
                height=dp(40)
            )
        )

    def row(self, left, right):
        box = MDBoxLayout(adaptive_height=True)
        box.add_widget(MDLabel(text=str(left), bold=True))
        box.add_widget(MDLabel(text=str(right)))
        self.content.add_widget(box)

    def card(self, title, widget):
        card = MDCard(
            padding=dp(12),
            radius=[12],
            elevation=4,
            size_hint_x=1,
            size_hint_y=None,
            height=dp(360)
        )

        card.add_widget(
            MDLabel(
                text=title,
                font_style="Subtitle1",
                size_hint_y=None,
                height=dp(28)
            )
        )

        container = MDBoxLayout(
            size_hint_y=None,
            height=dp(280),
            padding=(dp(8), dp(8), dp(8), dp(8))
        )

        widget.size_hint = (1, 1)
        container.add_widget(widget)
        card.add_widget(container)
        self.content.add_widget(card)

    # ==================================================
    # DIALOG
    # ==================================================

    def dialog(self, title, fields, action):
        inputs = []

        form = MDBoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=dp(20),
            size_hint_y=None
        )
        form.bind(minimum_height=form.setter("height"))

        for f in fields:
            ti = MDTextField(hint_text=f, mode="rectangle")
            inputs.append(ti)
            form.add_widget(ti)

        scroll = MDScrollView(size_hint=(1, None), height=dp(420))
        scroll.add_widget(form)

        dialog = MDDialog(
            title=title,
            type="custom",
            content_cls=scroll,
            width=dp(480),
            auto_dismiss=False,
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
    # USER CREATE
    # ==================================================

    def create_user_action(self, v):
        username, password, role = v
        role = role.upper()

        if role not in ("ADMIN", "TEACHER", "STUDENT"):
            self.error("Invalid role")
            return

        create_user(
            username=username,
            password_hash=hash_password(password),
            user_type=role
        )

    def error(self, msg):
        MDDialog(
            title="Error",
            text=msg,
            buttons=[MDFlatButton(text="OK")]
        ).open()

    # ==================================================
    # LOGOUT
    # ==================================================

    def logout(self):
        self.manager.current = "login"