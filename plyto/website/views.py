from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models import User
from . import db

views = Blueprint("views", __name__)

@views.route("/")
@login_required
def home():
    return render_template("home.html", user=current_user)

@views.route("/add-friend", methods=["GET", "POST"])
@login_required
def add_friend():
    if request.method == "POST":
        friend_code = request.form.get("friend_code")
        
        if friend_code:
            friend_code = friend_code.upper()
        
        target_user = User.query.filter_by(unique_code=friend_code).first()
        
        if not target_user:
            flash("This user doesn't exists!", category="error")
            
        elif target_user.id == current_user.id:
            flash("You canot add yourself as a friend!", category="error")
        
        else:
            current_user.friends.append(target_user)
            db.session.commit()
            
            flash(f"{target_user.first_name} added!", category="success")
            return redirect(url_for("views.home"))
    
    return render_template("add_friend.html", user=current_user)
    