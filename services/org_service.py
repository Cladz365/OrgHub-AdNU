import json
from datetime import datetime
from extensions import db
from models import Organization, Announcement, Product
import re

class OrgService:
    @staticmethod
    def _generate_unique_slug(name, fallback_id, exclude_org_id=None):
        base_slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or f"org-{fallback_id}"
        slug = base_slug
        counter = 1
        while True:
            existing = Organization.query.filter_by(slug=slug).first()
            if not existing or (exclude_org_id and existing.id == exclude_org_id):
                return slug
            slug = f"{base_slug}-{fallback_id}" if counter == 1 else f"{base_slug}-{fallback_id}-{counter}"
            counter += 1

    @staticmethod
    def _resolve_proof_url(proof_file, proof_url_input, existing_url=None):
        from services.upload_service import UploadService

        if proof_file and proof_file.filename:
            uploaded_url = UploadService.save_file(proof_file)
            if uploaded_url:
                return uploaded_url
        cleaned_url = (proof_url_input or "").strip()
        if cleaned_url:
            return cleaned_url
        return existing_url

    @staticmethod
    def create_profile(
        user_id,
        name,
        category,
        bio=None,
        adviser_name=None,
        contact_email=None,
        registration_notes=None,
        proof_file=None,
        proof_url=None,
    ):
        clean_name = (name or "").strip()
        clean_category = (category or "").strip()
        if not clean_name or clean_category not in Organization.VALID_CATEGORIES:
            return None

        slug = OrgService._generate_unique_slug(clean_name, user_id)
        resolved_proof_url = OrgService._resolve_proof_url(proof_file, proof_url)

        org = Organization(
            user_id=user_id,
            name=clean_name,
            slug=slug,
            category=clean_category,
            bio=(bio or "").strip() or None,
            adviser_name=(adviser_name or "").strip() or None,
            contact_email=(contact_email or "").strip() or None,
            registration_notes=(registration_notes or "").strip() or None,
            proof_document_url=resolved_proof_url,
            status=Organization.STATUS_PENDING,
            submitted_at=datetime.utcnow(),
        )
        db.session.add(org)
        db.session.commit()
        return org

    @staticmethod
    def resubmit_profile(org, form, proof_file=None):
        clean_name = (form.get("name") or "").strip()
        clean_category = (form.get("category") or "").strip()
        if not clean_name or clean_category not in Organization.VALID_CATEGORIES:
            return False, "Organization name and valid category are required."

        org.name = clean_name
        org.slug = OrgService._generate_unique_slug(clean_name, org.user_id, exclude_org_id=org.id)
        org.category = clean_category
        org.bio = (form.get("bio") or "").strip() or None
        org.adviser_name = (form.get("adviser_name") or "").strip() or None
        org.contact_email = (form.get("contact_email") or "").strip() or None
        org.registration_notes = (form.get("registration_notes") or "").strip() or None
        org.proof_document_url = OrgService._resolve_proof_url(
            proof_file,
            form.get("proof_url"),
            existing_url=org.proof_document_url,
        )

        org.status = Organization.STATUS_PENDING
        org.submitted_at = datetime.utcnow()
        org.reviewed_by = None
        org.reviewed_at = None
        org.review_remarks = None

        db.session.commit()
        return True, org

    @staticmethod
    def approve_organization(org_id, moderator_id, remarks=None):
        org = Organization.query.get(org_id)
        if not org:
            return False, "Organization not found."

        org.status = Organization.STATUS_APPROVED
        org.reviewed_by = moderator_id
        org.reviewed_at = datetime.utcnow()
        org.review_remarks = (remarks or "").strip() or None
        db.session.commit()
        return True, org

    @staticmethod
    def reject_organization(org_id, moderator_id, remarks):
        org = Organization.query.get(org_id)
        if not org:
            return False, "Organization not found."

        clean_remarks = (remarks or "").strip()
        if not clean_remarks:
            return False, "Please provide a reason or remarks when rejecting an organization."

        org.status = Organization.STATUS_REJECTED
        org.reviewed_by = moderator_id
        org.reviewed_at = datetime.utcnow()
        org.review_remarks = clean_remarks
        db.session.commit()
        return True, org

    @staticmethod
    def update_profile(org, form, logo_file, cover_file):
        from services.upload_service import UploadService
        
        org.name = form.get("name")
        org.bio = form.get("bio")
        
        labels = form.getlist("link_label")
        urls = form.getlist("link_url")
        
        links_data = []
        for i in range(len(labels)):
            if labels[i].strip() and urls[i].strip():
                links_data.append({"label": labels[i].strip(), "url": urls[i].strip()})
        
        org.links = json.dumps(links_data) if links_data else None
        # Update images if new ones were uploaded
        if logo_file:
            new_logo = UploadService.save_image(logo_file)
            if new_logo: org.logo_url = new_logo
            
        if cover_file:
            new_cover = UploadService.save_image(cover_file)
            if new_cover: org.cover_image_url = new_cover
            
        db.session.commit()
        return org

    @staticmethod
    def create_announcement(org_id, form, image_file):
        from services.upload_service import UploadService

        image_url = UploadService.save_image(image_file)

        announcement = Announcement(
            org_id=org_id,
            title=(form.get("title") or "").strip(),
            content=(form.get("content") or "").strip(),
            image_url=image_url,
            status=Announcement.STATUS_PENDING,
            submitted_at=datetime.utcnow(),
        )
        db.session.add(announcement)
        db.session.commit()
        return announcement

    @staticmethod
    def resubmit_announcement(announcement_id, org_id, form, image_file=None):
        from services.upload_service import UploadService

        announcement = Announcement.query.filter_by(id=announcement_id, org_id=org_id).first()
        if not announcement:
            return False, "Announcement not found."

        clean_title = (form.get("title") or "").strip()
        clean_content = (form.get("content") or "").strip()
        if not clean_title or not clean_content:
            return False, "Title and content are required."

        announcement.title = clean_title
        announcement.content = clean_content
        if image_file and image_file.filename:
            new_image = UploadService.save_image(image_file)
            if new_image:
                announcement.image_url = new_image

        announcement.status = Announcement.STATUS_PENDING
        announcement.submitted_at = datetime.utcnow()
        announcement.reviewed_by = None
        announcement.reviewed_at = None
        announcement.review_remarks = None

        db.session.commit()
        return True, announcement

    @staticmethod
    def approve_announcement(announcement_id, moderator_id, remarks=None):
        announcement = Announcement.query.get(announcement_id)
        if not announcement:
            return False, "Announcement not found."

        announcement.status = Announcement.STATUS_APPROVED
        announcement.reviewed_by = moderator_id
        announcement.reviewed_at = datetime.utcnow()
        announcement.review_remarks = (remarks or "").strip() or None
        db.session.commit()
        return True, announcement

    @staticmethod
    def reject_announcement(announcement_id, moderator_id, remarks):
        announcement = Announcement.query.get(announcement_id)
        if not announcement:
            return False, "Announcement not found."

        clean_remarks = (remarks or "").strip()
        if not clean_remarks:
            return False, "Please provide a reason or remarks when rejecting an announcement."

        announcement.status = Announcement.STATUS_REJECTED
        announcement.reviewed_by = moderator_id
        announcement.reviewed_at = datetime.utcnow()
        announcement.review_remarks = clean_remarks
        db.session.commit()
        return True, announcement

    @staticmethod
    def delete_announcement(announcement_id, org_id):
        announcement = Announcement.query.filter_by(id=announcement_id, org_id=org_id).first()
        if announcement:
            db.session.delete(announcement)
            db.session.commit()
            return True
        return False

    @staticmethod
    def create_product(org_id, form, image_file):
        from services.upload_service import UploadService
        
        image_url = UploadService.save_image(image_file)
        
        product = Product(
            org_id=org_id,
            name=form.get("name"),
            description=form.get("description"),
            price=float(form.get("price")),
            stock=int(form.get("stock")),
            image_url=image_url
        )
        db.session.add(product)
        db.session.commit()
        return product

    @staticmethod
    def update_product(product_id, org_id, form, image_file):
        from services.upload_service import UploadService
        
        # Security: Ensure the product belongs to this org
        product = Product.query.filter_by(id=product_id, org_id=org_id).first()
        if not product:
            return False
            
        product.name = form.get("name")
        product.description = form.get("description")
        product.price = float(form.get("price"))
        product.stock = int(form.get("stock"))
        
        if image_file and image_file.filename != "":
            new_image = UploadService.save_image(image_file)
            if new_image:
                product.image_url = new_image
                
        db.session.commit()
        return True

    @staticmethod
    def delete_product(product_id, org_id):
        product = Product.query.filter_by(id=product_id, org_id=org_id).first()
        if product:
            db.session.delete(product)
            db.session.commit()
            return True
        return False