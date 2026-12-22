
import os
import sqlite3
import ollama

from flask import (
    Flask,
    request,
    render_template_string,
    redirect,
    url_for,
    flash
)

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "career_guidance_secret_key"
)

DATABASE = os.environ.get(
    "DATABASE_PATH",
    "career_guidance.db"
)

MODEL = "tinyllama:latest"

if os.path.dirname(DATABASE):
    os.makedirs(os.path.dirname(DATABASE), exist_ok=True)


# ================= DATABASE ================= #

def get_db():
    conn = sqlite3.connect(DATABASE, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age TEXT NOT NULL,
            interest TEXT NOT NULL,
            skills TEXT NOT NULL,
            career TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


init_db()


# ================= HOME PAGE ================= #

home_page = """
<!DOCTYPE html>
<html>
<head>
<title>AI Career Guidance System</title>

<meta name="viewport" content="width=device-width, initial-scale=1.0">

<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: Arial, sans-serif;
    min-height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 30px 15px;
    background: linear-gradient(135deg, #141e30, #243b55);
}

.container {
    width: 550px;
    max-width: 100%;
    padding: 35px;
    border-radius: 25px;
    background: rgba(255,255,255,0.12);
    backdrop-filter: blur(15px);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4);
}

h1 {
    text-align: center;
    color: white;
    margin-bottom: 15px;
    font-size: 30px;
}

.subtitle {
    text-align: center;
    color: #ddd;
    margin-bottom: 25px;
}

input, textarea {
    width: 100%;
    padding: 14px;
    margin: 10px 0 15px;
    border: none;
    border-radius: 12px;
    outline: none;
    font-size: 15px;
}

input:focus, textarea:focus {
    box-shadow: 0 0 10px #00c6ff;
}

button {
    width: 100%;
    padding: 14px;
    border: none;
    border-radius: 12px;
    background: linear-gradient(45deg, #00c6ff, #0072ff);
    color: white;
    font-size: 17px;
    font-weight: bold;
    cursor: pointer;
    margin-top: 8px;
}

button:hover {
    opacity: 0.85;
}

.view-btn {
    background: linear-gradient(45deg, #28a745, #20c997);
}

.flash {
    background: #fff3cd;
    color: #664d03;
    padding: 12px;
    margin-bottom: 15px;
    border-radius: 8px;
}
</style>
</head>

<body>

<div class="container">

    <h1>AI Powered Career Guidance</h1>

    <div class="subtitle">
        Smart AI Based Career Recommendation System
    </div>

    {% with messages = get_flashed_messages() %}
    {% for message in messages %}
        <div class="flash">{{ message }}</div>
    {% endfor %}
    {% endwith %}

    <form method="POST" action="/predict">

        <input type="text"
        name="name"
        placeholder="Enter Your Name"
        required>

        <input type="number"
        name="age"
        placeholder="Enter Your Age"
        min="1"
        max="100"
        required>

        <textarea name="interest"
        rows="3"
        placeholder="Enter Your Interests"
        required></textarea>

        <textarea name="skills"
        rows="3"
        placeholder="Enter Your Skills"
        required></textarea>

        <button type="submit">
            Get AI Career Suggestion
        </button>

    </form>

    <form action="/students" method="GET">
        <button class="view-btn" type="submit">
            View Stored Records
        </button>
    </form>

</div>

</body>
</html>
"""


# ================= HOME ROUTE ================= #

@app.route("/")
def home():
    return render_template_string(home_page)


# ================= AI PREDICTION ================= #

@app.route("/predict", methods=["POST"])
def predict():

    name = request.form.get("name", "").strip()
    age = request.form.get("age", "").strip()
    interest = request.form.get("interest", "").strip()
    skills = request.form.get("skills", "").strip()

    if not all([name, age, interest, skills]):
        flash("Please fill all the fields.")
        return redirect(url_for("home"))

    prompt = f"""
    You are a professional career guidance assistant.

    Student Name: {name}
    Age: {age}
    Interests: {interest}
    Skills: {skills}

    Suggest suitable career options for this student.

    Include:
    1. Best career option.
    2. Other suitable career options.
    3. Required skills.
    4. Learning roadmap.
    5. Short explanation.

    Give a clear and student-friendly answer.
    """

    try:

        response = ollama.chat(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        career = response["message"]["content"]

        if not career:
            raise ValueError("AI returned an empty response.")

    except Exception:

        app.logger.exception("Ollama prediction failed")

        return render_template_string("""
        <html>
        <head>
        <title>AI Connection Error</title>
        <style>
        body {
            font-family: Arial;
            background: #141e30;
            color: white;
            text-align: center;
            padding: 50px 15px;
        }
        .box {
            background: #243b55;
            padding: 30px;
            border-radius: 15px;
            max-width: 650px;
            margin: auto;
        }
        a {
            display: inline-block;
            background: #0072ff;
            color: white;
            padding: 12px 20px;
            text-decoration: none;
            border-radius: 8px;
            margin-top: 20px;
        }
        </style>
        </head>
        <body>
        <div class="box">
            <h2>AI Connection Error</h2>
            <p>Unable to generate career suggestions.</p>
            <p>Please check whether Ollama is running and TinyLlama is available.</p>
            <a href="/">Go Back</a>
        </div>
        </body>
        </html>
        """, status=503)

    try:

        conn = get_db()

        conn.execute("""
            INSERT INTO students
            (name, age, interest, skills, career)
            VALUES (?, ?, ?, ?, ?)
        """, (name, age, interest, skills, career))

        conn.commit()
        conn.close()

    except sqlite3.Error:

        app.logger.exception("Database save failed")
        return "Unable to save student record.", 500

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
    <title>Career Suggestion</title>

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <style>
    body {
        font-family: Arial;
        background: linear-gradient(135deg, #141e30, #243b55);
        color: white;
        padding: 40px 15px;
    }

    .box {
        max-width: 800px;
        margin: auto;
        background: rgba(255,255,255,0.12);
        padding: 30px;
        border-radius: 20px;
        box-shadow: 0 8px 32px rgba(0,0,0,0.4);
    }

    h1 {
        text-align: center;
        color: #00ff99;
        margin-bottom: 25px;
    }

    pre {
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        line-height: 1.7;
        font-size: 16px;
        font-family: Arial;
    }

    a {
        display: inline-block;
        text-decoration: none;
        background: #0072ff;
        color: white;
        padding: 12px 20px;
        border-radius: 10px;
        margin-top: 20px;
    }
    </style>
    </head>

    <body>

    <div class="box">

        <h1>AI Career Suggestion</h1>

        <p><b>Student Name:</b> {{ name }}</p>
        <br>

        <pre>{{ career }}</pre>

        <a href="/">Go Back</a>
        <a href="/students">View Records</a>

    </div>

    </body>
    </html>
    """, name=name, career=career)


# ================= VIEW STUDENT RECORDS ================= #

@app.route("/students")
def students():

    conn = get_db()

    records = conn.execute(
        "SELECT * FROM students ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
    <title>Stored Student Records</title>

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <style>
    body {
        font-family: Arial;
        background: #0f172a;
        color: white;
        padding: 25px;
    }

    h1 {
        text-align: center;
        color: #00e5ff;
        margin-bottom: 25px;
    }

    .table-container {
        overflow-x: auto;
        background: white;
        border-radius: 10px;
    }

    table {
        width: 100%;
        min-width: 850px;
        border-collapse: collapse;
        color: black;
    }

    th, td {
        padding: 13px;
        border: 1px solid #ccc;
        text-align: center;
        overflow-wrap: anywhere;
    }

    th {
        background: #0072ff;
        color: white;
    }

    tr:nth-child(even) {
        background: #f2f2f2;
    }

    .update-btn, .delete-btn {
        display: inline-block;
        padding: 9px 14px;
        border-radius: 7px;
        color: white;
        text-decoration: none;
        border: none;
        cursor: pointer;
        font-weight: bold;
    }

    .update-btn {
        background: #28a745;
    }

    .delete-btn {
        background: #dc3545;
    }

    .back-btn {
        display: inline-block;
        margin-top: 25px;
        background: #0072ff;
        color: white;
        padding: 12px 20px;
        border-radius: 10px;
        text-decoration: none;
    }

    .delete-form {
        margin: 0;
    }

    .empty {
        text-align: center;
        padding: 25px;
        color: black;
    }
    </style>
    </head>

    <body>

    <h1>Stored Student Records</h1>

    <div class="table-container">

    <table>

    <tr>
        <th>ID</th>
        <th>Name</th>
        <th>Age</th>
        <th>Interest</th>
        <th>Skills</th>
        <th>AI Career Suggestion</th>
        <th>Update</th>
        <th>Delete</th>
    </tr>

    {% for row in records %}

    <tr>
        <td>{{ row['id'] }}</td>
        <td>{{ row['name'] }}</td>
        <td>{{ row['age'] }}</td>
        <td>{{ row['interest'] }}</td>
        <td>{{ row['skills'] }}</td>
        <td style="text-align:left; min-width:250px;">
            <pre style="white-space:pre-wrap; font-family:Arial;">{{ row['career'] }}</pre>
        </td>

        <td>
            <a class="update-btn"
            href="/update/{{ row['id'] }}">
            Update
            </a>
        </td>

        <td>
            <form class="delete-form"
            method="POST"
            action="/delete/{{ row['id'] }}"
            onsubmit="return confirm('Are you sure you want to delete this record?');">

                <button class="delete-btn" type="submit">
                    Delete
                </button>

            </form>
        </td>
    </tr>

    {% else %}

    <tr>
        <td colspan="8" class="empty">
            No Student Records Found
        </td>
    </tr>

    {% endfor %}

    </table>

    </div>

    <center>
        <a class="back-btn" href="/">Go Back</a>
    </center>

    </body>
    </html>
    """, records=records)


# ================= UPDATE PAGE ================= #

@app.route("/update/<int:id>")
def update(id):

    conn = get_db()

    student = conn.execute(
        "SELECT * FROM students WHERE id=?",
        (id,)
    ).fetchone()

    conn.close()

    if student is None:
        return "Student record not found.", 404

    return render_template_string("""
    <!DOCTYPE html>
    <html>

    <head>
    <title>Update Student</title>

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <style>
    body {
        font-family: Arial;
        background: linear-gradient(135deg, #141e30, #243b55);
        color: white;
        padding: 40px 15px;
    }

    .box {
        max-width: 550px;
        margin: auto;
        background: rgba(255,255,255,0.12);
        padding: 30px;
        border-radius: 20px;
    }

    h1 {
        text-align: center;
        margin-bottom: 25px;
    }

    input, textarea {
        width: 100%;
        padding: 13px;
        margin: 10px 0 18px;
        border: none;
        border-radius: 10px;
        box-sizing: border-box;
        font-size: 15px;
    }

    button {
        width: 100%;
        padding: 13px;
        background: #00c853;
        color: white;
        border: none;
        border-radius: 10px;
        font-size: 16px;
        cursor: pointer;
    }

    a {
        display: block;
        text-align: center;
        color: white;
        margin-top: 20px;
    }

    label {
        font-weight: bold;
    }
    </style>

    </head>

    <body>

    <div class="box">

        <h1>Update Student Record</h1>

        <form method="POST" action="/update_data/{{ student['id'] }}">

            <label>Name</label>
            <input type="text"
            name="name"
            value="{{ student['name'] }}"
            required>

            <label>Age</label>
            <input type="number"
            name="age"
            min="1"
            max="100"
            value="{{ student['age'] }}"
            required>

            <label>Interests</label>
            <textarea name="interest"
            rows="3"
            required>{{ student['interest'] }}</textarea>

            <label>Skills</label>
            <textarea name="skills"
            rows="3"
            required>{{ student['skills'] }}</textarea>

            <button type="submit">Update Record</button>

        </form>

        <a href="/students">Cancel and Go Back</a>

    </div>

    </body>
    </html>
    """, student=student)


# ================= UPDATE DATA ================= #

@app.route("/update_data/<int:id>", methods=["POST"])
def update_data(id):

    name = request.form.get("name", "").strip()
    age = request.form.get("age", "").strip()
    interest = request.form.get("interest", "").strip()
    skills = request.form.get("skills", "").strip()

    if not all([name, age, interest, skills]):
        return "All fields are required.", 400

    conn = get_db()

    existing = conn.execute(
        "SELECT id FROM students WHERE id=?",
        (id,)
    ).fetchone()

    if existing is None:
        conn.close()
        return "Student record not found.", 404

    conn.execute("""
        UPDATE students
        SET name=?, age=?, interest=?, skills=?
        WHERE id=?
    """, (name, age, interest, skills, id))

    conn.commit()
    conn.close()

    flash("Student record updated successfully!")

    return redirect(url_for("students"))


# ================= DELETE DATA ================= #

@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):

    conn = get_db()

    conn.execute(
        "DELETE FROM students WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    flash("Student record deleted successfully!")

    return redirect(url_for("students"))


# ================= MAIN ================= #

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
