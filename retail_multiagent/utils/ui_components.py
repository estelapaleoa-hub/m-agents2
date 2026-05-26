import streamlit as st

def apply_custom_css():
    """
    Se eliminan los estilos personalizados para restaurar la legibilidad nativa 
    de Streamlit (compatible con modo claro y oscuro).
    """
    pass

def card_container(title, content_func):
    """Contenedor nativo sin estilos CSS intrusivos."""
    with st.container():
        st.subheader(title)
        content_func()
        st.divider()
