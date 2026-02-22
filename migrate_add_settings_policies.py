#!/usr/bin/env python3
"""
Migration script to add school settings and policy pages tables
"""
from app import create_app
from models import db, SchoolSettings, PolicyPage
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate():
    """Create new tables for school settings and policy pages"""
    app = create_app()
    with app.app_context():
        try:
            # Create tables
            SchoolSettings.__table__.create(db.engine, checkfirst=True)
            PolicyPage.__table__.create(db.engine, checkfirst=True)
            
            logger.info("✅ School settings and policy pages tables created successfully!")
            logger.info("   - school_settings")
            logger.info("   - policy_pages")
            
            # Create default school settings if not exists
            existing_settings = SchoolSettings.query.first()
            if not existing_settings:
                default_settings = SchoolSettings(
                    school_name='Modern Idea Kindergarten',
                    school_tagline='Excellence in Primary Education',
                    school_description='Providing quality education and nurturing young minds for a bright future.',
                    established_year=2005,
                    address='Dhaka, Bangladesh',
                    phone='+880 1712-345678',
                    email='info@modernidea.edu.bd',
                    school_hours='Sat - Thu: 8:00 AM - 2:00 PM',
                    footer_text='All rights reserved. | Designed & Developed by IT Department',
                    is_active=True
                )
                db.session.add(default_settings)
                db.session.commit()
                logger.info("✅ Default school settings created")
            else:
                logger.info("ℹ️  School settings already exist, skipping default creation")
            
            # Create default policy pages if not exist
            default_pages = [
                {
                    'title': 'About Us',
                    'slug': 'about-us',
                    'content': 'Welcome to Modern Idea Kindergarten. We are dedicated to providing quality primary education...',
                    'icon': 'fas fa-info-circle',
                    'display_order': 1
                },
                {
                    'title': 'Admission Policy',
                    'slug': 'admission',
                    'content': 'Admission is open throughout the year. Please contact our office for details...',
                    'icon': 'fas fa-user-plus',
                    'display_order': 2
                },
                {
                    'title': 'Facilities',
                    'slug': 'facilities',
                    'content': 'Our school provides modern facilities including computer labs, library, playground...',
                    'icon': 'fas fa-building',
                    'display_order': 3
                },
                {
                    'title': 'Contact Us',
                    'slug': 'contact',
                    'content': 'For any inquiries, please reach us at info@modernidea.edu.bd or call +880 1712-345678',
                    'icon': 'fas fa-phone',
                    'display_order': 4
                }
            ]
            
            existing_pages = PolicyPage.query.count()
            if existing_pages == 0:
                for page_data in default_pages:
                    page = PolicyPage(**page_data)
                    db.session.add(page)
                
                db.session.commit()
                logger.info(f"✅ Created {len(default_pages)} default policy pages")
            else:
                logger.info(f"ℹ️  {existing_pages} policy pages already exist, skipping default creation")
            
            logger.info("\n✅ Migration completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Migration failed: {e}")
            db.session.rollback()
            raise

if __name__ == '__main__':
    migrate()
