import pandas as pd
import docx
import PyPDF2
from io import BytesIO
import streamlit as st

class FileProcessor:
    """Procesador de diferentes tipos de archivos"""
    
    def __init__(self):
        self.supported_formats = ['pdf', 'docx', 'xlsx', 'csv', 'txt']
    
    def process_file(self, uploaded_file):
        """
        Procesa un archivo subido y extrae su contenido como texto
        
        Args:
            uploaded_file: Archivo subido por Streamlit
            
        Returns:
            str: Contenido del archivo como texto
        """
        try:
            # Obtener extensión del archivo
            file_extension = uploaded_file.name.split('.')[-1].lower()
            
            if file_extension == 'pdf':
                return self._process_pdf(uploaded_file)
            elif file_extension == 'docx':
                return self._process_docx(uploaded_file)
            elif file_extension in ['xlsx', 'xls']:
                return self._process_excel(uploaded_file)
            elif file_extension == 'csv':
                return self._process_csv(uploaded_file)
            elif file_extension == 'txt':
                return self._process_txt(uploaded_file)
            else:
                raise ValueError(f"Formato de archivo no soportado: {file_extension}")
                
        except Exception as e:
            raise Exception(f"Error procesando archivo {uploaded_file.name}: {str(e)}")
    
    def _process_pdf(self, uploaded_file):
        """Procesa archivos PDF"""
        try:
            # Usar PyPDF2 para extraer texto
            pdf_reader = PyPDF2.PdfReader(BytesIO(uploaded_file.read()))
            text = ""
            
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text += page.extract_text() + "\n"
            
            return text.strip() if text.strip() else "No se pudo extraer texto del PDF"
            
        except Exception as e:
            # Alternativa: leer como texto plano (para PDFs simples)
            try:
                uploaded_file.seek(0)
                content = uploaded_file.read().decode('utf-8', errors='ignore')
                return content[:5000] + "..." if len(content) > 5000 else content
            except:
                return f"Error procesando PDF: {str(e)}"
    
    def _process_docx(self, uploaded_file):
        """Procesa archivos DOCX"""
        try:
            doc = docx.Document(BytesIO(uploaded_file.read()))
            text = ""
            
            # Extraer texto de párrafos
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # Extraer texto de tablas
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " "
                    text += "\n"
            
            return text.strip() if text.strip() else "Documento DOCX vacío"
            
        except Exception as e:
            return f"Error procesando DOCX: {str(e)}"
    
    def _process_excel(self, uploaded_file):
        """Procesa archivos Excel"""
        try:
            # Leer todas las hojas
            excel_file = pd.ExcelFile(BytesIO(uploaded_file.read()))
            text = f"Archivo Excel con {len(excel_file.sheet_names)} hojas:\n\n"
            
            for sheet_name in excel_file.sheet_names[:3]:  # Máximo 3 hojas
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                text += f"=== HOJA: {sheet_name} ===\n"
                text += f"Dimensiones: {df.shape[0]} filas x {df.shape[1]} columnas\n"
                text += f"Columnas: {', '.join(df.columns.tolist())}\n\n"
                
                # Mostrar primeras 5 filas como texto
                text += "Primeras filas:\n"
                text += df.head().to_string() + "\n\n"
                
                # Estadísticas básicas para columnas numéricas
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    text += "Estadísticas numéricas:\n"
                    text += df[numeric_cols].describe().to_string() + "\n\n"
            
            return text
            
        except Exception as e:
            return f"Error procesando Excel: {str(e)}"
    
    def _process_csv(self, uploaded_file):
        """Procesa archivos CSV"""
        try:
            # Intentar diferentes encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            df = None
            
            for encoding in encodings:
                try:
                    uploaded_file.seek(0)
                    df = pd.read_csv(uploaded_file, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                return "Error: No se pudo decodificar el archivo CSV"
            
            text = f"Archivo CSV:\n"
            text += f"Dimensiones: {df.shape[0]} filas x {df.shape[1]} columnas\n"
            text += f"Columnas: {', '.join(df.columns.tolist())}\n\n"
            
            # Mostrar primeras filas
            text += "Primeras 10 filas:\n"
            text += df.head(10).to_string() + "\n\n"
            
            # Estadísticas básicas
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                text += "Estadísticas numéricas:\n"
                text += df[numeric_cols].describe().to_string() + "\n\n"
            
            # Valores únicos para columnas categóricas (máximo 10)
            categorical_cols = df.select_dtypes(include=['object']).columns
            for col in categorical_cols[:3]:  # Máximo 3 columnas
                unique_vals = df[col].unique()[:10]
                text += f"Valores únicos en '{col}': {', '.join(map(str, unique_vals))}\n"
            
            return text
            
        except Exception as e:
            return f"Error procesando CSV: {str(e)}"
    
    def _process_txt(self, uploaded_file):
        """Procesa archivos TXT"""
        try:
            # Intentar diferentes encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    uploaded_file.seek(0)
                    content = uploaded_file.read().decode(encoding)
                    
                    # Limitar tamaño para evitar problemas de memoria
                    if len(content) > 10000:
                        content = content[:10000] + "\n\n[Contenido truncado...]"
                    
                    return content
                    
                except UnicodeDecodeError:
                    continue
            
            return "Error: No se pudo decodificar el archivo de texto"
            
        except Exception as e:
            return f"Error procesando TXT: {str(e)}"
    
    def extract_wine_data(self, content):
        """
        Extrae datos relacionados con vinos del contenido del archivo
        
        Args:
            content (str): Contenido del archivo
            
        Returns:
            dict: Datos de vinos extraídos
        """
        wine_keywords = [
            'alcohol', 'ph', 'acidez', 'fermentación', 'sulfitos', 
            'densidad', 'azúcar', 'taninos', 'vino', 'viñedo',
            'uva', 'cosecha', 'barrica', 'embotellado'
        ]
        
        relevant_info = {}
        content_lower = content.lower()
        
        # Buscar palabras clave relacionadas con vinos
        found_keywords = [kw for kw in wine_keywords if kw in content_lower]
        
        if found_keywords:
            relevant_info['wine_keywords'] = found_keywords
            relevant_info['relevance_score'] = len(found_keywords) / len(wine_keywords)
            
            # Extraer párrafos que contengan palabras clave
            paragraphs = content.split('\n')
            relevant_paragraphs = []
            
            for paragraph in paragraphs:
                if any(kw in paragraph.lower() for kw in wine_keywords):
                    relevant_paragraphs.append(paragraph.strip())
            
            relevant_info['relevant_content'] = relevant_paragraphs[:5]  # Máximo 5 párrafos
        else:
            relevant_info['relevance_score'] = 0.0
            relevant_info['wine_keywords'] = []
        
        return relevant_info
    
    def get_file_summary(self, uploaded_file):
        """
        Obtiene un resumen rápido del archivo
        
        Args:
            uploaded_file: Archivo subido
            
        Returns:
            dict: Resumen del archivo
        """
        file_info = {
            'name': uploaded_file.name,
            'size': uploaded_file.size,
            'type': uploaded_file.type,
            'extension': uploaded_file.name.split('.')[-1].lower()
        }
        
        try:
            content = self.process_file(uploaded_file)
            
            file_info['content_length'] = len(content)
            file_info['word_count'] = len(content.split()) if content else 0
            file_info['line_count'] = content.count('\n') if content else 0
            
            # Análisis de relevancia para vinos
            wine_relevance = self.extract_wine_data(content)
            file_info.update(wine_relevance)
            
        except Exception as e:
            file_info['error'] = str(e)
        
        return file_info