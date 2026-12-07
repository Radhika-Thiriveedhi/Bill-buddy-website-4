import os
from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, send_from_directory, url_for
from flask_login import current_user, login_required, login_user, logout_user
from extensions import db
from app.forms import ChangePasswordForm, ForgotPasswordForm, LoginForm, ProfileForm, RegisterForm
from app.models import Group, Expense, Settlement, User
from app.services import log_activity
from app.utils import save_uploaded_file

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    stats = {
        "users": User.query.count(),
        "groups": Group.query.count(),
        "expenses": Expense.query.count(),
        "settlements": Settlement.query.count(),
    }
    return render_template("index.html", stats=stats)


@auth_bp.route("/about")
def about():
    return render_template("about.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(form.password.data):
            flash("Invalid email or password. Please try again.", "danger")
            return render_template("auth/login.html", form=form), 401
        if not user.is_active:
            flash("This account has been deactivated by an administrator.", "danger")
            return render_template("auth/login.html", form=form), 403
        login_user(user, remember=form.remember_me.data)
        log_activity(user.id, "Signed in", "Authenticated via web login", commit=True)
        flash(f"Welcome back, {user.name.split()[0]}.", "success")
        if user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("dashboard.home"))
    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html", form=form), 400
        user = User(
            name=form.name.data.strip(),
            email=email,
            phone=form.phone.data.strip() if form.phone.data else None,
            default_currency=form.default_currency.data or "INR",
            role="member",
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()
        log_activity(user.id, "Registered account", f"Created account for {email}")
        db.session.commit()
        login_user(user)
        flash("Your BillBuddy account is ready. Create your first group to get started!", "success")
        return redirect(url_for("dashboard.home"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user:
            flash("No account was found with that email address.", "warning")
            return render_template("auth/forgot_password.html", form=form)
        user.set_password(form.new_password.data)
        log_activity(user.id, "Reset password", "Updated account password", commit=True)
        flash("Password updated. You can now sign in with your new password.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot_password.html", form=form)


@auth_bp.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    log_activity(current_user.id, "Signed out", "Ended session", commit=True)
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.index"))


@auth_bp.route("/profile")
@login_required
def profile():
    from app.services import get_user_balance_overview

    overview = get_user_balance_overview(current_user.id)
    return render_template("profile/profile.html", overview=overview)


@auth_bp.route("/profile/edit", methods=["GET", "POST"])
@auth_bp.route("/settings", methods=["GET", "POST"])
@login_required
def edit_profile():
    profile_form = ProfileForm(obj=current_user)
    password_form = ChangePasswordForm()

    from flask import request

    if request.method == "POST":
        action = request.form.get("form_action", "profile")
        if action == "password":
            if password_form.validate_on_submit():
                if not current_user.check_password(password_form.current_password.data):
                    flash("Current password is incorrect.", "danger")
                else:
                    current_user.set_password(password_form.new_password.data)
                    log_activity(current_user.id, "Changed password", "Updated account password", commit=True)
                    flash("Your password has been updated.", "success")
                    return redirect(url_for("auth.edit_profile"))
        else:
            if profile_form.validate_on_submit():
                current_user.name = profile_form.name.data.strip()
                current_user.phone = profile_form.phone.data.strip() if profile_form.phone.data else None
                current_user.bio = profile_form.bio.data.strip() if profile_form.bio.data else None
                current_user.default_currency = profile_form.default_currency.data
                if profile_form.avatar.data:
                    try:
                        saved = save_uploaded_file(
                            profile_form.avatar.data,
                            current_app.config["PROFILE_PHOTOS_FOLDER"],
                            current_app.config["ALLOWED_IMAGE_EXTENSIONS"],
                            prefix=f"u{current_user.id}_",
                        )
                        if saved:
                            current_user.avatar_filename = saved
                    except ValueError as exc:
                        flash(str(exc), "danger")
                        return render_template(
                            "profile/edit_profile.html",
                            profile_form=profile_form,
                            password_form=password_form,
                        )
                log_activity(current_user.id, "Updated profile", "Updated personal profile settings")
                db.session.commit()
                flash("Profile and preferences saved.", "success")
                return redirect(url_for("auth.profile"))

    return render_template(
        "profile/edit_profile.html",
        profile_form=profile_form,
        password_form=password_form,
    )


@auth_bp.route("/uploads/profile_photos/<path:filename>")
@login_required
def uploaded_avatar(filename):
    folder = current_app.config["PROFILE_PHOTOS_FOLDER"]
    if not os.path.exists(os.path.join(folder, filename)):
        return send_from_directory(os.path.join(current_app.root_path, "static", "images"), "default-avatar.png")
    return send_from_directory(folder, filename)


@auth_bp.route("/uploads/receipts/<path:filename>")
@login_required
def uploaded_receipt(filename):
    return send_from_directory(current_app.config["RECEIPTS_FOLDER"], filename)


@auth_bp.route("/health")
def health():
    """Return service readiness status payload as JSON."""
    return jsonify({"status": "ok", "service": "BillBuddy"}), 200


@auth_bp.route("/api/stats")
def api_stats():
    """Return live platform counts for users, groups, expenses, and settlements."""
    return jsonify({
        "users": User.query.count(),
        "groups": Group.query.count(),
        "expenses": Expense.query.count(),
        "settlements": Settlement.query.count(),
    })
