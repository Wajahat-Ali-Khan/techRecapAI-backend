
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from datetime import datetime
from typing import Optional, List
import io

class PDFExportService:
    def generate_minutes_pdf(
        self,
        filename: str,
        transcript: Optional[str],
        summary: Optional[str],
        action_items: Optional[List[str]],
        decisions: Optional[List[str]],
        topics: Optional[List[str]],
        upload_date: datetime
    ) -> bytes:
        """Generate PDF for meeting minutes"""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#6B46C1'),
            spaceAfter=30,
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#805AD5'),
            spaceAfter=12,
            spaceBefore=20,
        )
        
        # Title
        story.append(Paragraph("Meeting Minutes", title_style))
        story.append(Paragraph(f"<b>File:</b> {filename}", styles['Normal']))
        story.append(Paragraph(f"<b>Date:</b> {upload_date.strftime('%B %d, %Y at %I:%M %p')}", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # Summary Section
        if summary:
            story.append(Paragraph("Summary", heading_style))
            story.append(Paragraph(summary, styles['BodyText']))
            story.append(Spacer(1, 0.2*inch))
        
        # Topics
        if topics:
            story.append(Paragraph("Discussion Topics", heading_style))
            topics_text = ", ".join(topics)
            story.append(Paragraph(topics_text, styles['BodyText']))
            story.append(Spacer(1, 0.2*inch))
        
        # Action Items
        if action_items:
            story.append(Paragraph("Action Items", heading_style))
            for item in action_items:
                story.append(Paragraph(f"• {item}", styles['BodyText']))
            story.append(Spacer(1, 0.2*inch))
        
        # Decisions
        if decisions:
            story.append(Paragraph("Decisions Made", heading_style))
            for decision in decisions:
                story.append(Paragraph(f"• {decision}", styles['BodyText']))
            story.append(Spacer(1, 0.2*inch))
        
        # Full Transcript
        if transcript:
            story.append(Paragraph("Full Transcript", heading_style))
            story.append(Paragraph(transcript, styles['BodyText']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer.read()

pdf_service = PDFExportService()