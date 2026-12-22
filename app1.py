import os
import sqlite3

from flask import (
    Flask,
    request,
    render_template_string,
    redirect,
    url_for,
    flash
)

from google import genai

# ================= CONFIGURATION ================= #

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "career_guidance_secret_key"
)

DATABASE = os.environ.get(
    "DATABASE_PATH",
    "career_guidance.db"
)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

GEMINI_MODELS = [
    os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    "gemini-3.1-flash-lite"
]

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


# ================= GEMINI AI ================= #

def generate_career_suggestion(prompt):

    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing.")

    client = genai.Client(api_key=GEMINI_API_KEY)

    errors = []

    for model in dict.fromkeys(GEMINI_MODELS):

        try:
            app.logger.info("Trying Gemini model: %s", model)

            response = client.models.generate_content(
                model=model,
                contents=prompt
            )

            result = (response.text or "").strip()

            if result:
                app.logger.info(
                    "Career suggestion generated using %s",
                    model
                )
                return result

            errors.append(f"{model}: Empty response")

        except Exception as error:
            app.logger.exception(
                "Gemini model %s failed",
                model
            )
            errors.append(f"{model}: {str(error)}")

    raise RuntimeError(
        "All Gemini models failed. " + " | ".join(errors)
    )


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

        <input type="text" name="name"
        placeholder="Enter Your Name" required>

        <input type="number" name="age"
        placeholder="Enter Your Age"
        min="1" max="100" required>

        <textarea name="interest" rows="3"
        placeholder="Enter Your Interests" required></textarea>

        <textarea name="skills" rows="3"
        placeholder="Enter Your Skills" required></textarea>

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

    try:
        age_value = int(age)

        if age_value < 1 or age_value > 100:
            flash("Please enter a valid age.")
            return redirect(url_for("home"))

    except ValueError:
        flash("Please enter a valid age.")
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
3. Required technical and soft skills.
4. Step-by-step learning roadmap.
5. Useful courses and technologies.
6. Explanation of why these careers match the student.

Give a clear, practical and student-friendly answer.
Use simple English and properly structured headings.
Do not guarantee jobs or salaries.
"""

    try:
        career = generate_career_suggestion(prompt)

    except Exception:
        app.logger.exception("Career suggestion generation failed")

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
        <title>AI Connection Error</title>
        <meta name="viewport"
        content="width=device-width, initial-scale=1.0">
        </head>

        <body style="
            font-family:Arial;
            background:#141e30;
            color:white;
            text-align:center;
            padding:50px 15px;">

            <div style="
                background:#243b55;
                padding:30px;
                border-radius:15px;
                max-width:650px;
                margin:auto;">

                <h2>AI Connection Error</h2>

                <p>Unable to generate career suggestions.</p>

                <p>AI service is temporarily unavailable.
                Please try again later.</p>

                <a href="/" style="color:white;">Go Back</a>

            </div>
        </body>
        </html>
        """, status=503)

    # Save student record

    conn = get_db()

    try:
        conn.execute("""
            INSERT INTO students
            (name, age, interest, skills, career)
            VALUES (?, ?, ?, ?, ?)
        """, (name, age, interest, skills, career))

        conn.commit()

    except sqlite3.Error:
        app.logger.exception("Database save failed")
        return "Unable to save student record.", 500

    finally:
        conn.close()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
    <title>Career Suggestion</title>
    <meta name="viewport"
    content="width=device-width, initial-scale=1.0">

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

    try:
        records = conn.execute(
            "SELECT * FROM students ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
    <title>Stored Student Records</title>
    <meta name="viewport"
    content="width=device-width, initial-scale=1.0">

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

    .flash {
        background: #d1e7dd;
        color: #0f5132;
        padding: 12px;
        margin-bottom: 15px;
        border-radius: 8px;
    }
    </style>
    </head>

    <body>

    <h1>Stored Student Records</h1>

    {% with messages = get_flashed_messages() %}
    {% for message in messages %}
        <div class="flash">{{ message }}</div>
    {% endfor %}
    {% endwith %}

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
            <pre style="
                white-space:pre-wrap;
                font-family:Arial;">{{ row['career'] }}</pre>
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
            onsubmit="return confirm(
            'Are you sure you want to delete this record?');">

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

    try:
        student = conn.execute(
            "SELECT * FROM students WHERE id=?",
            (id,)
        ).fetchone()
    finally:
        conn.close()

    if student is None:
        return "Student record not found.", 404

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
    <title>Update Student</title>
    <meta name="viewport"
    content="width=device-width, initial-scale=1.0">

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

        <form method="POST"
        action="/update_data/{{ student['id'] }}">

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

    try:
        age_value = int(age)

        if age_value < 1 or age_value > 100:
            return "Please enter a valid age.", 400

    except ValueError:
        return "Please enter a valid age.", 400

    conn = get_db()

    try:
        existing = conn.execute(
            "SELECT id FROM students WHERE id=?",
            (id,)
        ).fetchone()

        if existing is None:
            return "Student record not found.", 404

        conn.execute("""
            UPDATE students
            SET name=?, age=?, interest=?, skills=?
            WHERE id=?
        """, (name, age, interest, skills, id))

        conn.commit()

    except sqlite3.Error:
        app.logger.exception("Database update failed")
        return "Unable to update student record.", 500

    finally:
        conn.close()

    flash("Student record updated successfully!")

    return redirect(url_for("students"))


# ================= DELETE DATA ================= #

@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):

    conn = get_db()

    try:
        cursor = conn.execute(
            "DELETE FROM students WHERE id=?",
            (id,)
        )

        conn.commit()

        if cursor.rowcount == 0:
            return "Student record not found.", 404

    except sqlite3.Error:
        app.logger.exception("Database delete failed")
        return "Unable to delete student record.", 500

    finally:
        conn.close()

    flash("Student record deleted successfully!")

    return redirect(url_for("students"))


# ================= HEALTH CHECK ================= #

@app.route("/health")
def health():
    return {"status": "healthy"}, 200


# ================= MAIN ================= #

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
