from flask import Flask, render_template

app = Flask(__name__)

# In-memory data structures
students = []
teachers = []
courses = []

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/students')
def list_students():
    return render_template('students.html', students=students)

if __name__ == '__main__':
    app.run(debug=True)
