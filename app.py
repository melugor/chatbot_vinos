import streamlit as st
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from io import BytesIO
import ollama
import json
import os

# Importar módulos personalizados
from chatbot_vinos import ChatbotVinos
from utils.file_processors import FileProcessor

# =========================
# Configuración de página
# =========================
st.set_page_config(
    page_title="🍷 Chatbot Inteligente de Vinos",
    page_icon="🍷",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================
# CSS personalizado
# =========================
st.markdown("""
<style>
    .main-header {
        text-align: center;
        color: #8B0000;
        font-size: 2.5em;
        margin-bottom: 0.5em;
    }
    .user-badge {
        background: linear-gradient(90deg, #8B0000, #DC143C);
        color: white;
        padding: 0.5em 1em;
        border-radius: 20px;
        display: inline-block;
        margin: 0.5em 0;
    }
    .quality-good {
        background-color: #d4edda;
        border-left: 5px solid #28a745;
        padding: 1em;
        border-radius: 5px;
    }
    .quality-bad {
        background-color: #f8d7da;
        border-left: 5px solid #dc3545;
        padding: 1em;
        border-radius: 5px;
    }
    .chat-message {
        background-color: #f8f9fa;
        padding: 1em;
        border-radius: 10px;
        margin: 0.5em 0;
        border-left: 4px solid #007bff;
    }
    .login-info {
        background-color: #e3f2fd;
        border: 1px solid #90caf9;
        border-radius: 8px;
        padding: 1em;
        margin: 1em 0;
        font-size: 0.9em;
    }
    .parameter-range {
        font-size: 0.8em;
        color: #666;
        font-style: italic;
    }
</style>
""", unsafe_allow_html=True)

# =========================
# Inicialización
# =========================
@st.cache_resource
def load_models():
    """Cargar modelos de ML"""
    try:
        modelo = joblib.load("vino_model.pkl")
        scaler = joblib.load("scaler.pkl")
        return modelo, scaler
    except FileNotFoundError as e:
        st.error(f"❌ Error cargando modelos: {e}")
        st.info("💡 Asegúrese de que los archivos vino_model.pkl y scaler.pkl estén en el directorio principal")
        st.stop()

@st.cache_resource
def initialize_chatbot():
    """Inicializar chatbot"""
    return ChatbotVinos()

@st.cache_resource
def initialize_file_processor():
    """Inicializar procesador de archivos"""
    return FileProcessor()

# Cargar recursos
modelo, scaler = load_models()
chatbot = initialize_chatbot()
file_processor = initialize_file_processor()

# =========================
# Estado de sesión
# =========================
def init_session_state():
    """Inicializar variables de estado"""
    default_values = {
        'usuario_tipo': None,
        'authenticated': False,
        'wine_analysis_done': False,
        'wine_quality': None,
        'wine_values': {},
        'chat_history': [],
        'uploaded_files_content': {},
        'pdf_ready': False,
        'analysis_count': 0,
        'chat_count': 0
    }
    
    for key, value in default_values.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_session_state()

# =========================
# Header principal
# =========================
st.markdown('<h1 class="main-header">🍷 Sistema Inteligente de Análisis de Vinos</h1>', unsafe_allow_html=True)
st.markdown("---")

# =========================
# Función de autenticación
# =========================
def authenticate_user():
    """Panel de autenticación"""
    st.subheader("🔐 Inicio de Sesión")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        with st.form("login_form"):            
            usuario = st.text_input("👤 Usuario", placeholder="Ingrese su usuario")
            clave = st.text_input("🔑 Contraseña", type="password", placeholder="Ingrese su contraseña")
            
            login_btn = st.form_submit_button("🚀 Iniciar Sesión", use_container_width=True)
            
            if login_btn:
                if usuario == "operario" and clave == "operario123":
                    st.session_state.usuario_tipo = "operario"
                    st.session_state.authenticated = True
                    st.success("✅ ¡Bienvenido Operario!")
                    st.rerun()
                elif usuario == "gerente" and clave == "gerente123":
                    st.session_state.usuario_tipo = "gerente"
                    st.session_state.authenticated = True
                    st.success("✅ ¡Bienvenido Gerente!")
                    st.rerun()
                else:
                    st.error("❌ Credenciales incorrectas")

# =========================
# Función para subir archivos
# =========================
def file_upload_section():
    """Sección de carga de archivos"""
    st.subheader("📁 Carga de Documentos")
    
    uploaded_files = st.file_uploader(
        "Sube archivos para análisis (PDF, DOCX, XLSX, CSV)",
        type=['pdf', 'docx', 'xlsx', 'csv', 'txt'],
        accept_multiple_files=True,
        help="Los archivos se procesarán automáticamente para consultas posteriores"
    )
    
    if uploaded_files:
        with st.spinner("📄 Procesando archivos..."):
            for file in uploaded_files:
                if file.name not in st.session_state.uploaded_files_content:
                    try:
                        content = file_processor.process_file(file)
                        st.session_state.uploaded_files_content[file.name] = content
                        st.success(f"✅ Archivo procesado: {file.name}")
                    except Exception as e:
                        st.error(f"❌ Error procesando {file.name}: {str(e)}")
        
        # Mostrar resumen de archivos procesados
        if st.session_state.uploaded_files_content:
            with st.expander("📋 Archivos Procesados"):
                for filename, content in st.session_state.uploaded_files_content.items():
                    st.write(f"**{filename}**")
                    st.write(f"Contenido: {len(content)} caracteres")
                    
                    # Generar resumen automático
                    if st.button(f"📝 Generar Resumen de {filename}", key=f"summary_{filename}"):
                        with st.spinner("🧠 Generando resumen..."):
                            summary = chatbot.generate_file_summary(content[:2000])  # Limitar contenido
                            st.info(f"**Resumen de {filename}:**\n{summary}")

# =========================
# Análisis de vino
# =========================
def wine_analysis_section():
    """Sección de análisis de vino"""
    st.subheader("🧪 Análisis de Calidad del Vino")
    
    # Características del vino con rangos típicos y valores para vino de buena calidad
    wine_params = {
        "fixed acidity": {"range": "4.6-15.9", "good_value": 8.5, "unit": "g/L"},
        "volatile acidity": {"range": "0.12-1.58", "good_value": 0.4, "unit": "g/L"},
        "citric acid": {"range": "0.0-1.0", "good_value": 0.3, "unit": "g/L"},
        "residual sugar": {"range": "0.9-15.5", "good_value": 2.5, "unit": "g/L"},
        "chlorides": {"range": "0.01-0.61", "good_value": 0.08, "unit": "g/L"},
        "free sulfur dioxide": {"range": "1-72", "good_value": 25.0, "unit": "mg/L"},
        "total sulfur dioxide": {"range": "6-289", "good_value": 120.0, "unit": "mg/L"},
        "density": {"range": "0.99-1.00", "good_value": 0.9965, "unit": "g/cm³"},
        "pH": {"range": "2.74-4.01", "good_value": 3.3, "unit": ""},
        "sulphates": {"range": "0.33-2.0", "good_value": 0.65, "unit": "g/L"},
        "alcohol": {"range": "8.4-14.9", "good_value": 11.5, "unit": "% vol"}
    }
    
    with st.form("wine_analysis_form"):
        st.info("🔬 **Ingrese los parámetros fisicoquímicos del vino:**")
        
        col1, col2 = st.columns(2)
        valores = {}
        
        param_list = list(wine_params.keys())
        
        for i, feature in enumerate(param_list):
            col = col1 if i < len(param_list)//2 else col2
            with col:
                param_info = wine_params[feature]
                label = feature.replace('_', ' ').title()
                
                valores[feature] = st.number_input(
                    label,
                    value=float(param_info["good_value"]),
                    format="%.4f",
                    step=0.001,
                    key=f"wine_{feature}",
                    help=f"Rango típico: {param_info['range']} {param_info['unit']}"
                )
                
                # Mostrar rango debajo del input
                st.markdown(f'<p class="parameter-range">Rango: {param_info["range"]} {param_info["unit"]}</p>', 
                           unsafe_allow_html=True)
        
        analyze_btn = st.form_submit_button("🔍 Analizar Vino", use_container_width=True)
        
        if analyze_btn:
            try:
                # Realizar predicción
                X = np.array(list(valores.values())).reshape(1, -1)
                X_scaled = scaler.transform(X)
                prediccion = modelo.predict(X_scaled)[0]
                probabilidad = modelo.predict_proba(X_scaled)[0]
                
                # Guardar resultados
                st.session_state.wine_quality = "Bueno" if prediccion == 1 else "Malo"
                st.session_state.wine_values = valores.copy()
                st.session_state.wine_analysis_done = True
                st.session_state.pdf_ready = True
                st.session_state.analysis_count += 1  # Incrementar contador
                
                # Mostrar resultados (sin los valores detallados)
                quality_class = "quality-good" if st.session_state.wine_quality == "Bueno" else "quality-bad"
                
                st.markdown(f"""
                <div class="{quality_class}">
                    <h3>🎯 Resultado del Análisis</h3>
                    <p><strong>Calidad Predicha:</strong> {st.session_state.wine_quality}</p>
                    <p><strong>Nivel de Confianza:</strong> {max(probabilidad)*100:.1f}%</p>
                    <p><strong>Análisis #:</strong> {st.session_state.analysis_count}</p>
                </div>
                """, unsafe_allow_html=True)
                
                if st.session_state.wine_quality == "Bueno":
                    st.balloons()
                    st.success("✅ ¡Excelente! Este lote cumple con los estándares de calidad.")
                else:
                    st.error("⚠️ Atención: Este lote requiere revisión antes de continuar con el procesamiento.")
                
            except Exception as e:
                st.error(f"❌ Error en el análisis: {str(e)}")

# =========================
# Chat inteligente
# =========================
def chat_section():
    """Sección de chat inteligente"""
    st.subheader("💬 Asistente Virtual Enológico")
    
    # Mostrar contexto actual
    context_items = []
    if st.session_state.wine_analysis_done:
        context_items.append(f"🍷 Análisis de vino: {st.session_state.wine_quality}")
    if st.session_state.uploaded_files_content:
        context_items.append(f"📁 {len(st.session_state.uploaded_files_content)} archivos procesados")
    
    if context_items:
        st.info("📋 **Contexto disponible:** " + " | ".join(context_items))
    
    # Preguntas sugeridas según el usuario
    if st.session_state.usuario_tipo == "gerente":
        suggestions = [
            "¿Cómo puedo mejorar la calidad de este vino?",
            "¿Qué factores están afectando la calidad?",
            "¿Cuáles son las mejores prácticas para la fermentación?",
            "¿Qué dice la documentación sobre este proceso?"
        ]
    else:  # operario
        suggestions = [
            "¿Está bien este lote para procesar?",
            "¿Qué debo hacer con este vino?",
            "¿Cuáles son los pasos a seguir?",
            "¿Hay algo importante en los documentos?"
        ]
    
    st.write("💡 **Preguntas sugeridas:**")
    cols = st.columns(2)
    for i, suggestion in enumerate(suggestions):
        with cols[i % 2]:
            if st.button(suggestion, key=f"suggestion_{i}"):
                st.session_state.current_question = suggestion
    
    # Input de chat
    user_question = st.text_area(
        "🤔 **Tu pregunta:**",
        value=st.session_state.get('current_question', ''),
        height=100,
        placeholder="Escribe tu pregunta aquí... Puedo ayudarte con el análisis del vino, documentos subidos, o preguntas generales sobre enología."
    )
    
    col1, col2 = st.columns([3, 1])
    with col1:
        ask_btn = st.button("🚀 Preguntar", use_container_width=True)
    with col2:
        clear_btn = st.button("🗑️ Limpiar Chat")
    
    if clear_btn:
        st.session_state.chat_history = []
        st.session_state.chat_count = 0  # Resetear contador
        st.rerun()
    
    if ask_btn and user_question.strip():
        with st.spinner("🧠 Pensando..."):
            try:
                # Preparar contexto
                context = {
                    'wine_analysis': {
                        'quality': st.session_state.wine_quality,
                        'values': st.session_state.wine_values
                    } if st.session_state.wine_analysis_done else None,
                    'user_type': st.session_state.usuario_tipo,
                    'uploaded_files': st.session_state.uploaded_files_content
                }
                
                # Generar respuesta
                response = chatbot.generate_response(user_question, context)
                
                # Guardar en historial
                st.session_state.chat_history.append({
                    'question': user_question,
                    'response': response,
                    'timestamp': datetime.now().strftime("%H:%M:%S")
                })
                
                # Incrementar contador de chat
                st.session_state.chat_count += 1
                
                # Limpiar pregunta actual
                if 'current_question' in st.session_state:
                    del st.session_state.current_question
                
            except Exception as e:
                st.error(f"❌ Error generando respuesta: {str(e)}")
                st.info("💡 Asegúrese de que Ollama esté ejecutándose: `ollama serve`")
    
    # Mostrar historial de chat
    if st.session_state.chat_history:
        st.markdown("### 📝 Historial de Conversación")
        for i, chat in enumerate(reversed(st.session_state.chat_history[-5:])):  # Últimos 5
            with st.expander(f"💬 {chat['timestamp']} - {chat['question'][:50]}..."):
                st.markdown(f"""
                <div class="chat-message">
                    <strong>❓ Pregunta:</strong> {chat['question']}<br><br>
                    <strong>🤖 Respuesta:</strong><br>
                    {chat['response']}
                </div>
                """, unsafe_allow_html=True)

# =========================
# Generación de PDF
# =========================
def pdf_section():
    """Sección de generación de PDF"""
    if not st.session_state.pdf_ready:
        st.info("📊 Realiza un análisis de vino para habilitar la generación de reportes.")
        return
    
    st.subheader("📄 Generar Reporte")
    
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"📊 **Estado:** Análisis completado - Calidad: **{st.session_state.wine_quality}**")
    
    with col2:
        if st.button("📥 Generar Reporte PDF", use_container_width=True):
            with st.spinner("📑 Generando reporte..."):
                try:
                    pdf_buffer = chatbot.generate_pdf_report(
                        st.session_state.usuario_tipo,
                        st.session_state.wine_quality,
                        st.session_state.wine_values,
                        st.session_state.chat_history
                    )
                    
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"Reporte_Vino_{st.session_state.usuario_tipo}_{timestamp}.pdf"
                    
                    st.download_button(
                        label="⬇️ Descargar Reporte",
                        data=pdf_buffer,
                        file_name=filename,
                        mime="application/pdf",
                        use_container_width=True
                    )
                    
                    st.success("✅ ¡Reporte generado exitosamente!")
                    
                except Exception as e:
                    st.error(f"❌ Error generando PDF: {str(e)}")

# =========================
# Función principal
# =========================
def main():
    """Función principal de la aplicación"""
    
    if not st.session_state.authenticated:
        # Panel de login
        authenticate_user()
        
        # Información adicional sin autenticación
        st.markdown("---")
        st.info("ℹ️ **Para acceder a todas las funcionalidades, por favor inicie sesión.**")
        
    else:
        # Usuario autenticado
        st.markdown(f'<div class="user-badge">👤 Conectado como: {st.session_state.usuario_tipo.upper()}</div>', 
                   unsafe_allow_html=True)
        
        # Botón de cerrar sesión
        if st.sidebar.button("🚪 Cerrar Sesión"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
        
        # Navegación por pestañas
        tab1, tab2, tab3, tab4 = st.tabs(["🧪 Análisis", "💬 Chat", "📁 Archivos", "📄 Reportes"])
        
        with tab1:
            wine_analysis_section()
        
        with tab2:
            chat_section()
        
        with tab3:
            file_upload_section()
        
        with tab4:
            pdf_section()

# =========================
# Sidebar con información
# =========================
with st.sidebar:
    st.header("ℹ️ Información del Sistema")
    st.info("""
    **🍷 Sistema de Análisis de Vinos**
    
    **Funcionalidades:**
    - 🧪 Análisis de calidad predictivo
    - 💬 Asistente IA conversacional  
    - 📁 Procesamiento de documentos
    - 📊 Reportes personalizados
    
    **Usuarios:**
    - 👷 Operario: Análisis básico
    - 👨‍💼 Gerente: Análisis completo + sugerencias
    """)
    
    if st.session_state.authenticated:
        st.success(f"✅ Sesión activa: {st.session_state.usuario_tipo}")
        
        # Información adicional del último análisis
        if st.session_state.wine_analysis_done:
            st.markdown("---")
            st.markdown("### 📈 Último Análisis")
            quality_emoji = "✅" if st.session_state.wine_quality == "Bueno" else "⚠️"
            st.markdown(f"{quality_emoji} **Calidad:** {st.session_state.wine_quality}")

# =========================
# Ejecutar aplicación
# =========================
if __name__ == "__main__":
    main()

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; font-size: 0.9em;">
    🍷 <strong>Sistema Inteligente de Vinos</strong> | 
    Powered by Ollama + Streamlit | 
    Versión 1.1
</div>
""", unsafe_allow_html=True)