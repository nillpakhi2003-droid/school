"""
CMS (Content Management System) Routes
Manage notices, gallery, and headteacher messages for homepage
"""
from flask import Blueprint, request, jsonify
from models import db, Notice, Gallery, HeadTeacherMessage, SchoolSettings, PolicyPage, User, UserRole
from utils.auth import login_required, require_role, get_current_user
from utils.response import success_response, error_response
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)

cms_bp = Blueprint('cms', __name__)

# ==================== NOTICE ROUTES ====================

@cms_bp.route('/notices', methods=['GET'])
def get_notices():
    """Get all notices (public endpoint for homepage)"""
    try:
        is_marquee = request.args.get('marquee', 'false').lower() == 'true'
        
        query = Notice.query.filter_by(is_active=True)
        
        if is_marquee:
            query = query.filter_by(is_marquee=True)
        
        notices = query.order_by(Notice.priority.desc(), Notice.created_at.desc()).all()
        
        notices_data = [{
            'id': notice.id,
            'title': notice.title,
            'content': notice.content,
            'notice_date': notice.notice_date.isoformat() if notice.notice_date else None,
            'is_marquee': notice.is_marquee,
            'priority': notice.priority,
            'created_at': notice.created_at.isoformat() if notice.created_at else None
        } for notice in notices]
        
        return success_response('Notices retrieved successfully', notices_data)
        
    except Exception as e:
        logger.error(f"Error getting notices: {e}")
        return error_response(f'Failed to get notices: {str(e)}', 500)


@cms_bp.route('/notices/all', methods=['GET'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def get_all_notices_admin():
    """Get all notices including inactive (for admin)"""
    try:
        notices = Notice.query.order_by(Notice.priority.desc(), Notice.created_at.desc()).all()
        
        notices_data = [{
            'id': notice.id,
            'title': notice.title,
            'content': notice.content,
            'notice_date': notice.notice_date.isoformat() if notice.notice_date else None,
            'is_active': notice.is_active,
            'is_marquee': notice.is_marquee,
            'priority': notice.priority,
            'created_by': notice.created_by,
            'created_at': notice.created_at.isoformat() if notice.created_at else None,
            'updated_at': notice.updated_at.isoformat() if notice.updated_at else None
        } for notice in notices]
        
        return success_response('All notices retrieved successfully', notices_data)
        
    except Exception as e:
        logger.error(f"Error getting all notices: {e}")
        return error_response(f'Failed to get notices: {str(e)}', 500)


@cms_bp.route('/notices', methods=['POST'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def create_notice():
    """Create a new notice"""
    try:
        current_user = get_current_user()
        data = request.get_json()
        
        if not data.get('title'):
            return error_response('Title is required', 400)
        
        # Parse date if provided
        notice_date = date.today()
        if data.get('notice_date'):
            try:
                notice_date = datetime.fromisoformat(data['notice_date']).date()
            except:
                notice_date = date.today()
        
        notice = Notice(
            title=data['title'],
            content=data.get('content', ''),
            notice_date=notice_date,
            is_active=data.get('is_active', True),
            is_marquee=data.get('is_marquee', False),
            priority=data.get('priority', 0),
            created_by=current_user.id
        )
        
        db.session.add(notice)
        db.session.commit()
        
        return success_response('Notice created successfully', {
            'id': notice.id,
            'title': notice.title,
            'content': notice.content,
            'notice_date': notice.notice_date.isoformat() if notice.notice_date else None,
            'is_active': notice.is_active,
            'is_marquee': notice.is_marquee,
            'priority': notice.priority
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating notice: {e}")
        return error_response(f'Failed to create notice: {str(e)}', 500)


@cms_bp.route('/notices/<int:notice_id>', methods=['PUT'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def update_notice(notice_id):
    """Update a notice"""
    try:
        notice = Notice.query.get(notice_id)
        if not notice:
            return error_response('Notice not found', 404)
        
        data = request.get_json()
        
        if 'title' in data:
            notice.title = data['title']
        if 'content' in data:
            notice.content = data['content']
        if 'notice_date' in data:
            try:
                notice.notice_date = datetime.fromisoformat(data['notice_date']).date()
            except:
                pass
        if 'is_active' in data:
            notice.is_active = data['is_active']
        if 'is_marquee' in data:
            notice.is_marquee = data['is_marquee']
        if 'priority' in data:
            notice.priority = data['priority']
        
        notice.updated_at = datetime.utcnow()
        db.session.commit()
        
        return success_response('Notice updated successfully', {
            'id': notice.id,
            'title': notice.title,
            'content': notice.content,
            'is_active': notice.is_active,
            'is_marquee': notice.is_marquee,
            'priority': notice.priority
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating notice: {e}")
        return error_response(f'Failed to update notice: {str(e)}', 500)


@cms_bp.route('/notices/<int:notice_id>', methods=['DELETE'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def delete_notice(notice_id):
    """Delete a notice"""
    try:
        notice = Notice.query.get(notice_id)
        if not notice:
            return error_response('Notice not found', 404)
        
        db.session.delete(notice)
        db.session.commit()
        
        return success_response('Notice deleted successfully', None)
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting notice: {e}")
        return error_response(f'Failed to delete notice: {str(e)}', 500)


# ==================== GALLERY ROUTES ====================

@cms_bp.route('/gallery', methods=['GET'])
def get_gallery():
    """Get all gallery items (public endpoint for homepage)"""
    try:
        category = request.args.get('category')
        
        query = Gallery.query.filter_by(is_active=True)
        
        if category:
            query = query.filter_by(category=category)
        
        gallery_items = query.order_by(Gallery.display_order, Gallery.created_at.desc()).all()
        
        gallery_data = [{
            'id': item.id,
            'title': item.title,
            'description': item.description,
            'image_url': item.image_url,
            'category': item.category,
            'display_order': item.display_order,
            'created_at': item.created_at.isoformat() if item.created_at else None
        } for item in gallery_items]
        
        return success_response('Gallery items retrieved successfully', gallery_data)
        
    except Exception as e:
        logger.error(f"Error getting gallery: {e}")
        return error_response(f'Failed to get gallery: {str(e)}', 500)


@cms_bp.route('/gallery/all', methods=['GET'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def get_all_gallery_admin():
    """Get all gallery items including inactive (for admin)"""
    try:
        gallery_items = Gallery.query.order_by(Gallery.display_order, Gallery.created_at.desc()).all()
        
        gallery_data = [{
            'id': item.id,
            'title': item.title,
            'description': item.description,
            'image_url': item.image_url,
            'category': item.category,
            'is_active': item.is_active,
            'display_order': item.display_order,
            'created_by': item.created_by,
            'created_at': item.created_at.isoformat() if item.created_at else None,
            'updated_at': item.updated_at.isoformat() if item.updated_at else None
        } for item in gallery_items]
        
        return success_response('All gallery items retrieved successfully', gallery_data)
        
    except Exception as e:
        logger.error(f"Error getting all gallery items: {e}")
        return error_response(f'Failed to get gallery: {str(e)}', 500)


@cms_bp.route('/gallery', methods=['POST'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def create_gallery_item():
    """Create a new gallery item"""
    try:
        current_user = get_current_user()
        data = request.get_json()
        
        if not data.get('title'):
            return error_response('Title is required', 400)
        if not data.get('image_url'):
            return error_response('Image is required', 400)
        
        gallery_item = Gallery(
            title=data['title'],
            description=data.get('description', ''),
            image_url=data['image_url'],
            category=data.get('category', 'general'),
            is_active=data.get('is_active', True),
            display_order=data.get('display_order', 0),
            created_by=current_user.id
        )
        
        db.session.add(gallery_item)
        db.session.commit()
        
        return success_response('Gallery item created successfully', {
            'id': gallery_item.id,
            'title': gallery_item.title,
            'description': gallery_item.description,
            'category': gallery_item.category,
            'is_active': gallery_item.is_active
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating gallery item: {e}")
        return error_response(f'Failed to create gallery item: {str(e)}', 500)


@cms_bp.route('/gallery/<int:item_id>', methods=['PUT'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def update_gallery_item(item_id):
    """Update a gallery item"""
    try:
        item = Gallery.query.get(item_id)
        if not item:
            return error_response('Gallery item not found', 404)
        
        data = request.get_json()
        
        if 'title' in data:
            item.title = data['title']
        if 'description' in data:
            item.description = data['description']
        if 'image_url' in data:
            item.image_url = data['image_url']
        if 'category' in data:
            item.category = data['category']
        if 'is_active' in data:
            item.is_active = data['is_active']
        if 'display_order' in data:
            item.display_order = data['display_order']
        
        item.updated_at = datetime.utcnow()
        db.session.commit()
        
        return success_response('Gallery item updated successfully', {
            'id': item.id,
            'title': item.title,
            'is_active': item.is_active
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating gallery item: {e}")
        return error_response(f'Failed to update gallery item: {str(e)}', 500)


@cms_bp.route('/gallery/<int:item_id>', methods=['DELETE'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def delete_gallery_item(item_id):
    """Delete a gallery item"""
    try:
        item = Gallery.query.get(item_id)
        if not item:
            return error_response('Gallery item not found', 404)
        
        db.session.delete(item)
        db.session.commit()
        
        return success_response('Gallery item deleted successfully', None)
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting gallery item: {e}")
        return error_response(f'Failed to delete gallery item: {str(e)}', 500)


# ==================== HEAD TEACHER MESSAGE ROUTES ====================

@cms_bp.route('/headteacher-message', methods=['GET'])
def get_headteacher_message():
    """Get active head teacher message (public endpoint for homepage)"""
    try:
        message = HeadTeacherMessage.query.filter_by(is_active=True).first()
        
        if not message:
            return success_response('No active message found', None)
        
        message_data = {
            'id': message.id,
            'name': message.name,
            'designation': message.designation,
            'message': message.message,
            'photo_url': message.photo_url,
            'created_at': message.created_at.isoformat() if message.created_at else None
        }
        
        return success_response('Head teacher message retrieved successfully', message_data)
        
    except Exception as e:
        logger.error(f"Error getting head teacher message: {e}")
        return error_response(f'Failed to get message: {str(e)}', 500)


@cms_bp.route('/headteacher-message/all', methods=['GET'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def get_all_headteacher_messages():
    """Get all head teacher messages (for admin)"""
    try:
        messages = HeadTeacherMessage.query.order_by(HeadTeacherMessage.created_at.desc()).all()
        
        messages_data = [{
            'id': msg.id,
            'name': msg.name,
            'designation': msg.designation,
            'message': msg.message,
            'photo_url': msg.photo_url,
            'is_active': msg.is_active,
            'created_by': msg.created_by,
            'created_at': msg.created_at.isoformat() if msg.created_at else None,
            'updated_at': msg.updated_at.isoformat() if msg.updated_at else None
        } for msg in messages]
        
        return success_response('All messages retrieved successfully', messages_data)
        
    except Exception as e:
        logger.error(f"Error getting all messages: {e}")
        return error_response(f'Failed to get messages: {str(e)}', 500)


@cms_bp.route('/headteacher-message', methods=['POST'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def create_headteacher_message():
    """Create a new head teacher message"""
    try:
        current_user = get_current_user()
        data = request.get_json()
        
        if not data.get('name'):
            return error_response('Name is required', 400)
        if not data.get('message'):
            return error_response('Message is required', 400)
        
        # If setting as active, deactivate all others
        if data.get('is_active', True):
            HeadTeacherMessage.query.update({'is_active': False})
        
        message = HeadTeacherMessage(
            name=data['name'],
            designation=data.get('designation', 'Head Teacher'),
            message=data['message'],
            photo_url=data.get('photo_url'),
            is_active=data.get('is_active', True),
            created_by=current_user.id
        )
        
        db.session.add(message)
        db.session.commit()
        
        return success_response('Head teacher message created successfully', {
            'id': message.id,
            'name': message.name,
            'designation': message.designation,
            'is_active': message.is_active
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating message: {e}")
        return error_response(f'Failed to create message: {str(e)}', 500)


@cms_bp.route('/headteacher-message/<int:message_id>', methods=['PUT'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def update_headteacher_message(message_id):
    """Update head teacher message"""
    try:
        message = HeadTeacherMessage.query.get(message_id)
        if not message:
            return error_response('Message not found', 404)
        
        data = request.get_json()
        
        # If setting as active, deactivate all others
        if data.get('is_active') and not message.is_active:
            HeadTeacherMessage.query.filter(HeadTeacherMessage.id != message_id).update({'is_active': False})
        
        if 'name' in data:
            message.name = data['name']
        if 'designation' in data:
            message.designation = data['designation']
        if 'message' in data:
            message.message = data['message']
        if 'photo_url' in data:
            message.photo_url = data['photo_url']
        if 'is_active' in data:
            message.is_active = data['is_active']
        
        message.updated_at = datetime.utcnow()
        db.session.commit()
        
        return success_response('Message updated successfully', {
            'id': message.id,
            'name': message.name,
            'is_active': message.is_active
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating message: {e}")
        return error_response(f'Failed to update message: {str(e)}', 500)


@cms_bp.route('/headteacher-message/<int:message_id>', methods=['DELETE'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def delete_headteacher_message(message_id):
    """Delete head teacher message"""
    try:
        message = HeadTeacherMessage.query.get(message_id)
        if not message:
            return error_response('Message not found', 404)
        
        db.session.delete(message)
        db.session.commit()
        
        return success_response('Message deleted successfully', None)
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting message: {e}")
        return error_response(f'Failed to delete message: {str(e)}', 500)


# ==================== SCHOOL SETTINGS ROUTES ====================

@cms_bp.route('/settings', methods=['GET'])
def get_school_settings():
    """Get school settings (public endpoint for homepage)"""
    try:
        settings = SchoolSettings.query.filter_by(is_active=True).first()
        
        if not settings:
            # Return default settings if none exist
            return success_response('Default settings', {
                'school_name': 'Modern Idea Kindergarten',
                'school_tagline': 'Excellence in Primary Education',
                'school_description': 'Providing quality education and nurturing young minds',
                'logo_url': None,
                'established_year': 2005,
                'address': 'Dhaka, Bangladesh',
                'phone': '+880 1712-345678',
                'email': 'info@modernidea.edu.bd',
                'facebook_url': None,
                'youtube_url': None,
                'twitter_url': None,
                'school_hours': 'Sat - Thu: 8:00 AM - 2:00 PM',
                'footer_text': 'All rights reserved.'
            })
        
        return success_response('Settings retrieved successfully', settings.to_dict())
        
    except Exception as e:
        logger.error(f"Error getting settings: {e}")
        return error_response(f'Failed to get settings: {str(e)}', 500)


@cms_bp.route('/settings', methods=['POST', 'PUT'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def update_school_settings():
    """Update school settings (creates if not exists)"""
    try:
        current_user = get_current_user()
        data = request.get_json()
        
        # Get existing settings or create new
        settings = SchoolSettings.query.filter_by(is_active=True).first()
        
        if not settings:
            settings = SchoolSettings()
            db.session.add(settings)
        
        # Update fields
        if 'school_name' in data:
            settings.school_name = data['school_name']
        if 'school_tagline' in data:
            settings.school_tagline = data['school_tagline']
        if 'school_description' in data:
            settings.school_description = data['school_description']
        if 'logo_url' in data:
            settings.logo_url = data['logo_url']
        if 'established_year' in data:
            settings.established_year = data['established_year']
        if 'address' in data:
            settings.address = data['address']
        if 'phone' in data:
            settings.phone = data['phone']
        if 'email' in data:
            settings.email = data['email']
        if 'website' in data:
            settings.website = data['website']
        if 'facebook_url' in data:
            settings.facebook_url = data['facebook_url']
        if 'youtube_url' in data:
            settings.youtube_url = data['youtube_url']
        if 'twitter_url' in data:
            settings.twitter_url = data['twitter_url']
        if 'school_hours' in data:
            settings.school_hours = data['school_hours']
        if 'footer_text' in data:
            settings.footer_text = data['footer_text']
        
        settings.updated_by_id = current_user.id
        settings.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return success_response('Settings updated successfully', settings.to_dict())
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating settings: {e}")
        return error_response(f'Failed to update settings: {str(e)}', 500)


# ==================== POLICY PAGES ROUTES ====================

@cms_bp.route('/policies', methods=['GET'])
def get_policy_pages():
    """Get all active policy pages (public endpoint)"""
    try:
        pages = PolicyPage.query.filter_by(is_active=True).order_by(PolicyPage.display_order).all()
        
        pages_data = [page.to_dict() for page in pages]
        
        return success_response('Policy pages retrieved successfully', pages_data)
        
    except Exception as e:
        logger.error(f"Error getting policy pages: {e}")
        return error_response(f'Failed to get policy pages: {str(e)}', 500)


@cms_bp.route('/policies/<slug>', methods=['GET'])
def get_policy_page_by_slug(slug):
    """Get a specific policy page by slug"""
    try:
        page = PolicyPage.query.filter_by(slug=slug, is_active=True).first()
        
        if not page:
            return error_response('Page not found', 404)
        
        return success_response('Page retrieved successfully', page.to_dict())
        
    except Exception as e:
        logger.error(f"Error getting policy page: {e}")
        return error_response(f'Failed to get page: {str(e)}', 500)


@cms_bp.route('/policies/all', methods=['GET'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def get_all_policy_pages_admin():
    """Get all policy pages including inactive (for admin)"""
    try:
        pages = PolicyPage.query.order_by(PolicyPage.display_order).all()
        
        pages_data = [page.to_dict() for page in pages]
        
        return success_response('All policy pages retrieved successfully', pages_data)
        
    except Exception as e:
        logger.error(f"Error getting all policy pages: {e}")
        return error_response(f'Failed to get pages: {str(e)}', 500)


@cms_bp.route('/policies', methods=['POST'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def create_policy_page():
    """Create a new policy page"""
    try:
        current_user = get_current_user()
        data = request.get_json()
        
        if not data.get('title'):
            return error_response('Title is required', 400)
        if not data.get('slug'):
            return error_response('Slug is required', 400)
        
        # Check if slug already exists
        existing = PolicyPage.query.filter_by(slug=data['slug']).first()
        if existing:
            return error_response('A page with this slug already exists', 400)
        
        page = PolicyPage(
            title=data['title'],
            slug=data['slug'],
            content=data.get('content', ''),
            icon=data.get('icon', 'fas fa-info-circle'),
            is_active=data.get('is_active', True),
            show_in_menu=data.get('show_in_menu', True),
            display_order=data.get('display_order', 0),
            created_by_id=current_user.id
        )
        
        db.session.add(page)
        db.session.commit()
        
        return success_response('Policy page created successfully', page.to_dict())
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating policy page: {e}")
        return error_response(f'Failed to create page: {str(e)}', 500)


@cms_bp.route('/policies/<int:page_id>', methods=['PUT'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def update_policy_page(page_id):
    """Update a policy page"""
    try:
        page = PolicyPage.query.get(page_id)
        if not page:
            return error_response('Page not found', 404)
        
        data = request.get_json()
        
        if 'title' in data:
            page.title = data['title']
        if 'slug' in data and data['slug'] != page.slug:
            # Check if new slug already exists
            existing = PolicyPage.query.filter_by(slug=data['slug']).first()
            if existing and existing.id != page_id:
                return error_response('A page with this slug already exists', 400)
            page.slug = data['slug']
        if 'content' in data:
            page.content = data['content']
        if 'icon' in data:
            page.icon = data['icon']
        if 'is_active' in data:
            page.is_active = data['is_active']
        if 'show_in_menu' in data:
            page.show_in_menu = data['show_in_menu']
        if 'display_order' in data:
            page.display_order = data['display_order']
        
        page.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return success_response('Policy page updated successfully', page.to_dict())
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating policy page: {e}")
        return error_response(f'Failed to update page: {str(e)}', 500)


@cms_bp.route('/policies/<int:page_id>', methods=['DELETE'])
@login_required
@require_role(UserRole.TEACHER, UserRole.SUPER_USER)
def delete_policy_page(page_id):
    """Delete a policy page"""
    try:
        page = PolicyPage.query.get(page_id)
        if not page:
            return error_response('Page not found', 404)
        
        db.session.delete(page)
        db.session.commit()
        
        return success_response('Policy page deleted successfully', None)
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting policy page: {e}")
        return error_response(f'Failed to delete page: {str(e)}', 500)
