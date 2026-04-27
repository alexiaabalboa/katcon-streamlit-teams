import streamlit as st
import snowflake.connector
import pandas as pd

st.set_page_config(layout="wide", page_title="Katcon Smart Agent")

@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        account=st.secrets["snowflake"]["account"],
        user=st.secrets["snowflake"]["user"],
        password=st.secrets["snowflake"]["password"],
        warehouse=st.secrets["snowflake"]["warehouse"],
        database=st.secrets["snowflake"]["database"],
        schema=st.secrets["snowflake"]["schema"],
        role=st.secrets["snowflake"]["role"]
    )

conn = get_connection()

def run_query(query):
    return pd.read_sql(query, conn)

def ask_ai_sql(user_prompt, data_context):
    full_prompt = f"Contexto de datos: {data_context}. Pregunta: {user_prompt}"
    safe_prompt = full_prompt.replace("'", "''")

    sql = f"""
    SELECT SNOWFLAKE.CORTEX.COMPLETE(
        'llama3-70b',
        '{safe_prompt}'
    ) AS RESPONSE
    """

    result = run_query(sql)
    return result.iloc[0]["RESPONSE"]

st.title("🤖 Katcon Smart Agent")

df = run_query("SELECT * FROM DEMO_DB.RAW.FORECAST_ANALYSIS")

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📊 Datos del Forecast")
    st.dataframe(df.head(10), use_container_width=True)

    df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
    chart_df = df.dropna(subset=["DATE"]).sort_values("DATE")
    st.line_chart(chart_df.set_index("DATE")["VALUE"])

with col2:
    st.subheader("💬 Chat con IA")

    if prompt := st.chat_input("¿Qué observas en los datos?"):
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            resumen = df.head(5).to_string().replace("'", "")

            try:
                response = ask_ai_sql(prompt, resumen)
                st.markdown(response)
            except Exception as e:
                st.error(f"Error: {e}")