import os
from flask import Blueprint, current_app, flash, redirect, render_template, send_from_directory, url_for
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
