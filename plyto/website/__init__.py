from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from os import path
from flask_login import LoginManager
from flask_socketio import SocketIO
import os
from dotenv import load_dotenv
load_dotenv()



db = SQLAlchemy()
DB_NAME = "database.db"
socketio = SocketIO()

def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "sfsqfdsfsd") 
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    else:
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + DB_NAME
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }
    db.init_app(app)
    
    socketio.init_app(app)
    
    from .views import views
    from .auth import auth
    
    app.register_blueprint(views, url_prefix="/")
    app.register_blueprint(auth, url_prefix="/")
    
    from .models import User
    
    create_database(app)
    
    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.login_message = None
    login_manager.init_app(app)
        
    @login_manager.user_loader
    def load_user(id):
        return User.query.get(int(id))
    
    return app
    

def create_database(app):
    from .models import User, Message, Friendship, ApiKey
    db_path = path.join(app.instance_path, DB_NAME)
    
    if not path.exists(db_path):
        with app.app_context():
            db.create_all()
            if not User.query.filter_by(unique_code="HACKCLUB-AI").first():
                ai_user = User(
                    email="ai@hackclub.com",
                    first_name="Hack Club AI",
                    password="no-login",
                    unique_code="HACKCLUB-AI",
                    is_ai=True
                )
                db.session.add(ai_user)
                db.session.commit()
        print('Created Database!')
    else:
        with app.app_context():
            db.create_all()
