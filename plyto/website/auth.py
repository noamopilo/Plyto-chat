from flask import Blueprint, render_template, request, flash, redirect, url_for
from .models import User
from werkzeug.security import generate_password_hash, check_password_hash
from . import db
from flask_login import login_user, login_required, logout_user, current_user
import secrets
from datetime import datetime, timedelta
import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv
load_dotenv()

RESET_CODES = {}

def send_reset_email(to_email, code):
    sender = os.environ.get("MAIL_EMAIL")
    password = os.environ.get("MAIL_PASSWORD")
    msg = MIMEText(f"Your Plyto password reset code is: {code}\n\nThis code expires in 15 minutes.")
    msg["Subject"] = "Plyto - Password reset code"
    msg["From"] = sender
    msg["To"] = to_email
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(msg)

auth = Blueprint("auth", __name__)

@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        
        user = User.query.filter_by(email=email).first()
        if user:
            if check_password_hash(user.password, password):
                flash("Logged in successfully!", category="success")
                login_user(user, remember=True)
                return redirect(url_for("views.home"))
            else:
                flash("Incorrect password, try again.", category="error")
        else:
            flash("User does not exist.", category="error")
        
    return render_template("login.html", user=current_user)

@auth.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

@auth.route("/sign-up", methods=["GET", "POST"])
def sign_up():
    if request.method == "POST":
        email = request.form.get("email") or""
        first_name = request.form.get("firstName") or ""
        password1 = request.form.get("password1") or ""
        password2 = request.form.get("password2") or ""
        
        user = User.query.filter_by(email=email).first()
        if user:
            flash("Email already in use!", category="error")
        elif len(email) < 4:
            flash("Email must be greater than 3 characters.", category="error")
        elif len(first_name) < 2:
            flash("First name must be greater than 1 character.", category="error")
        elif password1 != password2:
            flash("Your passwords must match.", category="error")
        elif len(password1) < 7:
            flash("Your password must be at least 6 characters.", category="error")
        else:
            user_code = secrets.token_hex(4).upper()
            
            new_user = User(email=email, first_name=first_name, password=generate_password_hash(password1, method="pbkdf2:sha256"), unique_code=user_code)
            db.session.add(new_user)
            db.session.commit()
            login_user(new_user, remember=True)
            flash("Account created succesfully", category="success")
            return redirect(url_for("views.home"))
            
        
    return render_template("sign_up.html", user=current_user)

@auth.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email")
        user = User.query.filter_by(email=email).first()
        if user:
            code = secrets.token_hex(3).upper()
            RESET_CODES[email] = {"code": code, "expires": datetime.now() + timedelta(minutes=15)}
            try:
                send_reset_email(email, code)
                flash("A reset code was sent to your email.", category="info")
                return redirect(url_for("auth.reset_password", email=email))
            except Exception as e:
                print(f"EMAIL FAILED - RESET CODE for {email}: {code}")
                flash(f"Email sending failed. error: {e}", category="error")
        else:
            flash("No account found with that email.", category="error")
    return render_template("forgot_password.html", user=current_user)

@auth.route("/reset-password/<email>", methods=["GET", "POST"])
def reset_password(email):
    if request.method == "POST":
        code = request.form.get("code") or ""
        password1 = request.form.get("password1") or ""
        password2 = request.form.get("password2") or ""
        info = RESET_CODES.get(email)
        if not info:
            flash("No reset code found. Start again.", category="error")
        elif info["expires"] < datetime.now():
            RESET_CODES.pop(email, None)
            flash("Your code expired. Request a new one.", category="error")
        elif info["code"] != code.strip().upper():
            flash("Wrong code.", category="error")
        elif password1 != password2:
            flash("Your passwords must match.", category="error")
        elif len(password1) < 7:
            flash("Your password must be at least 6 characters.", category="error")
        else:
            user = User.query.filter_by(email=email).first()
            user.password = generate_password_hash(password1, method="pbkdf2:sha256")
            db.session.commit()
            RESET_CODES.pop(email, None)
            flash("Password updated! Log in with your new password.", category="success")
            return redirect(url_for("auth.login"))
    return render_template("reset_password.html", email=email, user=current_user)
            
