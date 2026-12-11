from django.contrib.auth.views import PasswordResetConfirmView


class BlogicumPasswordResetConfirmView(PasswordResetConfirmView):
    def get_template_names(self):
        if not self.validlink:
            return ['registration/password_reset_invalid.html']
        return super().get_template_names()
