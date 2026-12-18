import os
import sqlite3
from random import shuffle
from flask import Flask, session, request, redirect, render_template, url_for, render_template_string

START_HTML = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Викторины</title>
    <link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Press Start 2P', monospace; background: #2c3e50; color: #fff; padding: 40px; }
        h1 { color: #ffd86b; text-shadow: 3px 3px 0 #000; margin-bottom: 30px; }
        select {
            padding: 14px; font-family: inherit; font-size: 0.8rem;
            background: #6b4423; color: #fff; border: 3px solid #000;
            box-shadow: 4px 4px 0 #000; margin-bottom: 20px; width: 100%;
        }
        .btn {
            padding: 14px 22px; background: #4a7c0f; color: #fff;
            border: 3px solid #000; box-shadow: 4px 4px 0 #000;
            cursor: pointer; font-family: inherit; font-size: 0.8rem;
        }
        .btn:hover { transform: translate(-2px,-2px); box-shadow: 6px 6px 0 #000; }
    </style>
</head>
<body>
    <h1>⛏️ Выбери викторину</h1>
    <form method="post" action="/">
        <select name="quiz" required>
            <option value="" disabled selected>-- Выберите викторину --</option>
            {% for id, name in q_list %}
                <option value="{{ id }}">{{ name }}</option>
            {% endfor %}
        </select>
        <br>
        <button type="submit" class="btn">Начать ▶</button>
    </form>
</body>
</html>
'''

TEST_HTML = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Викторина</title>
    <link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Press Start 2P', monospace; }
        body {
            min-height: 100vh;
            background: linear-gradient(rgba(0,0,0,.6),rgba(0,0,0,.6)),
                        repeating-linear-gradient(0deg,#3a5f0b 0 32px,#4a7c0f 32px 64px);
            color: #fff; padding: 30px;
        }
        .container { max-width: 700px; margin: 0 auto; }
        h1 {
            font-size: 1.1rem; line-height: 1.8; text-align: center;
            color: #ffd86b; text-shadow: 3px 3px 0 #000;
            background: #8b5a2b; border: 4px solid #000;
            box-shadow: inset 0 0 0 4px #a0703a, 8px 8px 0 #000;
            padding: 30px; margin-bottom: 25px;
        }
        .outer-div {
            background: #8b5a2b; border: 4px solid #000;
            box-shadow: inset 0 0 0 4px #a0703a, 8px 8px 0 #000;
            padding: 30px;
        }
        .form_radio_btn {
            display: block; padding: 14px; background: #6b4423;
            border: 3px solid #000; margin: 10px 0;
            cursor: pointer; font-size: 0.75rem;
            text-shadow: 1px 1px 0 #000;
        }
        .form_radio_btn:hover { background: #7a5028; }
        .form_radio_btn input { margin-right: 10px; }
        .inner-div { text-align: center; margin-top: 20px; }
        .btn {
            padding: 14px 22px; background: #4a7c0f; color: #fff;
            border: 3px solid #000; box-shadow: 4px 4px 0 #000;
            cursor: pointer; font-family: inherit; font-size: 0.8rem;
        }
        .btn:hover { transform: translate(-2px,-2px); box-shadow: 6px 6px 0 #000; }
    </style>
</head>
<body>
    <div class="container">
        {% if question %}
            <h1>{{ question }}</h1>
        {% endif %}
        <form method="post" action="/test">
            <input type="hidden" name="q_id" value="{{ quest_id }}">
            <div class="outer-div">
                {% for answer in answers_list %}
                    <label class="form_radio_btn">
                        <input type="radio" name="ans_text" value="{{ answer }}" required>
                        {{ answer }}
                    </label>
                {% endfor %}
                <div class="inner-div">
                    <input class="btn" type="submit" value="Ответить →">
                </div>
            </div>
        </form>
    </div>
</body>
</html>
'''

RESULT_HTML = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Результат</title>
    <link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Press Start 2P', monospace; }
        body {
            min-height: 100vh;
            background: linear-gradient(rgba(0,0,0,.6),rgba(0,0,0,.6)),
                        repeating-linear-gradient(0deg,#3a5f0b 0 32px,#4a7c0f 32px 64px);
            color: #fff; padding: 30px;
            display: flex; justify-content: center; align-items: center;
        }
        .container {
            max-width: 600px; text-align: center;
            background: #8b5a2b; border: 4px solid #000;
            box-shadow: inset 0 0 0 4px #a0703a, 8px 8px 0 #000;
            padding: 40px;
        }
        h1 { font-size: 1.5rem; color: #ffd86b; text-shadow: 3px 3px 0 #000; margin-bottom: 30px; }
        .score { font-size: 2rem; color: #ffd86b; margin: 20px 0; text-shadow: 3px 3px 0 #000; }
        .message { font-size: 0.9rem; line-height: 1.8; margin-bottom: 30px; text-shadow: 2px 2px 0 #000; }
        .btn {
            display: inline-block; padding: 14px 22px; background: #4a7c0f; color: #fff;
            border: 3px solid #000; box-shadow: 4px 4px 0 #000;
            cursor: pointer; font-family: inherit; font-size: 0.8rem;
            text-decoration: none; margin: 5px;
        }
        .btn:hover { transform: translate(-2px,-2px); box-shadow: 6px 6px 0 #000; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🏆 Викторина завершена!</h1>
        <div class="score">{{ right }} / {{ total }}</div>
        <p class="message">
            {% if total > 0 and right == total %}
                Идеально! Ты настоящий мастер! ⛏️💎
            {% elif total > 0 and right >= total / 2 %}
                Хороший результат! Продолжай в том же духе! 🌟
            {% else %}
                Попробуй ещё раз — в следующий раз получится лучше! 💪
            {% endif %}
        </p>
        <a href="/" class="btn">🔄 Пройти другую викторину</a>
    </div>
</body>
</html>
'''

class QuizDatabase:
    def __init__(self, db_name='quiz.sqlite'):
        self.db_name = db_name
        self.conn = None
        self.cursor = None

    def __enter__(self):
        self.conn = sqlite3.connect(self.db_name)
        self.cursor = self.conn.cursor()
        self.cursor.execute('PRAGMA foreign_keys = on')
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conn:
            self.conn.close()

    def clear_db(self):
        self.cursor.execute('DROP TABLE IF EXISTS quiz_content')
        self.cursor.execute('DROP TABLE IF EXISTS question')
        self.cursor.execute('DROP TABLE IF EXISTS quiz')
        self.conn.commit()

    def create_tables(self):
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS quiz(
                id INTEGER PRIMARY KEY,
                name TEXT)''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS question(
                id INTEGER PRIMARY KEY,
                question TEXT,
                answer TEXT,
                wrong1 TEXT,
                wrong2 TEXT,
                wrong3 TEXT)''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_content(
                id INTEGER PRIMARY KEY,
                quiz_id INTEGER,
                question_id INTEGER,
                FOREIGN KEY (quiz_id) REFERENCES quiz (id),
                FOREIGN KEY (question_id) REFERENCES question (id))''')
        self.conn.commit()

    def add_questions(self):
        questions = [
            ('Сколько месяцев в году имеют 28 дней?', 'Все', 'Один', 'Ни одного', 'Два'),
            ('Каких камней не бывает в море?', 'Сухих', 'Мокрых', 'Из почек', 'Гладких'),
            ('Из чего делают стекло в MINECRAFT?', 'Из песка', 'Из глины', 'Из почек', 'Из камней')
        ]
        self.cursor.executemany(
            '''INSERT INTO question (question, answer, wrong1, wrong2, wrong3)
               VALUES (?, ?, ?, ?, ?)''', questions)
        self.conn.commit()

    def add_quizzes(self):
        quizzes = [('MINECRAFT', ), ('Викторина 2', ), ('Викторина-непоймикакая', )]
        self.cursor.executemany('''INSERT INTO quiz (name) VALUES (?)''', quizzes)
        self.conn.commit()

    def add_links(self):
        """Автоматически связывает все вопросы со всеми викторинами"""
        self.cursor.execute('SELECT id FROM question')
        q_ids = [row[0] for row in self.cursor.fetchall()]
        self.cursor.execute('SELECT id FROM quiz')
        quiz_ids = [row[0] for row in self.cursor.fetchall()]
        for qid in quiz_ids:
            for pid in q_ids:
                self.cursor.execute(
                    'INSERT INTO quiz_content (quiz_id, question_id) VALUES (?, ?)',
                    (qid, pid))
        self.conn.commit()


def get_quises():
    """Список всех викторин [(id, name), ...]"""
    with QuizDatabase() as db:
        db.cursor.execute('SELECT id, name FROM quiz')
        return db.cursor.fetchall()


def get_question_after(last_id=0, quiz_id=1):
    """Следующий вопрос после last_id в викторине quiz_id"""
    with QuizDatabase() as db:
        query = '''
        SELECT quiz_content.id, question.question, question.answer,
               question.wrong1, question.wrong2, question.wrong3
        FROM question
        JOIN quiz_content ON quiz_content.question_id = question.id
        WHERE quiz_content.id > ? AND quiz_content.quiz_id = ?
        ORDER BY quiz_content.id
        LIMIT 1'''
        db.cursor.execute(query, (last_id, quiz_id))
        return db.cursor.fetchone()


def check_answer(q_id, answer):
    """Проверяет правильность ответа"""
    with QuizDatabase() as db:
        db.cursor.execute('SELECT answer FROM question WHERE id = ?', (q_id,))
        row = db.cursor.fetchone()
        return row is not None and row[0] == answer


def start_quiz(quiz_id):
    session['quiz'] = quiz_id
    session['last_question'] = 0
    session['answers'] = 0
    session['total'] = 0


def end_quiz():
    session.clear()


def quiz_form():
    q_list = get_quises()
    return render_template_string(START_HTML, q_list=q_list)


def index():
    if request.method == 'GET':
        session.clear()
        return quiz_form()
    else:
        quest_id = request.form.get('quiz')
        if not quest_id:
            return redirect(url_for('index'))
        start_quiz(int(quest_id))
        return redirect(url_for('test'))


def save_answers():
    answer = request.form.get('ans_text')
    quest_id = request.form.get('q_id')
    session['last_question'] = quest_id
    session['total'] += 1
    if check_answer(quest_id, answer):
        session['answers'] += 1


def question_form(question):
    answers_list = [question[2], question[3], question[4], question[5]]
    shuffle(answers_list)
    return render_template_string(
        TEST_HTML,
        question=question[1],
        quest_id=question[0],
        answers_list=answers_list
    )


def test():
    if 'quiz' not in session or int(session['quiz']) < 0:
        return redirect(url_for('index'))
    if request.method == 'POST':
        save_answers()
    next_question = get_question_after(session['last_question'], session['quiz'])
    if next_question is None or len(next_question) == 0:
        return redirect(url_for('result'))
    return question_form(next_question)


def result():
    html = render_template_string(
        RESULT_HTML,
        right=session.get('answers', 0),
        total=session.get('total', 0)
    )
    end_quiz()
    return html


def init_db(force=False):
    """Создаёт и наполняет базу данных при первом запуске"""
    if force or not os.path.exists('quiz.sqlite'):
        print("🔧 Создаём базу данных...")
        with QuizDatabase() as db:
            if force:
                db.clear_db()
            db.create_tables()
            db.add_questions()
            db.add_quizzes()
            db.add_links()
        print("✅ База данных готова!")
    else:
        print("📦 База данных уже существует.")


if __name__ == '__main__':
    init_db()

    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'ThisIsSecretSecretSecretLife'

    app.add_url_rule('/', 'index', index, methods=['GET', 'POST'])
    app.add_url_rule('/test', 'test', test, methods=['GET', 'POST'])
    app.add_url_rule('/result', 'result', result)

    print("\n🚀 Сервер запущен: http://127.0.0.1:5000/")
    app.run(debug=True)
