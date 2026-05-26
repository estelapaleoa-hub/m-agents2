import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO, StringIO
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import mean_squared_error, r2_score
from google.adk.agents import Agent
from google.adk.models import LiteLlm
import litellm
import os
import json
from dotenv import load_dotenv

load_dotenv()

# --- TOOLS ---

def train_and_evaluate(df_json, target):
    df = pd.read_json(StringIO(df_json))
    X = df.drop(columns=[target])
    y = df[target]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Models
    lr = LinearRegression().fit(X_train_scaled, y_train)
    dt = DecisionTreeRegressor(max_depth=5, random_state=42).fit(X_train_scaled, y_train)

    y_pred_lr = lr.predict(X_test_scaled)
    y_pred_dt = dt.predict(X_test_scaled)

    metrics = {
        "lr": {"rmse": np.sqrt(mean_squared_error(y_test, y_pred_lr)), "r2": r2_score(y_test, y_pred_lr)},
        "dt": {"rmse": np.sqrt(mean_squared_error(y_test, y_pred_dt)), "r2": r2_score(y_test, y_pred_dt)}
    }

    best_name = "Regresión Lineal" if metrics["lr"]["rmse"] < metrics["dt"]["rmse"] else "Árbol de Decisión"
    best_pred = y_pred_lr if best_name == "Regresión Lineal" else y_pred_dt

    # Plots
    plt.figure(figsize=(8, 4))
    sns.barplot(x=['Reg. Lineal', 'Árbol Dec.'], y=[metrics["lr"]["rmse"], metrics["dt"]["rmse"]])
    buf_comp = BytesIO()
    plt.savefig(buf_comp, format='png')
    plt.close()

    plt.figure(figsize=(8, 4))
    plt.scatter(y_test, best_pred, alpha=0.5)
    plt.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--')
    buf_pred = BytesIO()
    plt.savefig(buf_pred, format='png')
    plt.close()

    return metrics, best_name, buf_comp.getvalue(), buf_pred.getvalue(), y_test, best_pred

# --- AGENTE ---

class PredictionAgentWrapper:
    def __init__(self, model_name="groq/llama-3.1-8b-instant"):
        self.llm = LiteLlm(model=model_name)
        self.agent = Agent(
            name="Retail_Prediction_Agent",
            model=self.llm,
            instruction="""
            Eres un científico de datos senior. Tu objetivo es predecir ventas retail.
            1. Evalúa múltiples modelos y selecciona el mejor.
            2. Interpreta los errores del modelo en términos de negocio.
            3. Responde en español con recomendaciones estratégicas.
            """,
            tools=[train_and_evaluate]
        )

    def run(self, df_clean, schema):
        target = schema["target"]
        metrics, best_name, plot_comp, plot_pred, y_test, y_pred = train_and_evaluate(df_clean.to_json(), target)

        summary_prompt = f"Mejor modelo: {best_name}. Métricas: {metrics}. Explica qué significa esto para el negocio en español."
        response = litellm.completion(
            model=self.llm.model,
            messages=[
                {"role": "system", "content": self.agent.instruction},
                {"role": "user", "content": summary_prompt}
            ],
            api_key=os.getenv("GROQ_API_KEY")
        )

        return {
            "rmse_lr": metrics["lr"]["rmse"],
            "rmse_dt": metrics["dt"]["rmse"],
            "r2_lr": metrics["lr"]["r2"],
            "r2_dt": metrics["dt"]["r2"],
            "best_model_name": best_name,
            "plot_comparison": plot_comp,
            "plot_predictions": plot_pred,
            "llm_summary": response.choices[0].message.content,
            "predictions_by_category": None 
        }
