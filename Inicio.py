"""
ArXiv Explorer Simplificado - Solo búsqueda y descarga
"""

import streamlit as st
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
import re

class ArxivExplorer:
    """Explorador simplificado para artículos de ArXiv"""
    
    def __init__(self):
        self.base_url = "http://export.arxiv.org/api/query"
        self.categories = {
            'all': 'Todas las categorías',
            'cs': 'Computer Science',
            'physics': 'Physics', 
            'math': 'Mathematics',
            'q-bio': 'Quantitative Biology',
            'stat': 'Statistics',
            'cs.AI': 'Artificial Intelligence',
            'cs.LG': 'Machine Learning',
            'cs.CV': 'Computer Vision',
            'cs.CL': 'Computational Linguistics',
            'cs.RO': 'Robotics'
        }
    
    def search_papers(self, query, category=None, max_results=10):
        """Busca papers en ArXiv"""
        try:
            # Construir búsqueda
            search_query = f"all:{query}"
            if category and category != 'all':
                search_query += f" AND cat:{category}"
            
            params = {
                'search_query': search_query,
                'start': 0,
                'max_results': max_results,
                'sortBy': 'relevance',
                'sortOrder': 'descending'
            }
            
            response = requests.get(self.base_url, params=params, timeout=30)
            response.raise_for_status()
            
            # Parsear XML
            root = ET.fromstring(response.content)
            papers = []
            entries = root.findall('{http://www.w3.org/2005/Atom}entry')
            
            for entry in entries:
                paper = self._parse_paper(entry)
                if paper:
                    papers.append(paper)
            
            return papers
            
        except Exception as e:
            st.error(f"Error buscando en ArXiv: {e}")
            return []
    
    def _parse_paper(self, entry):
        """Parsea un paper de ArXiv"""
        try:
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            
            # ID y URLs
            paper_id = entry.find('atom:id', ns).text.split('/')[-1]
            abstract_url = entry.find('atom:id', ns).text
            pdf_url = abstract_url.replace('/abs/', '/pdf/') + '.pdf'
            
            # Información básica
            title = entry.find('atom:title', ns).text.strip()
            summary = entry.find('atom:summary', ns).text.strip()
            
            # Autores
            authors = []
            for author in entry.findall('atom:author', ns):
                name = author.find('atom:name', ns)
                if name is not None:
                    authors.append(name.text)
            
            # Fecha
            published = entry.find('atom:published', ns)
            pub_date = published.text[:10] if published is not None else 'N/A'
            
            # Categorías
            categories = []
            for category in entry.findall('atom:category', ns):
                cat_term = category.get('term')
                if cat_term:
                    categories.append(cat_term)
            
            return {
                'id': paper_id,
                'title': title,
                'summary': summary,
                'authors': authors,
                'published': pub_date,
                'categories': categories,
                'abstract_url': abstract_url,
                'pdf_url': pdf_url
            }
            
        except Exception as e:
            return None

def display_paper(paper, index):
    """Muestra un paper de forma simple"""
    with st.container():
        st.markdown("---")
        
        # Título
        st.markdown(f"### 📄 {paper['title']}")
        
        # Información básica
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown(f"**Autores:** {', '.join(paper['authors'][:3])}{'...' if len(paper['authors']) > 3 else ''}")
            st.markdown(f"**Fecha:** {paper['published']}")
            st.markdown(f"**Categorías:** {', '.join(paper['categories'])}")
            st.markdown(f"**ArXiv ID:** `{paper['id']}`")
        
        with col2:
            # Botones de acción
            st.link_button("📖 Ver Abstract", paper['abstract_url'])
            st.link_button("📥 Descargar PDF", paper['pdf_url'])
        
        # Resumen expandible
        with st.expander("📝 Ver Resumen Completo"):
            st.markdown(paper['summary'])

def main():
    st.set_page_config(
        page_title="ArXiv Explorer",
        page_icon="🔬",
        layout="wide"
    )
    
    # Inicializar explorador
    if 'arxiv_explorer' not in st.session_state:
        st.session_state.arxiv_explorer = ArxivExplorer()
    
    st.title("🔬 ArXiv Explorer")
    st.markdown("*Busca y descarga artículos científicos de ArXiv*")
    st.markdown("---")
    
    # Sidebar para configuración
    with st.sidebar:
        st.header("⚙️ Configuración de Búsqueda")
        
        # Categoría
        selected_category = st.selectbox(
            "Categoría:",
            options=list(st.session_state.arxiv_explorer.categories.keys()),
            format_func=lambda x: st.session_state.arxiv_explorer.categories[x]
        )
        
        # Número de resultados
        max_results = st.slider("Máximo de resultados:", 5, 50, 15)
        
        st.markdown("---")
        st.markdown("### 💡 Tips de Búsqueda")
        st.markdown("""
        - Usa términos en inglés
        - Combina palabras clave: "neural networks"
        - Busca por autor: "Hinton"
        - Conceptos específicos: "transformer attention"
        """)
        
        st.markdown("---")
        st.markdown("### 📊 Categorías Populares")
        popular_searches = [
            ("machine learning", "cs.LG"),
            ("computer vision", "cs.CV"), 
            ("artificial intelligence", "cs.AI"),
            ("quantum computing", "quant-ph"),
            ("deep learning", "cs.LG")
        ]
        
        for search_term, cat in popular_searches:
            if st.button(f"🔍 {search_term.title()}", key=f"quick_{search_term}"):
                st.session_state.quick_search = search_term
                st.session_state.quick_category = cat
    
    # Área principal de búsqueda
    st.header("🔍 Buscar en ArXiv")
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        search_query = st.text_input(
            "¿Qué quieres buscar?",
            placeholder="Ej: neural networks, quantum computing, transformer...",
            value=st.session_state.get('quick_search', '')
        )
    
    with col2:
        search_button = st.button("🔍 Buscar", type="primary", use_container_width=True)
    
    # Realizar búsqueda
    if search_button or st.session_state.get('quick_search'):
        if search_query:
            # Usar categoría de búsqueda rápida si existe
            category = st.session_state.get('quick_category', selected_category)
            if category == 'all':
                category = None
            
            with st.spinner("🔎 Buscando en ArXiv..."):
                papers = st.session_state.arxiv_explorer.search_papers(
                    search_query,
                    category=category,
                    max_results=max_results
                )
                
                # Limpiar búsqueda rápida
                if 'quick_search' in st.session_state:
                    del st.session_state.quick_search
                if 'quick_category' in st.session_state:
                    del st.session_state.quick_category
                
                if papers:
                    st.success(f"✅ Encontrados {len(papers)} papers sobre '{search_query}'")
                    
                    # Mostrar estadísticas
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("📄 Papers encontrados", len(papers))
                    with col2:
                        categories_found = set()
                        for paper in papers:
                            categories_found.update(paper['categories'])
                        st.metric("🏷️ Categorías", len(categories_found))
                    with col3:
                        recent_papers = sum(1 for p in papers if p['published'] >= (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
                        st.metric("🆕 Últimos 30 días", recent_papers)
                    
                    st.markdown("---")
                    
                    # Mostrar papers
                    for i, paper in enumerate(papers):
                        display_paper(paper, i)
                        
                else:
                    st.warning(f"❌ No se encontraron papers para '{search_query}'")
                    st.info("💡 Intenta con:")
                    st.markdown("- Términos más generales")
                    st.markdown("- Palabras clave en inglés") 
                    st.markdown("- Una categoría diferente")
        else:
            st.warning("⚠️ Ingresa términos de búsqueda")
    
    # Mostrar mensaje inicial
    if not search_query and 'quick_search' not in st.session_state:
        st.info("👆 Ingresa términos de búsqueda o usa los botones de búsqueda rápida en la barra lateral")
        
        # Ejemplos de búsqueda
        st.markdown("### 🎯 Ejemplos de Búsqueda")
        
        examples = [
            "transformer neural networks",
            "quantum machine learning", 
            "computer vision attention",
            "reinforcement learning robotics",
            "natural language processing"
        ]
        
        cols = st.columns(len(examples))
        for i, example in enumerate(examples):
            with cols[i]:
                if st.button(f"📝 {example}", key=f"example_{i}"):
                    st.session_state.quick_search = example

if __name__ == "__main__":
    main()
