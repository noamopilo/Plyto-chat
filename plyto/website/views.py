from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models import User, Message, Friendship
from . import db, socketio
from flask_socketio import join_room, emit
from sqlalchemy import or_

views = Blueprint("views", __name__)

def get_room_name(user1_id, user2_id):
    ids = sorted([user1_id, user2_id])
    return f"room_{ids[0]}_{ids[1]}"

def get_pending_requests(user_id):
    return Friendship.query.filter_by(receiver_id=user_id, status="pending").all()

def get_friends(user_id):
    friendships = Friendship.query.filter_by( Friendship.status == "accepted", or_(Friendship.sender_id == user_id, Friendship.receiver_id == user_id)).all()
    
    friends_list = []
    for f in friendships:
        if f.sender_id == user_id:
            friends_list.append(f.receiver)
        else:
            friends_list.append(f.sender)
    return friends_list

@views.route("/")
@login_required
def home():
    return render_template("home.html", user=current_user, active_friend=None, message=[])

@views.route("/chat/<int:friend_id>")
@login_required
def chat(friend_id):
    friend = User.query.get_or_404(friend_id)
    
    if not current_user.friends.filter_by(id=friend.id).first():
        flash("You're not a friend with this user.", category="error")
        return redirect(url_for("views.home"))
    
    room = get_room_name(current_user.id, friend.id)
    messages = Message.query.filter_by(room=room).order_by(Message.date.asc()).all()
    return render_template("home.html", user=current_user, active_friend=friend, messages=messages, room=room)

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
    

@socketio.on("join")
def handle_join(data):
    room = data["room"]
    join_room(room)
    
@socketio.on("message")
def message(data):
    room = data["room"]
    text = data["message"]
    
    msg = Message(sender_id=current_user.id, room=room, content=text)
    db.session.add(msg)
    db.session.commit()
    emit("receive_message", {"message": text, "sender": current_user.first_name, "sender_id": current_user.id}, to=room)