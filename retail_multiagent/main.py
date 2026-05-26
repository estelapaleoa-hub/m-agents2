import streamlit as st
import pandas as pd
import sys
import os

# Add the current directory to sys.path to ensure imports work
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

from utils.column_detector import ColumnDetector
from utils.ui_components import apply_custom_css
from orchestrator import RetailOrchestratorAgent
from agents.discovery_agent import DiscoveryAgent
from dotenv import load_dotenv

# Page config
st.set_page_config(page_title="Retail Multi-Agent System", layout="wide")
load_dotenv()
apply_custom_css()

# Check for API Key
if not os.getenv("GROQ_API_KEY"):
    st.error("GROQ_API_KEY no encontrada. Por favor, configúrala en el archivo .env.")
    st.stop()

st.title("📊 Análisis Retail Inteligente")
st.markdown("---")

# Sidebar
st.sidebar.header("⚙️ Configuración")
uploaded_file = st.sidebar.file_uploader("Cargar dataset (CSV o XLSX)", type=["csv", "xlsx"])

if uploaded_file is not None:
    try:
        # Detect if file changed to reset discovery
        if "last_file" not in st.session_state or st.session_state["last_file"] != uploaded_file.name:
            st.session_state["last_file"] = uploaded_file.name
            if "ai_discovery" in st.session_state:
                del st.session_state["ai_discovery"]

        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        
        st.sidebar.success(f"✅ Archivo cargado: {len(df)} filas")
        # Detect schema (Heuristics)
        schema = ColumnDetector.detect(df)

        st.sidebar.subheader("🎯 Configuración del Target")

        # Checkbox to let AI choose
        use_ai_target = st.sidebar.checkbox("🤖 Dejar que la IA seleccione el target", value=True)

        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()

        if use_ai_target:
            # Check if we already ran the Discovery Agent
            if "ai_discovery" not in st.session_state:
                with st.sidebar:
                    with st.spinner("🤖 Agente de Descubrimiento analizando..."):
                        discovery = DiscoveryAgent()
                        st.session_state["ai_discovery"] = discovery.run(df)
            
            ai_result = st.session_state["ai_discovery"]
            selected_target = ai_result["target_column"]
            
            # Validation: check if AI picked a valid numeric column
            if selected_target not in numeric_cols:
                st.sidebar.warning(f"IA sugirió '{selected_target}', pero no es numérica. Usando heurística.")
                selected_target = schema["target"]
            
            st.sidebar.info(f"**Target sugerido:** {selected_target}")
            st.sidebar.caption(f"💡 {ai_result['reasoning']}")
        else:
            # Determine index of detected target for convenience
            default_index = 0
            if schema["target"] in numeric_cols:
                default_index = numeric_cols.index(schema["target"])

            selected_target = st.sidebar.selectbox(
                "Selecciona manualmente:",
                options=numeric_cols,
                index=default_index
            )

        # Sync selection with schema
        schema["target"] = selected_target
        st.sidebar.markdown(ColumnDetector.summarize_schema(schema))

        if st.sidebar.button("🚀 Iniciar Análisis"):

            orchestrator = RetailOrchestratorAgent()
            orchestrator.set_data(df, schema)
            progress_bar = st.sidebar.progress(0)
            status_text = st.sidebar.empty()
            
            pipeline = orchestrator.run_pipeline()
            steps = 4
            current_step = 0
            
            for status in pipeline:
                status_text.text(status)
                current_step += 1
                progress_bar.progress(min(current_step / steps, 1.0))
            
            results = orchestrator.get_full_report()
            st.session_state["results"] = results
            st.session_state["schema"] = schema
            
    except Exception as e:
        st.sidebar.error(f"❌ Error: {e}")

# Display results if available
if "results" in st.session_state:
    results = st.session_state["results"]
    schema = st.session_state["schema"]
    
    tabs = st.tabs(["🏠 Resumen", "📊 Exploración", "🧹 Limpieza", "🔮 Predicción"])

    # TAB 0: DASHBOARD
    with tabs[0]:
        st.header("Vista General de Negocio")
        c1, c2, c3 = st.columns(3)
        
        target_col = schema["target"]
        avg_sales = results["eda"]["stats"]["target_stats"].get("mean", 0)
        null_pct = results["eda"]["stats"]["null_pct"].get(target_col, 0)
        model_r2 = max(results["prediction"].get("r2_lr", 0), results["prediction"].get("r2_dt", 0))
        
        c1.metric("Ventas Promedio", f"${avg_sales:,.2f}")
        c2.metric("Salud de Datos", f"{100 - null_pct:.1f}%")
        c3.metric("Confianza Modelo", f"{model_r2:.1%}")
        
        st.subheader("🤖 Veredicto Global")
        st.info(results["eda"].get("llm_summary", "Analizando..."))

    # TAB 1: EDA
    with tabs[1]:
        st.header("Análisis Exploratorio de Datos")
        if "error" in results["eda"]:
            st.error(results["eda"]["error"])
        else:
            eda = results["eda"]
            col_l, col_r = st.columns([2, 1])
            
            with col_l:
                st.image(eda["plot_histogram"], use_container_width=True)
                if eda["plot_correlation"]:
                    st.image(eda["plot_correlation"], use_container_width=True)
            
            with col_r:
                st.subheader("💡 Insights del Agente")
                st.write(eda["llm_summary"])
            
            with st.expander("📊 Detalles Técnicos (Estadísticas)"):
                st.dataframe(pd.DataFrame([eda["stats"]["target_stats"]]).T)

    # TAB 2: CLEANING
    with tabs[2]:
        st.header("Procesamiento y Calidad")
        if "error" in results["cleaning"]:
            st.error(results["cleaning"]["error"])
        else:
            cleaning = results["cleaning"]
            report = cleaning["cleaning_report"]
            
            # 1. Barra de salud
            health = report["rows_after"] / report["rows_before"]
            st.write(f"**Integridad del Dataset:** {health:.1%}")
            st.progress(health)
            
            # 2. Fila de KPIs
            st.subheader("📊 Métricas de Limpieza")
            kpi1, kpi2, kpi3, kpi4 = st.columns(4)
            
            # Calcular total de imputaciones (parsing de los strings "X (metodo)")
            total_imputed = 0
            for val in report.get("imputations", {}).values():
                try:
                    total_imputed += int(val.split()[0])
                except:
                    total_imputed += 1
            
            kpi1.metric("Valores Imputados", total_imputed)
            kpi2.metric("Duplicados Borrados", report.get("duplicates_removed", 0))
            kpi3.metric("Columnas Codificadas", len(report.get("encodings", {})))
            kpi4.metric("Nuevas Features", len(report.get("date_features", [])))
            
            st.divider()

            # 3. Resumen y Detalle
            st.subheader("✨ Insights del Agente")
            st.success(cleaning["llm_summary"])
            
            with st.expander("🛠️ Detalle Técnico de Transformaciones"):
                col_imp, col_enc = st.columns(2)
                
                with col_imp:
                    st.write("**Imputaciones por Columna:**")
                    if report.get("imputations"):
                        imp_df = pd.DataFrame.from_dict(report["imputations"], orient='index', columns=['Detalle'])
                        st.table(imp_df)
                    else:
                        st.write("Ninguna")
                
                with col_enc:
                    st.write("**Codificaciones Realizadas:**")
                    if report.get("encodings"):
                        enc_df = pd.DataFrame.from_dict(report["encodings"], orient='index', columns=['Método'])
                        st.table(enc_df)
                    else:
                        st.write("Ninguna")
                
                st.write("**Otras transformaciones:**")
                st.write(f"- Filas iniciales: {report['rows_before']}")
                st.write(f"- Filas finales: {report['rows_after']}")

    # TAB 3: PREDICTION
    with tabs[3]:
        st.header("Modelado Predictivo")
        if "error" in results["prediction"]:
            st.error(results["prediction"]["error"])
        else:
            pred = results["prediction"]
            
            # 1. Comparativa de Modelos
            st.subheader("📊 Comparativa de Modelos")
            
            col_metrics, col_chart = st.columns([1, 1])
            
            with col_metrics:
                # Crear tabla comparativa
                comparison_data = {
                    "Métrica": ["RMSE (Error)", "R² (Precisión)"],
                    "Regresión Lineal": [f"{pred['rmse_lr']:.2f}", f"{pred['r2_lr']:.1%}"],
                    "Árbol de Decisión": [f"{pred['rmse_dt']:.2f}", f"{pred['r2_dt']:.1%}"]
                }
                st.table(pd.DataFrame(comparison_data))
                
                winner_color = "green"
                st.markdown(f"**Veredicto:** El mejor modelo es **: {winner_color}[{pred['best_model_name']}]**")

            with col_chart:
                if pred.get("plot_comparison"):
                    st.image(pred["plot_comparison"], use_container_width=True, caption="Error Relativo (RMSE)")

            st.divider()

            # 2. Resultados del Ganador
            st.subheader(f"🏆 Resultados: {pred['best_model_name']}")
            st.image(pred["plot_predictions"], use_container_width=True, caption="Predicciones vs Reales")
            
            st.subheader("📈 Recomendación Estratégica")
            st.success(pred["llm_summary"])
            
            with st.expander("🔬 Detalles Adicionales"):
                if pred.get("predictions_by_category") is not None:
                    st.write("**Predicciones Medias por Categoría:**")
                    st.dataframe(pred["predictions_by_category"])
                st.write("El modelo ganador ha sido seleccionado automáticamente basándose en el menor error cuadrático medio (RMSE).")

else:
    st.info("👋 Carga un dataset en la barra lateral para comenzar.")
