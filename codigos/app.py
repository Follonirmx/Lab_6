import streamlit as st
from threading import Thread, Lock
import time
from typing import List, Tuple

# Configuración de la página
st.set_page_config(
    page_title="Análisis de Sentimientos",
    page_icon="💬",
    layout="wide"
)

# Diccionario de palabras predefinidas
positive_words = {
    "bueno", "excelente,", "maravilloso", "genial", "increíble", 
    "perfecto", "encanta", "fantástico", "recomiendo",
    "excepcional", "impresionante", "satisfecho", "contento", "increible"
}

negative_words = {
    "malo", "terrible", "horrible", "pésimo", "deficiente", 
    "rompió", "falla", "decepción", "basura", "inútil",
    "defectuoso", "fraudulento", "estafa", "deplorable", "Decepción" ,"pésima"
    , "Terrible" 
}

# Lock para sincronización de hilos
results = []
lock = Lock()

def analyze_sentiment(comments_chunk: List[str]) -> None:
    """
    Analiza el sentimiento de un chunk de comentarios.
    Clasifica como positivo, negativo o neutro.
    """
    for comment in comments_chunk:
        sentiment = "neutral"
        words = comment.lower().split()
        
        positive_count = sum(1 for word in words if word in positive_words)
        negative_count = sum(1 for word in words if word in negative_words)
        
        if positive_count > negative_count:
            sentiment = "positive"
        elif negative_count > positive_count:
            sentiment = "negative"
        
        # Sincronización con Lock para evitar condiciones de carrera
        with lock:
            results.append({
                "comment": comment,
                "sentiment": sentiment,
                "positive_count": positive_count,
                "negative_count": negative_count
            })
        
        # Simular procesamiento
        time.sleep(0.1)

def process_comments_parallel(comments: List[str], chunk_size: int = 2) -> List[dict]:
    """
    Procesa comentarios en paralelo usando hilos.
    """
    global results
    results = []
    threads = []
    
    # Dividir comentarios en chunks y crear hilos
    for i in range(0, len(comments), chunk_size):
        chunk = comments[i:i + chunk_size]
        t = Thread(target=analyze_sentiment, args=(chunk,))
        threads.append(t)
        t.start()
    
    # Esperar a que todos los hilos terminen
    for t in threads:
        t.join()
    
    return results

def main():
    st.title("💬 Análisis de Sentimientos - Reseñas de Productos")
    st.markdown("### Procesamiento paralelo usando hilos en Python")
    
    # Sidebar para configuración
    with st.sidebar:
        st.header("⚙️ Configuración")
        chunk_size = st.slider(
            "Tamaño del chunk (comentarios por hilo)", 
            min_value=1, 
            max_value=5, 
            value=2
        )
        
        st.markdown("---")
        st.markdown("### 📚 Palabras clave")
        
        with st.expander("Palabras Positivas"):
            st.write(", ".join(sorted(positive_words)))
        
        with st.expander("Palabras Negativas"):
            st.write(", ".join(sorted(negative_words)))
    
    # Inicializar estado de sesión
    if 'comments' not in st.session_state:
        st.session_state.comments = [
            "Este producto es excelente, muy buena calidad",
            "Terrible experiencia, no lo recomiendo para nada",
            "El precio está bien, nada especial realmente",
            "Maravilloso teléfono, me encanta totalmente",
            "Muy malo, se rompió al segundo día de uso",
            "Funciona correctamente, cumple su función básica",
            "Increíble producto, superó mis expectativas",
            "Decepción total, pésima calidad del material"
        ]
    
    # Área para agregar nuevos comentarios
    col1, col2 = st.columns([4, 1])
    with col1:
        new_comment = st.text_input(
            "Agregar nueva reseña:",
            placeholder="Escribe una reseña del producto..."
        )
    with col2:
        if st.button("➕ Agregar", use_container_width=True):
            if new_comment.strip():
                st.session_state.comments.append(new_comment)
                st.rerun()
    
    # Mostrar comentarios actuales
    st.markdown("### 📝 Comentarios a procesar")
    
    for idx, comment in enumerate(st.session_state.comments):
        col1, col2 = st.columns([10, 1])
        with col1:
            st.text(f"{idx + 1}. {comment}")
        with col2:
            if st.button("🗑️", key=f"del_{idx}"):
                st.session_state.comments.pop(idx)
                st.rerun()
    
    st.markdown("---")
    
    # Botón de análisis
    if st.button("🚀 Analizar Sentimientos con Hilos", type="primary", use_container_width=True):
        if not st.session_state.comments:
            st.warning("⚠️ No hay comentarios para analizar. Agrega al menos uno.")
            return
        
        with st.spinner(f"🔄 Procesando {len(st.session_state.comments)} comentarios usando {chunk_size} comentarios por hilo..."):
            start_time = time.time()
            results = process_comments_parallel(st.session_state.comments, chunk_size)
            elapsed_time = time.time() - start_time
        
        st.success(f"✅ Análisis completado en {elapsed_time:.2f} segundos")
        
        # Estadísticas
        col1, col2, col3, col4 = st.columns(4)
        
        positive_count = sum(1 for r in results if r['sentiment'] == 'positive')
        negative_count = sum(1 for r in results if r['sentiment'] == 'negative')
        neutral_count = sum(1 for r in results if r['sentiment'] == 'neutral')
        
        with col1:
            st.metric("Total", len(results))
        with col2:
            st.metric("Positivos 👍", positive_count)
        with col3:
            st.metric("Negativos 👎", negative_count)
        with col4:
            st.metric("Neutros ⚖️", neutral_count)
        
        st.markdown("---")
        
        # Mostrar resultados
        st.markdown("### 📊 Resultados del Análisis")
        
        for result in results:
            sentiment = result['sentiment']
            
            if sentiment == 'positive':
                color = "green"
                icon = "👍"
                label = "POSITIVO"
            elif sentiment == 'negative':
                color = "red"
                icon = "👎"
                label = "NEGATIVO"
            else:
                color = "gray"
                icon = "⚖️"
                label = "NEUTRO"
            
            with st.container():
                st.markdown(f"""
                <div style='padding: 15px; border-left: 5px solid {color}; background-color: rgba(128,128,128,0.1); border-radius: 5px; margin-bottom: 10px;'>
                    <p style='margin: 0; font-weight: bold;'>{icon} {label}</p>
                    <p style='margin: 5px 0;'>{result['comment']}</p>
                    <small>Palabras positivas: {result['positive_count']} | Palabras negativas: {result['negative_count']}</small>
                </div>
                """, unsafe_allow_html=True)
        
        # Información de procesamiento
        st.info(f"""
        ℹ️ **Detalles del procesamiento:**
        - Hilos utilizados: {len(range(0, len(st.session_state.comments), chunk_size))}
        - Comentarios por hilo: {chunk_size}
        - Tiempo de ejecución: {elapsed_time:.2f}s
        """)

if __name__ == "__main__":
    main()