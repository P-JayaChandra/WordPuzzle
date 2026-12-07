"""Role-protected Admin blueprint: user management, lexicon CRUD, analytics, CSV export, and announcements."""

from __future__ import annotations

import json

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.admin.csv_exporter import build_csv_string
from app.admin.analytics import AdminAnalyticsService
from app.admin.decorators import admin_required, log_admin_action
from app.extensions import db
from app.models import (
    Achievement,
    AdminLog,
    Announcement,
    Game,
    GameScore,
    User,
    UserProfile,
    Word,
    WordCategory,
)
from app.services import AnalyticsService
from app.utils.validators import VALID_DIFFICULTIES, clamp_int, is_valid_word_token, sanitize_word

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    """Admin overview with platform KPIs, game analytics, and recent audit activity."""
    overview = AnalyticsService.get_platform_overview()
    recent_logs = AdminLog.query.order_by(AdminLog.created_at.desc()).limit(12).all()
    recent_activity = (
        db.session.query(GameScore, User, Game)
        .join(User, User.id == GameScore.user_id)
        .join(Game, Game.id == GameScore.game_id)
        .order_by(GameScore.created_at.desc())
        .limit(15)
        .all()
    )
    return render_template(
        "admin/dashboard.html",
        overview=overview,
        recent_logs=recent_logs,
        recent_activity=recent_activity,
    )



@admin_bp.route("/analytics")
@admin_required
def analytics():
    """Detailed date-bounded platform analytics and game performance reports."""
    period = clamp_int(request.args.get("days"), 7, 365, 30)
    if period not in AdminAnalyticsService.ALLOWED_PERIODS:
        period = 30
    report = AdminAnalyticsService.overview(period)
    audit = AdminAnalyticsService.audit_summary(period)
    return render_template("admin/analytics.html", report=report, audit=audit, period=period)


@admin_bp.route("/analytics/export")
@admin_required
def analytics_export():
    """Export the selected period's aggregate game analytics as CSV."""
    import csv
    import io

    period = clamp_int(request.args.get("days"), 7, 365, 30)
    if period not in AdminAnalyticsService.ALLOWED_PERIODS:
        period = 30
    report = AdminAnalyticsService.overview(period)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["Game", "Slug", "Plays", "Wins", "Average score", "Average accuracy", "Average duration seconds"])
    for row in report["games"]:
        writer.writerow([row["name"], row["slug"], row["plays"], row["wins"],
                         row["avg_score"], row["avg_accuracy"], row["avg_duration"]])
    response = Response("\ufeff" + stream.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename=wordverse-analytics-{period}d.csv"
    log_admin_action("export_analytics", "report", period, f"days={period}")
    return response

@admin_bp.route("/users", methods=["GET", "POST"])
@admin_required
def users():
    """List, search, and manage user accounts and roles."""
    if request.method == "POST":
        action = request.form.get("action", "")
        target_id = clamp_int(request.form.get("user_id"), 1, 10_000_000, 0)
        user = db.session.get(User, target_id)
        if user is None:
            flash("User not found.", "warning")
            return redirect(url_for("admin.users"))

        if action == "toggle_active":
            if user.id == current_user.id:
                flash("You cannot deactivate your own admin account.", "danger")
            else:
                user.is_active_account = not user.is_active_account
                db.session.commit()
                log_admin_action(
                    "toggle_user_active",
                    "user",
                    user.id,
                    f"active={user.is_active_account}",
                )
                flash(f"Updated status for {user.username}.", "success")
        elif action == "change_role":
            new_role = (request.form.get("role") or "").strip().lower()
            if new_role not in {"player", "moderator", "admin"}:
                flash("Invalid role selected.", "danger")
            elif user.id == current_user.id and new_role != "admin":
                flash("You cannot demote yourself.", "danger")
            else:
                user.role = new_role
                db.session.commit()
                log_admin_action("change_user_role", "user", user.id, f"role={new_role}")
                flash(f"Changed {user.username}'s role to {new_role}.", "success")
        return redirect(url_for("admin.users"))

    search = (request.args.get("q") or "").strip()
    query = db.session.query(User, UserProfile).outerjoin(UserProfile, UserProfile.user_id == User.id)
    if search:
        like_term = f"%{search}%"
        query = query.filter(
            db.or_(User.username.ilike(like_term), User.email.ilike(like_term))
        )
    rows = query.order_by(User.created_at.desc()).limit(100).all()
    return render_template("admin/users.html", user_rows=rows, search=search)


@admin_bp.route("/words", methods=["GET", "POST"])
@admin_required
def words():
    """Add, edit, toggle, or delete offline dictionary words."""
    categories = WordCategory.query.order_by(WordCategory.name.asc()).all()

    if request.method == "POST":
        action = request.form.get("action", "create")

        if action in {"create", "update"}:
            raw_text = sanitize_word(request.form.get("word", ""))
            meaning = (request.form.get("meaning") or "").strip()
            difficulty = (request.form.get("difficulty") or "intermediate").strip().lower()
            category_id = clamp_int(request.form.get("category_id"), 1, 100000, 1)
            pos = (request.form.get("part_of_speech") or "noun").strip().lower()[:24]
            example = (request.form.get("example_sentence") or "").strip()[:300]
            synonyms = [s.strip().lower() for s in (request.form.get("synonyms") or "").split(",") if s.strip()]
            antonyms = [a.strip().lower() for a in (request.form.get("antonyms") or "").split(",") if a.strip()]

            if not is_valid_word_token(raw_text, min_len=3, max_len=24):
                flash("Word must be 3–24 alphabetic letters.", "danger")
                return redirect(url_for("admin.words"))
            if not meaning:
                flash("Word meaning is required.", "danger")
                return redirect(url_for("admin.words"))
            if difficulty not in VALID_DIFFICULTIES:
                difficulty = "intermediate"

            if action == "create":
                if Word.query.filter_by(text=raw_text).first():
                    flash(f"Word '{raw_text}' already exists.", "warning")
                else:
                    w = Word(
                        text=raw_text,
                        length=len(raw_text),
                        difficulty=difficulty,
                        category_id=category_id,
                        meaning=meaning,
                        example_sentence=example,
                        synonyms_json=json.dumps(synonyms[:6]),
                        antonyms_json=json.dumps(antonyms[:6]),
                        part_of_speech=pos,
                        is_wordle_target=(len(raw_text) == 5),
                        is_active=True,
                    )
                    db.session.add(w)
                    db.session.commit()
                    log_admin_action("create_word", "word", w.id, raw_text)
                    flash(f"Added word '{raw_text}'.", "success")
            else:
                word_id = clamp_int(request.form.get("word_id"), 1, 10_000_000, 0)
                w = db.session.get(Word, word_id)
                if w is None:
                    flash("Word not found.", "warning")
                else:
                    w.text = raw_text
                    w.length = len(raw_text)
                    w.difficulty = difficulty
                    w.category_id = category_id
                    w.meaning = meaning
                    w.example_sentence = example
                    w.synonyms_json = json.dumps(synonyms[:6])
                    w.antonyms_json = json.dumps(antonyms[:6])
                    w.part_of_speech = pos
                    w.is_wordle_target = (len(raw_text) == 5)
                    db.session.commit()
                    log_admin_action("update_word", "word", w.id, raw_text)
                    flash(f"Updated word '{raw_text}'.", "success")

        elif action == "delete":
            word_id = clamp_int(request.form.get("word_id"), 1, 10_000_000, 0)
            w = db.session.get(Word, word_id)
            if w:
                label = w.text
                db.session.delete(w)
                db.session.commit()
                log_admin_action("delete_word", "word", word_id, label)
                flash(f"Deleted word '{label}'.", "info")

        return redirect(url_for("admin.words"))

    search = (request.args.get("q") or "").strip().upper()
    diff_filter = (request.args.get("difficulty") or "").strip().lower()
    page = clamp_int(request.args.get("page"), 1, 10000, 1)

    query = Word.query
    if search:
        query = query.filter(Word.text.ilike(f"%{search}%"))
    if diff_filter in VALID_DIFFICULTIES:
        query = query.filter(Word.difficulty == diff_filter)

    pagination = query.order_by(Word.text.asc()).paginate(page=page, per_page=25, error_out=False)
    return render_template(
        "admin/words.html",
        words=pagination.items,
        pagination=pagination,
        categories=categories,
        difficulties=VALID_DIFFICULTIES,
        search=search,
        diff_filter=diff_filter,
    )


@admin_bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    """Manage word categories and view difficulty distribution."""
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            name = (request.form.get("name") or "").strip()[:60]
            slug = (request.form.get("slug") or name.lower().replace(" ", "_")).strip().lower()[:40]
            desc = (request.form.get("description") or "").strip()[:250]
            icon = (request.form.get("icon") or "bi-book").strip()[:40]
            if not name or not slug:
                flash("Category name and slug are required.", "danger")
            elif WordCategory.query.filter(
                db.or_(WordCategory.slug == slug, WordCategory.name == name)
            ).first():
                flash("Category already exists.", "warning")
            else:
                cat = WordCategory(slug=slug, name=name, description=desc, icon=icon, is_active=True)
                db.session.add(cat)
                db.session.commit()
                log_admin_action("create_category", "category", cat.id, slug)
                flash(f"Created category '{name}'.", "success")
        elif action == "toggle":
            cat_id = clamp_int(request.form.get("category_id"), 1, 100000, 0)
            cat = db.session.get(WordCategory, cat_id)
            if cat:
                cat.is_active = not cat.is_active
                db.session.commit()
                log_admin_action("toggle_category", "category", cat.id, f"active={cat.is_active}")
                flash(f"Updated '{cat.name}'.", "success")
        return redirect(url_for("admin.categories"))

    all_cats = WordCategory.query.order_by(WordCategory.name.asc()).all()
    diff_counts = (
        db.session.query(Word.difficulty, db.func.count(Word.id))
        .group_by(Word.difficulty)
        .all()
    )
    return render_template(
        "admin/categories.html",
        categories=all_cats,
        diff_counts=dict(diff_counts),
    )


@admin_bp.route("/achievements", methods=["GET", "POST"])
@admin_required
def achievements():
    """Manage platform achievements and badge rewards."""
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "toggle":
            ach_id = clamp_int(request.form.get("achievement_id"), 1, 100000, 0)
            ach = db.session.get(Achievement, ach_id)
            if ach:
                ach.is_active = not ach.is_active
                db.session.commit()
                log_admin_action("toggle_achievement", "achievement", ach.id, ach.code)
                flash(f"Updated achievement '{ach.name}'.", "success")
        elif action == "create":
            code = (request.form.get("code") or "").strip().lower()[:60]
            name = (request.form.get("name") or "").strip()[:80]
            desc = (request.form.get("description") or "").strip()[:250]
            tier = (request.form.get("tier") or "bronze").strip().lower()
            xp_reward = clamp_int(request.form.get("xp_reward"), 10, 10000, 100)
            criteria_type = (request.form.get("criteria_type") or "total_victories").strip()
            criteria_value = clamp_int(request.form.get("criteria_value"), 1, 1000000, 1)
            if not code or not name or not desc:
                flash("Code, name, and description are required.", "danger")
            elif Achievement.query.filter_by(code=code).first():
                flash("Achievement code already exists.", "warning")
            else:
                ach = Achievement(
                    code=code,
                    name=name,
                    description=desc,
                    tier=tier if tier in {"bronze", "silver", "gold", "platinum", "obsidian"} else "bronze",
                    xp_reward=xp_reward,
                    criteria_type=criteria_type,
                    criteria_value=criteria_value,
                )
                db.session.add(ach)
                db.session.commit()
                log_admin_action("create_achievement", "achievement", ach.id, code)
                flash(f"Created achievement '{name}'.", "success")
        return redirect(url_for("admin.achievements"))

    all_ach = Achievement.query.order_by(Achievement.xp_reward.asc()).all()
    return render_template("admin/achievements.html", achievements=all_ach)


@admin_bp.route("/announcements", methods=["GET", "POST"])
@admin_required
def announcements():
    """Create, toggle, or delete platform announcements."""
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            title = (request.form.get("title") or "").strip()[:120]
            message = (request.form.get("message") or "").strip()
            severity = (request.form.get("severity") or "info").strip().lower()
            if severity not in {"info", "success", "warning", "event"}:
                severity = "info"
            if not title or not message:
                flash("Title and message are required.", "danger")
            else:
                ann = Announcement(
                    title=title,
                    message=message,
                    severity=severity,
                    is_active=True,
                    created_by=current_user.id,
                )
                db.session.add(ann)
                db.session.commit()
                log_admin_action("create_announcement", "announcement", ann.id, title)
                flash("Announcement published.", "success")
        elif action == "toggle":
            ann_id = clamp_int(request.form.get("announcement_id"), 1, 100000, 0)
            ann = db.session.get(Announcement, ann_id)
            if ann:
                ann.is_active = not ann.is_active
                db.session.commit()
                log_admin_action("toggle_announcement", "announcement", ann.id, f"active={ann.is_active}")
                flash("Announcement updated.", "success")
        elif action == "delete":
            ann_id = clamp_int(request.form.get("announcement_id"), 1, 100000, 0)
            ann = db.session.get(Announcement, ann_id)
            if ann:
                db.session.delete(ann)
                db.session.commit()
                log_admin_action("delete_announcement", "announcement", ann_id, "")
                flash("Announcement removed.", "info")
        return redirect(url_for("admin.announcements"))

    items = Announcement.query.order_by(Announcement.created_at.desc()).all()
    return render_template("admin/announcements.html", announcements=items)


@admin_bp.route("/logs")
@admin_required
def logs():
    """View administrative audit logs."""
    entries = AdminLog.query.order_by(AdminLog.created_at.desc()).limit(200).all()
    return render_template("admin/logs.html", logs=entries)


@admin_bp.route("/export/<report_type>")
@admin_required
def export_csv(report_type: str):
    """Export platform users, game scores, or word lexicon reports as CSV."""
    report = report_type.strip().lower()
    if report == "users":
        rows_q = (
            db.session.query(User, UserProfile)
            .outerjoin(UserProfile, UserProfile.user_id == User.id)
            .order_by(User.id.asc())
            .all()
        )
        csv_data = build_csv_string(
            ["ID", "Username", "Email", "Role", "Guest", "Active", "XP", "Level", "Games", "Wins"],
            [
                [
                    u.id,
                    u.username,
                    u.email,
                    u.role,
                    u.is_guest,
                    u.is_active_account,
                    p.xp if p else 0,
                    p.level if p else 1,
                    p.total_games_played if p else 0,
                    p.total_victories if p else 0,
                ]
                for u, p in rows_q
            ],
        )
    elif report == "scores":
        rows_q = (
            db.session.query(GameScore, User, Game)
            .join(User, User.id == GameScore.user_id)
            .join(Game, Game.id == GameScore.game_id)
            .order_by(GameScore.created_at.desc())
            .limit(2000)
            .all()
        )
        csv_data = build_csv_string(
            ["ScoreID", "Username", "Game", "Mode", "Difficulty", "Score", "XP", "Won", "Accuracy", "DurationSec", "Date"],
            [
                [
                    s.id,
                    u.username,
                    g.slug,
                    s.mode,
                    s.difficulty,
                    s.score,
                    s.xp_earned,
                    s.won,
                    s.accuracy,
                    s.duration_seconds,
                    s.created_at.isoformat(),
                ]
                for s, u, g in rows_q
            ],
        )
    elif report == "words":
        all_words = Word.query.order_by(Word.text.asc()).all()
        csv_data = build_csv_string(
            ["ID", "Word", "Length", "Difficulty", "POS", "Meaning"],
            [[w.id, w.text, w.length, w.difficulty, w.part_of_speech, w.meaning] for w in all_words],
        )
    else:
        flash("Unknown export report type.", "warning")
        return redirect(url_for("admin.dashboard"))

    log_admin_action("export_csv", "report", report, f"type={report}")
    return Response(
        csv_data,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="wordverse_{report}_report.csv"'},
    )
