"""
Create CMS Tables Migration
Creates tables for Notice, Gallery, and HeadTeacherMessage
"""
from app import create_app
from models import db, Notice, Gallery, HeadTeacherMessage
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_cms_tables():
    """Create CMS tables"""
    app = create_app()
    
    with app.app_context():
        try:
            logger.info("Creating CMS tables...")
            
            # Create tables
            db.create_all()
            
            logger.info("✅ CMS tables created successfully!")
            logger.info("   - notices")
            logger.info("   - gallery")
            logger.info("   - headteacher_messages")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to create CMS tables: {e}")
            return False

if __name__ == '__main__':
    create_cms_tables()
