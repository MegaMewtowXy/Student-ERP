from kivymd.uix.screen import MDScreen
from kivymd.uix.card import MDCard
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.snackbar import Snackbar
from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton
from gui.auth import authenticate_user_gui


class LoginScreen(MDScreen):

    def on_enter(self):
        self.clear_widgets()

        card = MDCard(
            orientation="vertical",
            size_hint=(None, None),
            size=(420, 380),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            padding=25,
            spacing=20,
            elevation=8,
            radius=[16]
        )

        card.add_widget(
            MDLabel(
                text="Academic ERP",
                halign="center",
                font_style="H4"
            )
        )

        card.add_widget(
            MDLabel(
                text="Login to continue",
                halign="center",
                theme_text_color="Secondary"
            )
        )

        self.username = MDTextField(
            hint_text="Username",
            mode="rectangle"
        )

        self.password = MDTextField(
            hint_text="Password",
            mode="rectangle",
            password=True
        )

        login_btn = MDRaisedButton(
            text="LOGIN",
            pos_hint={"center_x": 0.5},
            on_release=self.login
        )

        card.add_widget(self.username)
        card.add_widget(self.password)
        card.add_widget(login_btn)

        self.add_widget(card)

    def login(self, instance):
        uname = self.username.text.strip()
        pwd = self.password.text.strip()

        if not uname or not pwd:
            Snackbar(text="Username and password required").open()
            return

        user = authenticate_user_gui(uname, pwd)

        if not user:
           dialog = MDDialog(title="Login Failed",text="Invalid credentials",buttons=[
                MDFlatButton(
            text="OK",
            on_release=lambda x: dialog.dismiss())])
           dialog.open()
           return

        app = MDApp.get_running_app()
        app.user_id = user["user_id"]
        app.user_type = user["user_type"]

        if user["user_type"] == "STUDENT":
            self.manager.current = "student"
        elif user["user_type"] == "TEACHER":
            self.manager.current = "teacher"
        elif user["user_type"] == "ADMIN":
            self.manager.current = "admin"
