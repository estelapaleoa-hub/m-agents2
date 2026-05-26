# 📊 Análisis Retail Inteligente: Sistema Multiagente

Sistema avanzado de ciencia de datos automatizada para el sector retail. Utiliza una arquitectura multiagente para ejecutar el ciclo completo de análisis: desde el descubrimiento inteligente de variables hasta la recomendación estratégica de negocio.

## 🏗️ Arquitectura del Sistema

El sistema sigue un modelo de capas que separa la interfaz de usuario, la lógica de orquestación y el procesamiento especializado.

### Diagrama de Arquitectura de Componentes

```mermaid
graph TB
    subgraph UI_Layer [Capa de Interfaz]
        Main[main.py: Dashboard Narrativo]
        Styles[ui_components.py: Estilos Premium]
    end

    subgraph Logic_Layer [Capa de Inteligencia y Orquestación]
        ORC[Orchestrator Agent: Coordinador del Pipeline]
        DET[ColumnDetector: Heurísticas de Datos]
        DIS[DiscoveryAgent: Identificación de Target]
    end

    subgraph Agent_Layer [Capa de Agentes Especialistas]
        EDA[EDAAgent: Exploración y Visualización]
        CLN[CleaningAgent: Ingeniería de Características]
        PRD[PredictionAgent: Modelado Predictivo]
    end

    subgraph Infra_Layer [Infraestructura de IA]
        Lite[LiteLLM: Abstracción de Modelos]
        Groq[Groq Cloud: Inferencia LLM]
    end

    Main --- ORC
    Main --- DET
    Main --- DIS
    ORC --- EDA
    ORC --- CLN
    ORC --- PRD
    EDA --- Lite
    CLN --- Lite
    PRD --- Lite
    DIS --- Lite
    ORC --- Lite
    Lite --- Groq

    %% Estilos de colores y fuentes mejorados
    classDef ui_style fill:#e1f5fe,stroke:#01579b,stroke-width:2px,color:#01579b,font-weight:bold;
    classDef logic_style fill:#fff3e0,stroke:#e65100,stroke-width:2px,color:#e65100,font-weight:bold;
    classDef agent_style fill:#f3e5f5,stroke:#4a148c,stroke-width:2px,color:#4a148c,font-weight:bold;
    classDef infra_style fill:#e8f5e9,stroke:#1b5e20,stroke-width:2px,color:#1b5e20,font-weight:bold;

    class Main,Styles ui_style;
    class ORC,DET,DIS logic_style;
    class EDA,CLN,PRD agent_style;
    class Lite,Groq infra_style;
```

## 🔄 Flujo de Red y Datos (Pipeline)

Este diagrama describe cómo viajan los datos y el control a través de los nodos del sistema.

```mermaid
sequenceDiagram
    participant U as Usuario
    participant S as "Streamlit UI"
    participant D as "Discovery Agent"
    participant O as "Orchestrator Agent"
    participant A as "Agentes Especialistas"
    participant L as "LLM (Groq)"

    U->>S: Carga CSV/XLSX
    S->>D: Envía muestra de datos
    D->>L: ¿Cuál es el mejor target?
    L-->>D: Sugerencia (ej. "Total_Sales")
    D-->>S: Propone Target al Usuario
    U->>S: Click en "Iniciar Análisis"
    S->>O: Inicia Pipeline Secuencial
    Note over O,A: Paso 1: Exploración (EDA)
    O->>A: Ejecuta run_eda_step()
    A->>L: Interpreta distribuciones
    Note over O,A: Paso 2: Limpieza
    O->>A: Ejecuta run_cleaning_step()
    A->>S: Transforma Dataset (In-memory)
    Note over O,A: Paso 3: Predicción
    O->>A: Ejecuta run_prediction_step()
    A->>L: Genera recomendaciones de negocio
    O-->>S: Entrega Reporte Consolidado
    S->>U: Muestra Dashboard con Pestañas
```

## 🤖 Los Agentes y sus Roles

| Agente | Responsabilidad | Acción Clave y Capacidades |
| :--- | :--- | :--- |
| **Supervisor (Orchestrator)** | Director de Proyecto. | Gestiona el estado y asegura la ejecución secuencial del pipeline con narrativa final. |
| **Discovery Agent** | Analista de Negocio. | Detección automática de variables (IDs, fechas, categorías) y selección inteligente de target. |
| **EDA Agent** | Estadístico Visual. | Genera histogramas y matrices de correlación con interpretación de insights de IA. |
| **Cleaning Agent** | Ingeniero de Datos. | Tratamiento inteligente de nulos, eliminación de duplicados y *Feature Engineering* (fechas). |
| **Prediction Agent** | Científico de Datos. | Entrenamiento Auto-ML (LR/DT), selección por RMSE y traducción a recomendaciones estratégicas. |

## 🛠️ Tecnologías Utilizadas

- **Frontend:** Streamlit (Layout Wide, Custom CSS).
- **Orquestación:** Google ADK Agents.
- **Modelos de Lenguaje:** Llama 3.1 (vía Groq) para inferencia de alto rendimiento.
- **Procesamiento de Datos:** Pandas, NumPy, Scikit-Learn.
- **Visualización:** Matplotlib, Seaborn.
- **Abstracción:** LiteLLM.

## 🛠️ Instalación y Uso

El proyecto incluye un `Makefile` para automatizar tareas en macOS y Linux, y comandos estándar para Windows.

### 1. Requisitos Previos
- Python 3.10 o superior.
- Una `GROQ_API_KEY` válida.

### 2. Configurar Entorno
Crea un archivo `.env` en la raíz del proyecto o dentro de `retail_multiagent/`:
```env
GROQ_API_KEY=tu_api_key_aqui
```

### 3. Instalación y Ejecución

#### 🍎 macOS / 🐧 Linux (Vía Makefile)
Si tienes `make` instalado, puedes usar estos comandos rápidos:
- **Instalar todo:** `make install`
- **Generar datos de prueba:** `make generate-data`
- **Ejecutar App:** `make run`
- **Limpiar entorno:** `make clean`

#### 🪟 Windows (Comandos estándar)
Si estás en Windows (PowerShell o CMD), ejecuta:
```powershell
# 1. Crear entorno virtual e instalar dependencias
python -m venv .venv
.\.venv\Scripts\activate
pip install -r retail_multiagent/requirements.txt

# 2. Generar datos de prueba (Opcional)
cd retail_multiagent
python generate_test_data.py

# 3. Ejecutar la aplicación
streamlit run main.py
```
