import streamlit as st
import pandas as pd
from datetime import datetime
from modules.database import (
    get_all_users, get_all_documents, get_activity_logs,
    get_processing_stats, delete_user, update_user_role
)


def render_admin_dashboard():
    st.markdown("## 🛡️ Admin Dashboard")

    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "👥 Users", "📄 Documents", "📋 Activity Logs"])

    with tab1:
        render_overview()

    with tab2:
        render_user_management()

    with tab3:
        render_documents_table()

    with tab4:
        render_activity_logs()


def render_overview():
    stats = get_processing_stats()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📄 Total Documents", stats["total_docs"])
    col2.metric("👥 Total Users", stats["total_users"])
    col3.metric("⚙️ Total Actions", stats["total_actions"])
    col4.metric("📋 Activity Logs", stats["total_logs"])

    st.markdown("---")

    if stats.get("by_type"):
        st.markdown("### 📂 Documents by Type")
        df_type = pd.DataFrame(stats["by_type"])
        df_type.columns = ["Document Type", "Count"]
        st.bar_chart(df_type.set_index("Document Type"))

    if stats.get("by_action"):
        st.markdown("### ⚙️ Processing Actions")
        df_actions = pd.DataFrame(stats["by_action"])
        df_actions.columns = ["Action", "Count"]
        st.dataframe(df_actions, use_container_width=True)

    st.markdown("### 📅 Server Time")
    st.info(f"Current server time: **{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}**")


def render_user_management():
    st.markdown("### 👥 User Management")
    users = get_all_users()

    if not users:
        st.info("No users found.")
        return

    df = pd.DataFrame(users)
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M")
    df["last_login"] = pd.to_datetime(df["last_login"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M")
    df = df.fillna("Never")

    st.dataframe(df[["id", "username", "role", "email", "created_at", "last_login"]],
                 use_container_width=True)

    st.markdown("### ✏️ Manage User")
    user_ids = [u["id"] for u in users]
    usernames = {u["id"]: u["username"] for u in users}
    roles = {u["id"]: u["role"] for u in users}

    non_admin_users = [u for u in users if u["username"] != "admin"]
    if non_admin_users:
        selected_id = st.selectbox(
            "Select user:",
            options=[u["id"] for u in non_admin_users],
            format_func=lambda x: f"{usernames.get(x, x)} ({roles.get(x, '')})"
        )

        col1, col2 = st.columns(2)
        with col1:
            new_role = st.selectbox("Change role:", ["user", "admin"])
            if st.button("💾 Update Role", use_container_width=True):
                update_user_role(selected_id, new_role)
                st.success(f"Role updated to '{new_role}'.")
                st.rerun()

        with col2:
            st.warning("⚠️ Deletion is permanent!")
            if st.button("🗑️ Delete User", type="secondary", use_container_width=True):
                confirm = st.session_state.get("confirm_delete", False)
                if not confirm:
                    st.session_state.confirm_delete = True
                    st.warning("Click again to confirm deletion.")
                else:
                    delete_user(selected_id)
                    st.session_state.confirm_delete = False
                    st.success("User deleted.")
                    st.rerun()
    else:
        st.info("Only the admin account exists. Register more users to manage them here.")


def render_documents_table():
    st.markdown("### 📄 Uploaded Documents")
    docs = get_all_documents()

    if not docs:
        st.info("No documents have been uploaded yet.")
        return

    df = pd.DataFrame(docs)
    df["upload_time"] = pd.to_datetime(df["upload_time"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M")
    df["file_size"] = df["file_size"].apply(lambda x: f"{x/1024:.1f} KB" if x else "N/A")
    df = df.fillna("Unknown")

    cols_to_show = ["id", "filename", "username", "doc_type", "page_count", "file_size", "status", "upload_time"]
    existing_cols = [c for c in cols_to_show if c in df.columns]
    st.dataframe(df[existing_cols], use_container_width=True)

    st.download_button(
        "⬇️ Export as CSV",
        data=df.to_csv(index=False),
        file_name="documents_report.csv",
        mime="text/csv",
        use_container_width=True
    )


def render_activity_logs():
    st.markdown("### 📋 Activity Logs")

    col1, col2 = st.columns([3, 1])
    with col1:
        filter_action = st.text_input("Filter by action:", placeholder="e.g. upload, login")
    with col2:
        limit = st.selectbox("Show last", [50, 100, 200, 500], index=1)

    logs = get_activity_logs(limit=limit)

    if not logs:
        st.info("No activity logs yet.")
        return

    if filter_action:
        logs = [l for l in logs if filter_action.lower() in l.get("action", "").lower()]

    df = pd.DataFrame(logs)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
    df = df.fillna("")

    if "id" in df.columns:
        df = df.drop(columns=["id"])

    st.dataframe(df, use_container_width=True)

    st.download_button(
        "⬇️ Export Logs as CSV",
        data=df.to_csv(index=False),
        file_name="activity_logs.csv",
        mime="text/csv",
        use_container_width=True
    )
