
import os
from flask import Flask, render_template, request, redirect, session, send_from_directory
from flask_socketio import SocketIO, send
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash  

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chat.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
socketio = SocketIO(app, async_mode='threading')

# Database Model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(500))

with app.app_context():
    db.create_all()

@app.route('/')
def home():
    if 'username' in session:
        return redirect('/chat')
    return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if user:
            if check_password_hash(user.password, password):
                session['username'] = username
                return redirect('/chat')
        else:
            hashed_pw = generate_password_hash(password)
            new_user = User(username=username, password=hashed_pw)
            db.session.add(new_user)
            db.session.commit()
            session['username'] = username
            return redirect('/chat')

    return render_template('login.html')

@app.route('/chat')
def chat():
    if 'username' not in session:
        return redirect('/login')
    messages = Message.query.all()
    return render_template('chat.html', username=session['username'], messages=messages)

@socketio.on('message')
def handle_message(msg):
    message = Message(content=msg)
    db.session.add(message)
    db.session.commit()
    send(msg, broadcast=True)

@app.route('/manifest.json')
def manifest():
    return send_from_directory('.', 'manifest.json')

if __name__ == '__main__':
    import os

port = int(os.environ.get("PORT", 5000))
socketio.run(app, host="0.0.0.0", port=port)