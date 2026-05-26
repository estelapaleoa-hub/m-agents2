import pandas as pd
import numpy as np

class ColumnDetector:
    @staticmethod
    def detect(df):
        schema = {
            "target": None,
            "categoricals": [],
            "numerics": [],
            "date_cols": [],
            "product_category_col": None,
            "n_rows": df.shape[0],
            "n_cols": df.shape[1]
        }

        # Detect dates
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                schema["date_cols"].append(col)
            elif "date" in col.lower() or "fecha" in col.lower() or "time" in col.lower() or "period" in col.lower():
                try:
                    pd.to_datetime(df[col], errors='raise')
                    schema["date_cols"].append(col)
                except:
                    pass

        # Detect numerics and potential target
        target_patterns = ['sales', 'ventas', 'revenue', 'amount', 'monto', 'total', 'precio', 'price', 'ingreso']
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Filter out IDs from numerics
        potential_numerics = []
        for col in numeric_cols:
            is_id = "id" in col.lower() and df[col].nunique() > df.shape[0] * 0.9
            if not is_id:
                potential_numerics.append(col)
        
        schema["numerics"] = potential_numerics

        # Identify target
        best_target = None
        # First by name
        for col in potential_numerics:
            if any(p in col.lower() for p in target_patterns):
                best_target = col
                break
        
        # If not found by name, pick numeric with high variance/range
        if not best_target and potential_numerics:
            best_target = df[potential_numerics].var().idxmax()
        
        schema["target"] = best_target

        # Detect categoricals
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        # Add low cardinality numerics that are not target
        for col in potential_numerics:
            if col != best_target and df[col].nunique() < 20:
                if col not in categorical_cols:
                    categorical_cols.append(col)
        
        # Remove date cols from categoricals if they were accidentally included
        categorical_cols = [c for c in categorical_cols if c not in schema["date_cols"]]
        schema["categoricals"] = categorical_cols

        # Detect product category column
        cat_patterns = ['category', 'categoria', 'product_type', 'tipo', 'departamento', 'department']
        for col in categorical_cols:
            if any(p in col.lower() for p in cat_patterns):
                schema["product_category_col"] = col
                break
        
        # Fallback for product category
        if not schema["product_category_col"] and categorical_cols:
            # Pick one with reasonable cardinality
            for col in categorical_cols:
                if 2 < df[col].nunique() < 50:
                    schema["product_category_col"] = col
                    break

        return schema

    @staticmethod
    def summarize_schema(schema):
        summary = f"### Esquema Detectado\n"
        summary += f"- **Filas**: {schema['n_rows']}, **Columnas**: {schema['n_cols']}\n"
        summary += f"- **Target (Ventas)**: `{schema['target']}`\n"
        summary += f"- **Categoría de Producto**: `{schema['product_category_col']}`\n"
        summary += f"- **Columnas Numéricas**: {', '.join(schema['numerics']) if schema['numerics'] else 'Ninguna'}\n"
        summary += f"- **Columnas Categóricas**: {', '.join(schema['categoricals']) if schema['categoricals'] else 'Ninguna'}\n"
        summary += f"- **Columnas de Fecha**: {', '.join(schema['date_cols']) if schema['date_cols'] else 'Ninguna'}\n"
        return summary
