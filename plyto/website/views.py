from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models import User, Message, Friendship, ApiKey, Group, GroupMember, Reaction
from . import db, socketio
from flask_socketio import join_room, emit
from sqlalchemy import or_, and_
import json
import urllib.request
from datetime import datetime, timedelta

views = Blueprint("views", __name__)
ONLINE_SESSIONS = {}

@views.app_template_filter("daylabel")
def day_label_filter(value):
    today = datetime.now().date()
    d = value.date()
    if d == today:
        return "Today"
    if d == today - timedelta(days=1):
        return "Yesterday"
    return d.strftime("%B %d, %Y")
    

def get_room_name(user1_id, user2_id):
    ids = sorted([user1_id, user2_id])
    return f"room_{ids[0]}_{ids[1]}"

def get_friend_ids(user_id):
    return [f.receiver_id if f.sender_id == user_id else f.sender_id for f in Friendship.query.filter(Friendship.status == "accepted", or_(Friendship.sender_id == user_id, Friendship.receiver_id == user_id)).all()]

def can_access_room(user_id, room):
    if room == f"user_{user_id}":
        return True
    
    parts = room.split("_")
    if len(parts) == 3 and parts[0] == "room" and parts[1].isdigigit() and parts[2].isdigit():
        first_id = int(parts[1])
        second_id = int(parts[2])
        if first_id >= second_id or user_id not in (first_id, second_id):
            return False
        other_id = second_id if user_id == first_id else first_id
        return other_id in get_friend_ids(user_id)
    
    if len(parts) == 3 and parts[:2] == ["room", "group"] and parts[2].isdigit():
        membership = GroupMember.query.filter_by(group_id=int(parts[2]), user_id=user_id).first()
        return membership is not None
    
    return False

def get_authorized_room(data):
    if not current_user.is_authenticated:
        return None
    room = data.get("room")
    return room if can_access_room(current_user.id, room) else None

def get_pending_requests(user_id):
    return Friendship.query.filter_by(receiver_id=user_id, status="pending").all()

def get_groups(user_id):
    return Group.query.join(GroupMember).filter(GroupMember.user_id == user_id).all()

def get_friends(user_id):
    friendships = Friendship.query.filter( Friendship.status == "accepted", or_(Friendship.sender_id == user_id, Friendship.receiver_id == user_id)).all()
    
    friends_list = []
    for f in friendships:
        if f.sender_id == user_id:
            friends_list.append(f.receiver)
        else:
            friends_list.append(f.sender)
    return friends_list

HACKCLUB_MODEL = "qwen/qwen3-32b"
PROVIDER_URLS = {
    "hackclub": "https://ai.hackclub.com/proxy/v1/chat/completions",
    "openai": "https://api.openai.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "google": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
}

def ask_ai(url, api_key, model, messages):
    body = json.dumps({"model": model, "messages": messages}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]

@views.route("/")
@login_required
def home():
    friends = get_friends(current_user.id)
    pending_requests = get_pending_requests(current_user.id)
    return render_template("home.html", user=current_user, active_friend=None, messages=[], friends=friends, pending_requests=pending_requests, groups=get_groups(current_user.id))

@views.route("/chat/<int:friend_id>")
@login_required
def chat(friend_id):
    friends = get_friends(current_user.id)
    pending_requests = get_pending_requests(current_user.id)
    friend = User.query.get_or_404(friend_id)
    
    if friend not in friends:
        flash("You're not a friend with this user.", category="error")
        return redirect(url_for("views.home"))
    
    room = get_room_name(current_user.id, friend.id)
    messages = Message.query.filter_by(room=room).order_by(Message.date.asc()).all()
    return render_template("home.html", user=current_user, active_friend=friend, messages=messages, room=room, friends=friends, pending_requests=pending_requests, groups=get_groups(current_user.id))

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
        
        elif target_user.is_ai:
            flash("You can't send a user request to an AI!", category="error")
        
        else:
            existing = Friendship.query.filter(or_(and_(Friendship.sender_id == current_user.id, Friendship.receiver_id == target_user.id),
                                                   and_(Friendship.sender_id == target_user.id, Friendship.receiver_id == current_user.id))).first()
            if existing:
                flash("Request already sent or you're already friends!", category="error")
            else:
                new_request = Friendship(sender_id=current_user.id, receiver_id=target_user.id)
                db.session.add(new_request)
                db.session.commit()
                socketio.emit("new_request", {"req_id": new_request.id, "sender_name": current_user.first_name}, to=f"user_{target_user.id}")
                flash(f"Friend request sent to {target_user.first_name}!", category="success")
                return redirect(url_for("views.home"))
    
    return render_template("add_friend.html", user=current_user)

@views.route("/add-friend-by-id/<int:user_id>", methods=["POST"])
@login_required
def add_friend_by_id(user_id):
    target_user = User.query.get_or_404(user_id)
    if target_user.id == current_user.id:
        flash("You can't add yourself!", category="error")
    elif target_user.is_ai:
        flash("You can't add an AI!", category="error")
    else:
        existing = Friendship.query.filter(or_(and_(Friendship.sender_id == current_user.id, Friendship.receiver_id == target_user.id), and_(Friendship.sender_id == target_user.id, Friendship.receiver_id == current_user.id))).first()
        if existing:
            flash("Already friends or request pending!", category="error")
        else:
            new_request = Friendship(sender_id=current_user.id, receiver_id=target_user.id)
            db.session.add(new_request)
            db.session.commit()
            socketio.emit("new_request", {"req_id": new_request.id, "sender_name": current_user.first_name}, to=f"user_{target_user.id}")
            flash(f"Friend request sent to {target_user.first_name}!", category="success")
    return redirect(url_for("views.group_chat", group_id=int(request.form.get("group_id"))))

@views.route("/accept-friend/<int:request_id>", methods=["POST"])
@login_required
def accept_friend(request_id):
    req = Friendship.query.get_or_404(request_id)
    if req.receiver_id == current_user.id:
        req.status = "accepted"
        db.session.commit()
        socketio.emit("request_accepted", {"friend_id": current_user.id, "friend_name": current_user.first_name}, to=f"user_{req.sender_id}")
        flash("Friend request accepted!", category="success")
    return redirect(url_for("views.home"))

@views.route("/decline-friend/<int:request_id>", methods=["POST"])
@login_required
def decline_friend(request_id):
    req = Friendship.query.get_or_404(request_id)
    if req.receiver_id == current_user.id:
        db.session.delete(req)
        db.session.commit()
        flash("Friend request declined.", category="info")
    return redirect(url_for("views.home"))

@views.route("/remove-friend/<int:friend_id>", methods=["POST"])
@login_required
def remove_friend(friend_id):
    friendships = Friendship.query.filter(or_(and_(Friendship.sender_id == current_user.id, Friendship.receiver_id == friend_id),
                                                   and_(Friendship.sender_id == friend_id, Friendship.receiver_id == current_user.id))).all()
    for friendship in friendships:
        db.session.delete(friendship)
    if friendships:
        db.session.commit()
        socketio.emit("friend_removed", {"friend_id": current_user.id, "friend_name": current_user.first_name}, to=f"user_{friend_id}")
        flash("Friend removed.", category="info")
    return redirect(url_for("views.home"))

@socketio.on("join")
def handle_join(data):
    room = get_authorized_room(data)
    if room:
        join_room(room)
    
@socketio.on("connect")
def on_connect():
    if not current_user.is_authenticated:
        return False
    uid = current_user.id
    was_online = uid in ONLINE_SESSIONS.values()
    ONLINE_SESSIONS[request.sid] = uid
    if not was_online:
        for fid in get_friend_ids(uid):
            socketio.emit("user_status", {"user_id": uid, "online": True}, to=f"user_{fid}")
    emit("friends_online", {"user_ids": [fid for fid in get_friend_ids(uid) if fid in ONLINE_SESSIONS.values()]})

@socketio.on("disconnect")
def on_disconnect():
    uid = ONLINE_SESSIONS.pop(request.sid, None)
    if uid is None or uid in ONLINE_SESSIONS.values():
        return
    for fid in get_friend_ids(uid):
        socketio.emit("user_status", {"user_id": uid, "online": False}, to=f"user_{fid}")

@socketio.on("typing")
def typing(data):
    room = get_authorized_room(data)
    if not room:
        return
    emit("user_typing", {"name": current_user.first_name}, to=data["room"], include_self=False)
    
@socketio.on("message")
def message(data):
    room = get_authorized_room(data)
    if not room:
        return
    text = data["message"]
    
    reply_to = data.get("reply_to")
    original = None
    if reply_to is not None:
        original = Message.query.get(reply_to)
        if not original or original.room != room:
            original = None
            
    msg = Message(sender_id=current_user.id, room=room, content=text, reply_to_id=original.id if original else None)
    db.session.add(msg)
    db.session.commit()
    emit("receive_message", {"message": text, "sender": current_user.first_name, "sender_id": current_user.id, "time": datetime.now().strftime("%H:%M"), "day": datetime.now().strftime("%Y-%m-%d"), "daylabel": day_label_filter(datetime.now()), "id": msg.id, "reply_to_id": original.id if original else None, "reply_name": original.sender.first_name if original else None, "reply_text": original.content if original else None}, to=room)
    
    parts = room.split("_")
    if room.startswith("room_group_"):
        group_id = int(room.split("_")[2])
        for member in GroupMember.query.filter_by(group_id=group_id).all():
            if member.user_id != current_user.id:
                socketio.emit("unread_message", {"group_id": group_id, "sender_name": current_user.first_name}, to=f"user_{member.user_id}")
        return
    other_id = int(parts[1]) if int(parts[2]) == current_user.id else int(parts[2])
    other_user = User.query.get(other_id)
    
    if other_user and not other_user.is_ai:
        socketio.emit("unread_message", {"friend_id": current_user.id, "sender_name": current_user.first_name}, to=f"user_{other_id}")
    
    if other_user and other_user.is_ai:
        history = Message.query.filter_by(room=room).order_by(Message.date.asc()).all()
        messages = [{"role": "system", "content": "You'r friendly assistant keep answers short."}]
        for m in history[-5:]:
            if m.sender_id == other_id:
                messages.append({"role": "assistant", "content": m.content})
            else:
                messages.append({"role": "user", "content": m.content})
        
        try:
            if other_user.unique_code.startswith("AI-"):
                key = ApiKey.query.get(int(other_user.unique_code[3:]))
                if not key:
                    raise Exception("No API key!")
                url = PROVIDER_URLS.get(key.provider)
                if not url:
                    raise Exception(f"Unknown provider: {key.provider}")
                reply = ask_ai(url, key.api_key, key.model_name, messages)
            else:
                hackclub_key = ApiKey.query.filter_by(user_id=current_user.id, provider="hackclub").first()
                if not hackclub_key:
                    raise Exception("no Hack Club AI API key set in Settings.")
                reply = ask_ai(PROVIDER_URLS["hackclub"], hackclub_key.api_key, HACKCLUB_MODEL, messages)
        except Exception as e:
            reply = f"Error: {e}."
        ai_msg = Message(sender_id=other_id, room=room, content=reply)
        db.session.add(ai_msg)
        db.session.commit()
        emit("receive_message", {"message": reply, "sender": other_user.first_name, "sender_id": other_id, "time": datetime.now().strftime("%H:%M"), "day": datetime.now().strftime("%Y-%m-%d"), "daylabel": day_label_filter(datetime.now()), "id": ai_msg.id}, to=room)

@socketio.on("delete_message")
def delete_message(data):
    room = get_authorized_room(data)
    if not room:
            return
    msg = Message.query.get(data["id"])
    if msg and msg.sender_id == current_user.id and msg.room == data["room"]:
        Reaction.query.filter_by(message_id=msg.id).delete()
        db.session.delete(msg)
        db.session.commit()
        emit("message_deleted", {"id": data["id"]}, to=data["room"])

@views.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        provider = request.form.get("provider")
        model_name = request.form.get("model_name")
        api_key = request.form.get("api_key")
        
        if api_key:
            new_key = ApiKey(user_id=current_user.id, provider=provider, model_name=model_name, api_key=api_key)
            db.session.add(new_key)
            db.session.commit();
            flash("API key added!", category="success")
        else:
            flash("The API key is required.", category="error")
    api_keys = ApiKey.query.filter_by(user_id=current_user.id).all()
    return render_template("settings.html", user=current_user, api_keys=api_keys)

@views.route("/delete-key/<int:key_id>", methods=["POST"])
@login_required
def delete_key(key_id):
    key = ApiKey.query.get_or_404(key_id)
    if key.user_id == current_user.id:
        db.session.delete(key)
        db.session.commit()
        flash("API key deleted successfully!", category="success")
    return redirect(url_for("views.settings"))

@views.route("/start-ai-chat", methods=["POST"])
@login_required
def start_ai_chat():
    choice = request.form.get("ai_choice") or ""
    
    if choice.startswith("key_"):
        key = ApiKey.query.get_or_404(int(choice[4:]))
        if key.user_id != current_user.id:
            flash("This is not your API key!", category="error")
            return redirect(url_for("views.home"))
        ai_user = User.query.filter_by(unique_code=f"AI-{key.id}").first()
        if not ai_user:
            ai_user = User(email=f"{key.id}@ai.com", password="no-login", first_name=key.model_name, unique_code=f"AI-{key.id}", is_ai=True)
            db.session.add(ai_user)
            db.session.commit()
        elif ai_user.first_name != key.model_name:
            ai_user.first_name = key.model_name
            db.session.commit()
    else:
        flash("No AI chosen", category="error")
        return redirect(url_for("views.home"))
    
    existing = Friendship.query.filter_by(sender_id=current_user.id, receiver_id=ai_user.id).first()
    
    if not existing:
        friendship = Friendship(sender_id=current_user.id, receiver_id=ai_user.id, status="accepted")
        db.session.add(friendship)
        db.session.commit()
    elif existing.status != "accepted":
        existing.status = "accepted"
        db.session.commit()
    return redirect(url_for("views.chat", friend_id=ai_user.id))

@views.route("/ai-chat", methods=["GET"])
@login_required
def ai_chat():
    api_keys = ApiKey.query.filter_by(user_id=current_user.id).all()
    return render_template("ai_chat.html", user=current_user, api_keys=api_keys)

@views.route("/update-profile", methods=["POST"])
@login_required
def update_profile():
    first_name = request.form.get("first_name")
    email = request.form.get("email")
    
    if not first_name or not email:
        flash("Name and email are required.", category="error")
    elif User.query.filter(User.email == email, User.id != current_user.id).first():
        flash("That email is already in use.", category="error")
    else:
        current_user.first_name = first_name
        current_user.email = email
        db.session.commit()
        flash("Profile updated!", category="success")
    return redirect(url_for("views.settings"))

@views.route("/create-group", methods=["GET", "POST"])
@login_required
def create_group():
    friends = get_friends(current_user.id)
    if request.method == "POST":
        name = request.form.get("name")
        if not name:
            flash("Give your group a name!", category="error")
        else:
            new_group = Group(name=name, creator_id=current_user.id)
            db.session.add(new_group)
            db.session.commit()
            me = GroupMember(group_id=new_group.id, user_id=current_user.id)
            db.session.add(me)
            for friend_id in request.form.getlist("members"):
                member = GroupMember(group_id=new_group.id, user_id=int(friend_id))
                db.session.add(member)
            db.session.commit()
            return redirect(url_for("views.group_chat", group_id=new_group.id))
    return render_template("create_group.html", user=current_user, friends=friends)

@views.route("/group/<int:group_id>")
@login_required
def group_chat(group_id):
    group = Group.query.get_or_404(group_id)
    member_ids = [m.user_id for m in group.members]
    if current_user.id not in member_ids:
        flash("Your'e not in this group.", category="error")
        return redirect(url_for("views.home"))
    room = f"room_group_{group_id}"
    messages = Message.query.filter_by(room=room).order_by(Message.date.asc()).all()
    addable_friends = [f for f in get_friends(current_user.id) if f.id not in member_ids]
    return render_template("home.html", user=current_user, active_group=group, messages=messages, room=room, friends=get_friends(current_user.id), groups=get_groups(current_user.id), pending_requests=get_pending_requests(current_user.id), addable_friends=addable_friends)

@views.route("/leave-group/<int:group_id>", methods=["POST"])
@login_required
def leave_group(group_id):
    group = Group.query.get_or_404(group_id)
    GroupMember.query.filter_by(group_id=group_id, user_id=current_user.id).delete()
    db.session.commit()
    if not GroupMember.query.filter_by(group_id=group_id).first():
        Message.query.filter_by(room=f"room_group_{group_id}").delete()
        db.session.delete(group)
        db.session.commit()
    return redirect(url_for("views.home"))

@views.route("/add-to-group/<int:group_id>", methods=["POST"])
@login_required
def add_to_group(group_id):
    group = Group.query.get_or_404(group_id)
    member_ids = [m.user_id for m in group.members]
    if current_user.id not in member_ids:
        flash("Your'e not in this group.", category="error")
        return redirect(url_for("views.home"))
    friend = User.query.get(int(request.form.get("member_id")))
    if not friend:
        flash("This user doesn't exist.", category="error")
    elif friend.id in member_ids:
        flash("User already in the group.", category="error")
    elif friend not in get_friends(current_user.id):
        flash("You can only add you own friends.", category="error")
    else:
        db.session.add(GroupMember(group_id=group_id, user_id=friend.id))
        db.session.commit()
        socketio.emit("added_to_group", {"group_id": group_id, "group_name": group.name}, to=f"user_{friend.id}")
        flash(f"{friend.first_name} added to the group!", category="success")
    return redirect(url_for("views.group_chat", group_id=group_id))

@socketio.on("react")
def react(data):
    room = get_authorized_room(data)
    if not room:
        return
    msg = Message.query.get(data["msg_id"])
    if not msg or msg.room != data["room"]:
        return
    emoji = data["emoji"]
    existing = Reaction.query.filter_by(message_id=msg.id, user_id=current_user.id).first()
    if existing and existing.emoji == emoji:
        db.session.delete(existing)
    elif existing:
        existing.emoji = emoji
    else:
        db.session.add(Reaction(message_id=msg.id, user_id=current_user.id, emoji=emoji))
    db.session.commit()
    reactions = [{"emoji": r.emoji, "user_id": r.user_id, "user_name": r.user.first_name} for r in msg.reactions]
    emit("message_reactions", {"msg_id": msg.id, "reactions": reactions}, to=msg.room)