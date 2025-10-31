import streamlit as st
import sqlite3
import pandas as pd
import os
import shutil

# ========================================
# 1. DATABASE SETUP
# ========================================
DB_NAME = "users.db"
BACKUP_NAME = "users_backup.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL
        )
    ''')
    cur.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cur.fetchall()]
    if "phone" not in columns:
        cur.execute("ALTER TABLE users ADD COLUMN phone TEXT NOT NULL DEFAULT ''")
    conn.commit()
    conn.close()

def get_conn():
    return sqlite3.connect(DB_NAME)

# ========================================
# 2. CRUD OPERATIONS
# ========================================
def create_user(name, email, phone):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO users (name, email, phone) VALUES (?, ?, ?)", (name, email, phone))
        conn.commit()
        st.success(f"User **{name}** added!")
    except sqlite3.IntegrityError:
        st.error(f"Email **{email}** already exists!")
    finally:
        conn.close()

def read_users():
    conn = get_conn()
    df = pd.read_sql_query("SELECT id, name, email, phone FROM users", conn)
    conn.close()
    return df

def update_user(user_id, name, email, phone):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET name=?, email=?, phone=? WHERE id=?", (name, email, phone, user_id))
        if cur.rowcount:
            conn.commit()
            st.success(f"User ID **{user_id}** updated!")
        else:
            st.warning("No user found.")
    except sqlite3.IntegrityError:
        st.error(f"Email **{email}** already taken.")
    finally:
        conn.close()

def delete_user(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE id=?", (user_id,))
    if cur.rowcount:
        conn.commit()
        st.success(f"User ID **{user_id}** deleted!")
    else:
        st.warning("No user found.")
    conn.close()

# ========================================
# 3. DOWNLOAD FUNCTION
# ========================================
def get_db_download_link():
    if os.path.exists(DB_NAME):
        with open(DB_NAME, "rb") as f:
            return f.read()
    return None

# ========================================
# 4. UPLOAD & RESTORE FUNCTION
# ========================================
def restore_db(uploaded_file):
    if uploaded_file is not None:
        # Backup current DB
        if os.path.exists(DB_NAME):
            shutil.copy(DB_NAME, BACKUP_NAME)
        
        # Save uploaded file
        with open(DB_NAME, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        st.success("Database restored from uploaded file!")
        st.rerun()

# ========================================
# 5. STREAMLIT UI
# ========================================
st.set_page_config(page_title="CRUD + DB Sync", layout="wide")
st.title("User Management (Full DB Control)")

init_db()

tab_create, tab_read, tab_update, tab_delete = st.tabs(["Create", "Read", "Update", "Delete"])

# ---------- CREATE ----------
with tab_create:
    st.header("Add New User")
    with st.form("create_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Name")
        email = c1.text_input("Email")
        phone = c2.text_input("Phone")
        if st.form_submit_button("Add User"):
            if name and email and phone:
                create_user(name, email, phone)
            else:
                st.error("Fill all fields.")

# ---------- READ ----------
with tab_read:
    st.header("All Users")
    df = read_users()
    if df.empty:
        st.info("No users. Add one!")
    else:
        st.dataframe(df, use_container_width=True)

# ---------- UPDATE ----------
with tab_update:
    st.header("Update User")
    df = read_users()
    if not df.empty:
        user_id = st.selectbox("Select ID", df["id"], key="upd")
        user = df[df["id"] == user_id].iloc[0]
        with st.form("upd_form"):
            c1, c2 = st.columns(2)
            n = c1.text_input("Name", user["name"])
            e = c1.text_input("Email", user["email"])
            p = c2.text_input("Phone", user["phone"])
            if st.form_submit_button("Update"):
                update_user(user_id, n, e, p)

# ---------- DELETE ----------
with tab_delete:
    st.header("Delete User")
    df = read_users()
    if not df.empty:
        del_id = st.selectbox("Select ID", df["id"], key="del")
        if st.button("Delete", type="primary"):
            delete_user(del_id)
            st.rerun()

# ========================================
# 6. DOWNLOAD + UPLOAD DB
# ========================================
st.markdown("---")
st.subheader("Database Sync")

col1, col2 = st.columns(2)

with col1:
    st.markdown("**Download Current DB**")
    db_data = get_db_download_link()
    if db_data:
        st.download_button(
            label="Download users.db",
            data=db_data,
            file_name="users_downloaded.db",
            mime="application/octet-stream"
        )
    else:
        st.write("`users.db` not found.")

with col2:
    st.markdown("**Upload & Restore DB**")
    uploaded_file = st.file_uploader("Choose a .db file", type=["db", "sqlite", "sqlite3"])
    if uploaded_file is not None:
        if st.button("Restore from Upload"):
            restore_db(uploaded_file)

# Backup info
if os.path.exists(BACKUP_NAME):
    with st.expander("Backup Created"):
        st.write(f"Previous DB saved as `{BACKUP_NAME}`")

# ========================================
# 7. INFO
# ========================================
with st.expander("Help & Info"):
    st.markdown("""
    - **File:** `users.db` (in your project folder)
    - **Download:** Save current data
    - **Upload:** Replace with any `.db` file
    - **Open with:** DB Browser for SQLite
    """)