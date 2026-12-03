"""Thiết kế cấu trúc cơ sở dữ liệu (Database Schema).

Gồm 11 bảng dữ liệu cho toàn bộ hệ thống English Teaching Center.
"""

from app.database.connection import get_db


SQL_CREATE_TABLES = """
-- ============================================================
-- Học sinh (Students)
-- ============================================================
CREATE TABLE IF NOT EXISTS students (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    student_code    TEXT    UNIQUE,
    full_name       TEXT    NOT NULL,
    date_of_birth   TEXT,
    gender          TEXT,
    school          TEXT,
    grade_level     INTEGER,
    parent_name     TEXT,
    phone           TEXT,
    parent_phone    TEXT,
    email           TEXT,
    address         TEXT,
    enrollment_date TEXT,
    status          TEXT    DEFAULT 'Đang học',
    notes           TEXT,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Lớp học (Classes)
-- ============================================================
CREATE TABLE IF NOT EXISTS classes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    class_code      TEXT    UNIQUE,
    class_name      TEXT    NOT NULL,
    grade_level     INTEGER,
    level           TEXT,
    schedule        TEXT,
    start_date      TEXT,
    end_date        TEXT,
    max_students    INTEGER DEFAULT 30,
    status          TEXT    DEFAULT 'Đang học',
    notes           TEXT,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Học sinh - Lớp học (Enrollment)
-- ============================================================
CREATE TABLE IF NOT EXISTS class_students (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id                INTEGER NOT NULL,
    student_id              INTEGER NOT NULL,
    enrolled_date           TEXT    DEFAULT (datetime('now', 'localtime')),
    status                  TEXT    DEFAULT 'Đang học',
    transfer_date           TEXT,
    transferred_to_class_id INTEGER,
    notes                   TEXT,
    created_at              TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at              TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (class_id)   REFERENCES classes(id),
    FOREIGN KEY (student_id) REFERENCES students(id),
    FOREIGN KEY (transferred_to_class_id) REFERENCES classes(id)
);

-- ============================================================
-- Điểm danh (Attendance)
-- ============================================================
CREATE TABLE IF NOT EXISTS attendance (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id        INTEGER NOT NULL,
    student_id      INTEGER NOT NULL,
    attendance_date TEXT    NOT NULL,
    status          TEXT    NOT NULL DEFAULT 'Có mặt',
    notes           TEXT,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (class_id)   REFERENCES classes(id),
    FOREIGN KEY (student_id) REFERENCES students(id),
    UNIQUE(class_id, student_id, attendance_date)
);

-- ============================================================
-- Bộ sách giáo khoa (Textbooks)
-- ============================================================
CREATE TABLE IF NOT EXISTS textbooks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL UNIQUE,
    publisher       TEXT,
    description     TEXT,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Giáo án (Lesson Plans)
-- ============================================================
CREATE TABLE IF NOT EXISTS lessons (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    grade_level     INTEGER,
    textbook_id     INTEGER,
    textbook_name   TEXT,
    semester        TEXT,
    unit            TEXT,
    lesson_number   TEXT,
    topic           TEXT,
    objectives      TEXT,
    vocabulary      TEXT,
    grammar         TEXT,
    content         TEXT,
    examples        TEXT,
    exercises       TEXT,
    homework        TEXT,
    teacher_notes   TEXT,
    attachments     TEXT,
    status          TEXT    DEFAULT 'Đang soạn',
    class_id        INTEGER,
    lesson_date     TEXT,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (textbook_id) REFERENCES textbooks(id),
    FOREIGN KEY (class_id) REFERENCES classes(id)
);

-- ============================================================
-- Kho học liệu - Tài liệu tệp tin (Materials)
-- ============================================================
CREATE TABLE IF NOT EXISTS materials (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    category        TEXT,
    file_path       TEXT    NOT NULL,
    file_size       INTEGER,
    description     TEXT,
    tags            TEXT,
    grade_level     INTEGER,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Kho từ vựng (Vocabulary Bank)
-- ============================================================
CREATE TABLE IF NOT EXISTS vocab_repository (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    word            TEXT    NOT NULL,
    ipa             TEXT,
    part_of_speech  TEXT,
    meaning         TEXT    NOT NULL,
    example         TEXT,
    example_meaning TEXT,
    audio_path      TEXT,
    topic           TEXT,
    grade_level     INTEGER,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Kho ngữ pháp (Grammar Bank)
-- ============================================================
CREATE TABLE IF NOT EXISTS grammar_repository (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    formula         TEXT,
    usage_rules     TEXT,
    examples        TEXT,
    common_mistakes TEXT,
    related_exercises TEXT,
    topic           TEXT,
    grade_level     INTEGER,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Kho đọc hiểu (Reading Comprehension Bank)
-- ============================================================
CREATE TABLE IF NOT EXISTS reading_repository (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    content         TEXT    NOT NULL,
    questions       TEXT,
    answers         TEXT,
    explanation     TEXT,
    word_count      INTEGER,
    topic           TEXT,
    grade_level     INTEGER,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Kho nghe (Listening Bank)
-- ============================================================
CREATE TABLE IF NOT EXISTS listening_repository (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    audio_path      TEXT    NOT NULL,
    transcript      TEXT,
    questions       TEXT,
    answers         TEXT,
    explanation     TEXT,
    duration        TEXT,
    topic           TEXT,
    grade_level     INTEGER,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Liên kết học liệu với giáo án, bài tập, đề kiểm tra
-- ============================================================
CREATE TABLE IF NOT EXISTS material_links (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    material_type   TEXT    NOT NULL,
    material_id     INTEGER NOT NULL,
    target_type     TEXT    NOT NULL,
    target_id       INTEGER NOT NULL,
    notes           TEXT,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    UNIQUE(material_type, material_id, target_type, target_id)
);

-- ============================================================
-- Bài tập (Exercises)
-- ============================================================
CREATE TABLE IF NOT EXISTS exercises (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    exercise_type   TEXT    NOT NULL,
    grade_level     INTEGER,
    topic           TEXT,
    instructions    TEXT,
    difficulty      TEXT    DEFAULT 'Trung bình',
    total_points    REAL    DEFAULT 10.0,
    audio_path      TEXT,
    reading_passage TEXT,
    class_id        INTEGER,
    due_date        TEXT,
    status          TEXT    DEFAULT 'Hoàn thành',
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (class_id) REFERENCES classes(id)
);

-- ============================================================
-- Câu hỏi trong bài tập (Exercise Questions)
-- ============================================================
CREATE TABLE IF NOT EXISTS exercise_questions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_id     INTEGER NOT NULL,
    question_number INTEGER,
    question_type   TEXT    NOT NULL,
    question_text   TEXT    NOT NULL,
    options         TEXT,
    correct_answer  TEXT    NOT NULL,
    explanation     TEXT,
    points          REAL    DEFAULT 1.0,
    difficulty      TEXT    DEFAULT 'Trung bình',
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (exercise_id) REFERENCES exercises(id) ON DELETE CASCADE
);

-- ============================================================
-- Kết quả làm bài tập của học sinh (Exercise Submissions)
-- ============================================================
CREATE TABLE IF NOT EXISTS exercise_submissions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_id         INTEGER NOT NULL,
    student_id          INTEGER NOT NULL,
    submitted_date      TEXT    DEFAULT (datetime('now', 'localtime')),
    total_score         REAL,
    max_score           REAL,
    answers_json        TEXT,
    teacher_feedback    TEXT,
    status              TEXT    DEFAULT 'Đã chấm',
    graded_by           TEXT,
    created_at          TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (exercise_id) REFERENCES exercises(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

-- ============================================================
-- Ngân hàng câu hỏi (Question Bank)
-- ============================================================
CREATE TABLE IF NOT EXISTS questions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    question_code   TEXT    UNIQUE,
    question_text   TEXT    NOT NULL,
    question_type   TEXT    NOT NULL DEFAULT 'multiple_choice',
    grade_level     INTEGER,
    textbook_name   TEXT,
    unit            TEXT,
    topic           TEXT,
    skill           TEXT    DEFAULT 'Ngữ pháp',
    cognitive_level TEXT    DEFAULT 'Thông hiểu',
    difficulty      TEXT    DEFAULT 'Trung bình',
    option_a        TEXT,
    option_b        TEXT,
    option_c        TEXT,
    option_d        TEXT,
    options         TEXT,
    correct_answer  TEXT    NOT NULL,
    explanation     TEXT,
    points          REAL    DEFAULT 1.0,
    audio_path      TEXT,
    image_path      TEXT,
    status          TEXT    DEFAULT 'Hoạt động',
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);

-- ============================================================
-- Bài kiểm tra (Exams)
-- ============================================================
CREATE TABLE IF NOT EXISTS exams (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    class_id        INTEGER,
    exam_date       TEXT,
    duration        INTEGER,
    total_marks     REAL,
    status          TEXT    DEFAULT 'draft',
    notes           TEXT,
    created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (class_id) REFERENCES classes(id)
);

-- ============================================================
-- Câu hỏi trong bài kiểm tra (Exam - Questions)
-- ============================================================
CREATE TABLE IF NOT EXISTS exam_questions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id         INTEGER NOT NULL,
    question_id     INTEGER NOT NULL,
    marks           REAL    DEFAULT 1,
    order_num       INTEGER,
    FOREIGN KEY (exam_id)     REFERENCES exams(id),
    FOREIGN KEY (question_id) REFERENCES questions(id)
);

-- ============================================================
-- Kết quả kiểm tra (Exam Results)
-- ============================================================
CREATE TABLE IF NOT EXISTS exam_results (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id         INTEGER NOT NULL,
    student_id      INTEGER NOT NULL,
    score           REAL,
    notes           TEXT,
    graded_at       TEXT    DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (exam_id)    REFERENCES exams(id),
    FOREIGN KEY (student_id) REFERENCES students(id)
);

-- ============================================================
-- Cài đặt ứng dụng (Application Settings)
-- ============================================================
CREATE TABLE IF NOT EXISTS settings (
    key             TEXT    PRIMARY KEY,
    value           TEXT,
    updated_at      TEXT    DEFAULT (datetime('now', 'localtime'))
);
"""


def _migrate_students_table(db):
    """Nâng cấp bảng students nếu còn thiếu các cột mới mà không mất dữ liệu."""
    cursor = db.execute("PRAGMA table_info(students)")
    existing_cols = {row[1] for row in cursor.fetchall()}

    columns_to_add = [
        ("student_code", "TEXT UNIQUE"),
        ("school", "TEXT"),
        ("grade_level", "INTEGER"),
        ("enrollment_date", "TEXT"),
        ("status", "TEXT DEFAULT 'Đang học'"),
    ]

    for col_name, col_type in columns_to_add:
        if col_name not in existing_cols:
            try:
                # SQLite ALTER TABLE ADD COLUMN không cho phép UNIQUE trực tiếp trong ADD COLUMN
                # nên bỏ qua UNIQUE trong ALTER TABLE
                clean_type = col_type.replace("UNIQUE", "").strip()
                db.execute(f"ALTER TABLE students ADD COLUMN {col_name} {clean_type}")
            except Exception as e:
                print(f"Lỗi khi nâng cấp cột {col_name}: {e}")

    # Tạo chỉ mục UNIQUE cho student_code nếu chưa có
    try:
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_students_student_code ON students(student_code)")
    except Exception:
        pass


def _migrate_classes_tables(db):
    """Nâng cấp bảng classes, class_students và tạo bảng attendance."""
    # 1. Nâng cấp bảng classes
    cursor = db.execute("PRAGMA table_info(classes)")
    existing_cols = {row[1] for row in cursor.fetchall()}

    columns_to_add = [
        ("class_code", "TEXT"),
        ("grade_level", "INTEGER"),
    ]

    for col_name, col_type in columns_to_add:
        if col_name not in existing_cols:
            try:
                db.execute(f"ALTER TABLE classes ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi khi nâng cấp bảng classes: {e}")

    try:
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_classes_class_code ON classes(class_code)")
    except Exception:
        pass

    # 2. Nâng cấp bảng class_students
    cursor_cs = db.execute("PRAGMA table_info(class_students)")
    existing_cs_cols = {row[1] for row in cursor_cs.fetchall()}

    cs_columns_to_add = [
        ("transfer_date", "TEXT"),
        ("transferred_to_class_id", "INTEGER"),
        ("notes", "TEXT"),
        ("created_at", "TEXT"),
        ("updated_at", "TEXT"),
    ]

    for col_name, col_type in cs_columns_to_add:
        if col_name not in existing_cs_cols:
            try:
                db.execute(f"ALTER TABLE class_students ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi khi nâng cấp bảng class_students: {e}")

    # 3. Tạo bảng attendance nếu chưa có
    try:
        db.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id        INTEGER NOT NULL,
            student_id      INTEGER NOT NULL,
            attendance_date TEXT    NOT NULL,
            status          TEXT    NOT NULL DEFAULT 'Có mặt',
            notes           TEXT,
            created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
            updated_at      TEXT    DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (class_id)   REFERENCES classes(id),
            FOREIGN KEY (student_id) REFERENCES students(id),
            UNIQUE(class_id, student_id, attendance_date)
        )
        """)
    except Exception as e:
        print(f"Lỗi tạo bảng attendance: {e}")


def _migrate_lessons_tables(db):
    """Nâng cấp bảng lessons và textbooks."""
    # 1. Tạo bảng textbooks nếu chưa có
    try:
        db.execute("""
        CREATE TABLE IF NOT EXISTS textbooks (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL UNIQUE,
            publisher       TEXT,
            description     TEXT,
            created_at      TEXT    DEFAULT (datetime('now', 'localtime'))
        )
        """)
    except Exception as e:
        print(f"Lỗi tạo bảng textbooks: {e}")

    # Seed các bộ sách mặc định nếu chưa có
    default_textbooks = [
        ("Global Success", "NXB Giáo Dục Việt Nam", "Bộ sách chuẩn theo chương trình GDPT 2018"),
        ("Friends Plus", "NXB Giáo Dục Việt Nam & Oxford", "Bộ sách tích hợp kỹ năng thực hành"),
        ("i-Learn Smart World", "NXB Đại học Sư phạm TP.HCM", "Bộ sách định hướng giao tiếp quốc tế"),
        ("English Discovery", "NXB Đại học Sư phạm", "Bộ sách khám phá ngôn ngữ và văn hóa"),
        ("Bright", "NXB Giáo Dục Việt Nam", "Bộ sách phát triển tư duy thế kỷ 21"),
        ("Explore English", "NXB Đại học Sư phạm TP.HCM", "Bộ sách theo chuẩn National Geographic"),
    ]
    for name, pub, desc in default_textbooks:
        try:
            db.execute(
                "INSERT OR IGNORE INTO textbooks (name, publisher, description) VALUES (?, ?, ?)",
                (name, pub, desc),
            )
        except Exception:
            pass

    # 2. Nâng cấp bảng lessons nếu còn thiếu cột
    cursor_les = db.execute("PRAGMA table_info(lessons)")
    existing_les_cols = {row[1] for row in cursor_les.fetchall()}

    les_columns_to_add = [
        ("grade_level", "INTEGER"),
        ("textbook_id", "INTEGER"),
        ("textbook_name", "TEXT"),
        ("semester", "TEXT"),
        ("unit", "TEXT"),
        ("lesson_number", "TEXT"),
        ("topic", "TEXT"),
        ("vocabulary", "TEXT"),
        ("grammar", "TEXT"),
        ("examples", "TEXT"),
        ("exercises", "TEXT"),
        ("teacher_notes", "TEXT"),
        ("attachments", "TEXT"),
    ]

    for col_name, col_type in les_columns_to_add:
        if col_name not in existing_les_cols:
            try:
                db.execute(f"ALTER TABLE lessons ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi khi nâng cấp cột {col_name} trong bảng lessons: {e}")


def _migrate_materials_tables(db):
    """Nâng cấp các bảng trong phân hệ Kho học liệu."""
    # Nâng cấp bảng materials nếu thiếu cột
    cursor_mat = db.execute("PRAGMA table_info(materials)")
    existing_mat_cols = {row[1] for row in cursor_mat.fetchall()}

    mat_cols_to_add = [
        ("file_size", "INTEGER"),
        ("grade_level", "INTEGER"),
    ]
    for col_name, col_type in mat_cols_to_add:
        if col_name not in existing_mat_cols:
            try:
                db.execute(f"ALTER TABLE materials ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi nâng cấp cột {col_name} trong materials: {e}")


def _migrate_exercises_tables(db):
    """Nâng cấp bảng exercises, exercise_questions và exercise_submissions."""
    # Nâng cấp bảng exercises nếu thiếu cột
    cursor_ex = db.execute("PRAGMA table_info(exercises)")
    existing_ex_cols = {row[1] for row in cursor_ex.fetchall()}

    ex_cols_to_add = [
        ("grade_level", "INTEGER"),
        ("topic", "TEXT"),
        ("instructions", "TEXT"),
        ("difficulty", "TEXT DEFAULT 'Trung bình'"),
        ("total_points", "REAL DEFAULT 10.0"),
        ("audio_path", "TEXT"),
        ("reading_passage", "TEXT"),
    ]
    for col_name, col_type in ex_cols_to_add:
        if col_name not in existing_ex_cols:
            try:
                db.execute(f"ALTER TABLE exercises ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi nâng cấp cột {col_name} trong exercises: {e}")

    # Tạo bảng exercise_questions nếu chưa có
    try:
        db.execute("""
        CREATE TABLE IF NOT EXISTS exercise_questions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            exercise_id     INTEGER NOT NULL,
            question_number INTEGER,
            question_type   TEXT    NOT NULL,
            question_text   TEXT    NOT NULL,
            options         TEXT,
            correct_answer  TEXT    NOT NULL,
            explanation     TEXT,
            points          REAL    DEFAULT 1.0,
            difficulty      TEXT    DEFAULT 'Trung bình',
            created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (exercise_id) REFERENCES exercises(id) ON DELETE CASCADE
        )
        """)
    except Exception as e:
        print(f"Lỗi tạo bảng exercise_questions: {e}")

    # Tạo bảng exercise_submissions nếu chưa có
    try:
        db.execute("""
        CREATE TABLE IF NOT EXISTS exercise_submissions (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            exercise_id         INTEGER NOT NULL,
            student_id          INTEGER NOT NULL,
            submitted_date      TEXT    DEFAULT (datetime('now', 'localtime')),
            total_score         REAL,
            max_score           REAL,
            answers_json        TEXT,
            teacher_feedback    TEXT,
            status              TEXT    DEFAULT 'Đã chấm',
            graded_by           TEXT,
            created_at          TEXT    DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (exercise_id) REFERENCES exercises(id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
        """)
    except Exception as e:
        print(f"Lỗi tạo bảng exercise_submissions: {e}")


def _migrate_questions_table(db):
    """Nâng cấp bảng questions cho phân hệ Ngân hàng câu hỏi."""
    cursor_q = db.execute("PRAGMA table_info(questions)")
    existing_q_cols = {row[1] for row in cursor_q.fetchall()}

    q_cols_to_add = [
        ("question_code", "TEXT"),
        ("grade_level", "INTEGER"),
        ("textbook_name", "TEXT"),
        ("unit", "TEXT"),
        ("topic", "TEXT"),
        ("skill", "TEXT DEFAULT 'Ngữ pháp'"),
        ("cognitive_level", "TEXT DEFAULT 'Thông hiểu'"),
        ("options", "TEXT"),
        ("points", "REAL DEFAULT 1.0"),
        ("audio_path", "TEXT"),
        ("image_path", "TEXT"),
        ("status", "TEXT DEFAULT 'Hoạt động'"),
    ]
    for col_name, col_type in q_cols_to_add:
        if col_name not in existing_q_cols:
            try:
                db.execute(f"ALTER TABLE questions ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi nâng cấp cột {col_name} trong questions: {e}")

    try:
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_questions_code ON questions(question_code)")
    except Exception:
        pass


def _migrate_exams_tables(db):
    """Nâng cấp bảng exams, exam_questions, exam_results và tạo bảng exam_variants, exam_variant_questions."""
    # 1. Nâng cấp bảng exams
    cursor_e = db.execute("PRAGMA table_info(exams)")
    existing_e_cols = {row[1] for row in cursor_e.fetchall()}

    e_cols_to_add = [
        ("grade_level", "INTEGER"),
        ("exam_type", "TEXT DEFAULT '15 phút'"),
        ("semester", "TEXT DEFAULT 'Học kỳ 1'"),
        ("textbook_name", "TEXT"),
        ("topic", "TEXT"),
        ("exam_code", "TEXT"),
        ("matrix_json", "TEXT"),
        ("rubric_guide", "TEXT"),
    ]
    for col_name, col_type in e_cols_to_add:
        if col_name not in existing_e_cols:
            try:
                db.execute(f"ALTER TABLE exams ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi nâng cấp cột {col_name} trong exams: {e}")

    # 2. Tạo bảng exam_variants (các mã đề con đã trộn)
    try:
        db.execute("""
        CREATE TABLE IF NOT EXISTS exam_variants (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id         INTEGER NOT NULL,
            variant_code    TEXT    NOT NULL,
            title           TEXT,
            created_at      TEXT    DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE CASCADE,
            UNIQUE(exam_id, variant_code)
        )
        """)
    except Exception as e:
        print(f"Lỗi tạo bảng exam_variants: {e}")

    # 3. Tạo bảng exam_variant_questions (chi tiết câu hỏi theo từng mã đề đã trộn)
    try:
        db.execute("""
        CREATE TABLE IF NOT EXISTS exam_variant_questions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            variant_id      INTEGER NOT NULL,
            question_id     INTEGER NOT NULL,
            order_num       INTEGER NOT NULL,
            marks           REAL    DEFAULT 1.0,
            question_text   TEXT,
            question_type   TEXT,
            option_a        TEXT,
            option_b        TEXT,
            option_c        TEXT,
            option_d        TEXT,
            options_json    TEXT,
            correct_answer  TEXT    NOT NULL,
            explanation     TEXT,
            FOREIGN KEY (variant_id) REFERENCES exam_variants(id) ON DELETE CASCADE,
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
        """)
    except Exception as e:
        print(f"Lỗi tạo bảng exam_variant_questions: {e}")

    # 4. Nâng cấp bảng exam_results (bài làm và chấm điểm)
    cursor_res = db.execute("PRAGMA table_info(exam_results)")
    existing_res_cols = {row[1] for row in cursor_res.fetchall()}

    res_cols_to_add = [
        ("variant_id", "INTEGER"),
        ("answers_json", "TEXT"),
        ("objective_score", "REAL DEFAULT 0.0"),
        ("essay_score", "REAL DEFAULT 0.0"),
        ("teacher_feedback", "TEXT"),
        ("status", "TEXT DEFAULT 'Đã chấm'"),
        ("graded_at", "TEXT"),
    ]
    for col_name, col_type in res_cols_to_add:
        if col_name not in existing_res_cols:
            try:
                db.execute(f"ALTER TABLE exam_results ADD COLUMN {col_name} {col_type}")
            except Exception as e:
                print(f"Lỗi nâng cấp cột {col_name} trong exam_results: {e}")


SCHEMA_VERSION = 2


def create_tables():
    """Tạo tất cả các bảng trong database (nếu chưa tồn tại).

    Kiểm tra phiên bản schema qua PRAGMA user_version và tự động chụp bản snapshot
    an toàn trước khi chạy migration nâng cấp cấu trúc nếu CSDL đã có dữ liệu.
    """
    db = get_db()
    current_version = db.execute("PRAGMA user_version").fetchone()[0]

    if current_version < SCHEMA_VERSION:
        # Cơ chế bảo vệ dữ liệu: Chụp snapshot an toàn trước khi kiểm tra nâng cấp cấu trúc
        try:
            import os
            import zipfile
            from datetime import datetime
            from app.config import DB_PATH, BACKUPS_DIR

            if os.path.exists(DB_PATH) and os.path.getsize(DB_PATH) > 0 and os.path.exists(BACKUPS_DIR):
                cur = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='students'")
                if cur.fetchone():
                    today_prefix = f"PreUpgrade_Snapshot_{datetime.now().strftime('%Y%m%d')}"
                    existing_snaps = [f for f in os.listdir(BACKUPS_DIR) if f.startswith(today_prefix)]
                    if not existing_snaps:
                        snap_name = f"{today_prefix}_{datetime.now().strftime('%H%M%S')}.zip"
                        snap_path = os.path.join(BACKUPS_DIR, snap_name)
                        with zipfile.ZipFile(snap_path, "w", zipfile.ZIP_DEFLATED) as zf:
                            zf.write(DB_PATH, arcname="database/english_teaching.db")
        except Exception:
            # Không chặn khởi động nếu việc chụp snapshot phụ thất bại
            pass

    db.executescript(SQL_CREATE_TABLES)
    if current_version < SCHEMA_VERSION:
        _migrate_students_table(db)
        _migrate_classes_tables(db)
        _migrate_lessons_tables(db)
        _migrate_materials_tables(db)
        _migrate_exercises_tables(db)
        _migrate_questions_table(db)
        _migrate_exams_tables(db)
        db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    db.commit()
