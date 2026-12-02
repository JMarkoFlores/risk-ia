# -*- coding: utf-8 -*-
"""
Script para generar el documento científico FORMULA.docx
Ubicación: articulo/FORMULA.docx
Tipografía: Times New Roman 12 pt en cuerpo de texto.
Ecuaciones: Formato nativo de Office Math (OMML) con numeración académica alineada a la derecha.
Estilo: Formato de artículo científico de alto impacto (Q1 / IEEE / APA 7ma edición).
"""

import os
import sys
import lxml.etree as ET
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

# Localización de hoja de transformación MathML a OMML de Microsoft Word
XSLT_PATH = r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"
if not os.path.exists(XSLT_PATH):
    raise FileNotFoundError(f"No se encontró la plantilla XSLT en {XSLT_PATH}")

xslt_tree = ET.parse(XSLT_PATH)
transform_mml = ET.XSLT(xslt_tree)

def mml_to_omml_element(mml_code):
    """Convierte código MathML a un elemento XML OMML nativo de Word."""
    mml_doc = ET.fromstring(mml_code.strip())
    omml_tree = transform_mml(mml_doc)
    omml_str = ET.tostring(omml_tree, encoding='unicode')
    return parse_xml(omml_str)

def create_document():
    doc = Document()

    # 1. Configuración de página: Carta estándar con márgenes de 1 pulgada (2.54 cm)
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

        # Encabezado sutil
        header = section.header
        p_head = header.paragraphs[0]
        p_head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r_head = p_head.add_run("Compendio Matemático: Entrenamiento, Validación Cruzada e Hiperparámetros")
        r_head.font.name = "Times New Roman"
        r_head.font.size = Pt(8.5)
        r_head.font.italic = True
        r_head.font.color.rgb = RGBColor(100, 116, 139)

    # 2. Configurar Estilo Normal
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(15, 23, 42)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(5)

    # Helpers de texto
    def add_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(15.5)
        run.font.color.rgb = RGBColor(15, 23, 42)
        return p

    def add_subtitle(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(14)
        run = p.add_run(text)
        run.italic = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(71, 85, 105)
        return p

    def add_abstract_box(text):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tbl.columns[0].width = Inches(6.5)

        cell = tbl.cell(0, 0)
        tcPr = cell._tc.get_or_add_tcPr()
        
        # Sombreado gris muy sutil
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>')
        tcPr.append(shd)

        # Borde izquierdo decorativo
        borders = parse_xml(f'''
            <w:tcBorders {nsdecls("w")}>
                <w:top w:val="none"/>
                <w:left w:val="single" w:sz="18" w:space="0" w:color="2563EB"/>
                <w:bottom w:val="none"/>
                <w:right w:val="none"/>
            </w:tcBorders>
        ''')
        tcPr.append(borders)

        # Márgenes internos
        tcMar = parse_xml(f'''
            <w:tcMar {nsdecls("w")}>
                <w:top w:w="140" w:type="dxa"/>
                <w:left w:w="200" w:type="dxa"/>
                <w:bottom w:w="140" w:type="dxa"/>
                <w:right w:w="180" w:type="dxa"/>
            </w:tcMar>
        ''')
        tcPr.append(tcMar)

        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        
        r_label = p.add_run("Resumen Metodológico: ")
        r_label.bold = True
        r_label.font.name = 'Times New Roman'
        r_label.font.size = Pt(11)

        r_body = p.add_run(text)
        r_body.italic = True
        r_body.font.name = 'Times New Roman'
        r_body.font.size = Pt(11)

        p_spacer = doc.add_paragraph()
        p_spacer.paragraph_format.space_before = Pt(0)
        p_spacer.paragraph_format.space_after = Pt(6)

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(13.5)
        run.font.color.rgb = RGBColor(30, 41, 59)
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(15, 23, 42)
        return p

    def add_h3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.italic = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(51, 65, 85)
        return p

    def add_body_p(text, bold_prefix="", italic_prefix=""):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(5)
        
        if bold_prefix:
            rb = p.add_run(bold_prefix)
            rb.bold = True
            rb.font.name = 'Times New Roman'
            rb.font.size = Pt(12)
        if italic_prefix:
            ri = p.add_run(italic_prefix)
            ri.italic = True
            ri.font.name = 'Times New Roman'
            ri.font.size = Pt(12)
        
        r = p.add_run(text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(12)
        return p

    def add_bullet_item(term, description):
        p = doc.add_paragraph(style='List Bullet')
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(3)
        
        rt = p.add_run(term)
        rt.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(12)
        
        rd = p.add_run(description)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(12)
        return p

    def add_equation_block(mml_str, eq_num):
        """
        Inserta la ecuación centrada con el número alineado a la derecha en formato estándar de artículo.
        Utiliza una tabla de 1 fila x 2 columnas sin bordes.
        """
        table = doc.add_table(rows=1, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False

        # Eliminar bordes
        tblBorders = parse_xml(f'''
            <w:tblBorders {nsdecls("w")}>
                <w:top w:val="none"/>
                <w:left w:val="none"/>
                <w:bottom w:val="none"/>
                <w:right w:val="none"/>
                <w:insideH w:val="none"/>
                <w:insideV w:val="none"/>
            </w:tblBorders>
        ''')
        table._tbl.tblPr.append(tblBorders)

        cell_eq = table.cell(0, 0)
        cell_num = table.cell(0, 1)

        cell_eq.width = Inches(5.8)
        cell_num.width = Inches(0.7)

        cell_eq.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell_num.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

        # Párrafo de la ecuación
        p_eq = cell_eq.paragraphs[0]
        p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_eq.paragraph_format.space_before = Pt(4)
        p_eq.paragraph_format.space_after = Pt(4)

        omml_elem = mml_to_omml_element(mml_str)
        p_eq._p.append(omml_elem)

        # Párrafo del número de ecuación
        p_num = cell_num.paragraphs[0]
        p_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p_num.paragraph_format.space_before = Pt(4)
        p_num.paragraph_format.space_after = Pt(4)
        r_num = p_num.add_run(f"({eq_num})")
        r_num.font.name = 'Times New Roman'
        r_num.font.size = Pt(12)
        r_num.bold = True
        r_num.font.color.rgb = RGBColor(71, 85, 105)

        # Espaciador posterior
        p_post = doc.add_paragraph()
        p_post.paragraph_format.space_before = Pt(0)
        p_post.paragraph_format.space_after = Pt(4)

    # -------------------------------------------------------------
    # CONSTRUCCIÓN DEL CONTENIDO DEL ARTÍCULO
    # -------------------------------------------------------------

    # Título y Subtítulo
    add_title("FORMULACIÓN MATEMÁTICA Y FUNDAMENTOS ANALÍTICOS EN APRENDIZAJE AUTOMÁTICO")
    add_subtitle("Compendio de Ecuaciones Operativas para Entrenamiento, Validación Cruzada y Selección de Hiperparámetros")

    # Resumen Metodológico
    add_abstract_box(
        "El modelado predictivo robusto y matemáticamente riguroso se sustenta en tres pilares analíticos interdependientes: "
        "(1) la minimización empírica del riesgo mediante funciones de pérdida y optimización guiada por gradientes en el entrenamiento; "
        "(2) la estimación insesgada del error de generalización y dispersión muestral mediante validación cruzada; y "
        "(3) la navegación guiada en el espacio de configuraciones mediante métodos bi-nivel, criterios de información y optimización bayesiana. "
        "Este documento presenta la formulación canónica, desglose de parámetros y directrices de reporte formal de cada ecuación para su "
        "integración directa en la sección metodológica de artículos científicos de alto impacto."
    )

    # =============================================================
    # SECCIÓN 1: FASE DE ENTRENAMIENTO
    # =============================================================
    add_h1("1. Fase de Entrenamiento: Funciones de Pérdida, Regularización y Optimización")
    
    add_body_p(
        "Durante el entrenamiento, el objetivo central radica en estimar los parámetros internos óptimos del modelo (pesos w y sesgos b) "
        "a través de la minimización del riesgo empírico sobre un conjunto de datos etiquetado. Dependiendo de la naturaleza de la variable objetivo "
        "(continua o discreta) y de la necesidad de controlar la complejidad del espacio de hipótesis, se eligen funciones de discrepancia y términos de penalización específicos."
    )

    # 1.1 MSE
    add_h2("1.1. Error Cuadrático Medio (Mean Squared Error - MSE)")
    add_body_p(
        "El Error Cuadrático Medio es la función de pérdida y métrica canónica empleada en problemas de regresión. Cuantifica el promedio cuadrático de las discrepancias "
        "entre los valores observados y las aproximaciones generadas por la función de hipótesis del modelo:"
    )
    mml_mse = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <mtext>MSE</mtext><mo>=</mo>
        <mfrac><mn>1</mn><mi>N</mi></mfrac>
        <munderover><mo>&#x2211;</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>N</mi></munderover>
        <msup><mrow><mo>(</mo><msub><mi>y</mi><mi>i</mi></msub><mo>&#x2212;</mo><msub><mover><mi>y</mi><mo>^</mo></mover><mi>i</mi></msub><mo>)</mo></mrow><mn>2</mn></msup>
      </mrow>
    </math>"""
    add_equation_block(mml_mse, "1")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("N: ", "Número total de muestras de entrenamiento observadas.")
    add_bullet_item("y_i: ", "Valor empírico real o etiqueta continua observada para la i-ésima instancia.")
    add_bullet_item("ŷ_i: ", "Predicción estimada por el modelo para la i-ésima instancia (ŷ_i = f(x_i; θ)).")
    add_body_p(
        "Propiedades analíticas: Al elevar las desviaciones al cuadrado, el MSE impone una penalización exponencial sobre los errores de magnitud elevada. "
        "Es estrictamente convexo y diferenciable en todo su dominio, lo que garantiza la existencia de un mínimo global accesible mediante métodos de primer orden. "
        "No obstante, presenta una alta sensibilidad ante la presencia de valores atípicos (outliers) en la distribución empírica.",
        italic_prefix="Relevancia para el artículo: "
    )

    # 1.2 RMSE y MAE
    add_h2("1.2. Raíz del Error Cuadrático Medio (RMSE) y Error Absoluto Medio (MAE)")
    add_body_p(
        "Para preservar la interpretabilidad en las mismas unidades físicas de la variable de respuesta y controlar el sesgo frente a perturbaciones extremas, "
        "se definen el RMSE y el MAE:"
    )
    mml_rmse_mae = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <mtext>RMSE</mtext><mo>=</mo>
        <msqrt>
          <mrow>
            <mfrac><mn>1</mn><mi>N</mi></mfrac>
            <munderover><mo>&#x2211;</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>N</mi></munderover>
            <msup><mrow><mo>(</mo><msub><mi>y</mi><mi>i</mi></msub><mo>&#x2212;</mo><msub><mover><mi>y</mi><mo>^</mo></mover><mi>i</mi></msub><mo>)</mo></mrow><mn>2</mn></msup>
          </mrow>
        </msqrt>
        <mo>,</mo><mspace width="2em"/>
        <mtext>MAE</mtext><mo>=</mo>
        <mfrac><mn>1</mn><mi>N</mi></mfrac>
        <munderover><mo>&#x2211;</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>N</mi></munderover>
        <mrow><mo>|</mo><msub><mi>y</mi><mi>i</mi></msub><mo>&#x2212;</mo><msub><mover><mi>y</mi><mo>^</mo></mover><mi>i</mi></msub><mo>|</mo></mrow>
      </mrow>
    </math>"""
    add_equation_block(mml_rmse_mae, "2")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("RMSE: ", "Raíz cuadrada del MSE. Expresa la desviación típica promedio del error en la escala original de la variable objetivo.")
    add_bullet_item("MAE: ", "Error Absoluto Medio. Corresponde a la norma L1 del residuo; proporciona una estimación lineal robusta y no paramétrica frente a distribuciones de cola pesada.")
    add_body_p(
        "En publicaciones científicas es estándar reportar RMSE y MAE de manera complementaria: una discrepancia sustancial donde RMSE >> MAE evidencia la presencia de errores atípicos severos.",
        italic_prefix="Criterio de reporte: "
    )

    # 1.3 Entropía Cruzada Binaria
    add_h2("1.3. Entropía Cruzada Binaria (Binary Cross-Entropy / Log Loss)")
    add_body_p(
        "En clasificación binaria donde la variable respuesta sigue una distribución de Bernoulli y el modelo produce estimaciones probabilísticas condicionales, "
        "la función de pérdida derivada del principio de máxima verosimilitud corresponde a la Entropía Cruzada Binaria:"
    )
    mml_bce = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msub><mi mathvariant="script">L</mi><mtext>BCE</mtext></msub><mo>=</mo>
        <mo>&#x2212;</mo><mfrac><mn>1</mn><mi>N</mi></mfrac>
        <munderover><mo>&#x2211;</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>N</mi></munderover>
        <mrow><mo>[</mo>
          <msub><mi>y</mi><mi>i</mi></msub><mi>ln</mi><mrow><mo>(</mo><msub><mover><mi>y</mi><mo>^</mo></mover><mi>i</mi></msub><mo>)</mo></mrow>
          <mo>+</mo>
          <mrow><mo>(</mo><mn>1</mn><mo>&#x2212;</mo><msub><mi>y</mi><mi>i</mi></msub><mo>)</mo></mrow>
          <mi>ln</mi><mrow><mo>(</mo><mn>1</mn><mo>&#x2212;</mo><msub><mover><mi>y</mi><mo>^</mo></mover><mi>i</mi></msub><mo>)</mo></mrow>
        <mo>]</mo></mrow>
      </mrow>
    </math>"""
    add_equation_block(mml_bce, "3")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("y_i: ", "Etiqueta binaria real codificada como y_i ∈ {0, 1}.")
    add_bullet_item("ŷ_i: ", "Probabilidad a posteriori predicha de que la instancia pertenezca a la clase positiva, ŷ_i = P(Y=1|X=x_i) ∈ (0, 1).")
    add_bullet_item("ln: ", "Logaritmo natural que penaliza logarítmicamente las predicciones confiadas pero erróneas.")
    add_body_p(
        "Esta función es asintóticamente infinita si el modelo asigna una probabilidad ŷ_i → 0 cuando la etiqueta real es 1 (o ŷ_i → 1 cuando y_i = 0), "
        "lo que fuerza al optimizador a evitar sobreconfianza errónea en las fronteras de decisión.",
        italic_prefix="Comportamiento en optimización: "
    )

    # 1.4 Entropía Cruzada Categórica
    add_h2("1.4. Entropía Cruzada Categórica Multiclase (Categorical Cross-Entropy)")
    add_body_p(
        "Para tareas de clasificación multiclase mutuamente excluyentes con K clases (empleando normalmente una capa de activación Softmax final), "
        "la función se generaliza formalmente a través del tensor de probabilidad categórica:"
    )
    mml_cce = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msub><mi mathvariant="script">L</mi><mtext>CCE</mtext></msub><mo>=</mo>
        <mo>&#x2212;</mo><mfrac><mn>1</mn><mi>N</mi></mfrac>
        <munderover><mo>&#x2211;</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>N</mi></munderover>
        <munderover><mo>&#x2211;</mo><mrow><mi>k</mi><mo>=</mo><mn>1</mn></mrow><mi>K</mi></munderover>
        <msub><mi>y</mi><mrow><mi>i</mi><mi>k</mi></mrow></msub><mi>ln</mi><mrow><mo>(</mo><msub><mover><mi>y</mi><mo>^</mo></mover><mrow><mi>i</mi><mi>k</mi></mrow></msub><mo>)</mo></mrow>
      </mrow>
    </math>"""
    add_equation_block(mml_cce, "4")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("K: ", "Número total de clases discretas del problema.")
    add_bullet_item("y_ik: ", "Indicador binario one-hot; y_ik = 1 si la muestra i pertenece a la clase k, y 0 en cualquier otro caso.")
    add_bullet_item("ŷ_ik: ", "Probabilidad estimada por la función Softmax para la clase k: ŷ_ik = exp(z_k) / ∑ exp(z_j).")

    # 1.5 Regularizaciones
    add_h2("1.5. Regularización Estructural: Penalizaciones L1 (Lasso), L2 (Ridge) y Elastic Net")
    add_body_p(
        "Para evitar el sobreajuste (overfitting) y mitigar la colinealidad de características, se acoplan restricciones normativas "
        "a la función de pérdida base L_0 mediante los hiperparámetros de penalización λ_1 y λ_2:"
    )
    mml_reg = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msub><mi mathvariant="script">L</mi><mtext>total</mtext></msub><mo>=</mo>
        <msub><mi mathvariant="script">L</mi><mn>0</mn></msub><mo>+</mo>
        <msub><mi>&#x03BB;</mi><mn>1</mn></msub><munderover><mo>&#x2211;</mo><mrow><mi>j</mi><mo>=</mo><mn>1</mn></mrow><mi>p</mi></munderover><mrow><mo>|</mo><msub><mi>w</mi><mi>j</mi></msub><mo>|</mo></mrow><mo>+</mo>
        <msub><mi>&#x03BB;</mi><mn>2</mn></msub><munderover><mo>&#x2211;</mo><mrow><mi>j</mi><mo>=</mo><mn>1</mn></mrow><mi>p</mi></munderover><msubsup><mi>w</mi><mi>j</mi><mn>2</mn></msubsup>
      </mrow>
    </math>"""
    add_equation_block(mml_reg, "5")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("L_0: ", "Función de pérdida empírica original (ej. MSE o Log Loss).")
    add_bullet_item("p: ", "Dimensión del vector de coeficientes o características explicativas.")
    add_bullet_item("w_j: ", "Ponderación o coeficiente asignado al j-ésimo predictor.")
    add_bullet_item("λ_1 (Lasso): ", "Hiperparámetro que promueve la dispersión (sparsity), anulando exactamente los pesos irrelevantes (selección intrínseca de variables).")
    add_bullet_item("λ_2 (Ridge): ", "Hiperparámetro de decaimiento de peso (weight decay); comprime la norma cuadrática del vector de pesos, mitigando la varianza.")
    add_bullet_item("Elastic Net: ", "Combinación convexa de ambas normas que estabiliza el modelo cuando p >> N o cuando existen grupos de variables fuertemente correlacionadas.")

    # 1.6 Optimización con Momento
    add_h2("1.6. Optimización de Parámetros: Descenso de Gradiente con Momento (SGD + Momentum)")
    add_body_p(
        "La optimización iterativa de los parámetros θ = {w, b} se fundamenta en el cómputo del vector de gradiente de la superficie de pérdida, "
        "acelerado mediante un término de momento inercial que amortigua oscilaciones en direcciones de alta curvatura:"
    )
    mml_gd = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msup><mi>v</mi><mrow><mo>(</mo><mi>t</mi><mo>+</mo><mn>1</mn><mo>)</mo></mrow></msup><mo>=</mo>
        <mi>&#x03B2;</mi><msup><mi>v</mi><mrow><mo>(</mo><mi>t</mi><mo>)</mo></mrow></msup><mo>+</mo>
        <mrow><mo>(</mo><mn>1</mn><mo>&#x2212;</mo><mi>&#x03B2;</mi><mo>)</mo></mrow><msub><mo>&#x2207;</mo><mi>&#x03B8;</mi></msub><mi mathvariant="script">L</mi><mrow><mo>(</mo><msup><mi>&#x03B8;</mi><mrow><mo>(</mo><mi>t</mi><mo>)</mo></mrow></msup><mo>)</mo></mrow>
        <mo>,</mo><mspace width="2em"/>
        <msup><mi>&#x03B8;</mi><mrow><mo>(</mo><mi>t</mi><mo>+</mo><mn>1</mn><mo>)</mo></mrow></msup><mo>=</mo>
        <msup><mi>&#x03B8;</mi><mrow><mo>(</mo><mi>t</mi><mo>)</mo></mrow></msup><mo>&#x2212;</mo><mi>&#x03B7;</mi><msup><mi>v</mi><mrow><mo>(</mo><mi>t</mi><mo>+</mo><mn>1</mn><mo>)</mo></mrow></msup>
      </mrow>
    </math>"""
    add_equation_block(mml_gd, "6")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("θ^(t): ", "Vector de parámetros del modelo en la iteración o paso temporal t.")
    add_bullet_item("η: ", "Tasa de aprendizaje (learning rate), hiperparámetro que modula la longitud del paso en la dirección del gradiente descendente.")
    add_bullet_item("∇_θ L: ", "Vector jacobiano de derivadas parciales de la función de costo respecto a cada parámetro θ.")
    add_bullet_item("v^(t): ", "Acumulador de velocidad o momento inercial.")
    add_bullet_item("β: ", "Coeficiente de fricción o retención del momento (típicamente β ∈ [0.9, 0.99]).")

    # =============================================================
    # SECCIÓN 2: FASE DE VALIDACIÓN CRUZADA
    # =============================================================
    add_h1("2. Fase de Validación Cruzada: Métricas de Generalización y Dispersión")
    
    add_body_p(
        "La validación cruzada (Cross-Validation - CV) es el estándar metodológico para cuantificar la capacidad de generalización "
        "del modelo sobre datos no observados, controlando el sesgo de optimismo del error de entrenamiento. En un esquema K-Fold, el corpus "
        "de datos se divide en K particiones disjuntas de igual tamaño."
    )

    # 2.1 Puntaje Promedio CV
    add_h2("2.1. Estimador Puntual del Desempeño Promedio en K-Folds")
    add_body_p(
        "El estimador global de rendimiento CV_(K) corresponde a la media aritmética no ponderada de las métricas de prueba S_k obtenidas "
        "en cada una de las K rondas de validación:"
    )
    mml_cv = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msub><mtext>CV</mtext><mrow><mo>(</mo><mi>K</mi><mo>)</mo></mrow></msub><mo>=</mo>
        <mfrac><mn>1</mn><mi>K</mi></mfrac>
        <munderover><mo>&#x2211;</mo><mrow><mi>k</mi><mo>=</mo><mn>1</mn></mrow><mi>K</mi></munderover>
        <msub><mi mathvariant="script">S</mi><mi>k</mi></msub>
      </mrow>
    </math>"""
    add_equation_block(mml_cv, "7")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("K: ", "Número de pliegues o folds (estándar científico: K = 5 o K = 10; o K = N para Leave-One-Out).")
    add_bullet_item("S_k: ", "Puntaje de la métrica de evaluación (ej. R^2, Precisión, F1, Log Loss) medido exclusivamente sobre el pliegue k no visto durante el entrenamiento de esa ronda.")

    # 2.2 Error Estándar CV
    add_h2("2.2. Varianza y Error Estándar de la Validación Cruzada (Standard Error - SE)")
    add_body_p(
        "Para evaluar la estabilidad estocástica del estimador y efectuar pruebas de hipótesis rigurosas entre modelos competidores, "
        "se calcula el Error Estándar de la media muestral de CV:"
    )
    mml_se = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <mtext>SE</mtext><mrow><mo>(</mo><mtext>CV</mtext><mo>)</mo></mrow><mo>=</mo>
        <mfrac><msub><mi>&#x03C3;</mi><mi mathvariant="script">S</mi></msub><msqrt><mi>K</mi></msqrt></mfrac><mo>=</mo>
        <msqrt>
          <mfrac>
            <mrow><munderover><mo>&#x2211;</mo><mrow><mi>k</mi><mo>=</mo><mn>1</mn></mrow><mi>K</mi></munderover><msup><mrow><mo>(</mo><msub><mi mathvariant="script">S</mi><mi>k</mi></msub><mo>&#x2212;</mo><msub><mtext>CV</mtext><mrow><mo>(</mo><mi>K</mi><mo>)</mo></mrow></msub><mo>)</mo></mrow><mn>2</mn></msup></mrow>
            <mrow><mi>K</mi><mo>(</mo><mi>K</mi><mo>&#x2212;</mo><mn>1</mn><mo>)</mo></mrow>
          </mfrac>
        </msqrt>
      </mrow>
    </math>"""
    add_equation_block(mml_se, "8")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("σ_S: ", "Desviación estándar insesgada calculada a través de las evaluaciones en los K pliegues.")
    add_bullet_item("SE(CV): ", "Error estándar de la media de validación. Delimita el intervalo de confianza [CV_(K) ± t_{α/2} · SE(CV)].")
    add_body_p(
        "En artículos científicos de primer nivel, reportar únicamente la media de CV sin su dispersión o intervalo de confianza se considera metodológicamente insuficiente.",
        italic_prefix="Importancia editorial: "
    )

    # 2.3 R2 y R2 Ajustado
    add_h2("2.3. Coeficiente de Determinación (R²) y R² Ajustado")
    add_body_p(
        "En tareas de regresión, R² mide la fracción de la varianza total de la variable dependiente explicada por el modelo respecto a un predictor ingenuo constante (la media ȳ):"
    )
    mml_r2 = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msup><mi>R</mi><mn>2</mn></msup><mo>=</mo>
        <mn>1</mn><mo>&#x2212;</mo>
        <mfrac>
          <mrow><munderover><mo>&#x2211;</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>N</mi></munderover><msup><mrow><mo>(</mo><msub><mi>y</mi><mi>i</mi></msub><mo>&#x2212;</mo><msub><mover><mi>y</mi><mo>^</mo></mover><mi>i</mi></msub><mo>)</mo></mrow><mn>2</mn></msup></mrow>
          <mrow><munderover><mo>&#x2211;</mo><mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow><mi>N</mi></munderover><msup><mrow><mo>(</mo><msub><mi>y</mi><mi>i</mi></msub><mo>&#x2212;</mo><mover><mi>y</mi><mo>&#x00AF;</mo></mover><mo>)</mo></mrow><mn>2</mn></msup></mrow>
        </mfrac>
        <mo>,</mo><mspace width="2em"/>
        <msubsup><mi>R</mi><mtext>adj</mtext><mn>2</mn></msubsup><mo>=</mo>
        <mn>1</mn><mo>&#x2212;</mo>
        <mrow><mo>(</mo><mn>1</mn><mo>&#x2212;</mo><msup><mi>R</mi><mn>2</mn></msup><mo>)</mo></mrow>
        <mfrac><mrow><mi>N</mi><mo>&#x2212;</mo><mn>1</mn></mrow><mrow><mi>N</mi><mo>&#x2212;</mo><mi>p</mi><mo>&#x2212;</mo><mn>1</mn></mrow></mfrac>
      </mrow>
    </math>"""
    add_equation_block(mml_r2, "9")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("ȳ: ", "Media muestral observada de la variable dependiente: ȳ = (1/N) ∑ y_i.")
    add_bullet_item("p: ", "Número de predictores o variables explicativas incluidas en el modelo.")
    add_bullet_item("R²_adj: ", "Coeficiente ajustado por grados de libertad. Penaliza la adición de variables espurias que incrementan artificialmente el R² aparente sin aportar capacidad explicativa genuina.")

    # 2.4 Precision, Recall y F1
    add_h2("2.4. Métricas de Clasificación: Precisión, Recall, Medida F_β y Puntuación F_1")
    add_body_p(
        "Ante desbalances de clases severos donde la exactitud global (Accuracy) resulta engañosa, la validación se evalúa mediante "
        "el balance armónico entre la Precisión y la Exhaustividad (Recall):"
    )
    mml_f1 = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msub><mi>F</mi><mi>&#x03B2;</mi></msub><mo>=</mo>
        <mrow><mo>(</mo><mn>1</mn><mo>+</mo><msup><mi>&#x03B2;</mi><mn>2</mn></msup><mo>)</mo></mrow>
        <mfrac>
          <mrow><mtext>Precisi&#x00F3;n</mtext><mo>&#x22C5;</mo><mtext>Recall</mtext></mrow>
          <mrow><mo>(</mo><msup><mi>&#x03B2;</mi><mn>2</mn></msup><mo>&#x22C5;</mo><mtext>Precisi&#x00F3;n</mtext><mo>)</mo><mo>+</mo><mtext>Recall</mtext></mrow>
        </mfrac>
        <mo>,</mo><mspace width="2em"/>
        <msub><mi>F</mi><mn>1</mn></msub><mo>=</mo>
        <mfrac><mrow><mn>2</mn><mo>&#x22C5;</mo><mtext>TP</mtext></mrow><mrow><mn>2</mn><mo>&#x22C5;</mo><mtext>TP</mtext><mo>+</mo><mtext>FP</mtext><mo>+</mo><mtext>FN</mtext></mrow></mfrac>
      </mrow>
    </math>"""
    add_equation_block(mml_f1, "10")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("TP (Verdaderos Positivos): ", "Instancias de la clase positiva correctamente identificadas.")
    add_bullet_item("FP (Falsos Positivos - Error Tipo I): ", "Instancias negativas erróneamente clasificadas como positivas.")
    add_bullet_item("FN (Falsos Negativos - Error Tipo II): ", "Instancias positivas clasificadas incorrectamente como negativas.")
    add_bullet_item("Precisión: ", "TP / (TP + FP). Tasa de acierto entre los elementos asignados a la clase positiva.")
    add_bullet_item("Recall (Sensibilidad): ", "TP / (TP + FN). Cobertura del modelo sobre el total de casos positivos reales.")
    add_bullet_item("β: ", "Ponderación relativa. Con β = 1 se obtiene el estándar F1; con β = 2 se prioriza el Recall (crítico en ciberseguridad o diagnóstico médico).")

    # 2.5 AUC-ROC
    add_h2("2.5. Área bajo la Curva ROC (AUC-ROC) y su Formulación No Paramétrica")
    add_body_p(
        "El AUC mide la capacidad discriminativa del modelo independiente del umbral de decisión operativo. Matemáticamente equivale "
        "a la probabilidad de que una instancia positiva elegida al azar reciba un puntaje predictivo mayor que una negativa (estadístico de Wilcoxon-Mann-Whitney):"
    )
    mml_auc = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <mtext>AUC</mtext><mo>=</mo>
        <mfrac>
          <mrow><munder><mo>&#x2211;</mo><mrow><mi>i</mi><mo>&#x2208;</mo><mtext>Pos</mtext></mrow></munder><munder><mo>&#x2211;</mo><mrow><mi>j</mi><mo>&#x2208;</mo><mtext>Neg</mtext></mrow></munder><mi mathvariant="double-struck">I</mi><mrow><mo>(</mo><mi>f</mi><mrow><mo>(</mo><msub><mi>x</mi><mi>i</mi></msub><mo>)</mo></mrow><mo>&gt;</mo><mi>f</mi><mrow><mo>(</mo><msub><mi>x</mi><mi>j</mi></msub><mo>)</mo></mrow><mo>)</mo></mrow></mrow>
          <mrow><msub><mi>N</mi><mtext>pos</mtext></msub><mo>&#x22C5;</mo><msub><mi>N</mi><mtext>neg</mtext></msub></mrow>
        </mfrac>
      </mrow>
    </math>"""
    add_equation_block(mml_auc, "11")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("I(·): ", "Función indicatriz; toma el valor 1 si f(x_i) > f(x_j), 0.5 en caso de empate y 0 en caso contrario.")
    add_bullet_item("N_pos, N_neg: ", "Cantidad total de instancias en la clase positiva y negativa, respectivamente.")
    add_body_p(
        "Un valor de AUC = 0.5 representa una clasificación aleatoria, mientras que AUC = 1.0 refleja una separación perfecta de distribuciones.",
        italic_prefix="Interpretación analítica: "
    )

    # =============================================================
    # SECCIÓN 3: FASE DE ESTIMACIÓN DE HIPERPARÁMETROS
    # =============================================================
    add_h1("3. Fase de Estimación y Ajuste de Hiperparámetros")
    
    add_body_p(
        "A diferencia de los parámetros internos θ (aprendidos analíticamente por gradientes), los hiperparámetros λ gobiernan la topología "
        "y capacidad expresiva del modelo (profundidad máxima, penalizaciones de regularización, tasas de aprendizaje). Su ajuste define un problema formal de optimización bi-nivel."
    )

    # 3.1 Problema Bi-nivel
    add_h2("3.1. Formulación Matemática Bi-nivel de la Optimización de Hiperparámetros (HOO)")
    add_body_p(
        "El ajuste de hiperparámetros se modela formalmente como una estructura jerárquica de dos niveles de optimización acoplados:"
    )
    mml_bilevel = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msup><mi>&#x03BB;</mi><mo>*</mo></msup><mo>=</mo>
        <munder><mrow><mi>arg</mi><mspace width="0.16em"/><mi>min</mi></mrow><mrow><mi>&#x03BB;</mi><mo>&#x2208;</mo><mi>&#x039B;</mi></mrow></munder>
        <mspace width="0.2em"/>
        <msub><mi mathvariant="script">L</mi><mtext>val</mtext></msub><mrow><mo>(</mo><msup><mi>&#x03B8;</mi><mo>*</mo></msup><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>;</mo><msub><mi mathvariant="script">D</mi><mtext>val</mtext></msub><mo>)</mo></mrow>
        <mspace width="1.5em"/>
        <mtext>sujeto a:</mtext>
        <mspace width="1.5em"/>
        <msup><mi>&#x03B8;</mi><mo>*</mo></msup><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>=</mo>
        <munder><mrow><mi>arg</mi><mspace width="0.16em"/><mi>min</mi></mrow><mi>&#x03B8;</mi></munder>
        <mspace width="0.2em"/>
        <msub><mi mathvariant="script">L</mi><mtext>train</mtext></msub><mrow><mo>(</mo><mi>&#x03B8;</mi><mo>;</mo><mi>&#x03BB;</mi><mo>,</mo><msub><mi mathvariant="script">D</mi><mtext>train</mtext></msub><mo>)</mo></mrow>
      </mrow>
    </math>"""
    add_equation_block(mml_bilevel, "12")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("Λ: ", "Espacio multidimensional acotado de búsqueda de hiperparámetros (continuos, discretos o categóricos).")
    add_bullet_item("θ*(λ): ", "Vector óptimo de parámetros internos obtenido en el nivel inferior al entrenar con la configuración fija λ sobre D_train.")
    add_bullet_item("L_val: ", "Función de pérdida evaluada en el nivel superior sobre datos de validación independientes D_val.")

    # 3.2 AIC y BIC
    add_h2("3.2. Criterios de Información: Criterio de Akaike (AIC) y Criterio Bayesiano (BIC)")
    add_body_p(
        "Para comparar configuraciones de hiperparámetros que alteran la dimensión del modelo sin incurrir en validaciones computacionalmente costosas, "
        "se emplean criterios de información basados en la verosimilitud penalizada:"
    )
    mml_aic_bic = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <mtext>AIC</mtext><mo>=</mo><mn>2</mn><mi>k</mi><mo>&#x2212;</mo><mn>2</mn><mi>ln</mi><mrow><mo>(</mo><mover><mi>L</mi><mo>^</mo></mover><mo>)</mo></mrow>
        <mo>,</mo><mspace width="2.5em"/>
        <mtext>BIC</mtext><mo>=</mo><mi>k</mi><mi>ln</mi><mrow><mo>(</mo><mi>N</mi><mo>)</mo></mrow><mo>&#x2212;</mo><mn>2</mn><mi>ln</mi><mrow><mo>(</mo><mover><mi>L</mi><mo>^</mo></mover><mo>)</mo></mrow>
      </mrow>
    </math>"""
    add_equation_block(mml_aic_bic, "13")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("k: ", "Número total de parámetros libres o grados de libertad del modelo estimado.")
    add_bullet_item("L̂: ", "Máximo valor alcanzado por la función de verosimilitud estadística del modelo ajustado.")
    add_bullet_item("N: ", "Tamaño muestral de observaciones disponibles.")
    add_body_p(
        "Ambos criterios favorecen modelos con valores mínimos. El BIC impone una penalización proporcional a ln(N), siendo más conservador y parsimonioso "
        "que el AIC cuando el tamaño muestral N es grande (N >= 8).",
        italic_prefix="Comparativa teórica: "
    )

    # 3.3 Regla de Un Error Estándar
    add_h2("3.3. Regla de Selección de Un Error Estándar (1-Standard-Error Rule)")
    add_body_p(
        "Formulada originalmente por Breiman, Friedman y Stone, esta regla previene el sobreajuste a la partición de validación durante "
        "la búsqueda de hiperparámetros de complejidad (ej. poda en árboles de decisión o regularización Lasso/Ridge):"
    )
    mml_1se = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <msup><mi>&#x03BB;</mi><mo>*</mo></msup><mo>=</mo>
        <munder><mrow><mi>arg</mi><mspace width="0.16em"/><mi>min</mi></mrow><mrow><mi>&#x03BB;</mi><mo>&#x2208;</mo><msub><mi>&#x039B;</mi><mtext>simp</mtext></msub></mrow></munder>
        <mrow><mo>{</mo><mtext>Complejidad</mtext><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mspace width="0.5em"/><mo>|</mo><mspace width="0.5em"/>
          <mtext>CV</mtext><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>&#x2264;</mo>
          <mtext>CV</mtext><mrow><mo>(</mo><msub><mi>&#x03BB;</mi><mtext>min</mtext></msub><mo>)</mo></mrow><mo>+</mo>
          <mtext>SE</mtext><mrow><mo>(</mo><msub><mi>&#x03BB;</mi><mtext>min</mtext></msub><mo>)</mo></mrow>
        <mo>}</mo></mrow>
      </mrow>
    </math>"""
    add_equation_block(mml_1se, "14")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("λ_min: ", "Configuración que alcanzó el mínimo error muestral absoluto en la validación cruzada.")
    add_bullet_item("SE(λ_min): ", "Error estándar asociado a la estimación del mínimo global de CV.")
    add_bullet_item("λ*: ", "Modelo seleccionado: el más simple y parsimonioso cuyo desempeño se encuentra a menos de 1 desviación estándar del óptimo empírico.")

    # 3.4 Optimización Bayesiana: Expected Improvement
    add_h2("3.4. Optimización Bayesiana: Función de Adquisición Mejora Esperada (Expected Improvement - EI)")
    add_body_p(
        "En búsquedas guiadas (modelado mediante Procesos Gaussianos f ~ GP(μ, σ²)), la función de adquisición de Mejora Esperada (EI) "
        "determina analíticamente el próximo punto λ a muestrear en el espacio de hiperparámetros:"
    )
    mml_ei = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <mtext>EI</mtext><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>=</mo>
        <mrow><mo>(</mo><mi>&#x03BC;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>&#x2212;</mo><msup><mi>f</mi><mo>*</mo></msup><mo>&#x2212;</mo><mi>&#x03BE;</mi><mo>)</mo></mrow><mi>&#x03A6;</mi><mrow><mo>(</mo><mi>Z</mi><mo>)</mo></mrow>
        <mo>+</mo>
        <mi>&#x03C3;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mi>&#x03D5;</mi><mrow><mo>(</mo><mi>Z</mi><mo>)</mo></mrow>
        <mo>,</mo><mspace width="2em"/>
        <mi>Z</mi><mo>=</mo>
        <mfrac><mrow><mi>&#x03BC;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>&#x2212;</mo><msup><mi>f</mi><mo>*</mo></msup><mo>&#x2212;</mo><mi>&#x03BE;</mi></mrow><mrow><mi>&#x03C3;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow></mrow></mfrac>
      </mrow>
    </math>"""
    add_equation_block(mml_ei, "15")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("f*: ", "Mejor rendimiento observado históricamente en las evaluaciones previas.")
    add_bullet_item("μ(λ): ", "Media predicha por el Proceso Gaussiano en el punto candidato λ (término de explotación).")
    add_bullet_item("σ(λ): ", "Incertidumbre o desviación estándar predicha en λ (término de exploración).")
    add_bullet_item("Φ(·), ϕ(·): ", "Funciones de distribución acumulada y densidad de probabilidad de la Normal estándar N(0, 1).")
    add_bullet_item("ξ: ", "Parámetro de compromiso exploración/explotación (típicamente fijado en ξ = 0.01).")

    # 3.5 UCB / LCB
    add_h2("3.5. Función de Adquisición Límite de Confianza (Upper / Lower Confidence Bound - UCB / LCB)")
    add_body_p(
        "Como alternativa computacionalmente directa a la Mejora Esperada, los límites de confianza construyen un balance paramétrico explícito "
        "para problemas de minimización (LCB) o de maximización (UCB):"
    )
    mml_ucb_lcb = """<math xmlns="http://www.w3.org/1998/Math/MathML">
      <mrow>
        <mtext>LCB</mtext><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>=</mo>
        <mi>&#x03BC;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>&#x2212;</mo><mi>&#x03BA;</mi><mi>&#x03C3;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow>
        <mo>,</mo><mspace width="2.5em"/>
        <mtext>UCB</mtext><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>=</mo>
        <mi>&#x03BC;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow><mo>+</mo><mi>&#x03BA;</mi><mi>&#x03C3;</mi><mrow><mo>(</mo><mi>&#x03BB;</mi><mo>)</mo></mrow>
      </mrow>
    </math>"""
    add_equation_block(mml_ucb_lcb, "16")

    add_body_p("Desglose de variables y parámetros:", bold_prefix="• ")
    add_bullet_item("κ: ", "Hiperparámetro de exploración (típicamente κ = 1.96 para un intervalo de confianza del 95%). Permite modular si el algoritmo prefiere explorar regiones desconocidas (κ alto) o refinar el óptimo local (κ bajo).")

    # =============================================================
    # SECCIÓN 4: TABLA COMPARATIVA SINTÉTICA (APA 7MA EDICIÓN)
    # =============================================================
    add_h1("4. Cuadro Sintético de Ecuaciones para Artículos Científicos")
    add_body_p(
        "La Tabla 1 sintetiza de manera sistemática las ecuaciones expuestas, identificando la fase analítica, "
        "su rol metodológico y su aplicación concreta en investigaciones de aprendizaje automático predictivo."
    )

    table_data = [
        ("Fase / Categoría", "Ecuación", "Identificador", "Propósito Central", "Hiperparámetros / Parámetros"),
        ("Entrenamiento", "Error Cuadrático Medio", "Ecuación (1)", "Pérdida en regresión con penalización cuadrática", "N, y_i, ŷ_i"),
        ("Entrenamiento", "RMSE y MAE", "Ecuación (2)", "Magnitud del error en escala original y versión robusta", "N, y_i, ŷ_i"),
        ("Entrenamiento", "Entropía Cruzada Binaria", "Ecuación (3)", "Máxima verosimilitud en clasificación binaria", "y_i ∈ {0,1}, ŷ_i ∈ (0,1)"),
        ("Entrenamiento", "Entropía Cruzada Categórica", "Ecuación (4)", "Pérdida multiclase con activación Softmax", "K clases, y_ik, ŷ_ik"),
        ("Entrenamiento", "Regularización L1 / L2", "Ecuación (5)", "Prevención de sobreajuste y selección de variables", "λ_1 (Lasso), λ_2 (Ridge)"),
        ("Entrenamiento", "SGD con Momento", "Ecuación (6)", "Aceleración de convergencia en optimización", "η (tasa), β (momento)"),
        ("Validación Cruzada", "Desempeño Promedio CV", "Ecuación (7)", "Estimación insesgada del riesgo de generalización", "K particiones, S_k"),
        ("Validación Cruzada", "Error Estándar CV", "Ecuación (8)", "Incertidumbre y contraste de hipótesis formal", "σ_S, K folds"),
        ("Validación Cruzada", "R² y R² Ajustado", "Ecuación (9)", "Varianza explicada penalizando predictores espurios", "ȳ, p predictores, N"),
        ("Validación Cruzada", "F_β y Puntuación F1", "Ecuación (10)", "Balance armónico ante desbalances de clase", "TP, FP, FN, factor β"),
        ("Validación Cruzada", "AUC-ROC", "Ecuación (11)", "Capacidad discriminativa no paramétrica global", "N_pos, N_neg, f(x)"),
        ("Hiperparámetros", "Optimización Bi-nivel", "Ecuación (12)", "Formulación matemática jerárquica de HOO", "λ ∈ Λ, θ*(λ)"),
        ("Hiperparámetros", "AIC y BIC", "Ecuación (13)", "Selección basada en verosimilitud y parsimonia", "k parámetros, L̂, ln(N)"),
        ("Hiperparámetros", "Regla de 1 Error Estándar", "Ecuación (14)", "Heurística de parsimonia para evitar overfitting", "λ_min, SE(λ_min)"),
        ("Hiperparámetros", "Expected Improvement (EI)", "Ecuación (15)", "Adquisición bayesiana en Procesos Gaussianos", "μ(λ), σ(λ), f*, ξ"),
        ("Hiperparámetros", "Límite Confianza (UCB/LCB)", "Ecuación (16)", "Balance explícito exploración vs explotación", "μ(λ), σ(λ), factor κ")
    ]

    p_tbl_caption = doc.add_paragraph()
    p_tbl_caption.paragraph_format.space_before = Pt(10)
    p_tbl_caption.paragraph_format.space_after = Pt(3)
    p_tbl_caption.paragraph_format.keep_with_next = True
    r_cap_label = p_tbl_caption.add_run("Tabla 1\n")
    r_cap_label.bold = True
    r_cap_label.font.name = "Times New Roman"
    r_cap_label.font.size = Pt(11)
    r_cap_title = p_tbl_caption.add_run("Síntesis comparativa de ecuaciones analíticas en el flujo metodológico de Machine Learning")
    r_cap_title.italic = True
    r_cap_title.font.name = "Times New Roman"
    r_cap_title.font.size = Pt(11)

    table = doc.add_table(rows=len(table_data), cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    col_widths = [Inches(1.2), Inches(1.5), Inches(1.0), Inches(1.7), Inches(1.1)]

    # Formateo APA: Línea superior y línea debajo del encabezado, línea inferior final
    tblPr = table._tbl.tblPr
    tblBorders = parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="12" w:space="0" w:color="0F172A"/>
            <w:bottom w:val="single" w:sz="12" w:space="0" w:color="0F172A"/>
            <w:left w:val="none"/>
            <w:right w:val="none"/>
            <w:insideH w:val="none"/>
            <w:insideV w:val="none"/>
        </w:tblBorders>
    ''')
    tblPr.append(tblBorders)

    for r_idx, row in enumerate(table.rows):
        is_header = (r_idx == 0)
        # CantSplit para evitar quiebres feos de fila
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        for c_idx, cell in enumerate(row.cells):
            cell.width = col_widths[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            tcPr = cell._tc.get_or_add_tcPr()

            # Márgenes de celda
            tcMar = parse_xml(f'''
                <w:tcMar {nsdecls("w")}>
                    <w:top w:w="80" w:type="dxa"/>
                    <w:bottom w:w="80" w:type="dxa"/>
                    <w:left w:w="100" w:type="dxa"/>
                    <w:right w:w="100" w:type="dxa"/>
                </w:tcMar>
            ''')
            tcPr.append(tcMar)

            if is_header:
                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>')
                tcPr.append(shd)
                # Borde inferior del header
                b_bottom = parse_xml(f'''
                    <w:tcBorders {nsdecls("w")}>
                        <w:bottom w:val="single" w:sz="8" w:space="0" w:color="0F172A"/>
                    </w:tcBorders>
                ''')
                tcPr.append(b_bottom)
            else:
                if r_idx % 2 == 1:
                    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>')
                else:
                    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>')
                tcPr.append(shd)

            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            
            run = p.add_run(table_data[r_idx][c_idx])
            run.font.name = "Times New Roman"
            if is_header:
                run.bold = True
                run.font.size = Pt(10)
            else:
                run.font.size = Pt(9.5)

    p_tbl_note = doc.add_paragraph()
    p_tbl_note.paragraph_format.space_before = Pt(3)
    p_tbl_note.paragraph_format.space_after = Pt(14)
    r_note_lbl = p_tbl_note.add_run("Nota: ")
    r_note_lbl.italic = True
    r_note_lbl.font.name = "Times New Roman"
    r_note_lbl.font.size = Pt(9.5)
    r_note_txt = p_tbl_note.add_run(
        "Nomenclatura alineada con las convenciones de revistas científicas de primer cuartil (IEEE Trans., ACM, Elsevier). "
        "Las ecuaciones referenciadas permiten reproducibilidad metodológica y justificación teórica explícita."
    )
    r_note_txt.font.name = "Times New Roman"
    r_note_txt.font.size = Pt(9.5)

    # =============================================================
    # SECCIÓN 5: GUÍA EDITORIAL DE REPORTE CIENTÍFICO
    # =============================================================
    add_h1("5. Directrices para el Reporte de Ecuaciones en el Artículo")
    add_body_p(
        "Para garantizar la máxima pulcritud editorial al incorporar estas formulaciones en el manuscrito final, "
        "se recomienda aplicar las siguientes tres convenciones metodológicas:"
    )
    add_bullet_item(
        "Citación formal en el texto narrativo: ",
        "Toda ecuación numerada debe ser mencionada de forma fluida en la redacción metodológica antes de presentar los resultados "
        "(ejemplo: 'La penalización se reguló mediante el enfoque elástico descrito en la Ecuación (5), optimizando el balance de normas')."
    )
    add_bullet_item(
        "Inclusión preceptiva del Error Estándar: ",
        "Al contrastar modelos en tablas de resultados de validación cruzada, debe reportarse la estimación puntual junto con su dispersión "
        "en el formato: CV_(K) ± SE(CV), calculados a través de las Ecuaciones (7) y (8)."
    )
    add_bullet_item(
        "Defensa de la parsimonia de hiperparámetros: ",
        "La configuración de hiperparámetros seleccionada debe justificarse mediante el principio de parsimonia de la Ecuación (14) o el "
        "criterio penalizado BIC de la Ecuación (13), argumentando que modelos más complejos no aportaron ganancias estadísticamente significativas."
    )

    return doc

if __name__ == "__main__":
    output_dir = r"C:\Users\jeanm\Downloads\App_Caso19\articulo"
    output_path = os.path.join(output_dir, "FORMULA.docx")
    
    print(f"Generando documento en: {output_path}...")
    doc = create_document()
    doc.save(output_path)
    print("¡Documento FORMULA.docx generado exitosamente!")
