## Diagrama Mermaid

```mermaid
graph TD
    subgraph Capa de Interfaz y Entrada
        User((Usuario))
        UI[main.py: Streamlit App]
        Detector[ColumnDetector: utils/column_detector.py]
    end

    subgraph Capa de Orquestación
        Orchestrator[RetailOrchestratorAgent: orchestrator.py]
        State[(Estado Interno del Orquestador)]
    end

    subgraph Capa de Agentes Especializados
        Discovery[DiscoveryAgent: agents/discovery_agent.py]
        EDA[EDAAgentWrapper: agents/eda_agent.py]
        Cleaning[CleaningAgentWrapper: agents/cleaning_agent.py]
        Prediction[PredictionAgentWrapper: agents/prediction_agent.py]
    end

    subgraph Servicios Externos
        LLM[Groq API via LiteLLM]
    end

    %% Flujos de Entrada
    User -- Sube CSV/XLSX --> UI
    UI -- Detecta esquema inicial --> Detector
    Detector -- Retorna esquema --> UI
    UI -- Solicita target sugerido (opcional) --> Discovery
    Discovery -- Consulta metadatos --> LLM
    Discovery -- Retorna target_column y reasoning --> UI
    
    %% Flujo de Orquestación
    UI -- Inicia análisis (df, schema) --> Orchestrator
    Orchestrator -- Guarda df y schema --> State
    Orchestrator -- Coordina pipeline secuencial --> LLM
    
    %% Llamadas a sub-agentes desde el Orchestrator
    Orchestrator -- 1. Ejecuta run_eda_step --> EDA
    Orchestrator -- 2. Ejecuta run_cleaning_step --> Cleaning
    Orchestrator -- 3. Ejecuta run_prediction_step --> Prediction
    
    %% Acciones de los Agentes
    EDA -- Lee df y schema --> State
    EDA -- calculate_statistics, generate_eda_plots --> EDA
    EDA -- Solicita resumen de estadísticas --> LLM
    EDA -- Retorna resultados EDA --> State
    
    Cleaning -- Lee df y schema --> State
    Cleaning -- impute_data, encode_and_dates --> Cleaning
    Cleaning -- Solicita resumen de limpieza --> LLM
    Cleaning -- Retorna df_clean y reporte --> State
    
    Prediction -- Lee df_clean y target --> State
    Prediction -- train_and_evaluate (LR, DT) --> Prediction
    Prediction -- Solicita recomendación estratégica --> LLM
    Prediction -- Retorna métricas, plots y modelo --> State
    
    %% Salida final
    Orchestrator -- Obtiene reporte integrado --> State
    Orchestrator -- Retorna resultados --> UI
    UI -- Renderiza Dashboard, Gráficos y Métricas --> User
```

## README.md

# Análisis Retail Inteligente

Un sistema multiagente interactivo basado en Streamlit que automatiza el ciclo de vida completo de análisis de datos de retail (descubrimiento, exploración, limpieza y modelado predictivo) utilizando modelos de lenguaje de IA para orquestación e interpretación de resultados de negocio.

## Arquitectura

El sistema está diseñado en tres capas principales: una interfaz de usuario interactiva, un orquestador central y un conjunto de agentes especialistas en ciencia de datos. La aplicación de Streamlit (`main.py`) sirve como punto de entrada, manejando la carga de archivos (CSV/XLSX) y utilizando heurísticas clásicas (`ColumnDetector`) junto con un agente LLM (`DiscoveryAgent`) para inferir la estructura de los datos y sugerir la columna objetivo (Target) más relevante para el negocio.

Una vez iniciada la ejecución, el control pasa al `RetailOrchestratorAgent`. Este agente supervisor mantiene el estado global del pipeline (datasets originales, limpios y métricas) y asegura una ejecución secuencial estricta. Utilizando llamadas a herramientas (function calling) a través de LiteLLM, el orquestador coordina la invocación sistemática de tres pasos lógicos sin requerir intervención del usuario: Análisis Exploratorio de Datos (EDA), Limpieza y Predicción.

Cada fase es manejada por un "Wrapper" de subagente especializado (`EDAAgentWrapper`, `CleaningAgentWrapper`, `PredictionAgentWrapper`). Estos agentes no analizan los datos crudos directamente con el LLM, sino que utilizan herramientas Python tradicionales (pandas, scikit-learn, matplotlib, seaborn) para realizar cálculos, transformaciones y entrenamientos de modelos. Tras procesar los datos, envían las estadísticas o métricas resultantes al modelo de lenguaje (Llama 3.1) para generar un resumen ejecutivo en lenguaje natural. Finalmente, todos los artefactos, gráficos e insights se consolidan en el orquestador y se devuelven a Streamlit para su visualización en un dashboard interactivo.

```mermaid
graph TD
    subgraph Capa de Interfaz y Entrada
        User((Usuario))
        UI[main.py: Streamlit App]
        Detector[ColumnDetector: utils/column_detector.py]
    end

    subgraph Capa de Orquestación
        Orchestrator[RetailOrchestratorAgent: orchestrator.py]
        State[(Estado Interno del Orquestador)]
    end

    subgraph Capa de Agentes Especializados
        Discovery[DiscoveryAgent: agents/discovery_agent.py]
        EDA[EDAAgentWrapper: agents/eda_agent.py]
        Cleaning[CleaningAgentWrapper: agents/cleaning_agent.py]
        Prediction[PredictionAgentWrapper: agents/prediction_agent.py]
    end

    subgraph Servicios Externos
        LLM[Groq API via LiteLLM]
    end

    %% Flujos de Entrada
    User -- Sube CSV/XLSX --> UI
    UI -- Detecta esquema inicial --> Detector
    Detector -- Retorna esquema --> UI
    UI -- Solicita target sugerido (opcional) --> Discovery
    Discovery -- Consulta metadatos --> LLM
    Discovery -- Retorna target_column y reasoning --> UI
    
    %% Flujo de Orquestación
    UI -- Inicia análisis (df, schema) --> Orchestrator
    Orchestrator -- Guarda df y schema --> State
    Orchestrator -- Coordina pipeline secuencial --> LLM
    
    %% Llamadas a sub-agentes desde el Orchestrator
    Orchestrator -- 1. Ejecuta run_eda_step --> EDA
    Orchestrator -- 2. Ejecuta run_cleaning_step --> Cleaning
    Orchestrator -- 3. Ejecuta run_prediction_step --> Prediction
    
    %% Acciones de los Agentes
    EDA -- Lee df y schema --> State
    EDA -- calculate_statistics, generate_eda_plots --> EDA
    EDA -- Solicita resumen de estadísticas --> LLM
    EDA -- Retorna resultados EDA --> State
    
    Cleaning -- Lee df y schema --> State
    Cleaning -- impute_data, encode_and_dates --> Cleaning
    Cleaning -- Solicita resumen de limpieza --> LLM
    Cleaning -- Retorna df_clean y reporte --> State
    
    Prediction -- Lee df_clean y target --> State
    Prediction -- train_and_evaluate (LR, DT) --> Prediction
    Prediction -- Solicita recomendación estratégica --> LLM
    Prediction -- Retorna métricas, plots y modelo --> State
    
    %% Salida final
    Orchestrator -- Obtiene reporte integrado --> State
    Orchestrator -- Retorna resultados --> UI
    UI -- Renderiza Dashboard, Gráficos y Métricas --> User
```

## Agentes

| Agente | Archivo fuente | Rol | Herramientas que usa | Cómo se comunica |
|---|---|---|---|---|
| `RetailOrchestratorAgent` | `orchestrator.py` | Supervisor. Coordina el flujo secuencial de análisis y mantiene el estado general. | `run_eda_step`, `run_cleaning_step`, `run_prediction_step` | Invocado por Streamlit, se comunica con el LLM vía `litellm.completion` usando *function calling* para coordinar. |
| `DiscoveryAgent` | `agents/discovery_agent.py` | Identificar la estructura de negocio y sugerir el indicador de desempeño principal (Target). | Ninguna (consulta directa) | Invocado por Streamlit, devuelve un objeto JSON estructurado con el nombre de la columna y el razonamiento. |
| `EDAAgentWrapper` | `agents/eda_agent.py` | Exploración de datos: cálculo de distribuciones, análisis de nulos y generación de correlaciones y gráficas. | `calculate_statistics`, `generate_eda_plots` | Invocado internamente por el Orchestrator, utiliza herramientas pandas/seaborn y pide interpretación al LLM. |
| `CleaningAgentWrapper` | `agents/cleaning_agent.py` | Ingeniería de datos: remoción de duplicados, imputación estadística (mediana/moda), codificación de variables y parseo de fechas. | `impute_data`, `encode_and_dates` | Invocado internamente por el Orchestrator, realiza las transformaciones y pide confirmación al LLM. |
| `PredictionAgentWrapper` | `agents/prediction_agent.py` | Modelado de Machine Learning: partición de datos, escalado, entrenamiento (Regresión Lineal vs Árbol de Decisión) y selección por RMSE. | `train_and_evaluate` | Invocado internamente por el Orchestrator, usa scikit-learn y solicita recomendaciones estratégicas al LLM basadas en métricas. |

## Requisitos previos

- **Entorno de ejecución**: Python 3.13 (o compatible 3.8+).
- **Dependencias**:
  - `google-adk`
  - `litellm`
  - `groq==0.11.0`
  - `pandas>=2.0`
  - `numpy`
  - `scikit-learn`
  - `matplotlib`
  - `seaborn`
  - `streamlit`
  - `openpyxl`
  - `python-dotenv`

## Instalación

Clona el repositorio e instala las dependencias en un entorno virtual aislado:

```bash
git clone <url-del-repositorio>
cd m-agents2/retail_multiagent
python3 -m venv .venv
source .venv/bin/activate # En Windows usa: .venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

Asegúrate de estar en el directorio correcto y ejecuta la aplicación de Streamlit:

```bash
cd retail_multiagent
streamlit run main.py
```

Una vez desplegada la interfaz en tu navegador (usualmente en `http://localhost:8501`):
1. Usa el panel lateral para cargar tu dataset (por ejemplo, el `sample_retail.csv` incluido en el directorio raíz).
2. Revisa la sugerencia del target realizada por el IA, o anúlala y selecciona tu variable objetivo manualmente de la lista.
3. Presiona el botón "🚀 Iniciar Análisis" y observa cómo el agente orquestador coordina la ejecución en la barra de progreso.

## Flujo de ejecución

1. **Carga y Heurísticas**: Subes un archivo en formato CSV o XLSX. El sistema lee el archivo y el `ColumnDetector` infiere inmediatamente la naturaleza de las columnas (numéricas, fechas, categóricas).
2. **Descubrimiento de Inteligencia de Negocio**: Opcionalmente (por defecto activado), el sistema contacta al `DiscoveryAgent` pasándole una pequeña muestra de tus datos y sus nombres de columna para que el LLM deduzca qué columna tiene más sentido comercial predecir.
3. **Inicialización**: Al presionar "Iniciar Análisis", se instancia el `RetailOrchestratorAgent`, el cual almacena los datos y el esquema, y luego instruye recursivamente a la API LLM para seguir un pipeline de 3 pasos lógicos.
4. **Fase de Exploración (EDA)**: El orquestador delega la tarea al subagente de EDA. Se calculan estadísticas descriptivas, matriz de correlación y visualizaciones de distribución del target que luego son resumidas verbalmente por el modelo.
5. **Fase de Limpieza**: A continuación, el orquestador invoca al subagente de limpieza. Éste ejecuta operaciones críticas: limpieza de variables categóricas de alta cardinalidad (probables IDs), imputaciones de NaNs con medianas y modas, codificación categórica y descarte de duplicados, devolviendo un conjunto libre de inconsistencias.
6. **Fase de Predicción**: Con los datos purificados, el orquestador cede el paso al agente predictivo. Se extraen dos modelos (`LinearRegression` y `DecisionTreeRegressor`), se evalúan mediante Error Cuadrático Medio (RMSE) y Coeficiente de Determinación (R²), y el ganador automático sirve de base para que el LLM extraiga una conclusión de negocio final.
7. **Presentación de Resultados**: Finalmente, la aplicación renderiza todo el estado en un panel intuitivo dividido en cuatro pestañas: Resumen de KPIs de negocio, métricas técnicas de exploración, un reporte paramétrico de las mutaciones de limpieza, y una comparación gráfica del modelado y la precisión obtenida.

## Variables de entorno

| Variable | Descripción | Valor por defecto | Requerida |
|---|---|---|---|
| `GROQ_API_KEY` | Credencial de acceso a la infraestructura Groq, utilizada por LiteLLM para procesar las inferencias sobre el modelo `llama-3.1-8b-instant`. | Ninguno | Sí |

## Contribución

> ⚠️ No encontrado en el repositorio.

(Guía recomendada): Crea un fork de este repositorio, crea una nueva rama descriptiva (branch), asegura que las dependencias funcionen localmente ejecutando la app a través de Streamlit con un archivo de prueba. Finalmente, abre un Pull Request documentando exhaustivamente tus mejoras.

## Licencia

> ⚠️ No encontrado en el repositorio.