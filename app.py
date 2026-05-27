from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), default='user')
    created_at = db.Column(db.String(50), default=datetime.now().strftime('%d.%m.%Y %H:%M'))

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500))
    status = db.Column(db.String(20), default='To Do')
    assignee = db.Column(db.String(80))
    created_by = db.Column(db.String(80))
    created_at = db.Column(db.String(50), default=datetime.now().strftime('%d.%m.%Y %H:%M'))

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        db.session.add(User(username='admin', password='admin', role='admin'))
        db.session.add(User(username='manager', password='manager', role='manager'))
        db.session.add(User(username='john', password='123', role='user'))
        db.session.add(User(username='viewer', password='viewer', role='viewer'))
        db.session.commit()

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'User exists'}), 400
    user = User(username=data['username'], password=data['password'], role='user')
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': 'OK'})

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(username=data['username'], password=data['password']).first()
    if user:
        return jsonify({'token': 'fake-token', 'role': user.role, 'username': user.username})
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    return jsonify([{
        'id': u.id,
        'username': u.username,
        'role': u.role,
        'created_at': u.created_at
    } for u in users])

@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    if user.username == 'admin':
        return jsonify({'error': 'Cannot delete admin'}), 403
    Task.query.filter_by(assignee=user.username).update({'assignee': ''})
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message': 'User deleted'})

@app.route('/tasks', methods=['GET'])
def get_tasks():
    tasks = Task.query.all()
    return jsonify([{
        'id': t.id,
        'title': t.title,
        'description': t.description,
        'status': t.status,
        'assignee': t.assignee,
        'created_by': t.created_by,
        'created_at': t.created_at
    } for t in tasks])

@app.route('/tasks', methods=['POST'])
def create_task():
    data = request.json
    task = Task(
        title=data['title'],
        description=data.get('description', ''),
        assignee=data.get('assignee', ''),
        created_by=data.get('created_by', '')
    )
    db.session.add(task)
    db.session.commit()
    return jsonify({'message': 'OK'})

@app.route('/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    data = request.json
    if 'title' in data:
        task.title = data['title']
    if 'description' in data:
        task.description = data['description']
    if 'status' in data:
        task.status = data['status']
    if 'assignee' in data:
        task.assignee = data['assignee']
    db.session.commit()
    return jsonify({'message': 'OK'})

@app.route('/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    role = request.headers.get('X-User-Role', 'user')
    if role == 'viewer':
        return jsonify({'error': 'Access denied'}), 403
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': 'OK'})

if __name__ == '__main__':
    app.run(debug=True)