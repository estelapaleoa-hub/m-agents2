import pandas as pd
import numpy as np
from io import StringIO
from sklearn.preprocessing import LabelEncoder
from google.adk.agents import Agent
from google.adk.models import LiteLlm
import litellm
import os
import json
from dotenv import load_dotenv

load_dotenv()

# --- TOOLS ---

def impute_data(df_json, schema_json):
    """Imputación agresiva para asegurar que no queden NaNs."""
    df = pd.read_json(StringIO(df_json))
    schema = json.loads(schema_json)
    imputations = {}
    
    # 1. Imputar numéricos (todos, no solo los del schema)
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        null_count = df[col].isnull().sum()
        if null_count > 0:
            df[col] = df[col].fillna(df[col].median())
            imputations[col] = f"{null_count} (mediana)"
            
    # 2. Imputar categóricos
    cat_cols = df.select_dtypes(include=['object', 'category']).columns
    for col in cat_cols:
        null_count = df[col].isnull().sum()
        if null_count > 0:
            mode_val = df[col].mode()
            if not mode_val.empty:
                df[col] = df[col].fillna(mode_val[0])
                imputations[col] = f"{null_count} (moda)"
            else:
                df[col] = df[col].fillna("Unknown")
                imputations[col] = f"{null_count} (fijo)"

    # 3. Eliminar filas donde el target sea NaN (si aún queda algo)
    target = schema.get("target")
    if target and target in df.columns:
        df = df.dropna(subset=[target])
                    
    return df.to_json(), imputations

def encode_and_dates(df_json, schema_json):
    df = pd.read_json(StringIO(df_json))
    schema = json.loads(schema_json)
    encodings = {}
    date_features = []
    
    # Dates
    for col in schema.get("date_cols", []):
        if col not in df.columns: continue
        try:
            date_series = pd.to_datetime(df[col], errors='coerce')
            df[f"{col}_month"] = date_series.dt.month.fillna(1)
            df[f"{col}_day"] = date_series.dt.dayofweek.fillna(0)
            df = df.drop(columns=[col])
            date_features.append(col)
        except: pass

    # Encoding
    categoricals = schema.get("categoricals", [])
    for col in categoricals:
        if col not in df.columns: continue
        
        # Eliminar columnas con cardinalidad excesiva (posibles IDs no detectados)
        if df[col].nunique() > df.shape[0] * 0.9:
            df = df.drop(columns=[col])
            encodings[col] = "Eliminado (Alta cardinalidad/ID)"
            continue

        if df[col].nunique() <= 20:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
            encodings[col] = "Label Encoding"
        else:
            top_15 = df[col].value_counts().nlargest(15).index
            df[col] = df[col].apply(lambda x: x if x in top_15 else "other")
            df = pd.get_dummies(df, columns=[col], prefix=col, drop_first=True)
            encodings[col] = "One-Hot"
            
    return df.to_json(), encodings, date_features

# --- AGENTE ---

class CleaningAgentWrapper:
    def __init__(self, model_name="groq/llama-3.1-8b-instant"):
        self.llm = LiteLlm(model=model_name)
        self.agent = Agent(
            name="Retail_Cleaning_Agent",
            model=self.llm,
            instruction="""
            Eres un experto en ingeniería de datos. Tu misión es limpiar el dataset para machine learning.
            Asegúrate de que NO queden valores nulos (NaN) bajo ninguna circunstancia.
            Identifica y elimina columnas que parezcan IDs para no confundir al modelo.
            """,
            tools=[impute_data, encode_and_dates]
        )

    def run(self, df, schema):
        # 1. Limpieza inicial de duplicados
        df_no_dup = df.drop_duplicates()
        
        # 2. Imputación
        df_json_imputed, imputations = impute_data(df_no_dup.to_json(), json.dumps(schema))
        
        # 3. Encoding y Fechas
        df_json_final, encodings, date_features = encode_and_dates(df_json_imputed, json.dumps(schema))
        
        df_clean = pd.read_json(StringIO(df_json_final))
        
        # Asegurar de nuevo que no hay NaNs antes de salir (doble check)
        df_clean = df_clean.fillna(0) # Último recurso
        
        report = {
            "imputations": imputations,
            "encodings": encodings,
            "duplicates_removed": len(df) - len(df_no_dup),
            "date_features": date_features,
            "rows_before": len(df),
            "rows_after": len(df_clean)
        }
        
        summary_prompt = f"Resume las acciones de limpieza realizadas: {report}. Confirma que el dato es apto para ML en español."
        response = litellm.completion(
            model=self.llm.model,
            messages=[
                {"role": "system", "content": self.agent.instruction},
                {"role": "user", "content": summary_prompt}
            ],
            api_key=os.getenv("GROQ_API_KEY")
        )
        
        return {
            "df_clean": df_clean,
            "cleaning_report": report,
            "llm_summary": response.choices[0].message.content,
            "feature_names": df_clean.columns.tolist()
        }
