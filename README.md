# 🎯 Khasim Event Dashboard — Project #2

A full-stack data dashboard built as part of Project #2 submission.  
This project converts messy CSV data into a clean relational model, deploys the database to the cloud, and presents a secure UI for data exploration.

---

## 🚀 Tech Stack

| Component        | Technology           |
| ---------------- | -------------------- |
| Frontend App     | Streamlit            |
| Database         | PostgreSQL on Render |
| Data Cleaning    | Python + SQLite      |
| Version Control  | Git & GitHub         |
| Notebook Queries | Jupyter Notebook     |

---

## 📌 Features

✔ Password-protected access  
✔ Cloud database connection (Render PostgreSQL)  
✔ Clean relational tables migrated from SQLite  
✔ Interactive product data preview  
✔ Professional two-column dashboard layout  
✔ Fully version-controlled GitHub project

---

## 🛠️ System Architecture

Database tables include:

- `ProductCategory`
- `Product`
- `OrderDetail` (sampled for demo)
- - other cleaned tables from project

---

## 📊 Data Source & Processing

- Raw data: `data/data.csv`
- ETL performed in Python (`mini_project2.py`)
- Clean normalized tables stored in SQLite (`mini_project.db`)
- Migrated to Render using:
  - `migrate_sqlite_to_postgres.py`

---

## 🧪 Database Test Notebook

Notebook: `render_db_test.ipynb`

Includes:

- Connecting to Render PostgreSQL
- Listing available tables
- SQL queries with visual output (Pandas DataFrame)

---

## 🔐 Streamlit Dashboard

Run locally:

```bash
pip install -r requirements.txt
streamlit run app.py


Password to access dashboard:
khasim123
```
