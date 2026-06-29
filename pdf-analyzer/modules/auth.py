import hashlib
import streamlit as st
from datetime import datetime
from modules.database import get_connection, log_activity, init_db


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def login(username: str, password: str):
    init_db()
    conn = get_connection()
    pw_hash = hash_password(password)
    row = conn.execute(
        "SELECT id, username, role FROM users WHERE username=? AND password_hash=?",
        (username, pw_hash)
    ).fetchone()
    if row:
        conn.execute("UPDATE users SET last_login=? WHERE id=?", (datetime.now().isoformat(), row["id"]))
        conn.commit()
    conn.close()
    return dict(row) if row else None


def register(username: str, password: str, email: str = ""):
    init_db()
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    conn = get_connection()
    existing = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
    if existing:
        conn.close()
        return False, "Username already exists."
    conn.execute(
        "INSERT INTO users (username, password_hash, role, email, created_at) VALUES (?,?,?,?,?)",
        (username, hash_password(password), "user", email, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return True, "Account created successfully."


def change_password(user_id: int, old_password: str, new_password: str):
    conn = get_connection()
    row = conn.execute("SELECT password_hash FROM users WHERE id=?", (user_id,)).fetchone()
    if not row or row["password_hash"] != hash_password(old_password):
        conn.close()
        return False, "Current password is incorrect."
    if len(new_password) < 6:
        conn.close()
        return False, "New password must be at least 6 characters."
    conn.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(new_password), user_id))
    conn.commit()
    conn.close()
    return True, "Password changed successfully."


def render_login_page():
    st.markdown("## 🔐 Sign In")
    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Sign In", use_container_width=True, type="primary")
            if submitted:
                if not username or not password:
                    st.error("Please enter username and password.")
                else:
                    user = login(username, password)
                    if user:
                        st.session_state.user = user
                        st.session_state.authenticated = True
                        log_activity(user["id"], user["username"], "login", "User logged in")
                        st.success(f"Welcome back, **{user['username']}**!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")
        st.info("**Demo credentials:** admin / admin123")

    with tab2:
        with st.form("register_form"):
            new_username = st.text_input("Username", placeholder="Choose a username", key="reg_user")
            new_email = st.text_input("Email (optional)", placeholder="your@email.com", key="reg_email")
            new_password = st.text_input("Password", type="password", placeholder="Min 6 characters", key="reg_pw")
            confirm_password = st.text_input("Confirm Password", type="password", placeholder="Repeat password", key="reg_pw2")
            submitted = st.form_submit_button("Create Account", use_container_width=True, type="primary")
            if submitted:
                if new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    ok, msg = register(new_username, new_password, new_email)
                    if ok:
                        st.success(msg + " You can now log in.")
                    else:
                        st.error(msg)


def logout():
    if "user" in st.session_state:
        log_activity(
            st.session_state.user["id"],
            st.session_state.user["username"],
            "logout", "User logged out"
        )
    for key in ["user", "authenticated", "current_doc", "current_text", "chat_history"]:
        st.session_state.pop(key, None)
    st.rerun()


def require_admin():
    return st.session_state.get("user", {}).get("role") == "admin"
