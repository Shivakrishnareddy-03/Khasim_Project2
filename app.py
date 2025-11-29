import streamlit as st
import psycopg2
import pandas as pd

# PostgreSQL connection string (Render)
CONN_STRING = "postgresql://khasim_project_db_user:fsxYoweenetb3m4YKyd48NAzCiLfQkSF@dpg-d4lf35a4d50c73e1unt0-a.oregon-postgres.render.com/khasim_project_db"

# Very simple login system
PASSWORD = "khasim123"  # change if needed

def check_password():
    if "auth" not in st.session_state:
        st.session_state.auth = False
    
    if not st.session_state.auth:
        pwd = st.text_input("Enter password to access dashboard", type="password")
        if st.button("Login"):
            if pwd == PASSWORD:
                st.session_state.auth = True
            else:
                st.error("Wrong password ❌")
        return st.session_state.auth

    return True


def main():
    st.set_page_config(page_title="Khasim Dashboard", layout="wide")

    if not check_password():
        st.stop()

    st.title("🎯 Khasim Event Dashboard")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📌 Product Data (Sample)")
        try:
            conn = psycopg2.connect(CONN_STRING)
            df_product = pd.read_sql('SELECT * FROM "Product" LIMIT 10;', conn)
            st.dataframe(df_product)
            conn.close()
        except Exception as e:
            st.error(f"Database error: {e}")

    with col2:
        st.subheader("ℹ️ About This App")
        st.markdown("""
        - 🔑 Password protected access  
        - 🗄️ Connected to PostgreSQL database on Render  
        - 🧮 Displays Product Table sample  
        - 🎓 This is part of Project #2 submission  
        """)


if __name__ == "__main__":
    main()
