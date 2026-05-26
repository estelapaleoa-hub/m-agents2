import pandas as pd
import json
import os
import litellm
from google.adk.agents import Agent
from google.adk.models import LiteLlm
from dotenv import load_dotenv

load_dotenv()

class DiscoveryAgent:
    def __init__(self, model_name="groq/llama-3.1-8b-instant"):
        self.llm = LiteLlm(model=model_name)
        self.model_name = model_name
        self.agent = Agent(
            name="Retail_Discovery_Agent",
            model=self.llm,
            description="Agente encargado de identificar la estructura de negocio y el objetivo de análisis.",
            instruction="""
            Eres un Arquitecto de Datos experto en Retail. Tu tarea es analizar los metadatos de un dataset 
            y determinar cuál es la columna 'Target' (el objetivo a predecir o analizar, usualmente ventas, ingresos o demanda).
            
            Debes devolver una respuesta en formato JSON con dos campos:
            1. 'target_column': El nombre exacto de la columna seleccionada.
            2. 'reasoning': Una explicación muy breve (1 oración) de por qué esa columna es el mejor objetivo.
            """
        )

    def run(self, df):
        """Analiza el dataframe y sugiere un target."""
        columns = df.columns.tolist()
        sample_data = df.head(3).to_json()
        
        prompt = f"""
        Analiza las siguientes columnas de un dataset de retail: {columns}
        
        Aquí tienes una muestra de los datos:
        {sample_data}
        
        Basado en tu experiencia en retail, ¿cuál es la columna que representa el indicador de rendimiento clave (KPI) 
        que deberíamos predecir para mejorar el negocio? 
        
        Responde estrictamente en formato JSON:
        {{
            "target_column": "nombre_de_la_columna",
            "reasoning": "explicación breve"
        }}
        """
        
        response = litellm.completion(
            model=self.model_name,
            messages=[
                {"role": "system", "content": self.agent.instruction},
                {"role": "user", "content": prompt}
            ],
            response_format={ "type": "json_object" },
            api_key=os.getenv("GROQ_API_KEY")
        )
        
        try:
            return json.loads(response.choices[0].message.content)
        except:
            
            return {
                "target_column": columns[0], 
                "reasoning": "No se pudo determinar con certeza, usando la primera columna por defecto."
            }
