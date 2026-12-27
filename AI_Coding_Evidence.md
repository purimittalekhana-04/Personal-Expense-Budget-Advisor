# AI Coding Evidence – Personal Expense Budget Advisor

## 1. Project Description

The Personal Expense Budget Advisor is developed using Python and Streamlit. AI assistance was used during the development process to understand coding concepts, improve code structure, and troubleshoot programming issues.

## 2. AI-Assisted Coding Example

### Feature: CSV Data Validation

**Purpose:**

To validate uploaded expense CSV files before storing the records in the SQLite database.

**AI Prompt Used:**

"Help me write a Python function using Pandas to validate uploaded expense CSV files. Check whether required columns such as Date, Category, and Amount are available. Convert dates and amounts into appropriate formats, handle missing descriptions, and remove invalid records."

**Implementation:**

The `clean_data()` function in app.py performs CSV validation and data cleaning.

It:
- Checks required columns.
- Converts date values.
- Converts expense amounts into numeric values.
- Handles missing descriptions.
- Removes invalid records.

## 3. Code Reference

File: `app.py`

Function: `clean_data()`

Lines: 184–199

## 4. Bug Fixing and Troubleshooting

During development, CSV data validation was an important area to handle carefully.

Potential issue: Uploaded CSV files may contain missing columns, invalid dates, non-numeric amounts, or missing descriptions.

Solution implemented:

- Required columns are checked before processing.
- Invalid dates are removed.
- Invalid amounts are removed.
- Missing descriptions are handled using a default value.
- Only valid expense records are returned.

## 5. Learning Outcomes

- Learned how to use Pandas for data cleaning.
- Understood CSV validation.
- Improved understanding of exception handling.
- Learned how to process user-uploaded data.
- Understood the importance of validating data before database storage.

## 6. Evidence Status

The code reference is taken from the existing project.

Actual AI conversation screenshots and a verified development bug-fix example can be added as additional evidence.
