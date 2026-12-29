[![Static Badge](https://img.shields.io/badge/github-repo-blue?logo=github)](https://github.com/noamopilo/Plyto-chat) [![Open](https://img.shields.io/badge/open-Plyto-brightgreen?logo=html5&logoColor=white)](https://plyto-chat.onrender.com)

# **Plyto Chat**

A chat website created with Flask and SocketIO. You can add friends, create groups and start chatting with friends or AI.

---

## Table of content

- [**Plyto Chat**](#plyto-chat)
  - [Table of content](#table-of-content)
  - [How to use?](#how-to-use)
  - [Local setup](#local-setup)
  - [Screenshots](#screenshots)
  - [File structure](#file-structure)
  - [How it is made](#how-it-is-made)
  - [Made with](#made-with)
  - [Suport](#suport)
  - [License](#license)
  - [Status](#status)

---

## How to use?

Test credentials
email: test@mail.com
password: 1234567

Create an account on the "Sign Up" page. (Don't use your real password!)

You can login on the "Login" page if you already have an account.

If you forgot you password you can reset you password by clicking "Forgot password", this will send an email with a 6-digits code.

Add a friend by clicking "+ New chat" and then "Add a friend". You need to put in their unique code vissible on the top right of the website.

You can also chat with AI by clicking "+ new chat" and then "Chat with AI", to do so you need to add API keys in the "Settings" page.

You can change between light and dark mode with the "☀︎/⏾" button.

To create a group click "+ new chat" and then "Create a group", give your group a name and add your friends to the group.
Group members can add their own friends by clicking "add members".
You can only add your friends! To see the members of a group click "members".

[OPEN IT](https://plyto-chat.onrender.com)

---

## Local setup

1. Clone the repository and go to the Flask folder:

   ```bash
    git clone https://github.com/noamopilo/Plyto-chat.git
    cd Plyto-chat/plyto
   ```

2. Create and activate a virtual enviroment:

   ```bash
    python -m venv .venv
    source .venv/bin/activate
   ```

   On windows activate with:

   ```bash
    .venv\Scripts\activate
   ```

3. Install the dependencies:

   ```bash
    pip install -r requirements.txt
   ```

4. Create .env and add a random secret key:

   ```bash
    python -c "import secrets, pathlib; pathlib.Path('.env').write_text('SECRET_KEY=' + secrets.token_hex(32) + '\n')"
   ```

   You can also add optional secret keys:
   - DATABASE_URL = ... (a PostgreSQL/Neon connection string, without it it uses a local SQLite database)
   - MAIL_EMAIL = ... (your Gmail adress, only needed for password reset emails)
   - MAIL_PASSWORD = ... (your Gmail app password, only needed for password reset emails)

5. Start the server:

   ```bash
    python main.py
   ```

6. Open http://127.0.0.1:5000 in your browser

---

## Screenshots

![Login page](plyto/image.png)

![Home page](plyto/image-1.png)

![+ new chat menu](plyto/image-2.png)

![Settings page](plyto/image-3.png)

---

## File structure

The main Plyto website is in the plyto/ folder. The other folders were little apps and tutorials I made and personalized to understand the concepts.

This is the file structure of the website:

```text
└── 📁plyto
    └── 📁website
        └── 📁static
            ├── style.css
        └── 📁templates
            ├── add_friend.html
            ├── ai_chat.html
            ├── base.html
            ├── create_group.html
            ├── forgot_password.html
            ├── home.html
            ├── login.html
            ├── reset_password.html
            ├── settings.html
            ├── sign_up.html
        ├── __init__.py
        ├── auth.py
        ├── models.py
        ├── views.py
    ├── main.py
    ├── README.md
    └── requirements.txt
```

---

## How it is made

It is made in python with Flask, Socketio and it is put on render and the database is on Neon. The frontend is made in HTML (with Jinja), CSS and JS. I used bootstrap for most of the styling with a Bootswatch theme (Brite).

I used AI for debugging and helping with some things in the website but mainly for research.

---

## Made with

![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS-1572B6?logo=css&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![Socket.IO](https://img.shields.io/badge/Socket.IO-010101?logo=socketdotio&logoColor=white)
![Render](https://img.shields.io/badge/Render-000000?logo=render&logoColor=white)
![Neon](https://img.shields.io/badge/Neon-00E599?logo=neon&logoColor=black)
![Bootstrap](https://img.shields.io/badge/Bootstrap-7952B3?logo=bootstrap&logoColor=white)
![Bootswatch](https://img.shields.io/badge/Bootswatch-2F4050?logo=bootstrap&logoColor=white)
![Jinja](https://img.shields.io/badge/Jinja-B41717?logo=jinja&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?logo=sqlalchemy&logoColor=white)

---

## Suport

For suport you can make an **Issue** on the Github repo, thanks for helping with my project :).

---

## License

[MIT](LICENSE)

---

## Status

finished: but I can still add some updates.

---
