from kivymd.app import MDApp
from kivy.uix.screenmanager import ScreenManager, FadeTransition

# Import screens
from gui.screens.login_screen import LoginScreen
from gui.screens.admin_screen import AdminScreen
from gui.screens.teacher_screen import TeacherScreen
from gui.screens.student_screen import StudentScreen


class AcademicERPApp(MDApp):
    """
    Main application controller.
    Holds global user state and screen navigation.
    """

    user_id = None
    user_type = None

    def build(self):
        # ================= THEME =================
        self.title = "Academic ERP System"
        self.theme_cls.theme_style = "Dark"      # Dark / Light
        self.theme_cls.primary_palette = "Blue"  # Blue, Indigo, Teal, etc.
        self.theme_cls.accent_palette = "Amber"

        # ================= SCREEN MANAGER =================
        self.sm = ScreenManager(transition=FadeTransition())

        self.sm.add_widget(LoginScreen(name="login"))
        self.sm.add_widget(AdminScreen(name="admin"))
        self.sm.add_widget(TeacherScreen(name="teacher"))
        self.sm.add_widget(StudentScreen(name="student"))

        self.sm.current = "login"
        return self.sm

    def on_start(self):
        """
        Called when the app starts.
        Ensures clean session state.
        """
        self.user_id = None
        self.user_type = None

    def logout(self):
        """
        Global logout helper (recommended).
        """
        self.user_id = None
        self.user_type = None
        self.sm.current = "login"


if __name__ == "__main__":
    AcademicERPApp().run()
