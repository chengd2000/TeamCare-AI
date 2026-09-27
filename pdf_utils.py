from fpdf import FPDF
import tempfile
import os
from bidi.algorithm import get_display
import arabic_reshaper

def fix_hebrew(text):
    """מעבד טקסט מעורב (עברית, אנגלית, מספרים וסמלים) לתצוגה ויזואלית נכונה ב-PDF"""
    if not text:
        return ""
    try:
        # עיצוב והתאמת כיווניות טקסט אוטומטית בעזרת Bidi
        reshaped_text = arabic_reshaper.reshape(str(text))
        return get_display(reshaped_text)
    except Exception:
        return str(text)

class PDFReport(FPDF):
    def header(self):
        self.set_font('HebrewFont', 'B', 16)
        self.set_text_color(15, 23, 42)
        title_text = fix_hebrew("TeamCare AI - דוח סיכום מנהלים")
        self.cell(0, 10, title_text, 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('HebrewFont', '', 8)
        self.set_text_color(100, 116, 139)
        page_text = fix_hebrew(f"עמוד {self.page_no()}")
        self.cell(0, 10, page_text, 0, 0, 'C')

def generate_pdf_summary(df):
    """מפיק דוח PDF סיכומי למנהלים בעברית מלאה, מסודרת ומקצועית"""
    pdf = PDFReport()
    
    font_added = False
    font_paths = [
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\david.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    
    for path in font_paths:
        if os.path.exists(path):
            try:
                pdf.add_font('HebrewFont', '', path, uni=True)
                pdf.add_font('HebrewFont', 'B', path, uni=True)
                font_added = True
                break
            except Exception:
                continue

    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    current_font = 'HebrewFont' if font_added else 'Helvetica'
    
    # כותרת משנה
    pdf.set_font(current_font, 'B', 12)
    pdf.set_text_color(30, 58, 138)
    pdf.cell(0, 10, fix_hebrew("סקירת רווחה ומשוב ארגוני"), 0, 1, 'R')
    
    # סטטיסטיקות כלליות
    pdf.set_font(current_font, '', 10)
    pdf.set_text_color(51, 65, 85)
    
    total_reports = len(df)
    urgent_reports = len(df[df['urgency'] >= 8]) if 'urgency' in df.columns else 0
    avg_sentiment = round(df['sentiment'].mean(), 1) if 'sentiment' in df.columns and not df.empty else 0
    
    pdf.cell(0, 8, fix_hebrew(f"סך הכל דיווחים: {total_reports}"), 0, 1, 'R')
    pdf.cell(0, 8, fix_hebrew(f"מקרים דחופים (8+): {urgent_reports}"), 0, 1, 'R')
    pdf.cell(0, 8, fix_hebrew(f"ציון סנטימנט ממוצע (1-5): {avg_sentiment}"), 0, 1, 'R')
    pdf.ln(10)
    
    # רשימת דיווחים אחרונים
    pdf.set_font(current_font, 'B', 12)
    pdf.cell(0, 10, fix_hebrew("סיכום דיווחים אחרונים:"), 0, 1, 'R')
    pdf.set_font(current_font, '', 9)
    
    for _, row in df.head(10).iterrows():
        row_id = row.get('id', '')
        row_date = str(row.get('תאריך', row.get('date', '')))
        row_urgency = str(row.get('דחיפות', row.get('urgency', '')))
        row_name = str(row.get('שם', row.get('name', row.get('worker', 'לא ידוע'))))
        
        # בניית שורת הפרטים בצורה נקייה וימין-לשמאל
        line = f"[{row_date}] | ID: {row_id} | עובד: {row_name} | דחיפות: {row_urgency}/10"
        pdf.cell(0, 6, fix_hebrew(line), 0, 1, 'R')
        
        summary_text = str(row.get('תקציר', row.get('summary', row.get('content', ''))))
        safe_summary = f"תקציר: {summary_text}"
        pdf.multi_cell(0, 5, fix_hebrew(safe_summary), align='R')
        pdf.ln(4)
        
    tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    pdf.output(tmp_file.name)
    return tmp_file.name