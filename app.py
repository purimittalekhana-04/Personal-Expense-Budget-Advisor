import streamlit as st
import pandas as pd
import sqlite3
import hashlib
import matplotlib.pyplot as plt

from datetime import date
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Personal Expense Budget Advisor",
    page_icon="💰",
    layout="wide"
)

DB_NAME = "expenses.db"


# ==========================================
# 2. DATABASE
# ==========================================

def get_connection():
    return sqlite3.connect(DB_NAME)


def create_tables():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            category TEXT,
            amount REAL,
            description TEXT,
            unique_key TEXT UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS savings_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            goal_name TEXT,
            target_amount REAL,
            saved_amount REAL,
            monthly_saving REAL,
            updated_at TEXT
        )
    """)

    conn.commit()
    conn.close()


create_tables()


# ==========================================
# 3. DATABASE OPERATIONS
# ==========================================

def make_key(row):

    value = (
        str(row["date"]) +
        str(row["category"]) +
        str(row["amount"]) +
        str(row["description"])
    )

    return hashlib.sha256(
        value.encode()
    ).hexdigest()


def save_expenses(data):

    conn = get_connection()
    cursor = conn.cursor()

    added = 0
    updated = 0

    for _, row in data.iterrows():

        existing = cursor.execute("""
            SELECT id FROM expenses
            WHERE date = ?
            AND category = ?
            AND amount = ?
            LIMIT 1
        """, (
            str(row["date"]),
            str(row["category"]),
            float(row["amount"])
        )).fetchone()

        if existing:

            cursor.execute("""
                UPDATE expenses
                SET description = ?
                WHERE id = ?
            """, (
                str(row["description"]),
                existing[0]
            ))

            updated += 1

        else:

            key = make_key(row)

            cursor.execute("""
                INSERT OR IGNORE INTO expenses
                (date, category, amount, description, unique_key)
                VALUES (?, ?, ?, ?, ?)
            """, (
                str(row["date"]),
                str(row["category"]),
                float(row["amount"]),
                str(row["description"]),
                key
            ))

            added += cursor.rowcount

    conn.commit()
    conn.close()

    return added, updated


def get_saved_expenses():

    conn = get_connection()

    data = pd.read_sql_query("""
        SELECT id, date, category, amount, description
        FROM expenses
        ORDER BY date DESC
    """, conn)

    conn.close()

    return data


# ==========================================
# 4. SAVINGS GOAL DATABASE
# ==========================================

def save_goal(name, target, saved, monthly):

    conn = get_connection()

    conn.execute("DELETE FROM savings_goals")

    conn.execute("""
        INSERT INTO savings_goals
        (goal_name, target_amount, saved_amount,
         monthly_saving, updated_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        name,
        target,
        saved,
        monthly,
        str(date.today())
    ))

    conn.commit()
    conn.close()


def get_goal():

    conn = get_connection()

    result = conn.execute("""
        SELECT goal_name, target_amount,
        saved_amount, monthly_saving
        FROM savings_goals
        ORDER BY id DESC
        LIMIT 1
    """).fetchone()

    conn.close()

    return result


# ==========================================
# 5. DATA CLEANING
# ==========================================

def clean_data(data):

    data = data.copy()

    data.columns = (
        data.columns.astype(str)
        .str.strip()
        .str.lower()
    )

    required = ["date", "category", "amount"]

    for column in required:

        if column not in data.columns:

            raise ValueError(
                "CSV must contain Date, Category and Amount."
            )

    if "description" not in data.columns:

        data["description"] = ""

    data["date"] = pd.to_datetime(
        data["date"],
        errors="coerce"
    ).dt.strftime("%Y-%m-%d")

    data["amount"] = pd.to_numeric(
        data["amount"],
        errors="coerce"
    )

    data["category"] = (
        data["category"]
        .fillna("Other")
        .astype(str)
    )

    data["description"] = (
        data["description"]
        .fillna("")
        .astype(str)
    )

    data = data.dropna(
        subset=["date", "amount"]
    )

    data = data[data["amount"] > 0]

    return data[
        ["date", "category", "amount", "description"]
    ].copy()


# ==========================================
# 6. HEADER AND SIDEBAR
# ==========================================

st.title("💰 Personal Expense Budget Advisor")

st.markdown(
    "### Your personal financial analysis and budgeting assistant"
)

st.sidebar.title("⚙️ Settings")

budget = st.sidebar.number_input(
    "Monthly Budget (₹)",
    min_value=100,
    value=15000,
    step=500
)

st.sidebar.markdown("---")

st.sidebar.info(
    "Version 2.0 | Python + Machine Learning + SQLite"
)


# ==========================================
# 7. UPLOAD EXPENSE CSV
# ==========================================

st.header("📂 Upload Expense Data")

uploaded_file = st.file_uploader(
    "Upload monthly_expenses.csv",
    type=["csv"],
    key="main_expense_upload"
)

if uploaded_file is not None:

    try:

        uploaded_data = pd.read_csv(uploaded_file)

        cleaned_data = clean_data(uploaded_data)

        st.session_state["expense_data"] = cleaned_data

        st.success("Expense data uploaded successfully!")

    except Exception as error:

        st.error(f"Upload error: {error}")


# ==========================================
# 8. LOAD EXPENSES
# ==========================================

if "expense_data" in st.session_state:

    df = st.session_state["expense_data"].copy()

else:

    saved_data = get_saved_expenses()

    if not saved_data.empty:

        df = clean_data(saved_data)

    else:

        df = pd.DataFrame(
            columns=[
                "date",
                "category",
                "amount",
                "description"
            ]
        )


# ==========================================
# 9. EDIT EXPENSE DESCRIPTIONS
# ==========================================

st.header("✏️ Edit Expense Details")

if not df.empty:

    edited_data = st.data_editor(
        df,
        use_container_width=True,
        num_rows="dynamic",
        key="expense_editor"
    )

    if st.button("Save Expense Changes"):

        try:

            edited_data = clean_data(edited_data)

            st.session_state["expense_data"] = edited_data

            added, updated = save_expenses(edited_data)

            st.success(
                f"Saved! {added} new records and "
                f"{updated} existing records processed."
            )

            st.rerun()

        except Exception as error:

            st.error(f"Update error: {error}")


# ==========================================
# 10. ADD NEW EXPENSE
# ==========================================

st.header("➕ Add New Expense")

with st.form("add_expense"):

    expense_date = st.date_input(
        "Date",
        value=date.today()
    )

    category = st.selectbox(
        "Category",
        [
            "Food",
            "Travel",
            "Shopping",
            "Bills",
            "Health",
            "Education",
            "Entertainment",
            "Other"
        ]
    )

    amount = st.number_input(
        "Amount (₹)",
        min_value=1.0,
        value=100.0
    )

    description = st.text_input(
        "Description"
    )

    submit = st.form_submit_button(
        "Save Expense"
    )

    if submit:

        new_expense = pd.DataFrame([{
            "date": str(expense_date),
            "category": category,
            "amount": amount,
            "description": description
        }])

        save_expenses(new_expense)

        st.success("Expense saved successfully!")

        st.rerun()


# ==========================================
# 11. SAVE UPLOADED EXPENSES
# ==========================================

if not df.empty:

    if st.button("💾 Save Expenses Permanently"):

        added, updated = save_expenses(df)

        st.success(
            f"{added} new expenses added and "
            f"{updated} existing expenses updated."
        )


# ==========================================
# 12. MAIN ANALYSIS
# ==========================================

if not df.empty:

    df["date"] = pd.to_datetime(df["date"])

    df["month"] = df["date"].dt.to_period("M").astype(str)

    months = sorted(df["month"].unique())

    selected_month = st.selectbox(
        "Select Month",
        months,
        index=len(months) - 1
    )

    monthly_data = df[
        df["month"] == selected_month
    ]

    total_expense = monthly_data["amount"].sum()

    remaining = budget - total_expense

    usage = total_expense / budget


    # ======================================
    # 13. ADVANCED DASHBOARD
    # ======================================

    st.divider()

    st.header("📊 Financial Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Monthly Budget",
        f"₹{budget:,.0f}"
    )

    col2.metric(
        "Total Spending",
        f"₹{total_expense:,.0f}"
    )

    col3.metric(
        "Remaining Budget",
        f"₹{remaining:,.0f}"
    )

    col4.metric(
        "Transactions",
        len(monthly_data)
    )

    st.subheader("Budget Utilisation")

    st.progress(
        min(max(usage, 0), 1)
    )

    st.write(
        f"You have used {usage * 100:.1f}% of your budget."
    )

    if remaining < 0:

        st.error("You have exceeded your monthly budget!")

    elif usage >= 0.8:

        st.warning("You are close to your budget limit.")

    else:

        st.success("Your spending is within your budget.")


    # ======================================
    # 14. CATEGORY ANALYSIS
    # ======================================

    st.divider()

    st.header("📈 Category-wise Spending")

    category_data = (
        monthly_data.groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    col1, col2 = st.columns(2)

    with col1:

        fig, ax = plt.subplots()

        category_data.plot(
            kind="bar",
            ax=ax
        )

        ax.set_title("Category Spending")
        ax.set_ylabel("Amount (₹)")

        st.pyplot(fig)

        plt.close(fig)

    with col2:

        fig, ax = plt.subplots()

        category_data.plot(
            kind="pie",
            autopct="%1.1f%%",
            ax=ax
        )

        ax.set_title("Expense Distribution")
        ax.set_ylabel("")

        st.pyplot(fig)

        plt.close(fig)


    # ======================================
    # 15. MONTHLY COMPARISON
    # ======================================

    st.divider()

    st.header("📅 Monthly Spending Comparison")

    monthly_totals = (
        df.groupby("month")["amount"]
        .sum()
        .sort_index()
    )

    if len(monthly_totals) >= 2:

        comparison = pd.DataFrame({
            "Month": monthly_totals.index,
            "Total Expenses": monthly_totals.values
        })

        st.dataframe(
            comparison,
            use_container_width=True
        )

        previous_month = monthly_totals.iloc[-2]

        latest_month = monthly_totals.iloc[-1]

        difference = latest_month - previous_month

        if previous_month != 0:

            percentage = (
                difference / previous_month
            ) * 100

        else:

            percentage = 0

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Previous Month",
            f"₹{previous_month:,.0f}"
        )

        c2.metric(
            "Latest Month",
            f"₹{latest_month:,.0f}"
        )

        c3.metric(
            "Spending Change",
            f"{percentage:+.1f}%"
        )

        if difference > 0:

            st.warning(
                "Your spending increased compared with the previous month."
            )

        elif difference < 0:

            st.success(
                "Your spending decreased compared with the previous month."
            )

        else:

            st.info("Your spending remained the same.")

    else:

        st.info(
            "Upload at least two different months to compare spending."
        )


    # ======================================
    # 16. SPENDING TREND ANALYSIS
    # ======================================

    st.divider()

    st.header("📉 Spending Trend Analysis")

    if len(monthly_totals) >= 2:

        fig, ax = plt.subplots()

        monthly_totals.plot(
            kind="line",
            marker="o",
            ax=ax
        )

        ax.set_title("Monthly Spending Trend")
        ax.set_xlabel("Month")
        ax.set_ylabel("Expenses (₹)")

        plt.xticks(rotation=45)

        st.pyplot(fig)

        plt.close(fig)

    else:

        st.info(
            "More monthly records are needed for trend analysis."
        )


    # ======================================
    # 17. CATEGORY COMPARISON
    # ======================================

    st.divider()

    st.header("🛍️ Category-wise Monthly Comparison")

    if len(months) >= 2:

        category_comparison = (
            df.pivot_table(
                index="month",
                columns="category",
                values="amount",
                aggfunc="sum",
                fill_value=0
            )
        )

        st.dataframe(
            category_comparison,
            use_container_width=True
        )

        fig, ax = plt.subplots()

        category_comparison.plot(
            kind="bar",
            ax=ax
        )

        ax.set_title("Category Spending Across Months")
        ax.set_ylabel("Amount (₹)")

        plt.xticks(rotation=45)

        st.pyplot(fig)

        plt.close(fig)

    else:

        st.info(
            "At least two months are needed for category comparison."
        )


    # ======================================
    # 18. SMART FINANCIAL INSIGHTS
    # ======================================

    st.divider()

    st.header("🧠 Smart Financial Insights")

    if total_expense > 0:

        highest_category = category_data.idxmax()

        highest_amount = category_data.max()

        highest_percentage = (
            highest_amount / total_expense
        ) * 100

        st.info(
            f"Your highest spending category is "
            f"{highest_category}, accounting for "
            f"{highest_percentage:.1f}% of your expenses."
        )

        if remaining < 0:

            st.warning(
                "You exceeded your budget. Consider reducing "
                "non-essential expenses."
            )

        elif usage >= 0.8:

            st.warning(
                "You have used most of your budget. "
                "Monitor your remaining expenses."
            )

        else:

            st.success(
                "You are within your budget. "
                "Continue maintaining your spending pattern."
            )

        if highest_percentage > 50:

            st.write(
                f"💡 More than half your expenses are in "
                f"{highest_category}. Review whether some "
                f"of these costs can be reduced."
            )

        if len(monthly_totals) >= 2:

            if monthly_totals.iloc[-1] > monthly_totals.iloc[-2]:

                st.write(
                    "💡 Your latest month's spending is higher "
                    "than the previous month's spending."
                )

            else:

                st.write(
                    "💡 Your latest month's spending has not "
                    "increased compared with the previous month."
                )


    # ======================================
    # 19. BUDGET HEALTH SCORE
    # ======================================

    st.divider()

    st.header("❤️ Budget Health Score")

    if usage <= 0.5:

        budget_score = 70

    elif usage <= 0.7:

        budget_score = 60

    elif usage <= 0.9:

        budget_score = 45

    elif usage <= 1:

        budget_score = 30

    else:

        budget_score = 10

    largest_share = (
        category_data.max() / total_expense
        if total_expense > 0 else 0
    )

    category_score = 30 * (1 - largest_share)

    health_score = min(
        100,
        max(0, int(budget_score + category_score))
    )

    st.metric(
        "Budget Health Score",
        f"{health_score}/100"
    )

    st.caption(
        "This is an illustrative project score, not a validated "
        "measure of financial health."
    )

    if health_score >= 75:

        st.success("Your spending pattern looks balanced.")

    elif health_score >= 50:

        st.warning("Try to manage your larger expenses.")

    else:

        st.error("Review your spending and budget carefully.")


    # ======================================
    # 20. UNUSUAL EXPENSE DETECTION
    # ======================================

    st.divider()

    st.header("🤖 Unusual Expense Detection")

    if len(monthly_data) >= 5:

        model = IsolationForest(
            n_estimators=100,
            contamination=0.15,
            random_state=42
        )

        predictions = model.fit_predict(
            monthly_data[["amount"]]
        )

        unusual_data = monthly_data.copy()

        unusual_data["Status"] = [
            "Normal" if x == 1 else "Unusual Expense"
            for x in predictions
        ]

        unusual = unusual_data[
            unusual_data["Status"] == "Unusual Expense"
        ]

        if not unusual.empty:

            st.warning("Some unusual expenses were detected.")

            st.dataframe(
                unusual[
                    [
                        "date",
                        "category",
                        "amount",
                        "description",
                        "Status"
                    ]
                ],
                use_container_width=True
            )

        else:

            st.success("No unusual expenses detected.")

        st.caption(
            "These flags are suggestions for review, not proof of fraud."
        )

    else:

        st.info(
            "At least 5 transactions are required for this analysis."
        )


    # ======================================
    # 21. SMART BUDGET PLANNER
    # ======================================

    st.divider()

    st.header("🧠 Smart Budget Planner")

    savings_percentage = st.slider(
        "Select your savings percentage",
        0,
        50,
        10
    )

    savings_target = (
        budget * savings_percentage / 100
    )

    spending_budget = budget - savings_target

    c1, c2 = st.columns(2)

    c1.metric(
        "Suggested Savings",
        f"₹{savings_target:,.0f}"
    )

    c2.metric(
        "Available Spending Budget",
        f"₹{spending_budget:,.0f}"
    )

    if total_expense > 0:

        suggested = (
            category_data / category_data.sum()
        ) * spending_budget

        st.subheader("Suggested Category Budgets")

        st.dataframe(
            suggested.rename(
                "Suggested Budget (₹)"
            ).round(2)
        )

        st.download_button(
            "Download Smart Budget Plan",
            suggested.to_csv().encode("utf-8"),
            file_name="smart_budget_plan.csv"
        )


    # ======================================
    # 22. SAVINGS GOAL TRACKER
    # ======================================

    st.divider()

    st.header("🎯 Savings Goal Tracker")

    previous_goal = get_goal()

    if previous_goal:

        default_name = previous_goal[0]
        default_target = float(previous_goal[1])
        default_saved = float(previous_goal[2])
        default_monthly = float(previous_goal[3])

    else:

        default_name = "My Dream Goal"
        default_target = 50000.0
        default_saved = 5000.0
        default_monthly = 2000.0

    with st.form("savings_goal_form"):

        goal_name = st.text_input(
            "Goal Name",
            value=default_name
        )

        target = st.number_input(
            "Target Amount (₹)",
            min_value=1.0,
            value=default_target
        )

        saved = st.number_input(
            "Already Saved (₹)",
            min_value=0.0,
            value=default_saved
        )

        monthly = st.number_input(
            "Monthly Savings (₹)",
            min_value=0.0,
            value=default_monthly
        )

        goal_submit = st.form_submit_button(
            "Save My Goal"
        )

        if goal_submit:

            save_goal(
                goal_name,
                target,
                saved,
                monthly
            )

            st.success("Savings goal saved!")

            st.rerun()

    remaining_goal = max(
        0,
        target - saved
    )

    progress = min(
        saved / target,
        1
    )

    st.subheader("Savings Progress")

    st.progress(progress)

    st.write(
        f"Goal completed: {progress * 100:.1f}%"
    )

    st.write(
        f"Remaining: ₹{remaining_goal:,.0f}"
    )

    if monthly > 0 and remaining_goal > 0:

        months_needed = int(
            remaining_goal / monthly + 0.999
        )

        st.info(
            f"Estimated time to reach goal: "
            f"{months_needed} months."
        )

    elif remaining_goal == 0:

        st.success("Congratulations! Goal completed!")


    # ======================================
    # 23. MONTHLY EXPENSE PREDICTION
    # ======================================

    st.divider()

    st.header("🔮 Monthly Expense Prediction")

    st.write(
        "Enter your monthly spending history or upload a prediction CSV."
    )

    prediction_file = st.file_uploader(
        "Upload prediction_history.csv",
        type=["csv"],
        key="prediction_upload"
    )

    if prediction_file is not None:

        try:

            history = pd.read_csv(prediction_file)

            history.columns = (
                history.columns.astype(str)
                .str.strip()
                .str.lower()
            )

            if "month" in history.columns and "amount" in history.columns:

                history = history[
                    ["month", "amount"]
                ].copy()

                history.columns = [
                    "Month",
                    "Amount"
                ]

                history["Amount"] = pd.to_numeric(
                    history["Amount"],
                    errors="coerce"
                )

                history = history.dropna()

                st.session_state["prediction_data"] = history

                st.success("Prediction file uploaded successfully!")

            else:

                st.error(
                    "CSV must contain Month and Amount columns."
                )

        except Exception as error:

            st.error(
                f"Prediction upload error: {error}"
            )

    if "prediction_data" not in st.session_state:

        st.session_state["prediction_data"] = pd.DataFrame({
            "Month": [
                "September",
                "October",
                "November",
                "December"
            ],
            "Amount": [
                5000,
                6500,
                7000,
                8500
            ]
        })

    st.subheader("✏️ Edit Prediction Data")

    edited_prediction = st.data_editor(
        st.session_state["prediction_data"],
        num_rows="dynamic",
        use_container_width=True,
        key="prediction_editor"
    )

    if st.button("Update Prediction Data"):

        edited_prediction.columns = [
            "Month",
            "Amount"
        ]

        edited_prediction["Amount"] = pd.to_numeric(
            edited_prediction["Amount"],
            errors="coerce"
        )

        edited_prediction = edited_prediction.dropna()

        st.session_state["prediction_data"] = edited_prediction

        st.success("Prediction data updated!")

        st.rerun()

    prediction_data = st.session_state[
        "prediction_data"
    ].copy()

    st.download_button(
        "Download Prediction CSV",
        prediction_data.to_csv(index=False),
        file_name="prediction_history.csv",
        mime="text/csv"
    )

    prediction_data["Amount"] = pd.to_numeric(
        prediction_data["Amount"],
        errors="coerce"
    )

    prediction_data = prediction_data.dropna()

    if len(prediction_data) >= 3:

        prediction_data = prediction_data.reset_index(
            drop=True
        )

        prediction_data["Month_Number"] = range(
            len(prediction_data)
        )

        model = LinearRegression()

        model.fit(
            prediction_data[["Month_Number"]],
            prediction_data["Amount"]
        )

        predicted_amount = model.predict(
            pd.DataFrame({
                "Month_Number": [
                    len(prediction_data)
                ]
            })
        )[0]

        st.metric(
            "Predicted Next Month Expense",
            f"₹{max(0, predicted_amount):,.2f}"
        )

        st.caption(
            "This is a simple trend estimate, not a guaranteed forecast."
        )

    else:

        st.warning(
            "At least 3 monthly records are needed for prediction."
        )


    # ======================================
    # 24. EXPENSE HISTORY
    # ======================================

    st.divider()

    st.header("📋 Expense History")

    st.dataframe(
        monthly_data[
            [
                "date",
                "category",
                "amount",
                "description"
            ]
        ],
        use_container_width=True
    )

    st.download_button(
        "Download Monthly Expense Report",
        monthly_data.to_csv(index=False).encode("utf-8"),
        file_name="monthly_expense_report.csv",
        mime="text/csv"
    )


# ==========================================
# 25. SQLITE DATABASE RECORDS
# ==========================================

st.divider()

st.header("🗄️ SQLite Database Records")

database_data = get_saved_expenses()

if not database_data.empty:

    st.success(
        f"{len(database_data)} expense records saved permanently."
    )

    st.dataframe(
        database_data.drop(columns=["id"]),
        use_container_width=True
    )

    st.download_button(
        "Download All Database Records",
        database_data.drop(columns=["id"]).to_csv(index=False),
        file_name="all_saved_expenses.csv",
        mime="text/csv"
    )

else:

    st.info(
        "No expenses have been saved to the database yet."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Personal Expense Budget Advisor 2.0 | "
    "Python | Streamlit | Machine Learning | SQLite"
)