from . import db
from flask_login import UserMixin
from sqlalchemy.sql import func

friends_table = db.Table(
    "friends", 
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("friend_id", db.Integer, db.ForeignKey("user.id"), primary_key=True)
)
    

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(150))
    first_name = db.Column(db.String(150))
    unique_code = db.Column(db.String(10), unique=True)
    
    friends = db.relationship(
        "User",
        secondary=friends_table,
        primaryjoin=(id == friends_table.c.user_id),
        secondaryjoin=(id == friends_table.c.friend_id),
        backref=db.backref("new_friends", lazy="dynamic"),
        lazy="dynamic"
    )
    
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    room = db.Column(db.String(50), nullable=False)
    content = db.Column(db.String(1000), nullable=False)
    date = db.Column(db.DateTime(timezone=True), default=func.now())
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    sender = db.relationship("User")