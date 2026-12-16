import streamlit as st
import pandas as pd
import sqlite3
import hashlib
import matplotlib.pyplot as plt
from datetime import date
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

# =====================================================
# 1. PAGE CONFIGURATION + THEME
# =====================================================
st.set_page_config(page_title="Personal Expense Budget Advisor", page_icon="💰", layout="wide", initial_sidebar_state="expanded")
DB_NAME = "expenses.db"

st.markdown("""
<style>
/* Main workspace: clean white */
.stApp { background: #ffffff; }
[data-testid="stAppViewContainer"] { background: #ffffff; }
.main .block-container {
    max-width: 1500px;
    padding-top: 1.6rem;
    padding-bottom: 3rem;
}

/* Purple left navigation */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #7257bd 0%, #59419f 100%);
    border-right: 1px solid #e7e0fa;
}
[data-testid="stSidebar"] > div:first-child { background: transparent; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stCaption {
    color: #ffffff !important;
}
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.25); }

/* Sidebar navigation items */
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 8px;
}
[data-testid="stSidebar"] [role="radiogroup"] label {
    background: rgba(255,255,255,.12);
    border: 1px solid rgba(255,255,255,.18);
    border-radius: 11px;
    padding: 10px 12px;
    color: #ffffff !important;
    transition: background .15s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(255,255,255,.23);
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: #ffffff;
    border-color: #ffffff;
    color: #59419f !important;
    font-weight: 750;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) * {
    color: #59419f !important;
}

/* Sidebar inputs */
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    border-radius: 9px;
}

/* Main page typography and cards */
h1, h2, h3 { color: #30264b; }
[data-testid="stMetric"] {
    background: #fbfaff;
    border: 1px solid #ebe6fa;
    padding: 17px 18px;
    border-radius: 15px;
    box-shadow: 0 3px 14px rgba(69,48,120,.05);
}
[data-testid="stMetricLabel"] { color: #756b91; font-weight: 600; }
[data-testid="stMetricValue"] { color: #5b49a5; font-weight: 800; }

div.stButton > button,
div.stDownloadButton > button,
div[data-testid="stFormSubmitButton"] > button {
    background: #6b58bd;
    color: white;
    border: 0;
    border-radius: 10px;
    font-weight: 650;
}
div.stButton > button:hover,
div.stDownloadButton > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    background: #55439f;
    color: white;
}
[data-testid="stDataFrame"] { border: 1px solid #ebe6fa; border-radius: 12px; }
[data-testid="stAlert"] { border-radius: 12px; }
hr { border-color: #e9e3f7; }

/* Keep the app usable on narrower screens */
@media (max-width: 700px) {
    .main .block-container { padding-left: 1rem; padding-right: 1rem; }
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# 2. DATABASE FUNCTIONS (same existing SQLite database)
# =====================================================
def get_connection():
    return sqlite3.connect(DB_NAME)


def create_tables():
    with get_connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT, category TEXT, amount REAL,
            description TEXT, unique_key TEXT UNIQUE
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS savings_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            goal_name TEXT, target_amount REAL, saved_amount REAL,
            monthly_saving REAL, updated_at TEXT
        )""")


def make_key(row):
    value = f"{row['date']}{row['category']}{row['amount']}{row['description']}"
    return hashlib.sha256(value.encode()).hexdigest()


def save_expenses(data):
    added = updated = 0
    with get_connection() as conn:
        for _, row in data.iterrows():
            desc = str(row.get("description", "")).strip()
            existing = conn.execute(
                "SELECT id, description FROM expenses WHERE date=? AND category=? AND amount=? LIMIT 1",
                (str(row["date"]), str(row["category"]), float(row["amount"]))
            ).fetchone()
            if existing:
                # A missing CSV description must never erase an existing description.
                if desc and desc != "No description provided":
                    conn.execute("UPDATE expenses SET description=? WHERE id=?", (desc, existing[0]))
                    updated += 1
            else:
                if not desc:
                    desc = "No description provided"
                row_for_key = row.copy()
                row_for_key["description"] = desc
                cur = conn.execute(
                    "INSERT OR IGNORE INTO expenses (date,category,amount,description,unique_key) VALUES (?,?,?,?,?)",
                    (str(row["date"]), str(row["category"]), float(row["amount"]), desc, make_key(row_for_key))
                )
                added += cur.rowcount
    return added, updated


def get_saved_expenses():
    with get_connection() as conn:
        return pd.read_sql_query("""SELECT id, date, category, amount,
            COALESCE(NULLIF(TRIM(description), ''), 'No description provided') AS description
            FROM expenses ORDER BY date DESC, id DESC""", conn)


def get_goal():
    with get_connection() as conn:
        return conn.execute("SELECT goal_name,target_amount,saved_amount,monthly_saving FROM savings_goals ORDER BY id DESC LIMIT 1").fetchone()


def save_goal(name, target, saved, monthly):
    with get_connection() as conn:
        conn.execute("DELETE FROM savings_goals")
        conn.execute("INSERT INTO savings_goals (goal_name,target_amount,saved_amount,monthly_saving,updated_at) VALUES (?,?,?,?,?)",
                     (name, target, saved, monthly, str(date.today())))


def clean_data(data):
    data = data.copy()
    data.columns = data.columns.astype(str).str.strip().str.lower()
    for col in ["date", "category", "amount"]:
        if col not in data.columns:
            raise ValueError("CSV must contain Date, Category and Amount columns.")
    if "description" not in data.columns:
        data["description"] = ""
    data["date"] = pd.to_datetime(data["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    data["amount"] = pd.to_numeric(data["amount"], errors="coerce")
    data["category"] = data["category"].fillna("Other").astype(str).str.strip()
    data["description"] = data["description"].fillna("").astype(str).str.strip()
    data.loc[data["description"] == "", "description"] = "No description provided"
    data = data.dropna(subset=["date", "amount"])
    data = data[data["amount"] > 0]
    return data[["date", "category", "amount", "description"]].copy()

create_tables()

# =====================================================
# 3. COMMON DATA + SIDEBAR NAVIGATION
# =====================================================
st.sidebar.markdown("# 💜 Expense Advisor")
st.sidebar.caption("YOUR PERSONAL FINANCE SPACE")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "NAVIGATION",
    ["🏠 Dashboard", "➕ Add Expense", "📊 Expense Analysis", "📋 Expense History", "🎯 Savings Goals", "🔮 Expense Prediction"],
    label_visibility="visible"
)
st.sidebar.markdown("---")
budget = st.sidebar.number_input("Monthly Budget (₹)", min_value=100, value=15000, step=500)
st.sidebar.info("Version 3.0 | Python • Streamlit • Machine Learning • SQLite")
st.sidebar.caption("Choose a section above to navigate without scrolling through the whole app.")

st.markdown("""
<div style="background:linear-gradient(115deg,#55449f 0%,#9283dc 100%);padding:25px 29px;border-radius:19px;margin-bottom:22px;box-shadow:0 8px 24px rgba(81,65,165,.15)">
 <div style="color:#eeeaff;font-size:12px;font-weight:700;letter-spacing:1.5px">PERSONAL FINANCE • SMART BUDGETING</div>
 <div style="color:white;font-size:30px;font-weight:800;margin-top:6px">Personal Expense Budget Advisor</div>
 <div style="color:#f4f1ff;font-size:14px;margin-top:6px">Understand your spending, plan your budget, and build better saving habits.</div>
</div>
""", unsafe_allow_html=True)

saved_all = get_saved_expenses()
if not saved_all.empty:
    df = clean_data(saved_all.drop(columns=["id"]))
else:
    df = pd.DataFrame(columns=["date", "category", "amount", "description"])
if not df.empty:
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M").astype(str)
    months = sorted(df["month"].unique())
    selected_month = st.sidebar.selectbox("Analysis month", months, index=len(months)-1)
    monthly_data = df[df["month"] == selected_month].copy()
    total_expense = float(monthly_data["amount"].sum())
    remaining = budget - total_expense
    usage = total_expense / budget if budget else 0
    category_data = monthly_data.groupby("category")["amount"].sum().sort_values(ascending=False)
    monthly_totals = df.groupby("month")["amount"].sum().sort_index()
else:
    months, selected_month = [], None
    monthly_data = df.copy()
    total_expense = remaining = usage = 0
    category_data = pd.Series(dtype=float)
    monthly_totals = pd.Series(dtype=float)

# =====================================================
# 4. DASHBOARD
# =====================================================
if page == "🏠 Dashboard":
    st.title("🏠 Dashboard")
    st.caption("Your monthly financial overview at a glance.")
    if df.empty:
        st.info("No expenses saved yet. Open **Add Expense** or **Expense History** to add or upload your first records.")
    else:
        st.caption(f"Showing summary for {selected_month}")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Monthly Budget", f"₹{budget:,.0f}")
        c2.metric("Total Spending", f"₹{total_expense:,.0f}")
        c3.metric("Remaining Budget", f"₹{remaining:,.0f}")
        c4.metric("Transactions", len(monthly_data))
        st.subheader("Budget utilisation")
        st.progress(min(max(usage, 0), 1))
        st.write(f"You have used **{usage*100:.1f}%** of your monthly budget.")
        if remaining < 0:
            st.error("You have exceeded your monthly budget!")
        elif usage >= .8:
            st.warning("You are close to your budget limit.")
        else:
            st.success("Your spending is within your budget.")
        left, right = st.columns(2)
        with left:
            st.subheader("Category-wise spending")
            if not category_data.empty:
                fig, ax = plt.subplots()
                category_data.plot(kind="bar", ax=ax, color="#8b7bd1")
                ax.set_ylabel("Amount (₹)")
                ax.set_xlabel("")
                plt.xticks(rotation=25, ha="right")
                st.pyplot(fig, use_container_width=True)
                plt.close(fig)
            else:
                st.info("No category data for this month.")
        with right:
            st.subheader("Recent expenses")
            recent = monthly_data.sort_values("date", ascending=False).head(6).copy()
            recent["date"] = recent["date"].dt.strftime("%Y-%m-%d")
            st.dataframe(recent[["date", "category", "amount", "description"]], use_container_width=True, hide_index=True)
        if total_expense > 0:
            highest = category_data.idxmax()
            pct = category_data.max() / total_expense * 100
            st.info(f"💡 Your highest spending category is **{highest}** ({pct:.1f}% of this month's expenses).")

# =====================================================
# 5. ADD EXPENSE
# =====================================================
elif page == "➕ Add Expense":
    st.title("➕ Add a new expense")
    st.caption("Record a transaction. A description is required so your history stays meaningful.")
    with st.form("add_expense_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            expense_date = st.date_input("Date", value=date.today())
            category = st.selectbox("Category", ["Food", "Travel", "Shopping", "Bills", "Health", "Education", "Entertainment", "Other"])
        with c2:
            amount = st.number_input("Amount (₹)", min_value=1.0, value=100.0, step=1.0)
            description = st.text_input("Description", placeholder="e.g. Lunch at restaurant, bus ticket")
        submitted = st.form_submit_button("💾 Save Expense", use_container_width=True)
    if submitted:
        if not description.strip():
            st.error("Please enter a description before saving.")
        else:
            new_row = pd.DataFrame([{"date": str(expense_date), "category": category, "amount": amount, "description": description.strip()}])
            added, updated = save_expenses(new_row)
            st.success("Expense saved successfully!")
            st.rerun()
    st.markdown("---")
    st.subheader("Quick tip")
    st.write("Use a short, clear description so you can identify the transaction later in Expense History.")

# =====================================================
# 6. EXPENSE ANALYSIS
# =====================================================
elif page == "📊 Expense Analysis":
    st.title("📊 Expense Analysis")
    st.caption("Category analysis, month-to-month comparison, trends and machine-learning insights.")
    if df.empty:
        st.info("Add or upload expenses to see your analysis.")
    else:
        st.subheader(f"Category-wise spending — {selected_month}")
        if not category_data.empty:
            a, b = st.columns(2)
            with a:
                fig, ax = plt.subplots()
                category_data.plot(kind="bar", ax=ax, color="#8b7bd1")
                ax.set_ylabel("Amount (₹)")
                ax.set_xlabel("")
                plt.xticks(rotation=25, ha="right")
                st.pyplot(fig, use_container_width=True)
                plt.close(fig)
            with b:
                fig, ax = plt.subplots()
                category_data.plot(kind="pie", autopct="%1.1f%%", ax=ax, colors=["#8170c8", "#b5a9e8", "#d6cff2", "#9c8bd8", "#c7bce9", "#eeeafd"])
                ax.set_ylabel("")
                st.pyplot(fig, use_container_width=True)
                plt.close(fig)
        st.divider()
        st.subheader("📅 Monthly spending comparison")
        if len(monthly_totals) >= 2:
            comp = monthly_totals.rename_axis("Month").reset_index(name="Total Expenses")
            st.dataframe(comp, use_container_width=True, hide_index=True)
            previous, latest = float(monthly_totals.iloc[-2]), float(monthly_totals.iloc[-1])
            change = ((latest-previous)/previous*100) if previous else 0
            x1, x2, x3 = st.columns(3)
            x1.metric("Previous Month", f"₹{previous:,.0f}")
            x2.metric("Latest Month", f"₹{latest:,.0f}")
            x3.metric("Spending Change", f"{change:+.1f}%")
            if latest > previous:
                st.warning("Your spending increased compared with the previous month.")
            elif latest < previous:
                st.success("Your spending decreased compared with the previous month.")
            else:
                st.info("Your spending remained the same.")
            fig, ax = plt.subplots()
            monthly_totals.plot(kind="line", marker="o", ax=ax, color="#7563bd")
            ax.set_ylabel("Expenses (₹)")
            ax.set_xlabel("Month")
            plt.xticks(rotation=35, ha="right")
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
        else:
            st.info("At least two different months are needed for monthly comparison and trend analysis.")
        st.divider()
        st.subheader("🛍️ Category-wise monthly comparison")
        if len(months) >= 2:
            pivot = df.pivot_table(index="month", columns="category", values="amount", aggfunc="sum", fill_value=0)
            st.dataframe(pivot, use_container_width=True)
            fig, ax = plt.subplots()
            pivot.plot(kind="bar", ax=ax)
            ax.set_ylabel("Amount (₹)")
            plt.xticks(rotation=35, ha="right")
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
        else:
            st.info("At least two months are needed for category comparison.")
        st.divider()
        st.subheader("🧠 Smart financial insights")
        if total_expense > 0:
            high_cat = category_data.idxmax()
            high_pct = category_data.max()/total_expense*100
            st.info(f"Your highest spending category is **{high_cat}**, accounting for **{high_pct:.1f}%** of expenses.")
            if remaining < 0:
                st.warning("You exceeded your budget. Review non-essential spending.")
            elif usage >= .8:
                st.warning("You have used most of your budget. Monitor remaining expenses.")
            else:
                st.success("You are within your budget. Keep monitoring your spending.")
            if high_pct > 50:
                st.write(f"💡 More than half your expenses are in {high_cat}. Review this category if you want to reduce spending.")
        st.divider()
        st.subheader("❤️ Budget health score")
        if usage <= .5: score_base = 70
        elif usage <= .7: score_base = 60
        elif usage <= .9: score_base = 45
        elif usage <= 1: score_base = 30
        else: score_base = 10
        largest_share = category_data.max()/total_expense if total_expense > 0 else 0
        health_score = min(100, max(0, int(score_base + 30*(1-largest_share))))
        st.metric("Budget Health Score", f"{health_score}/100")
        st.caption("Illustrative project score, not a validated measure of financial health.")
        if health_score >= 75: st.success("Your spending pattern looks balanced.")
        elif health_score >= 50: st.warning("Try to manage your larger expenses.")
        else: st.error("Review your spending and budget carefully.")
        st.divider()
        st.subheader("🤖 Unusual expense detection")
        if len(monthly_data) >= 5:
            model = IsolationForest(n_estimators=100, contamination=0.15, random_state=42)
            predictions = model.fit_predict(monthly_data[["amount"]])
            unusual_data = monthly_data.copy()
            unusual_data["Status"] = ["Normal" if p == 1 else "Unusual Expense" for p in predictions]
            unusual = unusual_data[unusual_data["Status"] == "Unusual Expense"].copy()
            if not unusual.empty:
                st.warning("Some expenses were flagged for review.")
                unusual["date"] = unusual["date"].dt.strftime("%Y-%m-%d")
                st.dataframe(unusual[["date", "category", "amount", "description", "Status"]], use_container_width=True, hide_index=True)
            else:
                st.success("No unusual expenses detected.")
            st.caption("These flags are suggestions for review, not proof of fraud.")
        else:
            st.info("At least 5 transactions in the selected month are required for this analysis.")

# =====================================================
# 7. EXPENSE HISTORY + CSV + EDITING + DATABASE
# =====================================================
elif page == "📋 Expense History":
    st.title("📋 Expense History")
    st.caption("Upload a CSV, review saved transactions, edit descriptions, and download your records.")
    uploaded_file = st.file_uploader("Upload monthly_expenses.csv", type=["csv"], key="history_csv_upload")
    if uploaded_file is not None:
        try:
            upload_df = clean_data(pd.read_csv(uploaded_file))
            st.success(f"CSV loaded: {len(upload_df)} valid expense rows found.")
            st.dataframe(upload_df, use_container_width=True, hide_index=True)
            if st.button("💾 Save uploaded expenses to SQLite"):
                added, updated = save_expenses(upload_df)
                st.success(f"Saved! {added} new records added; {updated} existing records updated.")
                st.rerun()
        except Exception as exc:
            st.error(f"Upload error: {exc}")
    st.divider()
    latest_records = get_saved_expenses()
    if latest_records.empty:
        st.info("No expenses saved yet. Add an expense or upload a CSV.")
    else:
        st.subheader("Edit expense details")
        editable = latest_records.drop(columns=["id"]).copy()
        edited = st.data_editor(editable, use_container_width=True, num_rows="dynamic", key="saved_expense_editor")
        if st.button("Save Expense Changes"):
            try:
                cleaned = clean_data(edited)
                added, updated = save_expenses(cleaned)
                st.success(f"Changes saved. {added} new records added; {updated} existing records updated.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save changes: {exc}")
        st.divider()
        st.subheader("All SQLite database records")
        latest_records = get_saved_expenses()
        st.success(f"{len(latest_records)} expense records saved permanently.")
        display = latest_records.drop(columns=["id"])
        st.dataframe(display, use_container_width=True, hide_index=True)
        st.download_button("⬇️ Download all database records", display.to_csv(index=False).encode("utf-8"), file_name="all_saved_expenses.csv", mime="text/csv")
        if selected_month:
            month_export = df[df["month"] == selected_month].copy() if not df.empty else pd.DataFrame()
            if not month_export.empty:
                month_export["date"] = month_export["date"].dt.strftime("%Y-%m-%d")
                st.download_button("⬇️ Download selected month report", month_export.drop(columns=["month"], errors="ignore").to_csv(index=False).encode("utf-8"), file_name=f"expense_report_{selected_month}.csv", mime="text/csv")

# =====================================================
# 8. SAVINGS GOALS
# =====================================================
elif page == "🎯 Savings Goals":
    st.title("🎯 Savings Goal Tracker")
    st.caption("Set a savings target and track your progress.")
    previous_goal = get_goal()
    if previous_goal:
        default_name, default_target, default_saved, default_monthly = previous_goal
        default_target, default_saved, default_monthly = float(default_target), float(default_saved), float(default_monthly)
    else:
        default_name, default_target, default_saved, default_monthly = "My Dream Goal", 50000.0, 5000.0, 2000.0
    with st.form("savings_goal_form"):
        goal_name = st.text_input("Goal Name", value=default_name)
        c1, c2, c3 = st.columns(3)
        with c1: target = st.number_input("Target Amount (₹)", min_value=1.0, value=default_target)
        with c2: saved = st.number_input("Already Saved (₹)", min_value=0.0, value=default_saved)
        with c3: monthly = st.number_input("Monthly Savings (₹)", min_value=0.0, value=default_monthly)
        goal_submit = st.form_submit_button("Save My Goal", use_container_width=True)
    if goal_submit:
        if not goal_name.strip():
            st.error("Please enter a goal name.")
        else:
            save_goal(goal_name.strip(), target, saved, monthly)
            st.success("Savings goal saved!")
            st.rerun()
    remaining_goal = max(0, target-saved)
    progress = min(saved/target, 1) if target > 0 else 0
    st.subheader("Savings progress")
    st.progress(progress)
    c1, c2 = st.columns(2)
    c1.metric("Completed", f"{progress*100:.1f}%")
    c2.metric("Remaining", f"₹{remaining_goal:,.0f}")
    if monthly > 0 and remaining_goal > 0:
        months_needed = int(remaining_goal/monthly + 0.999)
        st.info(f"Estimated time to reach your goal: {months_needed} months.")
    elif remaining_goal == 0:
        st.success("Congratulations! Goal completed!")

# =====================================================
# 9. MONTHLY EXPENSE PREDICTION
# =====================================================
elif page == "🔮 Expense Prediction":
    st.title("🔮 Monthly Expense Prediction")
    st.caption("Use monthly spending history to estimate the next month's expenses.")
    st.write("Edit the sample values or upload your own CSV containing **Month** and **Amount** columns.")
    prediction_file = st.file_uploader("Upload prediction_history.csv", type=["csv"], key="prediction_upload")
    if "prediction_data" not in st.session_state:
        st.session_state["prediction_data"] = pd.DataFrame({"Month": ["September", "October", "November", "December"], "Amount": [5000, 6500, 7000, 8500]})
    if prediction_file is not None:
        try:
            history = pd.read_csv(prediction_file)
            history.columns = history.columns.astype(str).str.strip().str.lower()
            if not {"month", "amount"}.issubset(history.columns):
                raise ValueError("CSV must contain Month and Amount columns.")
            history = history[["month", "amount"]].copy()
            history.columns = ["Month", "Amount"]
            history["Amount"] = pd.to_numeric(history["Amount"], errors="coerce")
            history = history.dropna()
            if len(history) < 3:
                raise ValueError("Please provide at least 3 valid monthly records.")
            st.session_state["prediction_data"] = history.reset_index(drop=True)
            st.success("Prediction file uploaded successfully.")
        except Exception as exc:
            st.error(f"Prediction upload error: {exc}")
    edited_prediction = st.data_editor(st.session_state["prediction_data"], num_rows="dynamic", use_container_width=True, key="prediction_editor")
    if st.button("Update Prediction Data"):
        edited_prediction["Amount"] = pd.to_numeric(edited_prediction["Amount"], errors="coerce")
        edited_prediction = edited_prediction.dropna(subset=["Amount"])
        st.session_state["prediction_data"] = edited_prediction.reset_index(drop=True)
        st.success("Prediction data updated!")
        st.rerun()
    prediction_data = st.session_state["prediction_data"].copy()
    st.download_button("⬇️ Download prediction CSV", prediction_data.to_csv(index=False).encode("utf-8"), file_name="prediction_history.csv", mime="text/csv")
    prediction_data["Amount"] = pd.to_numeric(prediction_data["Amount"], errors="coerce")
    prediction_data = prediction_data.dropna(subset=["Amount"]).reset_index(drop=True)
    if len(prediction_data) >= 3:
        prediction_data["Month_Number"] = range(len(prediction_data))
        model = LinearRegression()
        model.fit(prediction_data[["Month_Number"]], prediction_data["Amount"])
        predicted = float(model.predict(pd.DataFrame({"Month_Number": [len(prediction_data)]}))[0])
        st.metric("Predicted Next Month Expense", f"₹{max(0, predicted):,.2f}")
        st.caption("This is a simple trend estimate, not a guaranteed forecast.")
        fig, ax = plt.subplots()
        ax.plot(prediction_data["Month"], prediction_data["Amount"], marker="o", label="Past spending")
        ax.set_ylabel("Amount (₹)")
        plt.xticks(rotation=30, ha="right")
        ax.legend()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    else:
        st.warning("At least 3 monthly records are needed for prediction.")

# =====================================================
# 10. FOOTER
# =====================================================
st.markdown("---")
st.caption("Personal Expense Budget Advisor 3.0 | Python | Streamlit | Machine Learning | SQLite")
