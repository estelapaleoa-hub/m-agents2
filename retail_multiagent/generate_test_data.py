import pandas as pd
import numpy as np

def generate_retail_data(filename='retail_test.csv'):
    np.random.seed(42)
    n = 500
    df_test = pd.DataFrame({
        'fecha': pd.date_range('2023-01-01', periods=n, freq='D'),
        'categoria': np.random.choice(['Electrónica','Ropa','Alimentos','Hogar','Deportes'], n),
        'producto': np.random.choice([f'Prod_{i}' for i in range(20)], n),
        'cantidad': np.random.randint(1, 50, n),
        'precio_unitario': np.random.uniform(10, 500, n).round(2),
        'ventas': np.random.uniform(100, 5000, n).round(2),
        'region': np.random.choice(['Norte','Sur','Centro','Este','Oeste'], n),
        'descuento': np.random.uniform(0, 0.3, n).round(2),
    })

    # Introducir nulos y duplicados para probar la limpieza
    df_test.loc[np.random.choice(n, 30), 'ventas'] = np.nan
    df_test.loc[np.random.choice(n, 10), 'categoria'] = np.nan
    df_test = pd.concat([df_test, df_test.iloc[:5]])  # duplicados

    df_test.to_csv(filename, index=False)
    print(f"Dataset de prueba generado exitosamente: {filename}")

if __name__ == "__main__":
    generate_retail_data()
