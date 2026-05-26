import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO, StringIO
from google.adk.agents import Agent
from google.adk.models import LiteLlm
import litellm
import os
import json
from dotenv import load_dotenv

load_dotenv()

# --- HERRAMIENTAS (TOOLS) ---

def calculate_statistics(df_json, schema_json):
    """Calcula estadísticas descriptivas y nulos del dataset."""
    df = pd.read_json(StringIO(df_json))
    schema = json.loads(schema_json)
    target = schema["target"]
    
    stats = {
        "target_stats": df[target].describe().to_dict() if target else {},
        "null_pct": (df.isnull().sum() / len(df) * 100).to_dict(),
        "duplicates": int(df.duplicated().sum()),
        "categorical_counts": {}
    }
    
    for col in schema["categoricals"][:3]:
        stats["categorical_counts"][col] = df[col].value_counts().head(5).to_dict()
        
    return json.dumps(stats)

def generate_eda_plots(df_json, schema_json):
    """Genera histograma del target y matriz de correlación. Retorna bytes de las imágenes."""
    df = pd.read_json(StringIO(df_json))
    schema = json.loads(schema_json)
    target = schema["target"]
    numerics = schema["numerics"]
    
    plots = {}
    
    # Histograma
    if target:
        plt.figure(figsize=(8, 4))
        sns.histplot(df[target].dropna(), kde=True)
        buf = BytesIO()
        plt.savefig(buf, format='png')
        plt.close()
        plots["histogram"] = buf.getvalue()
        
    # Correlación
    if len(numerics) >= 2:
        plt.figure(figsize=(8, 6))
        sns.heatmap(df[numerics].corr(), annot=True, cmap='coolwarm')
        buf = BytesIO()
        plt.savefig(buf, format='png')
        plt.close()
        plots["correlation"] = buf.getvalue()
        
    return plots

# --- AGENTE EDA ---

class EDAAgentWrapper:
    def __init__(self, model_name="groq/llama-3.1-8b-instant"):
        self.llm = LiteLlm(model=model_name)
        self.agent = Agent(
            name="Retail_EDA_Agent",
            model=self.llm,
            description="Agente experto en análisis exploratorio de datos para retail.",
            instruction="""
            Eres un analista de datos senior. Tu objetivo es inspeccionar un dataset de retail.
            1. Usa la herramienta 'calculate_statistics' para entender la calidad y distribución.
            2. Usa 'generate_eda_plots' para visualizar los datos.
            3. Analiza los resultados y genera un informe ejecutivo en español.
            """,
            tools=[calculate_statistics, generate_eda_plots]
        )

    def run(self, df, schema):
        df_json = df.to_json()
        stats_str = calculate_statistics(df_json, json.dumps(schema))
        plots = generate_eda_plots(df_json, json.dumps(schema))
        
        summary_prompt = f"Basado en estas estadísticas: {stats_str}, genera el informe de EDA solicitado en español."
        response = litellm.completion(
            model=self.llm.model,
            messages=[
                {"role": "system", "content": self.agent.instruction},
                {"role": "user", "content": summary_prompt}
            ],
            api_key=os.getenv("GROQ_API_KEY")
        )
        
        return {
            "stats": json.loads(stats_str),
            "plot_histogram": plots.get("histogram"),
            "plot_correlation": plots.get("correlation"),
            "llm_summary": response.choices[0].message.content
        }
