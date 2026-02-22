"""
Migration script to add term_type to monthly_exams table
Converts monthly exam system to term-based exam system
"""
from app import create_app
from models import db
from sqlalchemy import text

def add_term_type_column():
    """Add term_type column to monthly_exams table"""
    app = create_app()
    
    with app.app_context():
        try:
            # For SQLite, use PRAGMA table_info to check if column exists
            result = db.session.execute(text("PRAGMA table_info(monthly_exams)"))
            columns = [row[1] for row in result.fetchall()]
            
            # Add term_type column if it doesn't exist
            if 'term_type' not in columns:
                db.session.execute(text("""
                    ALTER TABLE monthly_exams 
                    ADD COLUMN term_type VARCHAR(20) DEFAULT 'first_term'
                """))
                print("✓ Added term_type column")
            else:
                print("✓ term_type column already exists")
            
            # Add class_name column if it doesn't exist
            if 'class_name' not in columns:
                db.session.execute(text("""
                    ALTER TABLE monthly_exams 
                    ADD COLUMN class_name VARCHAR(100)
                """))
                print("✓ Added class_name column")
            else:
                print("✓ class_name column already exists")
            
            # Add academic_year column if it doesn't exist
            if 'academic_year' not in columns:
                db.session.execute(text("""
                    ALTER TABLE monthly_exams 
                    ADD COLUMN academic_year VARCHAR(20)
                """))
                print("✓ Added academic_year column")
            else:
                print("✓ academic_year column already exists")
            
            db.session.commit()
            
            print("✓ Migration completed successfully!")
            
            # Update existing records with class names from batches
            db.session.execute(text("""
                UPDATE monthly_exams 
                SET class_name = (SELECT batch_name FROM batches WHERE batches.id = monthly_exams.batch_id),
                    academic_year = CAST(year AS TEXT)
                WHERE class_name IS NULL
            """))
            
            db.session.commit()
            print("✓ Updated existing exams with class names")
            
        except Exception as e:
            db.session.rollback()
            print(f"✗ Migration failed: {e}")
            raise

if __name__ == '__main__':
    add_term_type_column()
