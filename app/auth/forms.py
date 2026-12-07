"""WTForms for registration, login, and local security-question password recovery."""

from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length, ValidationError

from app.auth.avatar_catalog import AVATAR_CATALOG
from app.auth.security import SECURITY_QUESTIONS
from app.utils.validators import validate_email, validate_password_strength, validate_username


class RegistrationForm(FlaskForm):
    """User account registration form with local security questions."""

    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=32)])
    display_name = StringField("Display Name", validators=[Length(max=60)])
    email = StringField("Email", validators=[DataRequired(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    avatar_key = SelectField(
        "Choose Avatar",
        choices=[(item.key, item.label) for item in AVATAR_CATALOG],
        default="owl_scholar",
    )
    security_question_1 = SelectField(
        "Security Question 1",
        choices=[(q, q) for q in SECURITY_QUESTIONS],
    )
    security_answer_1 = StringField(
        "Answer 1",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    security_question_2 = SelectField(
        "Security Question 2",
        choices=[(q, q) for q in reversed(SECURITY_QUESTIONS)],
    )
    security_answer_2 = StringField(
        "Answer 2",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    submit = SubmitField("Create Account")

    def validate_username(self, field) -> None:
        ok, msg_or_val = validate_username(field.data or "")
        if not ok:
            raise ValidationError(msg_or_val)

    def validate_email(self, field) -> None:
        ok, msg_or_val = validate_email(field.data or "")
        if not ok:
            raise ValidationError(msg_or_val)

    def validate_password(self, field) -> None:
        ok, msg = validate_password_strength(field.data or "")
        if not ok:
            raise ValidationError(msg)


class LoginForm(FlaskForm):
    """Standard username/email + password login form."""

    identifier = StringField("Username or Email", validators=[DataRequired(), Length(min=2, max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=1, max=128)])
    remember_me = BooleanField("Keep me signed in")
    submit = SubmitField("Sign In")


class ForgotPasswordLookupForm(FlaskForm):
    """Step 1 of local password reset: locate account."""

    identifier = StringField("Username or Email", validators=[DataRequired(), Length(min=2, max=120)])
    submit = SubmitField("Find Account")


class ForgotPasswordResetForm(FlaskForm):
    """Step 2 of local password reset: verify security answers and set new password."""

    answer_1 = StringField("Security Answer 1", validators=[DataRequired(), Length(min=1, max=120)])
    answer_2 = StringField("Security Answer 2", validators=[Length(max=120)])
    new_password = PasswordField("New Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[DataRequired(), EqualTo("new_password", message="Passwords must match.")],
    )
    submit = SubmitField("Reset Password")

    def validate_new_password(self, field) -> None:
        ok, msg = validate_password_strength(field.data or "")
        if not ok:
            raise ValidationError(msg)
