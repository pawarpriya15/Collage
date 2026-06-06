"""
╔══════════════════════════════════════════════════════════════════╗
║         COLLEGE MANAGEMENT SYSTEM — STREAMLIT UI                 ║
║         Run:  streamlit run college_management_ui.py             ║
║         Requires:  pip install streamlit                         ║
╚══════════════════════════════════════════════════════════════════╝
Place this file in the same folder as college_management.py (or
anywhere — it creates its own 'college_management.db' if absent).
"""

import streamlit as st
import sqlite3
import hashlib
import datetime
import os

# ─────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────
DB_FILE = "college_management.db"

st.set_page_config(
    page_title="College Management System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ---------- global ---------- */
[data-testid="stAppViewContainer"] {
    background: #0f1117;
}
[data-testid="stSidebar"] {
    background: #1a1d2e;
    border-right: 1px solid #2e3250;
}
/* ---------- sidebar nav buttons ---------- */
div[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    text-align: left;
    background: transparent;
    border: none;
    color: #b0b8d0;
    padding: 10px 16px;
    border-radius: 8px;
    font-size: 14px;
    transition: background 0.2s, color 0.2s;
}
div[data-testid="stSidebar"] .stButton > button:hover {
    background: #252a45;
    color: #ffffff;
}
/* ---------- metric cards ---------- */
[data-testid="metric-container"] {
    background: #1a1d2e;
    border: 1px solid #2e3250;
    border-radius: 12px;
    padding: 16px;
}
/* ---------- tables ---------- */
[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; }
/* ---------- success / error banners ---------- */
.stAlert { border-radius: 10px; }
/* ---------- headings ---------- */
h1, h2, h3 { color: #e2e8f0 !important; }
/* ---------- form labels ---------- */
label { color: #94a3b8 !important; }
/* ---------- login card ---------- */
.login-card {
    background: #1a1d2e;
    border: 1px solid #2e3250;
    border-radius: 16px;
    padding: 40px;
    max-width: 420px;
    margin: auto;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────────────────────────────
def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def compute_grade(obtained, maximum):
    pct = (obtained / maximum) * 100
    if pct >= 90: return "O"
    if pct >= 80: return "A+"
    if pct >= 70: return "A"
    if pct >= 60: return "B+"
    if pct >= 50: return "B"
    if pct >= 40: return "C"
    return "F"

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            dept_id INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_name TEXT NOT NULL UNIQUE,
            dept_code TEXT NOT NULL UNIQUE,
            hod_name TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','faculty','student')),
            full_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            dept_id INTEGER REFERENCES departments(dept_id),
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now'))
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(user_id),
            roll_number TEXT NOT NULL UNIQUE,
            dept_id INTEGER NOT NULL REFERENCES departments(dept_id),
            semester INTEGER NOT NULL CHECK(semester BETWEEN 1 AND 8),
            dob TEXT, gender TEXT CHECK(gender IN ('Male','Female','Other')),
            address TEXT, admission_year INTEGER,
            created_at TEXT DEFAULT (datetime('now'))
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS faculty (
            faculty_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(user_id),
            employee_id TEXT NOT NULL UNIQUE,
            dept_id INTEGER NOT NULL REFERENCES departments(dept_id),
            designation TEXT, qualification TEXT,
            experience INTEGER DEFAULT 0, salary REAL DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            course_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT NOT NULL UNIQUE,
            course_name TEXT NOT NULL,
            dept_id INTEGER NOT NULL REFERENCES departments(dept_id),
            semester INTEGER NOT NULL CHECK(semester BETWEEN 1 AND 8),
            credits INTEGER DEFAULT 3,
            faculty_id INTEGER REFERENCES faculty(faculty_id),
            created_at TEXT DEFAULT (datetime('now'))
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            course_id INTEGER NOT NULL REFERENCES courses(course_id),
            enrolled_at TEXT DEFAULT (datetime('now')),
            UNIQUE(student_id, course_id)
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            att_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            course_id INTEGER NOT NULL REFERENCES courses(course_id),
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present','Absent','Late')),
            marked_by INTEGER REFERENCES faculty(faculty_id),
            UNIQUE(student_id, course_id, date)
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS marks (
            mark_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            course_id INTEGER NOT NULL REFERENCES courses(course_id),
            exam_type TEXT NOT NULL CHECK(exam_type IN ('Internal1','Internal2','External','Assignment','Practical')),
            marks_obtained REAL NOT NULL,
            max_marks REAL NOT NULL DEFAULT 100,
            grade TEXT,
            entered_by INTEGER REFERENCES faculty(faculty_id),
            entered_at TEXT DEFAULT (datetime('now')),
            UNIQUE(student_id, course_id, exam_type)
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS fees (
            fee_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            fee_type TEXT NOT NULL,
            amount REAL NOT NULL,
            due_date TEXT, paid_date TEXT,
            status TEXT DEFAULT 'Pending' CHECK(status IN ('Pending','Paid','Partial')),
            receipt_no TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS notices (
            notice_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            posted_by INTEGER REFERENCES users(user_id),
            target_role TEXT DEFAULT 'all',
            posted_at TEXT DEFAULT (datetime('now'))
        )""")
    c.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            tt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL REFERENCES courses(course_id),
            day_of_week TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            room_no TEXT,
            dept_id INTEGER REFERENCES departments(dept_id),
            semester INTEGER
        )""")

    # Seed admin
    c.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
    if c.fetchone()[0] == 0:
        c.execute("""INSERT INTO users (username,password,role,full_name,email)
                     VALUES (?,?,'admin','System Administrator','admin@college.edu')""",
                  ("admin", hash_pw("admin123")))
    # Seed departments
    c.execute("SELECT COUNT(*) FROM departments")
    if c.fetchone()[0] == 0:
        depts = [
            ("Computer Science","CS","Dr. A. Kumar"),
            ("Electronics","EC","Dr. B. Sharma"),
            ("Mechanical","ME","Dr. C. Patil"),
            ("Civil","CE","Dr. D. Joshi"),
            ("Information Technology","IT","Dr. E. Rao"),
        ]
        c.executemany("INSERT INTO departments(dept_name,dept_code,hod_name) VALUES(?,?,?)", depts)
    conn.commit()
    conn.close()

# ─────────────────────────────────────────────────────────────────
# SESSION STATE BOOTSTRAP
# ─────────────────────────────────────────────────────────────────
init_db()

def ss(key, default=None):
    if key not in st.session_state:
        st.session_state[key] = default
    return st.session_state[key]

ss("logged_in", False)
ss("user_id", None)
ss("role", None)
ss("name", "")
ss("dept_id", None)
ss("page", "Dashboard")

# ─────────────────────────────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────────────────────────────
def login_page():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='text-align:center; margin-bottom:24px'>
          <span style='font-size:56px'>🎓</span>
          <h2 style='margin:8px 0 4px'>College Management System</h2>
          <p style='color:#64748b'>Sign in to your account</p>
        </div>""", unsafe_allow_html=True)

        with st.container():
            username = st.text_input("Username", placeholder="Enter username")
            password = st.text_input("Password", type="password", placeholder="Enter password")

            if st.button("Sign In", use_container_width=True, type="primary"):
                conn = get_conn()
                row = conn.execute(
                    "SELECT * FROM users WHERE username=? AND password=? AND is_active=1",
                    (username, hash_pw(password))
                ).fetchone()
                conn.close()
                if row:
                    st.session_state.logged_in = True
                    st.session_state.user_id   = row["user_id"]
                    st.session_state.role      = row["role"]
                    st.session_state.name      = row["full_name"]
                    st.session_state.dept_id   = row["dept_id"]
                    st.session_state.page      = "Dashboard"
                    st.rerun()
                else:
                    st.error("Invalid credentials or account disabled.")

        st.markdown("""
        <div style='text-align:center; margin-top:20px; color:#475569; font-size:13px'>
          Default admin → <b>admin</b> / <b>admin123</b>
        </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────
# SIDEBAR NAVIGATION
# ─────────────────────────────────────────────────────────────────
ADMIN_PAGES = [
    ("📊","Dashboard"),("🏛️","Departments"),("🎓","Students"),("👨‍🏫","Faculty"),
    ("📚","Courses"),("📋","Enrollments"),("📅","Attendance"),("📝","Marks & Grades"),
    ("💰","Fees"),("🕐","Timetable"),("📢","Notices"),("📈","Reports"),
]
FACULTY_PAGES = [
    ("📊","Dashboard"),("📚","My Courses"),("📅","Mark Attendance"),
    ("📝","Enter Marks"),("🕐","My Timetable"),("📢","Notices"),
]
STUDENT_PAGES = [
    ("📊","Dashboard"),("📋","My Enrollments"),("📅","My Attendance"),
    ("📝","My Marks"),("💰","My Fees"),("🕐","Timetable"),("📢","Notices"),
]

def sidebar():
    with st.sidebar:
        st.markdown(f"""
        <div style='padding:20px 12px 12px; text-align:center'>
          <div style='font-size:36px'>🎓</div>
          <div style='font-weight:700; color:#e2e8f0; margin-top:6px'>CMS Portal</div>
          <div style='font-size:12px; color:#64748b; margin-top:4px'>{st.session_state.name}</div>
          <div style='display:inline-block; background:#312e81; color:#a5b4fc;
                      font-size:11px; padding:2px 10px; border-radius:20px; margin-top:6px'>
            {st.session_state.role.upper()}
          </div>
        </div>
        <hr style='border-color:#2e3250; margin:8px 0 16px'>
        """, unsafe_allow_html=True)

        role = st.session_state.role
        pages = ADMIN_PAGES if role == "admin" else (FACULTY_PAGES if role == "faculty" else STUDENT_PAGES)
        for icon, label in pages:
            active = st.session_state.page == label
            btn_style = "primary" if active else "secondary"
            if st.button(f"{icon}  {label}", key=f"nav_{label}", use_container_width=True,
                         type=btn_style):
                st.session_state.page = label
                st.rerun()

        st.markdown("<hr style='border-color:#2e3250; margin:16px 0'>", unsafe_allow_html=True)
        if st.button("🚪  Logout", use_container_width=True):
            for k in ["logged_in","user_id","role","name","dept_id","page"]:
                st.session_state[k] = None if k != "logged_in" else False
            st.session_state.page = "Dashboard"
            st.rerun()

# ─────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────
def dept_options():
    conn = get_conn()
    rows = conn.execute("SELECT dept_id, dept_name, dept_code FROM departments ORDER BY dept_name").fetchall()
    conn.close()
    return {f"{r['dept_name']} ({r['dept_code']})": r["dept_id"] for r in rows}

def page_header(title: str, emoji: str = ""):
    st.markdown(f"<h2 style='margin-bottom:24px'>{emoji} {title}</h2>", unsafe_allow_html=True)

def status_badge(status, mapping):
    """mapping: dict of status -> (color, emoji)"""
    color, icon = mapping.get(status, ("#64748b", "•"))
    return f'<span style="background:{color}22; color:{color}; padding:2px 10px; border-radius:20px; font-size:12px">{icon} {status}</span>'

# ─────────────────────────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────────────────────────
def dashboard():
    page_header("Dashboard", "📊")
    conn = get_conn()

    role = st.session_state.role

    if role == "admin":
        col1, col2, col3, col4 = st.columns(4)
        students  = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        faculty   = conn.execute("SELECT COUNT(*) FROM faculty").fetchone()[0]
        courses   = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
        depts     = conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0]
        col1.metric("🎓 Students", students)
        col2.metric("👨‍🏫 Faculty", faculty)
        col3.metric("📚 Courses", courses)
        col4.metric("🏛️ Departments", depts)

        st.markdown("---")
        c1, c2 = st.columns(2)

        with c1:
            st.markdown("#### 🔴 Low Attendance (<75%)")
            low = conn.execute("""
                SELECT u.full_name, c.course_name,
                       ROUND(CAST(SUM(a.status='Present') AS REAL)/COUNT(*)*100,1) AS pct
                FROM attendance a
                JOIN students s ON s.student_id=a.student_id
                JOIN users u ON u.user_id=s.user_id
                JOIN courses c ON c.course_id=a.course_id
                GROUP BY a.student_id, a.course_id
                HAVING pct < 75 LIMIT 8
            """).fetchall()
            if low:
                for r in low:
                    st.markdown(
                        f"<div style='background:#1e1a2e; border-left:3px solid #ef4444; "
                        f"padding:8px 14px; border-radius:6px; margin-bottom:6px'>"
                        f"<b>{r['full_name']}</b> — {r['course_name']} "
                        f"<span style='color:#ef4444; float:right'>{r['pct']}%</span></div>",
                        unsafe_allow_html=True
                    )
            else:
                st.success("No students below 75%! 🎉")

        with c2:
            st.markdown("#### 📢 Recent Notices")
            notices = conn.execute(
                "SELECT title, posted_at FROM notices ORDER BY posted_at DESC LIMIT 5"
            ).fetchall()
            if notices:
                for n in notices:
                    st.markdown(
                        f"<div style='background:#1a1d2e; border:1px solid #2e3250; "
                        f"padding:10px 14px; border-radius:8px; margin-bottom:6px'>"
                        f"📌 <b>{n['title']}</b> "
                        f"<span style='color:#64748b; float:right; font-size:12px'>{n['posted_at'][:10]}</span></div>",
                        unsafe_allow_html=True
                    )
            else:
                st.info("No notices yet.")

    elif role == "faculty":
        fac = conn.execute("SELECT faculty_id FROM faculty WHERE user_id=?",
                           (st.session_state.user_id,)).fetchone()
        if fac:
            fid = fac["faculty_id"]
            courses  = conn.execute("SELECT COUNT(*) FROM courses WHERE faculty_id=?", (fid,)).fetchone()[0]
            enrolled = conn.execute("""
                SELECT COUNT(*) FROM enrollments e
                JOIN courses c ON c.course_id=e.course_id WHERE c.faculty_id=?
            """, (fid,)).fetchone()[0]
            c1, c2 = st.columns(2)
            c1.metric("📚 My Courses", courses)
            c2.metric("👥 Total Students Enrolled", enrolled)

    elif role == "student":
        sid_row = conn.execute("SELECT student_id FROM students WHERE user_id=?",
                               (st.session_state.user_id,)).fetchone()
        if sid_row:
            sid = sid_row["student_id"]
            enrolled  = conn.execute("SELECT COUNT(*) FROM enrollments WHERE student_id=?", (sid,)).fetchone()[0]
            att = conn.execute("""
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) as present
                FROM attendance WHERE student_id=?
            """, (sid,)).fetchone()
            pct = round((att["present"] / att["total"]) * 100, 1) if att["total"] else 0
            fees_due = conn.execute(
                "SELECT SUM(amount) FROM fees WHERE student_id=? AND status='Pending'", (sid,)
            ).fetchone()[0] or 0
            c1, c2, c3 = st.columns(3)
            c1.metric("📋 Enrolled Courses", enrolled)
            c2.metric("📅 Overall Attendance", f"{pct}%")
            c3.metric("💰 Fees Pending", f"₹{fees_due:,.0f}")

    conn.close()

# ─────────────────────────────────────────────────────────────────
# DEPARTMENTS
# ─────────────────────────────────────────────────────────────────
def departments_page():
    page_header("Departments", "🏛️")
    tabs = st.tabs(["📋 View All", "➕ Add", "✏️ Edit", "🗑️ Delete"])

    with tabs[0]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT d.dept_id, d.dept_name, d.dept_code, d.hod_name,
                   COUNT(DISTINCT s.student_id) AS students,
                   COUNT(DISTINCT f.faculty_id) AS faculty
            FROM departments d
            LEFT JOIN students s ON s.dept_id=d.dept_id
            LEFT JOIN faculty  f ON f.dept_id=d.dept_id
            GROUP BY d.dept_id ORDER BY d.dept_name
        """).fetchall()
        conn.close()
        if rows:
            st.dataframe(
                [{"ID": r["dept_id"], "Department": r["dept_name"], "Code": r["dept_code"],
                  "HOD": r["hod_name"] or "—", "Students": r["students"], "Faculty": r["faculty"]}
                 for r in rows],
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No departments found.")

    with tabs[1]:
        with st.form("add_dept"):
            st.subheader("Add New Department")
            name = st.text_input("Department Name *")
            code = st.text_input("Department Code (e.g. CS) *")
            hod  = st.text_input("HOD Name")
            if st.form_submit_button("Add Department", type="primary"):
                if name and code:
                    conn = get_conn()
                    try:
                        conn.execute("INSERT INTO departments(dept_name,dept_code,hod_name) VALUES(?,?,?)",
                                     (name, code.upper(), hod or None))
                        conn.commit()
                        st.success(f"✅ Department '{name}' added!")
                    except sqlite3.IntegrityError:
                        st.error("Department name or code already exists.")
                    conn.close()
                else:
                    st.error("Name and Code are required.")

    with tabs[2]:
        conn = get_conn()
        depts = conn.execute("SELECT * FROM departments ORDER BY dept_name").fetchall()
        conn.close()
        if not depts:
            st.info("No departments.")
        else:
            opts = {f"[{d['dept_id']}] {d['dept_name']}": d for d in depts}
            sel = st.selectbox("Select Department to Edit", list(opts.keys()))
            row = opts[sel]
            with st.form("edit_dept"):
                new_name = st.text_input("Department Name", value=row["dept_name"])
                new_hod  = st.text_input("HOD Name", value=row["hod_name"] or "")
                if st.form_submit_button("Update", type="primary"):
                    conn = get_conn()
                    conn.execute("UPDATE departments SET dept_name=?, hod_name=? WHERE dept_id=?",
                                 (new_name, new_hod or None, row["dept_id"]))
                    conn.commit(); conn.close()
                    st.success("✅ Department updated!")
                    st.rerun()

    with tabs[3]:
        conn = get_conn()
        depts = conn.execute("SELECT * FROM departments ORDER BY dept_name").fetchall()
        conn.close()
        if not depts:
            st.info("No departments.")
        else:
            opts = {f"[{d['dept_id']}] {d['dept_name']}": d["dept_id"] for d in depts}
            sel  = st.selectbox("Select Department to Delete", list(opts.keys()), key="del_dept")
            if st.button("🗑️ Delete Department", type="primary"):
                conn = get_conn()
                try:
                    conn.execute("DELETE FROM departments WHERE dept_id=?", (opts[sel],))
                    conn.commit()
                    st.success("Department deleted.")
                except Exception as e:
                    st.error(f"Cannot delete: {e}")
                conn.close()
                st.rerun()

# ─────────────────────────────────────────────────────────────────
# STUDENTS
# ─────────────────────────────────────────────────────────────────
def students_page():
    page_header("Student Management", "🎓")
    tabs = st.tabs(["📋 View All", "🔍 Search", "➕ Add", "✏️ Edit", "🗑️ Deactivate"])

    with tabs[0]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name, d.dept_code,
                   s.semester, u.email, u.phone, s.admission_year
            FROM students s JOIN users u ON u.user_id=s.user_id
            JOIN departments d ON d.dept_id=s.dept_id
            WHERE u.is_active=1 ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if rows:
            st.dataframe(
                [{"ID": r["student_id"], "Roll No": r["roll_number"], "Name": r["full_name"],
                  "Dept": r["dept_code"], "Sem": r["semester"], "Email": r["email"] or "—",
                  "Phone": r["phone"] or "—", "Adm. Year": r["admission_year"] or "—"}
                 for r in rows],
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No students found.")

    with tabs[1]:
        q = st.text_input("Search by name, roll number, or email", placeholder="e.g. Priya or CS001")
        if q:
            conn = get_conn()
            rows = conn.execute("""
                SELECT s.student_id, s.roll_number, u.full_name, d.dept_code, s.semester
                FROM students s JOIN users u ON u.user_id=s.user_id
                JOIN departments d ON d.dept_id=s.dept_id
                WHERE u.is_active=1 AND (u.full_name LIKE ? OR s.roll_number LIKE ? OR u.email LIKE ?)
            """, (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
            conn.close()
            if rows:
                st.dataframe(
                    [{"ID": r["student_id"], "Roll No": r["roll_number"], "Name": r["full_name"],
                      "Dept": r["dept_code"], "Sem": r["semester"]} for r in rows],
                    use_container_width=True, hide_index=True
                )
            else:
                st.warning("No results found.")

    with tabs[2]:
        d_opts = dept_options()
        with st.form("add_student"):
            st.subheader("Add New Student")
            c1, c2 = st.columns(2)
            full_name = c1.text_input("Full Name *")
            roll_no   = c2.text_input("Roll Number *")
            email     = c1.text_input("Email")
            phone     = c2.text_input("Phone")
            username  = c1.text_input("Username (login) *")
            password  = c2.text_input("Password *", type="password")
            dept_key  = st.selectbox("Department *", list(d_opts.keys()))
            c3, c4    = st.columns(2)
            semester  = c3.selectbox("Semester *", list(range(1, 9)))
            adm_year  = c4.number_input("Admission Year", min_value=2000,
                                         max_value=datetime.date.today().year,
                                         value=datetime.date.today().year)
            dob       = c3.date_input("Date of Birth", value=None)
            gender    = c4.selectbox("Gender", ["—", "Male", "Female", "Other"])
            address   = st.text_area("Address", height=70)

            if st.form_submit_button("Add Student", type="primary"):
                if full_name and roll_no and username and password:
                    conn = get_conn()
                    try:
                        cur = conn.cursor()
                        cur.execute("""
                            INSERT INTO users(username,password,role,full_name,email,phone,dept_id)
                            VALUES(?,?,'student',?,?,?,?)
                        """, (username, hash_pw(password), full_name, email or None,
                              phone or None, d_opts[dept_key]))
                        uid = cur.lastrowid
                        cur.execute("""
                            INSERT INTO students(user_id,roll_number,dept_id,semester,dob,gender,address,admission_year)
                            VALUES(?,?,?,?,?,?,?,?)
                        """, (uid, roll_no, d_opts[dept_key], semester,
                              str(dob) if dob else None,
                              None if gender == "—" else gender,
                              address or None, adm_year))
                        conn.commit()
                        st.success(f"✅ Student '{full_name}' added!")
                    except sqlite3.IntegrityError as e:
                        st.error(f"Error: {e}")
                    conn.close()
                else:
                    st.error("Name, Roll No, Username, Password are required.")

    with tabs[3]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name, u.email, u.phone,
                   s.semester, s.address, u.user_id
            FROM students s JOIN users u ON u.user_id=s.user_id
            WHERE u.is_active=1 ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if not students:
            st.info("No students.")
        else:
            opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r for r in students}
            sel  = st.selectbox("Select Student", list(opts.keys()))
            row  = opts[sel]
            with st.form("edit_student"):
                c1, c2 = st.columns(2)
                name    = c1.text_input("Full Name", value=row["full_name"])
                email   = c2.text_input("Email", value=row["email"] or "")
                phone   = c1.text_input("Phone", value=row["phone"] or "")
                sem     = c2.selectbox("Semester", list(range(1, 9)), index=row["semester"] - 1)
                address = st.text_area("Address", value=row["address"] or "", height=70)
                if st.form_submit_button("Update Student", type="primary"):
                    conn = get_conn()
                    conn.execute("UPDATE users SET full_name=?,email=?,phone=? WHERE user_id=?",
                                 (name, email or None, phone or None, row["user_id"]))
                    conn.execute("UPDATE students SET semester=?,address=? WHERE student_id=?",
                                 (sem, address or None, row["student_id"]))
                    conn.commit(); conn.close()
                    st.success("✅ Student updated!")
                    st.rerun()

    with tabs[4]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name, u.user_id
            FROM students s JOIN users u ON u.user_id=s.user_id
            WHERE u.is_active=1 ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if not students:
            st.info("No active students.")
        else:
            opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r for r in students}
            sel  = st.selectbox("Select Student to Deactivate", list(opts.keys()), key="deact_stu")
            row  = opts[sel]
            st.warning(f"This will deactivate **{row['full_name']}**. They will not be able to log in.")
            if st.button("🔴 Deactivate", type="primary"):
                conn = get_conn()
                conn.execute("UPDATE users SET is_active=0 WHERE user_id=?", (row["user_id"],))
                conn.commit(); conn.close()
                st.success("Student deactivated.")
                st.rerun()

# ─────────────────────────────────────────────────────────────────
# FACULTY
# ─────────────────────────────────────────────────────────────────
def faculty_page():
    page_header("Faculty Management", "👨‍🏫")
    tabs = st.tabs(["📋 View All", "➕ Add", "✏️ Edit", "🗑️ Deactivate"])

    with tabs[0]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT f.faculty_id, f.employee_id, u.full_name, d.dept_code,
                   f.designation, f.qualification, f.experience, f.salary
            FROM faculty f JOIN users u ON u.user_id=f.user_id
            JOIN departments d ON d.dept_id=f.dept_id
            WHERE u.is_active=1 ORDER BY u.full_name
        """).fetchall()
        conn.close()
        if rows:
            st.dataframe(
                [{"FID": r["faculty_id"], "Emp ID": r["employee_id"], "Name": r["full_name"],
                  "Dept": r["dept_code"], "Designation": r["designation"] or "—",
                  "Qualification": r["qualification"] or "—",
                  "Exp (yrs)": r["experience"], "Salary": f"₹{r['salary']:,.0f}"}
                 for r in rows],
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No faculty found.")

    with tabs[1]:
        d_opts = dept_options()
        with st.form("add_faculty"):
            st.subheader("Add New Faculty")
            c1, c2 = st.columns(2)
            full_name = c1.text_input("Full Name *")
            emp_id    = c2.text_input("Employee ID *")
            email     = c1.text_input("Email")
            phone     = c2.text_input("Phone")
            username  = c1.text_input("Username *")
            password  = c2.text_input("Password *", type="password")
            dept_key  = st.selectbox("Department *", list(d_opts.keys()))
            c3, c4    = st.columns(2)
            desig     = c3.text_input("Designation (e.g. Asst. Professor)")
            qual      = c4.text_input("Qualification (e.g. M.Tech)")
            exp       = c3.number_input("Experience (years)", min_value=0, value=0)
            salary    = c4.number_input("Salary (₹)", min_value=0.0, value=0.0, step=1000.0)
            if st.form_submit_button("Add Faculty", type="primary"):
                if full_name and emp_id and username and password:
                    conn = get_conn()
                    try:
                        cur = conn.cursor()
                        cur.execute("""
                            INSERT INTO users(username,password,role,full_name,email,phone,dept_id)
                            VALUES(?,?,'faculty',?,?,?,?)
                        """, (username, hash_pw(password), full_name, email or None,
                              phone or None, d_opts[dept_key]))
                        uid = cur.lastrowid
                        cur.execute("""
                            INSERT INTO faculty(user_id,employee_id,dept_id,designation,
                                               qualification,experience,salary)
                            VALUES(?,?,?,?,?,?,?)
                        """, (uid, emp_id, d_opts[dept_key], desig or None, qual or None, exp, salary))
                        conn.commit()
                        st.success(f"✅ Faculty '{full_name}' added!")
                    except sqlite3.IntegrityError as e:
                        st.error(f"Error: {e}")
                    conn.close()
                else:
                    st.error("Name, Employee ID, Username, Password are required.")

    with tabs[2]:
        conn = get_conn()
        faculty = conn.execute("""
            SELECT f.faculty_id, f.employee_id, u.full_name, u.user_id,
                   f.designation, f.qualification, f.experience, f.salary
            FROM faculty f JOIN users u ON u.user_id=f.user_id
            WHERE u.is_active=1 ORDER BY u.full_name
        """).fetchall()
        conn.close()
        if not faculty:
            st.info("No faculty.")
        else:
            opts = {f"[{r['faculty_id']}] {r['employee_id']} — {r['full_name']}": r for r in faculty}
            sel  = st.selectbox("Select Faculty", list(opts.keys()))
            row  = opts[sel]
            with st.form("edit_faculty"):
                c1, c2 = st.columns(2)
                name  = c1.text_input("Full Name", value=row["full_name"])
                desig = c2.text_input("Designation", value=row["designation"] or "")
                qual  = c1.text_input("Qualification", value=row["qualification"] or "")
                exp   = c2.number_input("Experience (yrs)", min_value=0, value=int(row["experience"]))
                sal   = st.number_input("Salary (₹)", min_value=0.0, value=float(row["salary"]), step=1000.0)
                if st.form_submit_button("Update Faculty", type="primary"):
                    conn = get_conn()
                    conn.execute("UPDATE users SET full_name=? WHERE user_id=?", (name, row["user_id"]))
                    conn.execute("""UPDATE faculty SET designation=?,qualification=?,
                                    experience=?,salary=? WHERE faculty_id=?""",
                                 (desig or None, qual or None, exp, sal, row["faculty_id"]))
                    conn.commit(); conn.close()
                    st.success("✅ Faculty updated!")
                    st.rerun()

    with tabs[3]:
        conn = get_conn()
        faculty = conn.execute("""
            SELECT f.faculty_id, f.employee_id, u.full_name, u.user_id
            FROM faculty f JOIN users u ON u.user_id=f.user_id
            WHERE u.is_active=1 ORDER BY u.full_name
        """).fetchall()
        conn.close()
        if not faculty:
            st.info("No active faculty.")
        else:
            opts = {f"[{r['faculty_id']}] {r['employee_id']} — {r['full_name']}": r for r in faculty}
            sel  = st.selectbox("Select Faculty to Deactivate", list(opts.keys()), key="deact_fac")
            row  = opts[sel]
            st.warning(f"This will deactivate **{row['full_name']}**.")
            if st.button("🔴 Deactivate", type="primary"):
                conn = get_conn()
                conn.execute("UPDATE users SET is_active=0 WHERE user_id=?", (row["user_id"],))
                conn.commit(); conn.close()
                st.success("Faculty deactivated.")
                st.rerun()

# ─────────────────────────────────────────────────────────────────
# COURSES
# ─────────────────────────────────────────────────────────────────
def courses_page():
    page_header("Course Management", "📚")
    tabs = st.tabs(["📋 View All", "➕ Add", "✏️ Edit", "👨‍🏫 Assign Faculty"])

    with tabs[0]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT c.course_id, c.course_code, c.course_name, d.dept_code,
                   c.semester, c.credits, u.full_name AS faculty_name
            FROM courses c JOIN departments d ON d.dept_id=c.dept_id
            LEFT JOIN faculty f ON f.faculty_id=c.faculty_id
            LEFT JOIN users u ON u.user_id=f.user_id
            ORDER BY d.dept_code, c.semester, c.course_code
        """).fetchall()
        conn.close()
        if rows:
            st.dataframe(
                [{"CID": r["course_id"], "Code": r["course_code"], "Course": r["course_name"],
                  "Dept": r["dept_code"], "Sem": r["semester"], "Credits": r["credits"],
                  "Faculty": r["faculty_name"] or "Unassigned"} for r in rows],
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No courses.")

    with tabs[1]:
        d_opts = dept_options()
        with st.form("add_course"):
            st.subheader("Add New Course")
            c1, c2 = st.columns(2)
            code    = c1.text_input("Course Code * (e.g. CS301)")
            name    = c2.text_input("Course Name *")
            dept_k  = st.selectbox("Department *", list(d_opts.keys()))
            c3, c4  = st.columns(2)
            sem     = c3.selectbox("Semester *", list(range(1, 9)))
            credits = c4.number_input("Credits", min_value=1, max_value=6, value=3)
            if st.form_submit_button("Add Course", type="primary"):
                if code and name:
                    conn = get_conn()
                    try:
                        conn.execute("""
                            INSERT INTO courses(course_code,course_name,dept_id,semester,credits)
                            VALUES(?,?,?,?,?)
                        """, (code.upper(), name, d_opts[dept_k], sem, credits))
                        conn.commit()
                        st.success(f"✅ Course '{name}' added!")
                    except sqlite3.IntegrityError:
                        st.error("Course code already exists.")
                    conn.close()
                else:
                    st.error("Code and Name are required.")

    with tabs[2]:
        conn = get_conn()
        courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        conn.close()
        if not courses:
            st.info("No courses.")
        else:
            opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r for r in courses}
            sel  = st.selectbox("Select Course", list(opts.keys()))
            row  = opts[sel]
            with st.form("edit_course"):
                c1, c2 = st.columns(2)
                name    = c1.text_input("Course Name", value=row["course_name"])
                sem     = c2.selectbox("Semester", list(range(1, 9)), index=row["semester"] - 1)
                credits = st.number_input("Credits", min_value=1, max_value=6, value=int(row["credits"]))
                if st.form_submit_button("Update", type="primary"):
                    conn = get_conn()
                    conn.execute("UPDATE courses SET course_name=?,semester=?,credits=? WHERE course_id=?",
                                 (name, sem, credits, row["course_id"]))
                    conn.commit(); conn.close()
                    st.success("✅ Updated!")
                    st.rerun()

    with tabs[3]:
        conn = get_conn()
        courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        faculty = conn.execute("""
            SELECT f.faculty_id, u.full_name, d.dept_code
            FROM faculty f JOIN users u ON u.user_id=f.user_id
            JOIN departments d ON d.dept_id=f.dept_id
            WHERE u.is_active=1 ORDER BY u.full_name
        """).fetchall()
        conn.close()
        if not courses or not faculty:
            st.info("Need at least one course and one active faculty member.")
        else:
            c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                      for r in courses}
            f_opts = {f"[{r['faculty_id']}] {r['full_name']} ({r['dept_code']})": r["faculty_id"]
                      for r in faculty}
            c_sel = st.selectbox("Course", list(c_opts.keys()))
            f_sel = st.selectbox("Assign Faculty", list(f_opts.keys()))
            if st.button("Assign", type="primary"):
                conn = get_conn()
                conn.execute("UPDATE courses SET faculty_id=? WHERE course_id=?",
                             (f_opts[f_sel], c_opts[c_sel]))
                conn.commit(); conn.close()
                st.success("✅ Faculty assigned!")
                st.rerun()

# ─────────────────────────────────────────────────────────────────
# ENROLLMENTS
# ─────────────────────────────────────────────────────────────────
def enrollments_page():
    page_header("Enrollment Management", "📋")
    tabs = st.tabs(["By Student", "By Course", "➕ Enroll", "❌ Remove"])

    with tabs[0]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name
            FROM students s JOIN users u ON u.user_id=s.user_id WHERE u.is_active=1
            ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if students:
            s_opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r["student_id"]
                      for r in students}
            sel = st.selectbox("Select Student", list(s_opts.keys()))
            conn = get_conn()
            rows = conn.execute("""
                SELECT c.course_code, c.course_name, c.semester, c.credits,
                       u.full_name AS faculty, e.enrolled_at
                FROM enrollments e JOIN courses c ON c.course_id=e.course_id
                LEFT JOIN faculty f ON f.faculty_id=c.faculty_id
                LEFT JOIN users u ON u.user_id=f.user_id
                WHERE e.student_id=?
            """, (s_opts[sel],)).fetchall()
            conn.close()
            if rows:
                st.dataframe(
                    [{"Code": r["course_code"], "Course": r["course_name"], "Sem": r["semester"],
                      "Credits": r["credits"], "Faculty": r["faculty"] or "—",
                      "Enrolled On": r["enrolled_at"][:10]} for r in rows],
                    use_container_width=True, hide_index=True
                )
            else:
                st.info("Not enrolled in any course.")

    with tabs[1]:
        conn = get_conn()
        courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        conn.close()
        if courses:
            c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                      for r in courses}
            sel = st.selectbox("Select Course", list(c_opts.keys()))
            conn = get_conn()
            rows = conn.execute("""
                SELECT s.roll_number, u.full_name, e.enrolled_at
                FROM enrollments e JOIN students s ON s.student_id=e.student_id
                JOIN users u ON u.user_id=s.user_id WHERE e.course_id=?
            """, (c_opts[sel],)).fetchall()
            conn.close()
            if rows:
                st.dataframe(
                    [{"Roll No": r["roll_number"], "Name": r["full_name"],
                      "Enrolled On": r["enrolled_at"][:10]} for r in rows],
                    use_container_width=True, hide_index=True
                )
            else:
                st.info("No students enrolled.")

    with tabs[2]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name
            FROM students s JOIN users u ON u.user_id=s.user_id WHERE u.is_active=1
            ORDER BY s.roll_number
        """).fetchall()
        courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        conn.close()
        if students and courses:
            s_opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r["student_id"]
                      for r in students}
            c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                      for r in courses}
            s_sel = st.selectbox("Student", list(s_opts.keys()), key="enr_stu")
            c_sel = st.selectbox("Course", list(c_opts.keys()), key="enr_crs")
            if st.button("Enroll", type="primary"):
                conn = get_conn()
                try:
                    conn.execute("INSERT INTO enrollments(student_id,course_id) VALUES(?,?)",
                                 (s_opts[s_sel], c_opts[c_sel]))
                    conn.commit()
                    st.success("✅ Enrolled!")
                except sqlite3.IntegrityError:
                    st.error("Already enrolled in this course.")
                conn.close()

    with tabs[3]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name
            FROM students s JOIN users u ON u.user_id=s.user_id WHERE u.is_active=1
            ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if students:
            s_opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r["student_id"]
                      for r in students}
            s_sel = st.selectbox("Student", list(s_opts.keys()), key="rem_stu")
            sid = s_opts[s_sel]
            conn = get_conn()
            enrolled = conn.execute("""
                SELECT c.course_id, c.course_code, c.course_name
                FROM enrollments e JOIN courses c ON c.course_id=e.course_id
                WHERE e.student_id=?
            """, (sid,)).fetchall()
            conn.close()
            if enrolled:
                c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                          for r in enrolled}
                c_sel = st.selectbox("Course to Remove", list(c_opts.keys()), key="rem_crs")
                if st.button("❌ Remove Enrollment", type="primary"):
                    conn = get_conn()
                    conn.execute("DELETE FROM enrollments WHERE student_id=? AND course_id=?",
                                 (sid, c_opts[c_sel]))
                    conn.commit(); conn.close()
                    st.success("Enrollment removed.")
                    st.rerun()
            else:
                st.info("No enrollments for this student.")

# ─────────────────────────────────────────────────────────────────
# ATTENDANCE
# ─────────────────────────────────────────────────────────────────
def attendance_page(is_faculty=False):
    page_header("Attendance", "📅")
    tabs = st.tabs(["📋 Mark Attendance", "🔍 View by Course & Date",
                    "📊 Student Summary", "🔴 Low Attendance"])

    with tabs[0]:
        conn = get_conn()
        if is_faculty:
            fac = conn.execute("SELECT faculty_id FROM faculty WHERE user_id=?",
                               (st.session_state.user_id,)).fetchone()
            fid = fac["faculty_id"] if fac else None
            courses = conn.execute("""
                SELECT course_id, course_code, course_name FROM courses
                WHERE faculty_id=? ORDER BY course_code
            """, (fid,)).fetchall() if fid else []
        else:
            courses = conn.execute(
                "SELECT course_id, course_code, course_name FROM courses ORDER BY course_code"
            ).fetchall()
        conn.close()

        if not courses:
            st.info("No courses available.")
        else:
            c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                      for r in courses}
            c_sel = st.selectbox("Course", list(c_opts.keys()))
            cid   = c_opts[c_sel]
            date  = st.date_input("Date", value=datetime.date.today())

            conn = get_conn()
            students = conn.execute("""
                SELECT s.student_id, s.roll_number, u.full_name
                FROM enrollments e JOIN students s ON s.student_id=e.student_id
                JOIN users u ON u.user_id=s.user_id
                WHERE e.course_id=? AND u.is_active=1 ORDER BY s.roll_number
            """, (cid,)).fetchall()
            conn.close()

            if not students:
                st.info("No students enrolled in this course.")
            else:
                st.markdown(f"**Marking attendance for {len(students)} students on {date}**")
                records = {}
                for s in students:
                    records[s["student_id"]] = st.radio(
                        f"[{s['roll_number']}] {s['full_name']}",
                        ["Present", "Absent", "Late"],
                        horizontal=True,
                        key=f"att_{s['student_id']}"
                    )
                if st.button("💾 Save Attendance", type="primary"):
                    conn = get_conn()
                    for sid, status in records.items():
                        conn.execute("""
                            INSERT OR REPLACE INTO attendance(student_id,course_id,date,status)
                            VALUES(?,?,?,?)
                        """, (sid, cid, str(date), status))
                    conn.commit(); conn.close()
                    st.success(f"✅ Attendance saved for {len(records)} students!")

    with tabs[1]:
        conn = get_conn()
        courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        conn.close()
        if courses:
            c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                      for r in courses}
            c_sel = st.selectbox("Course", list(c_opts.keys()), key="vatt_c")
            date2 = st.date_input("Date", value=datetime.date.today(), key="vatt_d")
            conn  = get_conn()
            rows  = conn.execute("""
                SELECT s.roll_number, u.full_name, a.status
                FROM attendance a JOIN students s ON s.student_id=a.student_id
                JOIN users u ON u.user_id=s.user_id
                WHERE a.course_id=? AND a.date=? ORDER BY s.roll_number
            """, (c_opts[c_sel], str(date2))).fetchall()
            conn.close()
            if rows:
                st.dataframe(
                    [{"Roll No": r["roll_number"], "Name": r["full_name"], "Status": r["status"]}
                     for r in rows],
                    use_container_width=True, hide_index=True
                )
                p = sum(1 for r in rows if r["status"] == "Present")
                st.metric("Present", f"{p}/{len(rows)} ({round(p/len(rows)*100,1)}%)")
            else:
                st.info("No records for this date.")

    with tabs[2]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name
            FROM students s JOIN users u ON u.user_id=s.user_id WHERE u.is_active=1
            ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if students:
            s_opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r["student_id"]
                      for r in students}
            s_sel = st.selectbox("Student", list(s_opts.keys()), key="vatt_s")
            conn  = get_conn()
            rows  = conn.execute("""
                SELECT c.course_code, c.course_name, COUNT(*) as total,
                       SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present,
                       SUM(CASE WHEN a.status='Absent' THEN 1 ELSE 0 END) as absent,
                       SUM(CASE WHEN a.status='Late' THEN 1 ELSE 0 END) as late
                FROM attendance a JOIN courses c ON c.course_id=a.course_id
                WHERE a.student_id=? GROUP BY a.course_id
            """, (s_opts[s_sel],)).fetchall()
            conn.close()
            if rows:
                data = []
                for r in rows:
                    pct = round((r["present"] / r["total"]) * 100, 1) if r["total"] else 0
                    data.append({"Code": r["course_code"], "Course": r["course_name"],
                                 "Total": r["total"], "Present": r["present"],
                                 "Absent": r["absent"], "Late": r["late"], "%": f"{pct}%",
                                 "Status": "✅ OK" if pct >= 75 else "⚠️ Low"})
                st.dataframe(data, use_container_width=True, hide_index=True)
            else:
                st.info("No attendance records.")

    with tabs[3]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT s.roll_number, u.full_name, c.course_code, c.course_name,
                   COUNT(*) as total,
                   SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present
            FROM attendance a
            JOIN students s ON s.student_id=a.student_id
            JOIN users u ON u.user_id=s.user_id
            JOIN courses c ON c.course_id=a.course_id
            GROUP BY a.student_id, a.course_id
            HAVING CAST(present AS REAL)/total*100 < 75 ORDER BY u.full_name
        """).fetchall()
        conn.close()
        if rows:
            st.warning(f"⚠️  {len(rows)} student-course combinations below 75%!")
            st.dataframe(
                [{"Roll": r["roll_number"], "Name": r["full_name"],
                  "Code": r["course_code"], "Course": r["course_name"],
                  "Present": r["present"], "Total": r["total"],
                  "%": f"{round(r['present']/r['total']*100,1)}%"} for r in rows],
                use_container_width=True, hide_index=True
            )
        else:
            st.success("🎉 No students below 75% attendance!")

# ─────────────────────────────────────────────────────────────────
# MARKS & GRADES
# ─────────────────────────────────────────────────────────────────
def marks_page(is_faculty=False):
    page_header("Marks & Grades", "📝")
    tabs = st.tabs(["➕ Enter Marks", "📋 View Marksheet"])

    with tabs[0]:
        conn = get_conn()
        if is_faculty:
            fac = conn.execute("SELECT faculty_id FROM faculty WHERE user_id=?",
                               (st.session_state.user_id,)).fetchone()
            fid = fac["faculty_id"] if fac else None
            courses = conn.execute("""
                SELECT course_id, course_code, course_name FROM courses
                WHERE faculty_id=? ORDER BY course_code
            """, (fid,)).fetchall() if fid else []
        else:
            courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        conn.close()

        if not courses:
            st.info("No courses available.")
        else:
            c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                      for r in courses}
            c_sel  = st.selectbox("Course", list(c_opts.keys()))
            cid    = c_opts[c_sel]
            exam   = st.selectbox("Exam Type", ["Internal1","Internal2","External","Assignment","Practical"])
            max_m  = st.number_input("Max Marks", min_value=1.0, value=100.0)

            conn = get_conn()
            students = conn.execute("""
                SELECT s.student_id, s.roll_number, u.full_name
                FROM enrollments e JOIN students s ON s.student_id=e.student_id
                JOIN users u ON u.user_id=s.user_id
                WHERE e.course_id=? AND u.is_active=1 ORDER BY s.roll_number
            """, (cid,)).fetchall()
            conn.close()

            if not students:
                st.info("No students enrolled.")
            else:
                marks_input = {}
                for s in students:
                    conn = get_conn()
                    existing = conn.execute("""
                        SELECT marks_obtained FROM marks
                        WHERE student_id=? AND course_id=? AND exam_type=?
                    """, (s["student_id"], cid, exam)).fetchone()
                    conn.close()
                    default_val = float(existing["marks_obtained"]) if existing else 0.0
                    marks_input[s["student_id"]] = st.number_input(
                        f"[{s['roll_number']}] {s['full_name']}",
                        min_value=0.0, max_value=float(max_m), value=default_val,
                        key=f"mark_{s['student_id']}"
                    )
                if st.button("💾 Save Marks", type="primary"):
                    conn = get_conn()
                    for sid, obtained in marks_input.items():
                        grade = compute_grade(obtained, max_m)
                        conn.execute("""
                            INSERT OR REPLACE INTO marks
                            (student_id,course_id,exam_type,marks_obtained,max_marks,grade)
                            VALUES(?,?,?,?,?,?)
                        """, (sid, cid, exam, obtained, max_m, grade))
                    conn.commit(); conn.close()
                    st.success(f"✅ Marks saved for {len(marks_input)} students!")

    with tabs[1]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name
            FROM students s JOIN users u ON u.user_id=s.user_id WHERE u.is_active=1
            ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if students:
            s_opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r["student_id"]
                      for r in students}
            s_sel = st.selectbox("Student", list(s_opts.keys()), key="mark_view")
            conn  = get_conn()
            rows  = conn.execute("""
                SELECT c.course_code, c.course_name, m.exam_type,
                       m.marks_obtained, m.max_marks, m.grade
                FROM marks m JOIN courses c ON c.course_id=m.course_id
                WHERE m.student_id=? ORDER BY c.course_code
            """, (s_opts[s_sel],)).fetchall()
            conn.close()
            if rows:
                st.dataframe(
                    [{"Code": r["course_code"], "Course": r["course_name"],
                      "Exam": r["exam_type"], "Obtained": r["marks_obtained"],
                      "Max": r["max_marks"], "Grade": r["grade"] or "—"} for r in rows],
                    use_container_width=True, hide_index=True
                )
            else:
                st.info("No marks available.")

# ─────────────────────────────────────────────────────────────────
# FEES
# ─────────────────────────────────────────────────────────────────
def fees_page():
    page_header("Fees Management", "💰")
    tabs = st.tabs(["📋 View Fees", "➕ Add Fee Record", "✅ Mark Paid"])

    with tabs[0]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name
            FROM students s JOIN users u ON u.user_id=s.user_id WHERE u.is_active=1
            ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if students:
            s_opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r["student_id"]
                      for r in students}
            s_sel = st.selectbox("Select Student", list(s_opts.keys()))
            conn  = get_conn()
            rows  = conn.execute("""
                SELECT fee_id, fee_type, amount, due_date, paid_date, status, receipt_no
                FROM fees WHERE student_id=?
            """, (s_opts[s_sel],)).fetchall()
            conn.close()
            if rows:
                st.dataframe(
                    [{"ID": r["fee_id"], "Type": r["fee_type"], "Amount": f"₹{r['amount']:,.0f}",
                      "Due": r["due_date"] or "—", "Paid": r["paid_date"] or "—",
                      "Status": r["status"], "Receipt": r["receipt_no"] or "—"} for r in rows],
                    use_container_width=True, hide_index=True
                )
                total = sum(r["amount"] for r in rows)
                paid  = sum(r["amount"] for r in rows if r["status"] == "Paid")
                c1, c2, c3 = st.columns(3)
                c1.metric("Total", f"₹{total:,.0f}")
                c2.metric("Paid", f"₹{paid:,.0f}")
                c3.metric("Pending", f"₹{total-paid:,.0f}")
            else:
                st.info("No fee records for this student.")

    with tabs[1]:
        conn = get_conn()
        students = conn.execute("""
            SELECT s.student_id, s.roll_number, u.full_name
            FROM students s JOIN users u ON u.user_id=s.user_id WHERE u.is_active=1
            ORDER BY s.roll_number
        """).fetchall()
        conn.close()
        if students:
            s_opts = {f"[{r['student_id']}] {r['roll_number']} — {r['full_name']}": r["student_id"]
                      for r in students}
            with st.form("add_fee"):
                s_sel    = st.selectbox("Student *", list(s_opts.keys()))
                fee_type = st.selectbox("Fee Type", ["Tuition Fee","Exam Fee","Library Fee",
                                                      "Lab Fee","Transport Fee","Hostel Fee","Other"])
                c1, c2   = st.columns(2)
                amount   = c1.number_input("Amount (₹) *", min_value=0.0, step=100.0)
                due_date = c2.date_input("Due Date", value=datetime.date.today())
                if st.form_submit_button("Add Fee Record", type="primary"):
                    conn = get_conn()
                    conn.execute("""
                        INSERT INTO fees(student_id,fee_type,amount,due_date)
                        VALUES(?,?,?,?)
                    """, (s_opts[s_sel], fee_type, amount, str(due_date)))
                    conn.commit(); conn.close()
                    st.success("✅ Fee record added!")

    with tabs[2]:
        conn = get_conn()
        pending = conn.execute("""
            SELECT f.fee_id, s.roll_number, u.full_name, f.fee_type, f.amount
            FROM fees f JOIN students s ON s.student_id=f.student_id
            JOIN users u ON u.user_id=s.user_id
            WHERE f.status='Pending' ORDER BY u.full_name
        """).fetchall()
        conn.close()
        if pending:
            opts = {f"[{r['fee_id']}] {r['roll_number']} — {r['full_name']} | {r['fee_type']} ₹{r['amount']:,.0f}": r["fee_id"]
                    for r in pending}
            sel = st.selectbox("Select Pending Fee", list(opts.keys()))
            receipt = st.text_input("Receipt Number")
            if st.button("✅ Mark as Paid", type="primary"):
                conn = get_conn()
                conn.execute("""
                    UPDATE fees SET status='Paid', paid_date=?, receipt_no=?
                    WHERE fee_id=?
                """, (str(datetime.date.today()), receipt or None, opts[sel]))
                conn.commit(); conn.close()
                st.success("✅ Fee marked as paid!")
                st.rerun()
        else:
            st.success("No pending fees! 🎉")

# ─────────────────────────────────────────────────────────────────
# TIMETABLE
# ─────────────────────────────────────────────────────────────────
def timetable_page(faculty_id=None):
    page_header("Timetable", "🕐")
    tabs = st.tabs(["📋 View", "➕ Add Entry"])

    with tabs[0]:
        conn = get_conn()
        if faculty_id:
            rows = conn.execute("""
                SELECT t.day_of_week, t.start_time, t.end_time,
                       c.course_code, c.course_name, t.room_no
                FROM timetable t JOIN courses c ON c.course_id=t.course_id
                WHERE c.faculty_id=?
                ORDER BY CASE t.day_of_week
                    WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
                    WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 ELSE 6 END, t.start_time
            """, (faculty_id,)).fetchall()
        else:
            d_opts  = dept_options()
            if d_opts:
                dept_sel = st.selectbox("Filter by Department", ["All"] + list(d_opts.keys()))
                sem_sel  = st.selectbox("Filter by Semester", ["All"] + [str(i) for i in range(1,9)])
                query = """
                    SELECT t.day_of_week, t.start_time, t.end_time,
                           c.course_code, c.course_name, t.room_no, d.dept_code
                    FROM timetable t JOIN courses c ON c.course_id=t.course_id
                    JOIN departments d ON d.dept_id=c.dept_id
                    WHERE 1=1
                """
                params = []
                if dept_sel != "All":
                    query += " AND c.dept_id=?"
                    params.append(d_opts[dept_sel])
                if sem_sel != "All":
                    query += " AND c.semester=?"
                    params.append(int(sem_sel))
                query += """ ORDER BY CASE t.day_of_week
                    WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
                    WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 ELSE 6 END, t.start_time"""
                rows = conn.execute(query, params).fetchall()
            else:
                rows = []
        conn.close()

        if rows:
            st.dataframe(
                [{"Day": r["day_of_week"], "Start": r["start_time"], "End": r["end_time"],
                  "Code": r["course_code"], "Course": r["course_name"],
                  "Room": r["room_no"] or "—"} for r in rows],
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No timetable entries found.")

    with tabs[1]:
        if st.session_state.role != "admin":
            st.info("Only admins can add timetable entries.")
            return
        conn = get_conn()
        courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        conn.close()
        if not courses:
            st.info("No courses to schedule.")
        else:
            c_opts = {f"[{r['course_id']}] {r['course_code']} — {r['course_name']}": r["course_id"]
                      for r in courses}
            with st.form("add_tt"):
                c_sel = st.selectbox("Course *", list(c_opts.keys()))
                day   = st.selectbox("Day *", ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"])
                c1, c2 = st.columns(2)
                start = c1.text_input("Start Time * (e.g. 09:00)")
                end   = c2.text_input("End Time * (e.g. 10:00)")
                room  = st.text_input("Room Number")
                if st.form_submit_button("Add Entry", type="primary"):
                    if start and end:
                        conn = get_conn()
                        cid = c_opts[c_sel]
                        course = conn.execute("SELECT dept_id,semester FROM courses WHERE course_id=?", (cid,)).fetchone()
                        conn.execute("""
                            INSERT INTO timetable(course_id,day_of_week,start_time,end_time,room_no,dept_id,semester)
                            VALUES(?,?,?,?,?,?,?)
                        """, (cid, day, start, end, room or None, course["dept_id"], course["semester"]))
                        conn.commit(); conn.close()
                        st.success("✅ Timetable entry added!")
                    else:
                        st.error("Start and End times are required.")

# ─────────────────────────────────────────────────────────────────
# NOTICES
# ─────────────────────────────────────────────────────────────────
def notices_page():
    page_header("Notice Board", "📢")
    tabs = st.tabs(["📋 View Notices", "➕ Post Notice"])

    with tabs[0]:
        conn = get_conn()
        role = st.session_state.role
        rows = conn.execute("""
            SELECT n.notice_id, n.title, n.content, u.full_name AS author,
                   n.target_role, n.posted_at
            FROM notices n LEFT JOIN users u ON u.user_id=n.posted_by
            WHERE n.target_role='all' OR n.target_role=?
            ORDER BY n.posted_at DESC
        """, (role,)).fetchall()
        conn.close()
        if rows:
            for r in rows:
                with st.expander(f"📌 {r['title']}  |  {r['posted_at'][:10]}  |  By {r['author'] or 'System'}"):
                    st.markdown(r["content"])
                    st.caption(f"Target: {r['target_role'].upper()}")
        else:
            st.info("No notices available.")

    with tabs[1]:
        if st.session_state.role not in ("admin", "faculty"):
            st.info("Only admin and faculty can post notices.")
            return
        with st.form("add_notice"):
            title   = st.text_input("Title *")
            content = st.text_area("Content *", height=150)
            target  = st.selectbox("Target Audience", ["all","student","faculty","admin"])
            if st.form_submit_button("📢 Post Notice", type="primary"):
                if title and content:
                    conn = get_conn()
                    conn.execute("""
                        INSERT INTO notices(title,content,posted_by,target_role)
                        VALUES(?,?,?,?)
                    """, (title, content, st.session_state.user_id, target))
                    conn.commit(); conn.close()
                    st.success("✅ Notice posted!")
                else:
                    st.error("Title and Content are required.")

# ─────────────────────────────────────────────────────────────────
# REPORTS
# ─────────────────────────────────────────────────────────────────
def reports_page():
    page_header("Reports & Analytics", "📈")
    tabs = st.tabs(["🎓 Student Summary", "📅 Attendance", "💰 Fee Collection"])

    with tabs[0]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT d.dept_name, d.dept_code, s.semester,
                   COUNT(DISTINCT s.student_id) as count
            FROM students s JOIN departments d ON d.dept_id=s.dept_id
            GROUP BY s.dept_id, s.semester ORDER BY d.dept_code, s.semester
        """).fetchall()
        conn.close()
        if rows:
            st.dataframe(
                [{"Department": r["dept_name"], "Code": r["dept_code"],
                  "Semester": r["semester"], "Students": r["count"]} for r in rows],
                use_container_width=True, hide_index=True
            )

    with tabs[1]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT c.course_code, c.course_name, d.dept_code,
                   COUNT(DISTINCT a.student_id) as students,
                   COUNT(*) as total_records,
                   ROUND(CAST(SUM(a.status='Present') AS REAL)/COUNT(*)*100,1) as avg_att
            FROM attendance a JOIN courses c ON c.course_id=a.course_id
            JOIN departments d ON d.dept_id=c.dept_id
            GROUP BY a.course_id ORDER BY avg_att
        """).fetchall()
        conn.close()
        if rows:
            st.dataframe(
                [{"Code": r["course_code"], "Course": r["course_name"],
                  "Dept": r["dept_code"], "Students": r["students"],
                  "Records": r["total_records"], "Avg %": f"{r['avg_att']}%"} for r in rows],
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No attendance data yet.")

    with tabs[2]:
        conn = get_conn()
        rows = conn.execute("""
            SELECT fee_type,
                   COUNT(*) as records,
                   SUM(amount) as total,
                   SUM(CASE WHEN status='Paid' THEN amount ELSE 0 END) as collected,
                   SUM(CASE WHEN status='Pending' THEN amount ELSE 0 END) as pending
            FROM fees GROUP BY fee_type ORDER BY total DESC
        """).fetchall()
        conn.close()
        if rows:
            st.dataframe(
                [{"Fee Type": r["fee_type"], "Records": r["records"],
                  "Total": f"₹{r['total']:,.0f}", "Collected": f"₹{r['collected']:,.0f}",
                  "Pending": f"₹{r['pending']:,.0f}"} for r in rows],
                use_container_width=True, hide_index=True
            )
            total_coll = sum(r["collected"] for r in rows)
            total_pend = sum(r["pending"] for r in rows)
            c1, c2 = st.columns(2)
            c1.metric("💚 Total Collected", f"₹{total_coll:,.0f}")
            c2.metric("🔴 Total Pending", f"₹{total_pend:,.0f}")
        else:
            st.info("No fee data yet.")

# ─────────────────────────────────────────────────────────────────
# STUDENT PORTAL PAGES
# ─────────────────────────────────────────────────────────────────
def student_my_courses():
    conn = get_conn()
    sid_row = conn.execute("SELECT student_id FROM students WHERE user_id=?",
                           (st.session_state.user_id,)).fetchone()
    if not sid_row:
        st.error("Student record not found."); conn.close(); return
    sid  = sid_row["student_id"]
    rows = conn.execute("""
        SELECT c.course_code, c.course_name, c.semester, c.credits,
               u.full_name AS faculty, e.enrolled_at
        FROM enrollments e JOIN courses c ON c.course_id=e.course_id
        LEFT JOIN faculty f ON f.faculty_id=c.faculty_id
        LEFT JOIN users u ON u.user_id=f.user_id
        WHERE e.student_id=?
    """, (sid,)).fetchall()
    conn.close()
    page_header("My Enrollments", "📋")
    if rows:
        st.dataframe(
            [{"Code": r["course_code"], "Course": r["course_name"], "Sem": r["semester"],
              "Credits": r["credits"], "Faculty": r["faculty"] or "—",
              "Enrolled": r["enrolled_at"][:10]} for r in rows],
            use_container_width=True, hide_index=True
        )
    else:
        st.info("You are not enrolled in any course.")

def student_my_attendance():
    conn = get_conn()
    sid_row = conn.execute("SELECT student_id FROM students WHERE user_id=?",
                           (st.session_state.user_id,)).fetchone()
    conn.close()
    if not sid_row:
        st.error("Student record not found."); return
    sid = sid_row["student_id"]
    page_header("My Attendance", "📅")
    conn = get_conn()
    rows = conn.execute("""
        SELECT c.course_code, c.course_name, COUNT(*) as total,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present,
               SUM(CASE WHEN a.status='Absent' THEN 1 ELSE 0 END) as absent,
               SUM(CASE WHEN a.status='Late' THEN 1 ELSE 0 END) as late
        FROM attendance a JOIN courses c ON c.course_id=a.course_id
        WHERE a.student_id=? GROUP BY a.course_id
    """, (sid,)).fetchall()
    conn.close()
    if rows:
        data = []
        for r in rows:
            pct = round((r["present"] / r["total"]) * 100, 1) if r["total"] else 0
            data.append({"Code": r["course_code"], "Course": r["course_name"],
                         "Total": r["total"], "Present": r["present"],
                         "Absent": r["absent"], "Late": r["late"],
                         "%": f"{pct}%", "Status": "✅ OK" if pct >= 75 else "⚠️ Low"})
        st.dataframe(data, use_container_width=True, hide_index=True)
    else:
        st.info("No attendance records found.")

def student_my_marks():
    conn = get_conn()
    sid_row = conn.execute("SELECT student_id FROM students WHERE user_id=?",
                           (st.session_state.user_id,)).fetchone()
    conn.close()
    if not sid_row:
        st.error("Student record not found."); return
    sid = sid_row["student_id"]
    page_header("My Marks", "📝")
    conn = get_conn()
    rows = conn.execute("""
        SELECT c.course_code, c.course_name, m.exam_type,
               m.marks_obtained, m.max_marks, m.grade
        FROM marks m JOIN courses c ON c.course_id=m.course_id
        WHERE m.student_id=? ORDER BY c.course_code
    """, (sid,)).fetchall()
    conn.close()
    if rows:
        st.dataframe(
            [{"Code": r["course_code"], "Course": r["course_name"],
              "Exam": r["exam_type"], "Obtained": r["marks_obtained"],
              "Max": r["max_marks"], "Grade": r["grade"] or "—"} for r in rows],
            use_container_width=True, hide_index=True
        )
    else:
        st.info("No marks available yet.")

def student_my_fees():
    conn = get_conn()
    sid_row = conn.execute("SELECT student_id FROM students WHERE user_id=?",
                           (st.session_state.user_id,)).fetchone()
    conn.close()
    if not sid_row:
        st.error("Student record not found."); return
    sid = sid_row["student_id"]
    page_header("My Fees", "💰")
    conn = get_conn()
    rows = conn.execute("""
        SELECT fee_type, amount, due_date, paid_date, status, receipt_no
        FROM fees WHERE student_id=?
    """, (sid,)).fetchall()
    conn.close()
    if rows:
        st.dataframe(
            [{"Type": r["fee_type"], "Amount": f"₹{r['amount']:,.0f}",
              "Due": r["due_date"] or "—", "Paid On": r["paid_date"] or "—",
              "Status": r["status"], "Receipt": r["receipt_no"] or "—"} for r in rows],
            use_container_width=True, hide_index=True
        )
        pending = sum(r["amount"] for r in rows if r["status"] == "Pending")
        if pending:
            st.error(f"⚠️ Pending dues: **₹{pending:,.0f}**")
        else:
            st.success("✅ All fees paid!")
    else:
        st.info("No fee records.")

# ─────────────────────────────────────────────────────────────────
# FACULTY PORTAL — MY COURSES
# ─────────────────────────────────────────────────────────────────
def faculty_my_courses():
    conn = get_conn()
    fac = conn.execute("SELECT faculty_id FROM faculty WHERE user_id=?",
                       (st.session_state.user_id,)).fetchone()
    conn.close()
    if not fac:
        st.error("Faculty record not found."); return
    fid = fac["faculty_id"]
    conn = get_conn()
    rows = conn.execute("""
        SELECT c.course_id, c.course_code, c.course_name, c.semester,
               c.credits, d.dept_code,
               COUNT(e.enrollment_id) as enrolled
        FROM courses c JOIN departments d ON d.dept_id=c.dept_id
        LEFT JOIN enrollments e ON e.course_id=c.course_id
        WHERE c.faculty_id=? GROUP BY c.course_id
    """, (fid,)).fetchall()
    conn.close()
    page_header("My Courses", "📚")
    if rows:
        st.dataframe(
            [{"CID": r["course_id"], "Code": r["course_code"], "Course": r["course_name"],
              "Dept": r["dept_code"], "Sem": r["semester"], "Credits": r["credits"],
              "Enrolled": r["enrolled"]} for r in rows],
            use_container_width=True, hide_index=True
        )
    else:
        st.info("No courses assigned to you.")

# ─────────────────────────────────────────────────────────────────
# ROUTER
# ─────────────────────────────────────────────────────────────────
def main():
    if not st.session_state.get("logged_in"):
        login_page()
        return

    sidebar()
    role = st.session_state.role
    page = st.session_state.page

    # ── ADMIN ──────────────────────────────────────
    if role == "admin":
        if page == "Dashboard":      dashboard()
        elif page == "Departments":  departments_page()
        elif page == "Students":     students_page()
        elif page == "Faculty":      faculty_page()
        elif page == "Courses":      courses_page()
        elif page == "Enrollments":  enrollments_page()
        elif page == "Attendance":   attendance_page()
        elif page == "Marks & Grades": marks_page()
        elif page == "Fees":         fees_page()
        elif page == "Timetable":    timetable_page()
        elif page == "Notices":      notices_page()
        elif page == "Reports":      reports_page()

    # ── FACULTY ────────────────────────────────────
    elif role == "faculty":
        conn = get_conn()
        fac = conn.execute("SELECT faculty_id FROM faculty WHERE user_id=?",
                           (st.session_state.user_id,)).fetchone()
        conn.close()
        fid = fac["faculty_id"] if fac else None

        if page == "Dashboard":         dashboard()
        elif page == "My Courses":      faculty_my_courses()
        elif page == "Mark Attendance": attendance_page(is_faculty=True)
        elif page == "Enter Marks":     marks_page(is_faculty=True)
        elif page == "My Timetable":    timetable_page(faculty_id=fid)
        elif page == "Notices":         notices_page()

    # ── STUDENT ────────────────────────────────────
    elif role == "student":
        if page == "Dashboard":         dashboard()
        elif page == "My Enrollments":  student_my_courses()
        elif page == "My Attendance":   student_my_attendance()
        elif page == "My Marks":        student_my_marks()
        elif page == "My Fees":         student_my_fees()
        elif page == "Timetable":       timetable_page()
        elif page == "Notices":         notices_page()


if __name__ == "__main__":
    main()
