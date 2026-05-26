from google.adk.agents import Agent
from google.adk.models import LiteLlm
from agents.eda_agent import EDAAgentWrapper
from agents.cleaning_agent import CleaningAgentWrapper
from agents.prediction_agent import PredictionAgentWrapper
import litellm
import json
import os
from dotenv import load_dotenv

load_dotenv()

class RetailOrchestratorAgent:
    def __init__(self, model_name="groq/llama-3.1-8b-instant"):
        self.llm = LiteLlm(model=model_name)
        self.model_name = model_name
        
        # Estado interno para persistencia entre herramientas
        self.state = {
            "df": None,
            "df_clean": None,
            "schema": None,
            "results": {
                "eda": None,
                "cleaning": None,
                "prediction": None
            }
        }
        
        # Instanciar wrappers de sub-agentes
        self.eda_wrapper = EDAAgentWrapper(model_name)
        self.cleaning_wrapper = CleaningAgentWrapper(model_name)
        self.prediction_wrapper = PredictionAgentWrapper(model_name)

        # Definir herramientas
        def run_eda_step():
            """Ejecuta el análisis exploratorio de datos (EDA). No requiere parámetros."""
            if self.state["df"] is None or self.state["schema"] is None:
                return "Error: Dataset o schema no cargados en el estado."
            try:
                self.state["results"]["eda"] = self.eda_wrapper.run(self.state["df"], self.state["schema"])
                return "EDA completado exitosamente."
            except Exception as e:
                return f"Error en EDA: {str(e)}"

        def run_cleaning_step():
            """Ejecuta la limpieza y preprocesamiento de datos. No requiere parámetros."""
            if self.state["df"] is None or self.state["schema"] is None:
                return "Error: Dataset o schema no cargados."
            try:
                self.state["results"]["cleaning"] = self.cleaning_wrapper.run(self.state["df"], self.state["schema"])
                self.state["df_clean"] = self.state["results"]["cleaning"]["df_clean"]
                return "Limpieza completada. Dataset listo para predicción."
            except Exception as e:
                return f"Error en Limpieza: {str(e)}"

        def run_prediction_step():
            """Ejecuta el modelado predictivo sobre los datos limpios. No requiere parámetros."""
            df_to_use = self.state["df_clean"] if self.state["df_clean"] is not None else self.state["df"]
            if df_to_use is None or self.state["schema"] is None:
                return "Error: No hay datos disponibles para predecir."
            try:
                self.state["results"]["prediction"] = self.prediction_wrapper.run(df_to_use, self.state["schema"])
                return "Modelado predictivo finalizado."
            except Exception as e:
                return f"Error en Predicción: {str(e)}"

        self.available_tools = {
            "run_eda_step": run_eda_step,
            "run_cleaning_step": run_cleaning_step,
            "run_prediction_step": run_prediction_step
        }

        # Crear el Agente Supervisor (para metadatos e instrucciones)
        self.agent = Agent(
            name="Retail_Supervisor_Agent",
            model=self.llm,
            description="Agente supervisor que coordina el flujo de análisis de retail.",
            instruction="""
            Eres el Director de Proyecto de Analítica. Tu objetivo es ejecutar un pipeline secuencial:
            1. Ejecuta 'run_eda_step'.
            2. Ejecuta 'run_cleaning_step'.
            3. Ejecuta 'run_prediction_step'.
            
            IMPORTANTE: Estas funciones NO aceptan parámetros. No intentes pasarles ningún argumento.
            Debes seguir este orden estrictamente. 
            Al finalizar la ejecución de las herramientas, genera un resumen ejecutivo breve en español.
            """,
            tools=[run_eda_step, run_cleaning_step, run_prediction_step]
        )

    def set_data(self, df, schema):
        self.state["df"] = df
        self.state["schema"] = schema

    def run_pipeline(self):
        """Ejecuta el agente usando un loop manual de herramientas con litellm."""
        yield "Agente Supervisor iniciando coordinación..."
        
        messages = [
            {"role": "system", "content": self.agent.instruction},
            {"role": "user", "content": "Inicia el pipeline de análisis retail completo sobre el dataset cargado. Llama a las herramientas en orden y sin parámetros."}
        ]
        
        # Definición de herramientas para litellm (especificando explícitamente que no hay parámetros)
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "run_eda_step",
                    "description": "Ejecuta el análisis exploratorio de datos (EDA).",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "run_cleaning_step",
                    "description": "Ejecuta la limpieza y preprocesamiento de datos.",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "run_prediction_step",
                    "description": "Ejecuta el modelado predictivo sobre los datos limpios.",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False
                    }
                }
            }
        ]

        # Loop de ejecución del Agente (hasta 5 turnos para evitar loops infinitos)
        for _ in range(5):
            response = litellm.completion(
                model=self.model_name,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                api_key=os.getenv("GROQ_API_KEY")
            )
            
            response_message = response.choices[0].message
            messages.append(response_message)
            
            # Si el modelo quiere usar herramientas
            if response_message.tool_calls:
                for tool_call in response_message.tool_calls:
                    function_name = tool_call.function.name
                    yield f"Supervisor ejecutando: {function_name}..."
                    
                    # Ejecutar herramienta local
                    tool_func = self.available_tools.get(function_name)
                    if tool_func:
                        result = tool_func()
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": result
                        })
                    else:
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": "Error: Herramienta no encontrada."
                        })
            else:
                # El modelo respondió con texto final
                self.state["summary"] = response_message.content
                break
        
        yield "Análisis finalizado por el Supervisor."

    def get_full_report(self):
        report = self.state["results"].copy()
        report["llm_summary"] = self.state.get("summary", "Análisis completado satisfactoriamente.")
        return report
