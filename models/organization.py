from extensions import db
from datetime import datetime

class Organization(db.Model):
    __tablename__ = 'organizations'

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    VALID_STATUSES = (STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED)
    VALID_CATEGORIES = ('curricular', 'extra-curricular', 'department')

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    
    name = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(150), unique=True, nullable=False) 
    category = db.Column(db.String(50), nullable=False) # 'curricular', 'extra-curricular', 'department'
    
    bio = db.Column(db.Text, nullable=True)
    logo_url = db.Column(db.String(255), nullable=True)
    cover_image_url = db.Column(db.String(255), nullable=True)
    links = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    status = db.Column(db.String(20), nullable=False, default=STATUS_PENDING)
    adviser_name = db.Column(db.String(150), nullable=True)
    contact_email = db.Column(db.String(120), nullable=True)
    registration_notes = db.Column(db.Text, nullable=True)
    proof_document_url = db.Column(db.String(255), nullable=True)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    review_remarks = db.Column(db.Text, nullable=True)

    reviewer = db.relationship('User', foreign_keys=[reviewed_by])
    announcements = db.relationship('Announcement', backref='organization', lazy=True, cascade="all, delete-orphan")
    products = db.relationship('Product', backref='organization', lazy=True, cascade="all, delete-orphan")
    
    announcements = db.relationship('Announcement', backref='organization', lazy=True, cascade="all, delete-orphan")
    products = db.relationship('Product', backref='organization', lazy=True, cascade="all, delete-orphan")
    memberships = db.relationship('OrgMembership', backref='organization', lazy=True, cascade="all, delete-orphan")


    @property
    def is_approved(self):
        return self.status == self.STATUS_APPROVED

class Announcement(db.Model):
    __tablename__ = 'announcements'

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    VALID_STATUSES = (STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED)

    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    status = db.Column(db.String(20), nullable=False, default=STATUS_PENDING)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    review_remarks = db.Column(db.Text, nullable=True)

    reviewer = db.relationship('User', foreign_keys=[reviewed_by])

    @property
    def is_approved(self):
        return self.status == self.STATUS_APPROVED

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    image_url = db.Column(db.String(255), nullable=True)
    stock = db.Column(db.Integer, default=0)
    
class OrgMembership(db.Model):
    __tablename__ = 'org_memberships'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    org_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending') # 'pending', 'approved', 'rejected'
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('memberships', lazy=True, cascade="all, delete-orphan"))