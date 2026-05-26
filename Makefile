# Variables
VENV = .venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip
STREAMLIT = $(VENV)/bin/streamlit

# Default target
.PHONY: all
all: install generate-data run

# Create virtual environment
$(VENV)/bin/activate:
	python3 -m venv $(VENV)
	@echo "Entorno virtual creado."

# Install dependencies
.PHONY: install
install: $(VENV)/bin/activate
	$(PIP) install --upgrade pip
	$(PIP) install -r retail_multiagent/requirements.txt
	@echo "Dependencias instaladas exitosamente."

# Generate test data
.PHONY: generate-data
generate-data:
	cd retail_multiagent && ../$(PYTHON) generate_test_data.py
	@echo "Datos de prueba generados."

# Run Streamlit application
.PHONY: run
run:
	@echo "Iniciando aplicación Streamlit..."
	cd retail_multiagent && ../$(STREAMLIT) run main.py

# Clean virtual environment and temporary files
.PHONY: clean
clean:
	rm -rf $(VENV)
	rm -f retail_multiagent/retail_test.csv
	find . -type d -name "__pycache__" -exec rm -rf {} +
	@echo "Limpieza completada. Entorno virtual y archivos temporales eliminados."

# Help command
.PHONY: help
help:
	@echo "Comandos disponibles:"
	@echo "  make install       - Crea el venv e instala dependencias."
	@echo "  make generate-data - Genera un dataset retail de prueba."
	@echo "  make run           - Ejecuta la aplicación Streamlit."
	@echo "  make all           - Ejecuta install, generate-data y run secuencialmente."
	@echo "  make clean         - Elimina el venv y archivos generados."
