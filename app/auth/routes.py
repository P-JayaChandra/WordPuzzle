"""Authentication blueprint: registration, login, logout, guest play, and local password recovery."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth.avatar_catalog import AVATAR_CATALOG, is_valid_avatar
from app.auth.forms import (
    ForgotPasswordLookupForm,
    ForgotPasswordResetForm,
    LoginForm,
    RegistrationForm,
)
from app.auth.security import (
    clear_failed_attempts,
    create_guest_user,
    get_client_ip,
    is_login_rate_limited,
    is_safe_redirect_target,
    provision_user_records,
    record_login_attempt,
)
from app.extensions import db
from app.models import User
from app.models.user import utcnow

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new persistent player account with local security questions."""
    if current_user.is_authenticated and not current_user.is_guest:
        return redirect(url_for("main.dashboard"))

    form = RegistrationForm()
    if form.validate_on_submit():
        username = (form.username.data or "").strip()
        email = (form.email.data or "").strip().lower()

        if User.query.filter(db.func.lower(User.username) == username.lower()).first():
            flash("That username is already taken.", "danger")
            return render_template("auth/register.html", form=form, avatars=AVATAR_CATALOG), 400

        if User.query.filter(db.func.lower(User.email) == email).first():
            flash("An account with that email already exists.", "danger")
            return render_template("auth/register.html", form=form, avatars=AVATAR_CATALOG), 400

        if form.security_question_1.data == form.security_question_2.data:
            flash("Please choose two different security questions.", "warning")
            return render_template("auth/register.html", form=form, avatars=AVATAR_CATALOG), 400

        avatar_key = form.avatar_key.data if is_valid_avatar(form.avatar_key.data) else "owl_scholar"
        display_name = (form.display_name.data or "").strip() or username

        user = provision_user_records(
            username=username,
            email=email,
            password=form.password.data or "",
            display_name=display_name,
            role="player",
            is_guest=False,
            avatar_key=avatar_key,
            security_q1=form.security_question_1.data or "",
            security_a1=form.security_answer_1.data or "",
            security_q2=form.security_question_2.data or "",
            security_a2=form.security_answer_2.data or "",
        )
        user.last_login_at = utcnow()
        db.session.commit()

        login_user(user)
        flash(f"Welcome to WordVerse, {user.profile.display_name}!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/register.html", form=form, avatars=AVATAR_CATALOG)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing user with local rate limiting."""
    if current_user.is_authenticated and not current_user.is_guest:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = (form.identifier.data or "").strip()
        ip = get_client_ip()
        limited, retry_after = is_login_rate_limited(identifier, ip)
        if limited:
            flash(
                f"Too many failed login attempts. Try again in {retry_after} seconds.",
                "danger",
            )
            return render_template("auth/login.html", form=form), 429

        lowered = identifier.lower()
        user = User.query.filter(
            db.or_(
                db.func.lower(User.username) == lowered,
                db.func.lower(User.email) == lowered,
            )
        ).first()

        if user is None or user.is_guest or not user.check_password(form.password.data or ""):
            record_login_attempt(identifier, succeeded=False, ip_address=ip)
            flash("Invalid username/email or password.", "danger")
            return render_template("auth/login.html", form=form), 401

        if not user.is_active_account:
            flash("This account has been deactivated by an administrator.", "danger")
            return render_template("auth/login.html", form=form), 403

        clear_failed_attempts(identifier, ip)
        record_login_attempt(identifier, succeeded=True, ip_address=ip)
        user.last_login_at = utcnow()
        db.session.commit()

        login_user(user, remember=bool(form.remember_me.data))
        next_url = request.args.get("next")
        if is_safe_redirect_target(next_url):
            return redirect(next_url)
        flash(f"Welcome back, {user.profile.display_name}!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Sign out the current user."""
    logout_user()
    session.pop("reset_user_id", None)
    flash("You have been signed out.", "info")
    return redirect(url_for("main.landing"))


@auth_bp.route("/guest", methods=["POST"])
def guest_login():
    """Start an instant local guest session persisted in SQLite."""
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    guest = create_guest_user()
    guest.last_login_at = utcnow()
    db.session.commit()
    login_user(guest)
    flash("Playing in Guest Mode. Register anytime to save your permanent legacy!", "info")
    return redirect(url_for("main.dashboard"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Local offline password recovery via security questions."""
    lookup_form = ForgotPasswordLookupForm()
    reset_user_id = session.get("reset_user_id")
    target_user = db.session.get(User, reset_user_id) if reset_user_id else None

    if request.method == "POST" and request.form.get("step") == "reset" and target_user:
        reset_form = ForgotPasswordResetForm()
        if reset_form.validate_on_submit():
            q1_ok = target_user.verify_security_answer(1, reset_form.answer_1.data or "")
            q2_required = bool(target_user.security_answer_2_hash)
            q2_ok = (
                target_user.verify_security_answer(2, reset_form.answer_2.data or "")
                if q2_required
                else True
            )

            if not (q1_ok and q2_ok):
                flash("Security answers did not match our records.", "danger")
                return (
                    render_template(
                        "auth/forgot_password.html",
                        lookup_form=lookup_form,
                        reset_form=reset_form,
                        target_user=target_user,
                    ),
                    400,
                )

            target_user.set_password(reset_form.new_password.data or "")
            db.session.commit()
            session.pop("reset_user_id", None)
            flash("Your password has been reset. You may now sign in.", "success")
            return redirect(url_for("auth.login"))

        return (
            render_template(
                "auth/forgot_password.html",
                lookup_form=lookup_form,
                reset_form=reset_form,
                target_user=target_user,
            ),
            400,
        )

    if lookup_form.validate_on_submit():
        lowered = (lookup_form.identifier.data or "").strip().lower()
        found = User.query.filter(
            User.is_guest.is_(False),
            db.or_(
                db.func.lower(User.username) == lowered,
                db.func.lower(User.email) == lowered,
            ),
        ).first()
        if not found or not found.security_question_1:
            flash("No recoverable account found for that username or email.", "warning")
            return render_template(
                "auth/forgot_password.html",
                lookup_form=lookup_form,
                reset_form=None,
                target_user=None,
            ), 404

        session["reset_user_id"] = found.id
        return render_template(
            "auth/forgot_password.html",
            lookup_form=lookup_form,
            reset_form=ForgotPasswordResetForm(),
            target_user=found,
        )

    return render_template(
        "auth/forgot_password.html",
        lookup_form=lookup_form,
        reset_form=ForgotPasswordResetForm() if target_user else None,
        target_user=target_user,
    )


@auth_bp.route("/forgot-password/cancel", methods=["POST"])
def cancel_forgot_password():
    """Clear password reset state from session."""
    session.pop("reset_user_id", None)
    return redirect(url_for("auth.forgot_password"))
