"""
Admit Card Generation Service
Generates admit cards for students with exam schedule, photo, and signatures
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas
from io import BytesIO
import base64
from PIL import Image as PILImage
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class AdmitCardGenerator:
    """Generate admit cards for monthly exams"""
    
    def __init__(self):
        self.pagesize = A4
        self.width, self.height = A4
        
    def generate_class_admit_cards(self, monthly_exam, students, individual_exams):
        """
        Generate admit cards for all students in a class
        
        Args:
            monthly_exam: MonthlyExam object
            students: List of User objects (students)
            individual_exams: List of IndividualExam objects
            
        Returns:
            BytesIO: PDF buffer
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=self.pagesize,
            rightMargin=15*mm,
            leftMargin=15*mm,
            topMargin=15*mm,
            bottomMargin=15*mm
        )
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#0033cc'),
            spaceAfter=6,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=12,
            textColor=colors.black,
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        info_style = ParagraphStyle(
            'InfoStyle',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=4,
            fontName='Helvetica'
        )
        
        # Generate admit card for each student
        for idx, student in enumerate(students):
            # Add page break between students (except first)
            if idx > 0:
                elements.append(PageBreak())
            
            # School header
            elements.append(Paragraph("Modern Idea Kindergarten", title_style))
            elements.append(Paragraph("Non-Government Primary School", subtitle_style))
            elements.append(Spacer(1, 6*mm))
            
            # Admit card title
            term_name = self._get_term_name(monthly_exam.term_type)
            elements.append(Paragraph(f"<b>ADMIT CARD - {term_name}</b>", subtitle_style))
            elements.append(Paragraph(f"Academic Year: {monthly_exam.academic_year or monthly_exam.year}", info_style))
            elements.append(Spacer(1, 8*mm))
            
            # Student information with photo
            student_info_data = self._create_student_info_table(student, monthly_exam)
            elements.append(student_info_data)
            elements.append(Spacer(1, 8*mm))
            
            # Exam schedule
            schedule_table = self._create_schedule_table(individual_exams)
            elements.append(Paragraph("<b>Examination Schedule:</b>", info_style))
            elements.append(Spacer(1, 3*mm))
            elements.append(schedule_table)
            elements.append(Spacer(1, 10*mm))
            
            # Instructions
            instructions = self._create_instructions()
            elements.append(instructions)
            elements.append(Spacer(1, 10*mm))
            
            # Signature section
            signature_table = self._create_signature_section()
            elements.append(signature_table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        return buffer
    
    def _get_term_name(self, term_type):
        """Get display name for term type"""
        term_names = {
            'first_term': 'First Term Examination',
            'second_term': 'Second Term Examination',
            'final_exam': 'Final Examination'
        }
        return term_names.get(term_type, 'Examination')
    
    def _create_student_info_table(self, student, monthly_exam):
        """Create student information table with photo"""
        # Prepare student photo
        photo_img = None
        try:
            if student.profile_image:
                # Decode base64 image
                if student.profile_image.startswith('data:image'):
                    # Extract base64 data
                    base64_data = student.profile_image.split(',')[1]
                    img_data = base64.b64decode(base64_data)
                    img_buffer = BytesIO(img_data)
                    photo_img = Image(img_buffer, width=25*mm, height=30*mm)
                else:
                    # Try to use as path
                    photo_img = Image(student.profile_image, width=25*mm, height=30*mm)
            else:
                # Default placeholder
                photo_img = Paragraph("NO PHOTO", getSampleStyleSheet()['Normal'])
        except Exception as e:
            logger.warning(f"Could not load photo for student {student.id}: {e}")
            photo_img = Paragraph("NO PHOTO", getSampleStyleSheet()['Normal'])
        
        # Student information
        info_data = [
            ["Student Name:", f"{student.first_name} {student.last_name}"],
            ["Class:", monthly_exam.class_name or "N/A"],
            ["Roll Number:", student.username or "N/A"],
            ["Phone:", student.phone or "N/A"],
            ["Exam:", monthly_exam.title],
        ]
        
        # Create info table
        info_table = Table(info_data, colWidths=[40*mm, 80*mm])
        info_table.setStyle(TableStyle([
            ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
            ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        
        # Combine photo and info
        main_data = [[photo_img, info_table]]
        main_table = Table(main_data, colWidths=[30*mm, 125*mm])
        main_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, 0), 'CENTER'),
            ('VALIGN', (0, 0), (0, 0), 'TOP'),
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        
        return main_table
    
    def _create_schedule_table(self, individual_exams):
        """Create examination schedule table"""
        # Sort exams by date
        sorted_exams = sorted(individual_exams, key=lambda x: x.exam_date if x.exam_date else datetime.now())
        
        # Table headers
        schedule_data = [
            ['Date', 'Subject', 'Time', 'Duration', 'Marks']
        ]
        
        # Add exam rows
        for exam in sorted_exams:
            date_str = exam.exam_date.strftime('%d-%b-%Y') if exam.exam_date else 'TBA'
            time_str = exam.exam_date.strftime('%I:%M %p') if exam.exam_date else '10:00 AM'
            duration_str = f"{exam.duration} min" if exam.duration else 'N/A'
            
            schedule_data.append([
                date_str,
                exam.subject or 'Subject',
                time_str,
                duration_str,
                str(exam.marks)
            ])
        
        # Create table
        schedule_table = Table(schedule_data, colWidths=[30*mm, 55*mm, 25*mm, 25*mm, 20*mm])
        schedule_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0033cc')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')]),
        ]))
        
        return schedule_table
    
    def _create_instructions(self):
        """Create instructions section"""
        styles = getSampleStyleSheet()
        style = ParagraphStyle(
            'Instructions',
            parent=styles['Normal'],
            fontSize=9,
            leading=12,
            spaceAfter=3
        )
        
        instructions_data = [
            ['<b>Important Instructions:</b>'],
            ['1. Students must bring this admit card to the examination hall.'],
            ['2. Students must arrive at least 15 minutes before the exam starts.'],
            ['3. Mobile phones and electronic devices are strictly prohibited.'],
            ['4. Students must bring their own pen, pencil, eraser, and other stationery.'],
            ['5. Late entry will not be permitted after 15 minutes of exam start time.']
        ]
        
        table = Table(instructions_data, colWidths=[155*mm])
        table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('BOX', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        
        return table
    
    def _create_signature_section(self):
        """Create signature section"""
        signature_data = [
            ['', ''],
            ['_________________', '_________________'],
            ['Student Signature', 'Head Teacher']
        ]
        
        table = Table(signature_data, colWidths=[77.5*mm, 77.5*mm])
        table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TOPPADDING', (0, 0), (-1, 0), 15),
            ('BOTTOMPADDING', (0, 1), (-1, 1), 2),
            ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
        ]))
        
        return table


def generate_admit_cards_pdf(monthly_exam, students, individual_exams):
    """
    Generate admit cards PDF for a class
    
    Args:
        monthly_exam: MonthlyExam object
        students: List of User objects
        individual_exams: List of IndividualExam objects
        
    Returns:
        BytesIO: PDF buffer
    """
    generator = AdmitCardGenerator()
    return generator.generate_class_admit_cards(monthly_exam, students, individual_exams)
