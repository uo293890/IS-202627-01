from pathlib import Path
import re
from xml.sax.saxutils import escape

from PIL import Image as PILImage, ImageChops
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak,
                               Flowable, KeepTogether, Preformatted, Table, TableStyle)

ROOT = Path(__file__).resolve().parent
font_sets = [
    (Path('C:/Windows/Fonts'), ('arial.ttf', 'arialbd.ttf', 'ariali.ttf')),
    (Path('/usr/share/fonts/truetype/dejavu'), ('DejaVuSans.ttf', 'DejaVuSans-Bold.ttf', 'DejaVuSans-Oblique.ttf')),
]
for folder, files in font_sets:
    if all((folder / f).exists() for f in files):
        for name, filename in zip(('Arial', 'Arial-Bold', 'Arial-Italic'), files):
            pdfmetrics.registerFont(TTFont(name, str(folder / filename)))
        break
else:
    from reportlab.pdfbase.pdfmetrics import Font
    for name, builtin in [('Arial', 'Helvetica'), ('Arial-Bold', 'Helvetica-Bold'), ('Arial-Italic', 'Helvetica-Oblique')]:
        pdfmetrics.registerFont(Font(name, builtin, 'WinAnsiEncoding'))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold', italic='Arial-Italic')
mono_candidates = [Path('C:/Windows/Fonts/consola.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')]
mono_path = next((p for p in mono_candidates if p.exists()), None)
if mono_path:
    pdfmetrics.registerFont(TTFont('Mono', str(mono_path)))
else:
    from reportlab.pdfbase.pdfmetrics import Font
    pdfmetrics.registerFont(Font('Mono', 'Courier', 'WinAnsiEncoding'))

normal = ParagraphStyle('Texto', fontName='Arial', fontSize=10.3, leading=14.4,
                        spaceAfter=9, textColor=colors.black, splitLongWords=True)
titulo = ParagraphStyle('Titulo', parent=normal, fontName='Arial-Bold', fontSize=25,
                        leading=30, spaceAfter=19)
encabezado = ParagraphStyle('Apartado', parent=normal, fontName='Arial-Bold', fontSize=17,
                            leading=21, spaceAfter=13, keepWithNext=True)
subapartado = ParagraphStyle('Subapartado', parent=normal, fontName='Arial-Bold', fontSize=13,
                            leading=17, spaceBefore=10, spaceAfter=9, keepWithNext=True)
caption = ParagraphStyle('Figura', parent=normal, fontSize=8.6, leading=11.5,
                         spaceBefore=6, spaceAfter=8)
codigo = ParagraphStyle('Codigo', fontName='Mono', fontSize=8.6, leading=11.5,
                        spaceBefore=4, spaceAfter=11, leftIndent=8)


def formato(s):
    s = escape(s)
    s = re.sub(r'`([^`]+)`', lambda m: '<font name="Mono" size="9">' + m[1] + '</font>', s)
    s = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', s)
    def enlace(m):
        url = m[1].rstrip('.,;')
        return '<link href="' + url + '" color="#175d83">' + url + '</link>' + m[1][len(url):]
    s = re.sub(r'(https://[^ <;]+)', enlace, s)
    return s


class Captura(Flowable):
    """Recorta margenes vacios al presentar; conserva los PNG originales."""
    def __init__(self, ruta, ancho=504, alto=340):
        super().__init__()
        self.ruta = str(ruta)
        with PILImage.open(ruta) as original:
            im = original.convert('RGB')
        if ruta.name.startswith(('04-', '06-', '07-', '14-')):
            blanco = PILImage.new('RGB', im.size, 'white')
            bbox = ImageChops.difference(im, blanco).getbbox()
            if bbox:
                x0, y0, x1, y1 = bbox
                im = im.crop((max(0, x0-6), max(0, y0-6), min(im.width, x1+6), min(im.height, y1+6)))
        elif ruta.name.startswith('03-'):
            im = im.crop((0, 350, im.width, 555))
        elif ruta.name.startswith('05-'):
            alto = min(alto, 290)
        elif ruta.name.startswith(('08-', '15-')):
            alto = 420
        elif ruta.name.startswith('10-'):
            alto = min(alto, 205)
        elif ruta.name.startswith('16-'):
            im = im.crop((590, 310, 1530, 925))
            alto = min(alto, 280)
        w, h = im.size
        self.imagen = ImageReader(im)
        self.escala = min(ancho / w, alto / h, 1.0)
        self.width, self.height = w * self.escala, h * self.escala

    def draw(self):
        c = self.canv
        c.saveState()
        c.drawImage(self.imagen, 0, 0, width=self.width, height=self.height)
        c.restoreState()


def pie(canvas, doc):
    canvas.setFont('Arial', 8)
    canvas.setFillColor(colors.HexColor('#555555'))
    canvas.drawString(54, 30, 'Ingeniería de Servicios | Sesión 7.2 | Memoria en preparación | uo293890')
    canvas.drawRightString(558, 30, str(doc.page))


story = []
lines = (ROOT / 'memoria.md').read_text(encoding='utf-8').splitlines()
parrafo = []
en_codigo = False
bloque_codigo = []
filas_tabla = []


def volcar_tabla():
    if not filas_tabla:
        return
    filas = [f for f in filas_tabla if not all(re.fullmatch(r':?-+:?', c.strip()) for c in f)]
    estilo = ParagraphStyle('Celda', parent=normal, fontSize=8.5, leading=11, spaceAfter=0)
    datos = [[Paragraph(formato(c.strip()), estilo) for c in fila] for fila in filas]
    tabla = Table(datos, colWidths=[504 / len(datos[0])] * len(datos[0]), repeatRows=1, hAlign='LEFT')
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8f0f7')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOX', (0, 0), (-1, -1), 0.4, colors.HexColor('#c2cdd8')),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#c2cdd8')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.extend([tabla, Spacer(1, 12)])
    filas_tabla.clear()


def volcar():
    if parrafo:
        story.append(Paragraph(formato(' '.join(parrafo)), normal))
        parrafo.clear()


for linea in lines:
    if filas_tabla and not linea.startswith('|'):
        volcar_tabla()
    if linea.startswith('```'):
        volcar()
        if en_codigo:
            # Las órdenes largas se mantienen completas y se envuelven para el PDF.
            envueltas = []
            import textwrap
            for cmd in bloque_codigo:
                envueltas.extend(textwrap.wrap(cmd, width=98, subsequent_indent='  ',
                                               replace_whitespace=False, drop_whitespace=False) or [''])
            story.append(Preformatted('\n'.join(envueltas), codigo))
            bloque_codigo.clear()
        en_codigo = not en_codigo
    elif en_codigo:
        bloque_codigo.append(linea)
    elif linea.startswith('|'):
        volcar()
        filas_tabla.append(linea.strip('|').split('|'))
    elif linea.startswith('# '):
        volcar()
        story.append(Spacer(1, 35))
        story.append(Paragraph(formato(linea[2:]), titulo))
    elif linea.startswith('## '):
        volcar()
        story.append(PageBreak())
        story.append(Paragraph(formato(linea[3:]), encabezado))
    elif linea.startswith('### '):
        volcar()
        story.append(Paragraph(formato(linea[4:]), subapartado))
    elif linea.startswith('!['):
        volcar()
        imagenes = re.findall(r'!\[(.*?)\]\((.*?)\)', linea)
        if len(imagenes) == 1:
            texto, ruta = imagenes[0]
            story.append(KeepTogether([Spacer(1, 4), Captura(ROOT / ruta),
                                       Paragraph(formato(texto), caption)]))
        else:
            celdas = [[Captura(ROOT / ruta, ancho=238, alto=350),
                       Paragraph(formato(texto), caption)] for texto, ruta in imagenes]
            tabla = Table([celdas], colWidths=[252] * len(celdas), hAlign='LEFT')
            tabla.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                       ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                       ('RIGHTPADDING', (0, 0), (-1, -1), 12)]))
            story.append(tabla)
    elif linea.strip():
        parrafo.append(linea.rstrip())
        if linea.endswith('  '):
            volcar()
    else:
        volcar()
volcar()
volcar_tabla()

dest = ROOT / 'memoria.pdf'
doc = SimpleDocTemplate(str(dest), pagesize=(612, 792), rightMargin=54, leftMargin=54,
                        topMargin=46, bottomMargin=50, title='Integración de servicios sobre móviles - en preparación',
                        author='uo293890', subject='Memoria de la sesión 7.2 de Ingeniería de Servicios; pruebas reales pendientes')
doc.build(story, onFirstPage=pie, onLaterPages=pie)
print(dest)
