import ollama
import json
from datetime import datetime
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

class ChatbotVinos:
    def __init__(self, model_name="llama3.2:1b"):
        """
        Inicializa el chatbot con el modelo de Ollama especificado
        
        Args:
            model_name (str): Nombre del modelo de Ollama a usar
        """
        self.model_name = model_name
        self.system_prompt = self._create_system_prompt()
        
        # Verificar que Ollama esté disponible
        try:
            ollama.list()
        except Exception as e:
            raise ConnectionError(f"No se puede conectar con Ollama. Asegúrese de que esté ejecutándose: {e}")
    
    def _create_system_prompt(self):
        """Crear el prompt del sistema especializado en vinos"""
        return """Eres un asistente virtual especializado en enología y análisis de vinos. 

PERFIL:
- Experto en análisis fisicoquímico de vinos
- Conocimiento en fermentación, control de calidad y producción
- Capaz de dar consejos técnicos y prácticos
- Adaptable al nivel del usuario (operario vs gerente)

INSTRUCCIONES:
1. Responde de forma clara y práctica
2. Para OPERARIOS: usa lenguaje simple, enfócate en acciones inmediatas
3. Para GERENTES: puedes ser más técnico, incluye análisis detallados y estrategias
4. Si hay datos de análisis de vino, úsalos para dar consejos específicos
5. Si hay documentos cargados, refiérete a ellos cuando sea relevante
6. Mantén respuestas concisas pero informativas (máximo 300 palabras)
7. Usa emojis moderadamente para hacer más amigable la respuesta

AREAS DE CONOCIMIENTO:
- Análisis fisicoquímico (pH, acidez, alcohol, sulfitos, etc.)
- Control de calidad y defectos del vino
- Procesos de fermentación y producción
- Almacenamiento y conservación
- Corrección de parámetros fuera de rango
- Interpretación de resultados analíticos
"""

    def generate_response(self, question, context=None):
        """
        Genera una respuesta usando Ollama
        
        Args:
            question (str): Pregunta del usuario
            context (dict): Contexto con información del análisis, usuario y archivos
            
        Returns:
            str: Respuesta generada
        """
        try:
            # Construir el mensaje con contexto
            message = self._build_message_with_context(question, context)
            
            # Llamar a Ollama
            response = ollama.chat(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": message}
                ],
                options={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "num_predict": 500  # Limitar respuesta para mantener velocidad
                }
            )
            
            return response['message']['content']
            
        except Exception as e:
            return f"❌ Error generando respuesta: {str(e)}. Verifique que Ollama esté ejecutándose con 'ollama serve'."
    
    def _build_message_with_context(self, question, context):
        """Construir mensaje con contexto completo"""
        message = f"PREGUNTA: {question}\n\n"
        
        if context:
            message += "CONTEXTO DISPONIBLE:\n"
            
            # Información del usuario
            if context.get('user_type'):
                user_type = "Operario de planta" if context['user_type'] == 'operario' else "Gerente de producción"
                message += f"- Usuario: {user_type}\n"
            
            # Información del análisis de vino
            if context.get('wine_analysis') and context['wine_analysis']['quality']:
                wine_info = context['wine_analysis']
                message += f"- Análisis de vino: Calidad {wine_info['quality']}\n"
                
                if wine_info.get('values'):
                    key_params = {
                        'alcohol': 'Alcohol',
                        'pH': 'pH',
                        'fixed acidity': 'Acidez fija',
                        'volatile acidity': 'Acidez volátil',
                        'total sulfur dioxide': 'SO2 total'
                    }
                    
                    message += "  Parámetros clave:\n"
                    for param, label in key_params.items():
                        if param in wine_info['values']:
                            value = wine_info['values'][param]
                            message += f"    * {label}: {value:.2f}\n"
            
            # Información de archivos
            if context.get('uploaded_files') and context['uploaded_files']:
                message += f"- Documentos disponibles: {list(context['uploaded_files'].keys())}\n"
                message += "  (Puedo consultar información específica de estos documentos)\n"
            
            message += "\n"
        
        message += "Por favor, proporciona una respuesta específica y práctica considerando el contexto disponible."
        
        return message
    
    def generate_file_summary(self, file_content):
        """
        Genera un resumen de un archivo
        
        Args:
            file_content (str): Contenido del archivo
            
        Returns:
            str: Resumen del archivo
        """
        try:
            prompt = f"""Analiza el siguiente documento y genera un resumen conciso (máximo 150 palabras) destacando:
1. Tema principal
2. Puntos clave o datos importantes
3. Información relevante para producción de vinos (si aplica)

DOCUMENTO:
{file_content[:1500]}...

RESUMEN:"""

            response = ollama.chat(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "Eres un asistente que genera resúmenes concisos y útiles de documentos."},
                    {"role": "user", "content": prompt}
                ],
                options={
                    "temperature": 0.3,
                    "num_predict": 200
                }
            )
            
            return response['message']['content']
            
        except Exception as e:
            return f"❌ Error generando resumen: {str(e)}"
    
    def generate_pdf_report(self, user_type, wine_quality, wine_values, chat_history=None):
        """
        Genera un reporte PDF personalizado según el tipo de usuario
        
        Args:
            user_type (str): 'operario' o 'gerente'
            wine_quality (str): 'Bueno' o 'Malo'
            wine_values (dict): Valores del análisis del vino
            chat_history (list): Historial de conversaciones
            
        Returns:
            BytesIO: Buffer con el PDF generado
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Estilos personalizados
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.darkblue,
            spaceAfter=20,
            alignment=TA_CENTER
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.darkred,
            spaceAfter=12,
            alignment=TA_LEFT
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=8,
            alignment=TA_JUSTIFY
        )
        
        # Encabezado
        fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M")
        story.append(Paragraph("🍷 REPORTE DE ANÁLISIS DE CALIDAD", title_style))
        story.append(Paragraph(f"Fecha: {fecha_actual} | Usuario: {user_type.capitalize()}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Resultado principal
        color_resultado = colors.green if wine_quality == "Bueno" else colors.red
        resultado_style = ParagraphStyle(
            'Resultado',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=color_resultado,
            spaceAfter=15,
            alignment=TA_CENTER
        )
        
        story.append(Paragraph(f"CALIDAD DEL VINO: {wine_quality.upper()}", resultado_style))
        story.append(Spacer(1, 15))
        
        # Tabla de parámetros (común para ambos usuarios)
        story.append(Paragraph("PARÁMETROS ANALIZADOS", subtitle_style))
        
        # Crear tabla con los valores
        table_data = [['Parámetro', 'Valor', 'Estado']]
        
        # Rangos óptimos para evaluación
        optimal_ranges = {
            'fixed acidity': (6.0, 8.5, 'g/L'),
            'volatile acidity': (0.0, 0.6, 'g/L'),
            'citric acid': (0.0, 0.8, 'g/L'),
            'residual sugar': (0.0, 4.0, 'g/L'),
            'pH': (3.2, 3.6, ''),
            'alcohol': (9.0, 15.0, '% vol'),
            'total sulfur dioxide': (50, 150, 'mg/L'),
            'free sulfur dioxide': (10, 50, 'mg/L'),
            'density': (0.990, 1.000, ''),
            'sulphates': (0.3, 0.8, 'g/L'),
            'chlorides': (0.01, 0.1, 'g/L')
        }
        
        for param, value in wine_values.items():
            param_name = param.replace('_', ' ').title()
            
            # Determinar estado del parámetro
            if param in optimal_ranges:
                min_val, max_val, unit = optimal_ranges[param]
                if min_val <= value <= max_val:
                    status = "✓ Óptimo"
                else:
                    status = "⚠ Revisar"
            else:
                status = "- Normal"
            
            # Formatear valor
            if param in ['density']:
                formatted_value = f"{value:.4f}"
            elif param in ['volatile acidity', 'citric acid', 'chlorides']:
                formatted_value = f"{value:.3f}"
            elif param in ['pH']:
                formatted_value = f"{value:.2f}"
            else:
                formatted_value = f"{value:.1f}"
            
            table_data.append([param_name, formatted_value, status])
        
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        
        story.append(table)
        story.append(Spacer(1, 20))
        
        # Contenido específico según tipo de usuario
        if user_type == "operario":
            # Reporte básico para operario
            story.append(Paragraph("INSTRUCCIONES OPERATIVAS", subtitle_style))
            
            if wine_quality == "Malo":
                instrucciones = """
                ⚠️ ATENCIÓN REQUERIDA:
                
                1. NO proceder con el embotellado de este lote
                2. Marcar el lote para revisión supervisada
                3. Notificar inmediatamente al supervisor
                4. Mantener temperatura controlada (12-15°C)
                5. Documentar observaciones en el registro
                6. Esperar nuevas instrucciones antes de continuar
                
                PRÓXIMOS PASOS:
                • Re-análisis programado en 48 horas
                • Evaluación técnica por supervisor
                • Posible tratamiento correctivo
                """
            else:
                instrucciones = """
                ✅ LOTE APROBADO PARA PROCESAMIENTO:
                
                1. Proceder con protocolo estándar
                2. Mantener condiciones de almacenamiento óptimas
                3. Continuar con siguiente fase de producción
                4. Registrar parámetros en sistema de calidad
                5. Seguimiento rutinario según cronograma
                
                CONDICIONES DE ALMACENAMIENTO:
                • Temperatura: 12-15°C
                • Humedad: 70-75%
                • Proteger de luz directa
                • Control diario de parámetros ambientales
                """
            
            story.append(Paragraph(instrucciones, normal_style))
            
        else:  # gerente
            # Reporte detallado para gerente
            story.append(Paragraph("ANÁLISIS TÉCNICO DETALLADO", subtitle_style))
            
            # Generar análisis con IA si está disponible
            try:
                context = {
                    'wine_analysis': {'quality': wine_quality, 'values': wine_values},
                    'user_type': 'gerente'
                }
                
                analysis_question = f"Genera un análisis técnico detallado de este vino con calidad {wine_quality}. Incluye recomendaciones específicas para mejorar la calidad y sugerencias comerciales."
                
                ai_analysis = self.generate_response(analysis_question, context)
                story.append(Paragraph(ai_analysis, normal_style))
                
            except Exception as e:
                # Análisis técnico por defecto si falla la IA
                alcohol = wine_values.get('alcohol', 0)
                ph = wine_values.get('pH', 0)
                acidez = wine_values.get('fixed acidity', 0)
                
                analisis_tecnico = f"""
                EVALUACIÓN FISICOQUÍMICA:
                
                • Equilibrio Alcohol-Acidez: Ratio {alcohol/acidez:.2f} 
                  {'(Óptimo: 1.4-2.0)' if 1.4 <= alcohol/acidez <= 2.0 else '(Requiere ajuste)'}
                
                • Estabilidad pH: {ph:.2f} 
                  {'garantiza conservación adecuada' if 3.2 <= ph <= 3.6 else 'requiere monitoreo especial'}
                
                • Potencial Comercial: {'Premium - Apto mercado exportación' if wine_quality == 'Bueno' else 'Estándar - Mercado local'}
                
                RECOMENDACIONES ESTRATÉGICAS:
                
                {'• Implementar protocolo de mejora urgente' if wine_quality == 'Malo' else '• Mantener estándares actuales'}
                • Análisis comparativo con lotes anteriores
                • {'Capacitación equipo en parámetros críticos' if wine_quality == 'Malo' else 'Optimización proceso para mayor consistencia'}
                • Evaluación costo-beneficio tratamientos correctivos
                
                PROYECCIÓN ECONÓMICA:
                
                • Valor estimado: {'€8-12/botella' if wine_quality == 'Bueno' else '€4-6/botella'}
                • {'Inversión en mejoras: €0.20-0.35/L' if wine_quality == 'Malo' else 'ROI proyectado: +25-35%'}
                """
                
                story.append(Paragraph(analisis_tecnico, normal_style))
            
            # Incluir consultas del chat si existen
            if chat_history:
                story.append(Spacer(1, 15))
                story.append(Paragraph("CONSULTAS Y RECOMENDACIONES IA", subtitle_style))
                
                # Mostrar últimas 3 consultas
                for i, chat in enumerate(chat_history[-3:], 1):
                    story.append(Paragraph(f"CONSULTA {i}: {chat['question']}", 
                                         ParagraphStyle('Question', parent=styles['Normal'], 
                                                      fontSize=9, textColor=colors.blue)))
                    story.append(Paragraph(f"RESPUESTA: {chat['response'][:300]}...", 
                                         ParagraphStyle('Answer', parent=styles['Normal'], 
                                                      fontSize=9, leftIndent=10)))
                    story.append(Spacer(1, 8))
        
        # Footer común
        story.append(Spacer(1, 30))
        story.append(Paragraph("INFORMACIÓN DEL SISTEMA", subtitle_style))
        
        footer_info = f"""
        Sistema: IA Especializada en Control de Calidad Enológica
        Modelo: Análisis Predictivo con >85% precisión
        Usuario: {user_type.capitalize()}
        Fecha Generación: {fecha_actual}
        
        Este reporte es generado automáticamente. Para consultas técnicas especializadas, 
        utilice el chat inteligente del sistema o contacte al departamento técnico.
        """
        
        story.append(Paragraph(footer_info, normal_style))
        
        # Generar PDF
        doc.build(story)
        buffer.seek(0)
        return buffer