# AI Prompt Templates – Personal Expense Budget Advisor

This document contains five AI prompt templates designed for the Personal Expense Budget Advisor project.

Each prompt includes an original version, an improved version, a test input, and the actual output obtained during testing.

## 1. Expense Categorisation

### Before (Original Prompt)
Categorise this expense.

### After (Improved Prompt)
You are an expense categorisation assistant.

Your task is to identify the most suitable category for the given expense description.

Choose from:
- Food
- Travel
- Shopping
- Education
- Entertainment
- Other

Return only the category name.

### Test Input
Bought lunch at a restaurant.

### Actual Output
Food

**Testing Result:** Pass

---

## 2. Monthly Expense Analysis

### Before (Original Prompt)
Analyse my expenses.

### After (Improved Prompt)
You are a personal finance assistant.

Analyse the user's monthly expenses and provide:
1. Total expenses.
2. Highest spending category.
3. Lowest spending category.
4. Remaining budget.

Show the results clearly and use Indian Rupees (₹).

### Test Input
Monthly Budget: ₹15,000

Expenses:
- Food: ₹2,000
- Shopping: ₹1,500
- Travel: ₹500

### Actual Output
- Total Expenses: ₹4,000
- Highest Spending Category: Food (₹2,000)
- Lowest Spending Category: Travel (₹500)
- Remaining Budget: ₹11,000

**Testing Result:** Pass

---

## 3. Spending Pattern Analysis

### Before (Original Prompt)
Find my spending pattern.

### After (Improved Prompt)
You are a spending pattern analysis assistant.

Analyse the given expense records and identify:
1. The most frequently used expense category.
2. The category with the highest total spending.
3. A short explanation of the user's spending pattern.

Use the provided data only.

### Test Input
Expenses:
- Food: ₹500
- Food: ₹700
- Travel: ₹300
- Shopping: ₹1,500

### Actual Output
- Most Frequently Used Category: Food (2 transactions)
- Highest Spending Category: Shopping (₹1,500)
- Spending Pattern: Food has the highest number of transactions, while Shopping has the highest total spending.

**Testing Result:** Pass

---

## 4. Budget and Saving Recommendations

### Before (Original Prompt)
Give me saving tips.

### After (Improved Prompt)
You are a personal budgeting assistant.

Analyse the user's monthly budget and expenses.

Calculate the total expenses and remaining budget. Identify the highest spending category and provide practical suggestions to manage spending and improve savings.

Keep the recommendations simple and realistic.

### Test Input
Monthly Budget: ₹10,000

Expenses:
- Food: ₹2,000
- Shopping: ₹3,000
- Travel: ₹1,000

### Actual Output
- Total Expenses: ₹6,000
- Remaining Budget: ₹4,000
- Highest Spending Category: Shopping (₹3,000)

Recommendations:
1. Review non-essential shopping expenses.
2. Set a monthly spending limit for shopping.
3. Save a portion of the remaining ₹4,000.

**Testing Result:** Pass

---

## 5. Future Expense Prediction

### Before (Original Prompt)
Predict my next month's expenses.

### After (Improved Prompt)
You are a monthly expense prediction assistant.

Analyse the user's previous monthly expenses and identify the spending trend.

Estimate the next month's expenses based on the available data. Clearly explain whether the trend is increasing, decreasing, or stable.

Mention that the prediction is an estimate and not a guarantee.

### Test Input
- January: ₹4,000
- February: ₹4,500
- March: ₹5,000

### Actual Output
- Spending Trend: Increasing
- Monthly Increase: ₹500
- Estimated April Expenses: ₹5,500

The expenses show an increasing trend. The April amount is a simple trend-based estimate, not a guaranteed result.

**Testing Result:** Pass

---

## Testing Summary

| No. | Prompt | Testing Result |
|---|---|---|
| 1 | Expense Categorisation | Pass |
| 2 | Monthly Expense Analysis | Pass |
| 3 | Spending Pattern Analysis | Pass |
| 4 | Budget and Saving Recommendations | Pass |
| 5 | Future Expense Prediction | Pass |

## Conclusion

Five AI prompt templates were prepared and tested using sample expense inputs. The tests demonstrated how structured prompts can help with expense categorisation, monthly analysis, spending pattern identification, budgeting recommendations, and future expense estimation.

**Note:** These prompt tests were performed in ChatGPT. They do not by themselves confirm that these prompts are integrated into the deployed Streamlit application.
