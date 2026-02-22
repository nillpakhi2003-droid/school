"""
Term-based exam ranking calculation service
Calculates final rankings based on:
- 25% First Term
- 25% Second Term
- 50% Final Exam
"""
from models import db, MonthlyExam, MonthlyMark, IndividualExam, MonthlyRanking, User
from sqlalchemy import func
import logging

logger = logging.getLogger(__name__)

def calculate_final_ranking(academic_year, class_name, batch_id):
    """
    Calculate final ranking for a class based on all three terms
    
    Args:
        academic_year: Academic year (e.g., "2026")
        class_name: Class name (e.g., "Class 1")
        batch_id: Batch ID
        
    Returns:
        dict: Ranking results with student scores
    """
    try:
        # Get all three term exams
        first_term = MonthlyExam.query.filter_by(
            academic_year=academic_year,
            class_name=class_name,
            batch_id=batch_id,
            term_type='first_term'
        ).first()
        
        second_term = MonthlyExam.query.filter_by(
            academic_year=academic_year,
            class_name=class_name,
            batch_id=batch_id,
            term_type='second_term'
        ).first()
        
        final_exam = MonthlyExam.query.filter_by(
            academic_year=academic_year,
            class_name=class_name,
            batch_id=batch_id,
            term_type='final_exam'
        ).first()
        
        if not final_exam:
            return {'error': 'Final exam not found. Cannot calculate final ranking.'}
        
        # Get all students from the batch
        from models import Batch
        batch = Batch.query.get(batch_id)
        if not batch:
            return {'error': 'Batch not found'}
        
        students = [s for s in batch.students if s.is_active]
        
        student_scores = []
        
        for student in students:
            # Calculate scores for each term
            first_term_score = 0
            first_term_total = 0
            
            if first_term:
                first_term_marks = MonthlyMark.query.filter_by(
                    monthly_exam_id=first_term.id,
                    user_id=student.id,
                    is_absent=False
                ).all()
                
                for mark in first_term_marks:
                    first_term_score += mark.marks_obtained
                    first_term_total += mark.total_marks
            
            second_term_score = 0
            second_term_total = 0
            
            if second_term:
                second_term_marks = MonthlyMark.query.filter_by(
                    monthly_exam_id=second_term.id,
                    user_id=student.id,
                    is_absent=False
                ).all()
                
                for mark in second_term_marks:
                    second_term_score += mark.marks_obtained
                    second_term_total += mark.total_marks
            
            final_exam_score = 0
            final_exam_total = 0
            
            final_exam_marks = MonthlyMark.query.filter_by(
                monthly_exam_id=final_exam.id,
                user_id=student.id,
                is_absent=False
            ).all()
            
            for mark in final_exam_marks:
                final_exam_score += mark.marks_obtained
                final_exam_total += mark.total_marks
            
            # Calculate weighted percentage
            first_term_percentage = (first_term_score / first_term_total * 100) if first_term_total > 0 else 0
            second_term_percentage = (second_term_score / second_term_total * 100) if second_term_total > 0 else 0
            final_exam_percentage = (final_exam_score / final_exam_total * 100) if final_exam_total > 0 else 0
            
            # Calculate final weighted score (25% + 25% + 50%)
            final_weighted_score = (
                first_term_percentage * 0.25 +
                second_term_percentage * 0.25 +
                final_exam_percentage * 0.50
            )
            
            student_scores.append({
                'user_id': student.id,
                'student_name': student.full_name,
                'roll_number': getattr(student, 'roll_number', None),
                'first_term_score': first_term_score,
                'first_term_total': first_term_total,
                'first_term_percentage': round(first_term_percentage, 2),
                'second_term_score': second_term_score,
                'second_term_total': second_term_total,
                'second_term_percentage': round(second_term_percentage, 2),
                'final_exam_score': final_exam_score,
                'final_exam_total': final_exam_total,
                'final_exam_percentage': round(final_exam_percentage, 2),
                'final_weighted_score': round(final_weighted_score, 2),
                'total_obtained': first_term_score + second_term_score + final_exam_score,
                'total_possible': first_term_total + second_term_total + final_exam_total
            })
        
        # Sort by final_weighted_score descending
        student_scores.sort(key=lambda x: x['final_weighted_score'], reverse=True)
        
        # Assign rankings
        for idx, student_data in enumerate(student_scores):
            student_data['rank'] = idx + 1
        
        return {
            'academic_year': academic_year,
            'class_name': class_name,
            'rankings': student_scores,
            'first_term_exists': first_term is not None,
            'second_term_exists': second_term is not None,
            'final_exam_exists': final_exam is not None
        }
        
    except Exception as e:
        logger.error(f"Error calculating final ranking: {e}")
        return {'error': str(e)}


def get_student_term_results(user_id, academic_year, batch_id=None):
    """
    Get all term results for a student in an academic year
    
    Args:
        user_id: Student user ID
        academic_year: Academic year
        batch_id: Optional batch ID filter
        
    Returns:
        dict: Student's results across all terms
    """
    try:
        query = MonthlyExam.query.filter_by(academic_year=academic_year)
        
        if batch_id:
            query = query.filter_by(batch_id=batch_id)
        
        exams = query.all()
        
        results = {
            'first_term': None,
            'second_term': None,
            'final_exam': None,
            'final_ranking': None
        }
        
        for exam in exams:
            # Get student's marks for this exam
            marks = MonthlyMark.query.filter_by(
                monthly_exam_id=exam.id,
                user_id=user_id,
                is_absent=False
            ).all()
            
            total_obtained = sum(m.marks_obtained for m in marks)
            total_possible = sum(m.total_marks for m in marks)
            percentage = (total_obtained / total_possible * 100) if total_possible > 0 else 0
            
            # Get ranking for this exam
            ranking = MonthlyRanking.query.filter_by(
                monthly_exam_id=exam.id,
                user_id=user_id
            ).first()
            
            term_data = {
                'exam_id': exam.id,
                'exam_title': exam.title,
                'total_obtained': total_obtained,
                'total_possible': total_possible,
                'percentage': round(percentage, 2),
                'rank': ranking.position if ranking else None,
                'roll_number': ranking.roll_number if ranking else None
            }
            
            if exam.term_type == 'first_term':
                results['first_term'] = term_data
            elif exam.term_type == 'second_term':
                results['second_term'] = term_data
            elif exam.term_type == 'final_exam':
                results['final_exam'] = term_data
        
        # If all three terms exist, calculate final ranking
        if results['first_term'] and results['second_term'] and results['final_exam']:
            first_pct = results['first_term']['percentage']
            second_pct = results['second_term']['percentage']
            final_pct = results['final_exam']['percentage']
            
            final_weighted = first_pct * 0.25 + second_pct * 0.25 + final_pct * 0.50
            
            results['final_ranking'] = {
                'weighted_score': round(final_weighted, 2),
                'calculation': f"({first_pct}×0.25) + ({second_pct}×0.25) + ({final_pct}×0.50)"
            }
        
        return results
        
    except Exception as e:
        logger.error(f"Error getting student term results: {e}")
        return {'error': str(e)}
