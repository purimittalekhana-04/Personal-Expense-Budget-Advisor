import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

# PAGE CONFIGURATION
st.set_page_config(
    page_title="Personal Expense Budget Advisor",
    page_icon="💰",
    layout="wide"
)

# CUSTOM DESIGN
st.markdown("""
<style>
.main {
    background-color: #f7f8fc;
}
h1 {
    color: #253858;
}
h2, h3 {
    color: #344563;
}
div[data-testid="stMetric"] {
    background-color: white;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #eeeeee;
}
</style>
""", unsafe_allow_html=True)

# TITLE
st.title("💰 Personal Expense Budget Advisor")
st.write("Manage your money, analyse your spending and make smarter financial decisions.")
st.divider()

# SIDEBAR
st.sidebar.header("⚙️ Budget Settings")

budget = st.sidebar.number_input(
    "Enter your monthly budget (₹)",
    min_value=1,
    value=15000,
    step=500
)

# DATA CLEANING FUNCTION
def clean_data(data):
    data.columns = data.columns.str.strip().str.lower()

    required_columns = ["date", "category", "amount"]

    if not all(col in data.columns for col in required_columns):
        return None

    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["amount"] = pd.to_numeric(data["amount"], errors="coerce")

    data = data.dropna(subset=["date", "category", "amount"])
    data = data[data["amount"] > 0].copy()
    data["category"] = data["category"].astype(str)

    return data

# EXPENSE UPLOAD
st.header("📂 Upload Your Expenses")

uploaded_file = st.file_uploader(
    "Upload your monthly expenses CSV",
    type=["csv"],
    key="main_upload"
)

if uploaded_file is None:
    st.info("Please upload your monthly_expenses.csv file.")
    st.stop()

try:
    expenses = pd.read_csv(uploaded_file)
    expenses = clean_data(expenses)

    if expenses is None or expenses.empty:
        st.error("Please upload a valid expense CSV.")
        st.stop()

except Exception as e:
    st.error(f"Unable to read your file: {e}")
    st.stop()

# MONTH SELECTION
expenses["month"] = expenses["date"].dt.to_period("M")

available_months = sorted(expenses["month"].unique())

selected_month = st.selectbox(
    "Select Month",
    available_months,
    format_func=lambda x: x.strftime("%B %Y")
)

monthly_data = expenses[expenses["month"] == selected_month].copy()

# EXPENSE CALCULATIONS
total_expense = monthly_data["amount"].sum()
remaining_budget = budget - total_expense
budget_used = (total_expense / budget) * 100
transaction_count = len(monthly_data)

# DASHBOARD
st.header("📊 Monthly Expense Dashboard")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Monthly Budget", f"₹{budget:,.0f}")
col2.metric("Total Expenses", f"₹{total_expense:,.0f}")
col3.metric("Remaining Budget", f"₹{remaining_budget:,.0f}")
col4.metric("Transactions", transaction_count)

# BUDGET PROGRESS
st.subheader("📈 Budget Usage")
st.progress(min(budget_used / 100, 1.0))

st.write(f"You have used **{budget_used:.1f}%** of your monthly budget.")

if remaining_budget < 0:
    st.error("⚠️ You have exceeded your monthly budget!")
else:
    st.success(f"₹{remaining_budget:,.0f} remaining in your budget.")

# CATEGORY ANALYSIS
st.divider()
st.header("🛍️ Category-wise Expense Analysis")

category_data = monthly_data.groupby("category")["amount"].sum().sort_values(ascending=False)

if not category_data.empty:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Category Bar Chart")
        fig, ax = plt.subplots()
        category_data.plot(kind="bar", ax=ax)
        ax.set_ylabel("Amount (₹)")
        ax.set_xlabel("Category")
        st.pyplot(fig)
        plt.close(fig)

    with col2:
        st.subheader("Expense Distribution")
        fig, ax = plt.subplots()
        category_data.plot(kind="pie", autopct="%1.1f%%", ax=ax)
        ax.set_ylabel("")
        st.pyplot(fig)
        plt.close(fig)

# BUDGET HEALTH SCORE
st.divider()
st.header("💚 Budget Health Score")

if budget_used <= 50:
    budget_score = 70
elif budget_used <= 70:
    budget_score = 60
elif budget_used <= 90:
    budget_score = 45
elif budget_used <= 100:
    budget_score = 30
else:
    budget_score = 10

if not category_data.empty and total_expense > 0:
    largest_category_percentage = (category_data.max() / total_expense) * 100
    category_score = max(0, 30 - int(largest_category_percentage / 4))
else:
    category_score = 0

health_score = budget_score + category_score

st.metric("Your Budget Health Score", f"{health_score}/100")

st.caption(
    "This is an illustrative budgeting score, not a complete measure of financial health."
)

# UNUSUAL EXPENSE DETECTION
st.divider()
st.header("🤖 AI Unusual Expense Detection")

if len(monthly_data) >= 5:
    ml_data = monthly_data.copy()

    model = IsolationForest(
        n_estimators=100,
        contamination=0.15,
        random_state=42
    )

    predictions = model.fit_predict(ml_data[["amount"]])
    ml_data["Status"] = predictions

    unusual = ml_data[ml_data["Status"] == -1]

    if not unusual.empty:
        st.warning("Some expenses may need your attention.")
        st.dataframe(unusual[["date", "category", "amount"]])
    else:
        st.success("No unusual expense amounts were flagged.")

    st.caption(
        "These are machine-learning flags for review, not proof of incorrect or fraudulent spending."
    )
else:
    st.info("At least 5 transactions are needed for unusual expense detection.")

# SMART RECOMMENDATIONS
st.divider()
st.header("💡 Smart Budget Recommendations")

if not category_data.empty:
    highest_category = category_data.idxmax()
    highest_amount = category_data.max()

    st.write(
        f"Your highest spending category is **{highest_category}**, "
        f"with expenses of ₹{highest_amount:,.0f}."
    )

    if remaining_budget < 0:
        st.warning("Try reducing non-essential spending next month.")
    elif budget_used > 80:
        st.warning("You are using most of your budget. Try controlling non-essential expenses.")
    else:
        st.success("Your spending is currently within your budget. Keep saving!")

# SMART BUDGET PLANNER
st.divider()
st.header("🧠 Smart Budget Planner")

st.write("Get category-wise spending limits based on your previous expenses.")

if not category_data.empty:
    savings_percentage = st.slider(
        "Choose your savings target (%)",
        min_value=0,
        max_value=50,
        value=10,
        step=5
    )

    savings_amount = budget * savings_percentage / 100
    spending_budget = budget - savings_amount

    col1, col2 = st.columns(2)

    col1.metric("Monthly Savings Target", f"₹{savings_amount:,.0f}")
    col2.metric("Available Spending Budget", f"₹{spending_budget:,.0f}")

    total_historical = category_data.sum()

    if total_historical > 0:
        planner_data = pd.DataFrame({
            "Category": category_data.index,
            "Previous Spending": category_data.values
        })

        planner_data["Suggested Budget"] = (
            planner_data["Previous Spending"] / total_historical * spending_budget
        ).round(2)

        planner_data["Difference"] = (
            planner_data["Previous Spending"] - planner_data["Suggested Budget"]
        ).round(2)

        st.subheader("📋 Recommended Category Budgets")
        st.dataframe(planner_data, use_container_width=True, hide_index=True)

        fig, ax = plt.subplots()
        ax.bar(planner_data["Category"], planner_data["Suggested Budget"])
        ax.set_ylabel("Suggested Budget (₹)")
        ax.set_title("Next Month's Category-wise Budget")
        plt.xticks(rotation=30)
        st.pyplot(fig)
        plt.close(fig)

        st.subheader("🎯 Smart Suggestions")

        for _, row in planner_data.iterrows():
            difference = row["Difference"]

            if difference > 0:
                st.write(
                    f"🔔 {row['Category']}: Try reducing spending by ₹{difference:,.0f}."
                )
            elif difference < 0:
                st.write(
                    f"✅ {row['Category']}: Suggested limit is ₹{abs(difference):,.0f} higher than previous spending."
                )
            else:
                st.write(
                    f"✔️ {row['Category']}: Spending matches the suggested budget."
                )

        st.download_button(
            "📥 Download Smart Budget Plan",
            data=planner_data.to_csv(index=False),
            file_name="smart_budget_plan.csv",
            mime="text/csv"
        )

# SAVINGS GOAL TRACKER
st.divider()
st.header("🎯 Savings Goal Tracker")

st.write("Set your financial goal and track your savings journey.")

goal_name = st.text_input(
    "Enter your savings goal",
    placeholder="Example: Buy a Laptop"
)

goal_amount = st.number_input(
    "Your savings target (₹)",
    min_value=1,
    value=50000,
    step=1000
)

saved_amount = st.number_input(
    "Amount already saved (₹)",
    min_value=0,
    value=5000,
    step=500
)

monthly_saving = st.number_input(
    "How much can you save every month? (₹)",
    min_value=0,
    value=2000,
    step=500
)

remaining_savings = max(0, goal_amount - saved_amount)
progress = min(saved_amount / goal_amount, 1.0)

st.subheader("📊 Your Savings Progress")
st.progress(progress)
st.write(f"**{progress * 100:.1f}% completed**")

col1, col2, col3 = st.columns(3)

col1.metric("Target Amount", f"₹{goal_amount:,.0f}")
col2.metric("Already Saved", f"₹{saved_amount:,.0f}")
col3.metric("Remaining Amount", f"₹{remaining_savings:,.0f}")

if saved_amount >= goal_amount:
    st.success(
        f"🎉 Congratulations! You achieved your goal: {goal_name or 'Savings Goal'}!"
    )
elif monthly_saving > 0:
    months_needed = (
        remaining_savings + monthly_saving - 1
    ) // monthly_saving

    st.info(
        f"You need approximately {int(months_needed)} months to reach your goal."
    )
else:
    st.warning("Enter a monthly savings amount greater than zero.")

if remaining_savings > 0:
    st.subheader("💡 Savings Advice")

    if progress < 0.25:
        st.write("Start small and build a regular savings habit.")
    elif progress < 0.75:
        st.write("Great progress! Keep following your savings plan.")
    else:
        st.write("You're almost there! Keep going!")

# MONTHLY EXPENSE PREDICTION
st.divider()
st.header("🔮 Monthly Expense Prediction")

st.write(
    "Estimate next month's expenses using Machine Learning and Linear Regression."
)

st.info(
    "Upload a separate CSV containing at least 3 different months of expense history."
)

sample_data = pd.DataFrame({
    "Date": [
        "2026-09-05", "2026-09-12", "2026-09-20",
        "2026-10-04", "2026-10-15", "2026-10-22",
        "2026-11-03", "2026-11-14", "2026-11-25",
        "2026-12-05", "2026-12-12", "2026-12-20"
    ],
    "Category": [
        "Food", "Travel", "Shopping",
        "Food", "Bills", "Travel",
        "Food", "Shopping", "Health",
        "Food", "Travel", "Shopping"
    ],
    "Amount": [
        250, 400, 600,
        350, 800, 500,
        450, 1200, 300,
        500, 700, 1500
    ]
})

st.download_button(
    "📥 Download Sample Prediction History",
    data=sample_data.to_csv(index=False),
    file_name="prediction_history.csv",
    mime="text/csv"
)

prediction_file = st.file_uploader(
    "Upload your prediction_history.csv",
    type=["csv"],
    key="prediction_upload"
)

if prediction_file is not None:
    try:
        history = pd.read_csv(prediction_file)
        history = clean_data(history)

        if history is None or history.empty:
            st.error("Please upload a valid prediction CSV.")
        else:
            history["month"] = history["date"].dt.to_period("M")

            monthly_totals = (
                history.groupby("month")["amount"].sum().sort_index()
            )

            st.subheader("Historical Monthly Expenses")

            history_display = monthly_totals.reset_index()
            history_display["month"] = history_display["month"].astype(str)
            history_display.columns = ["Month", "Total Expenses (₹)"]

            st.dataframe(history_display, use_container_width=True)

            if len(monthly_totals) >= 3:
                X = pd.DataFrame({
                    "month_number": range(len(monthly_totals))
                })

                y = monthly_totals.values

                prediction_model = LinearRegression()
                prediction_model.fit(X, y)

                next_month_number = len(monthly_totals)

                next_prediction = prediction_model.predict(
                    pd.DataFrame({
                        "month_number": [next_month_number]
                    })
                )[0]

                next_prediction = max(0, next_prediction)

                next_month = monthly_totals.index[-1] + 1

                st.success(
                    f"Predicted expenses for {next_month.strftime('%B %Y')}"
                )

                st.metric(
                    "Estimated Next Month Expenses",
                    f"₹{next_prediction:,.2f}"
                )

                fig, ax = plt.subplots()

                ax.plot(
                    range(len(monthly_totals)),
                    monthly_totals.values,
                    marker="o",
                    label="Actual Expenses"
                )

                ax.scatter(
                    [next_month_number],
                    [next_prediction],
                    marker="*",
                    s=200,
                    label="Predicted Expense"
                )

                ax.set_xlabel("Month Sequence")
                ax.set_ylabel("Expenses (₹)")
                ax.set_title("Monthly Expense Prediction")
                ax.legend()

                st.pyplot(fig)
                plt.close(fig)

                st.caption(
                    "This is a simple trend-based estimate, not a guaranteed future expense amount."
                )
            else:
                st.warning(
                    "Please provide at least 3 different months of expenses."
                )

    except Exception as e:
        st.error(f"Prediction error: {e}")
else:
    st.info("Upload your prediction history CSV to generate a prediction.")

# EXPENSE HISTORY
st.divider()
st.header("📋 Expense History")

st.dataframe(
    monthly_data[["date", "category", "amount"]],
    use_container_width=True
)

# DOWNLOAD REPORT
st.divider()
st.header("📥 Download Monthly Report")

st.download_button(
    "Download Expense Report",
    data=monthly_data[["date", "category", "amount"]].to_csv(index=False),
    file_name="monthly_expense_report.csv",
    mime="text/csv"
)

# FOOTER
st.divider()
st.caption(
    "Personal Expense Budget Advisor | Python | Streamlit | Machine Learning"
)
