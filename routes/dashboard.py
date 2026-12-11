<<<<<<< Updated upstream
import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.decorators import org_admin_required, approved_org_required
from services.org_service import OrgService
from services.order_service import OrderService
from models import User, Organization, Product, Announcement, PageView, Order
=======
from    extensions              import db
from    models                  import User, Product, Announcement, PageView, Order, OrgMembership
import  json
from    flask                   import Blueprint, render_template, request, redirect, url_for, flash, session
from    utils.decorators        import org_admin_required
from    services.org_service    import OrgService
from    services.order_service  import OrderService
from    models                  import User, Product, Announcement, PageView, Order
>>>>>>> Stashed changes

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

@dashboard_bp.route("/")
@org_admin_required
def index():
    user = User.query.get(session["user_id"])
    if not user.organization:
        return redirect(url_for('dashboard.setup_org'))

    org = user.organization
<<<<<<< Updated upstream
    if not org.is_approved:
        return render_template("dashboard/approval_status.html", org=org)

    # Get some quick stats for the overview
    total_announcements = len([a for a in org.announcements if a.is_approved])
=======

    pending_members = []
    if org.category == 'extra-curricular':
        pending_members = OrgMembership.query.filter_by(org_id=org.id, status='pending').order_by(OrgMembership.joined_at.desc()).all()

    total_announcements = len(org.announcements)
>>>>>>> Stashed changes
    total_merch = len(org.products)
    total_views = PageView.query.filter_by(org_id=org.id).count()

    return render_template(
        "dashboard/index.html", 
        org=org, 
        total_announcements=total_announcements,
        total_merch=total_merch,
        total_views=total_views,
        pending_members=pending_members
    )

@dashboard_bp.route("/announcements")
@approved_org_required
def announcements():
    user = User.query.get(session["user_id"])
    org = user.organization
    
    posts = sorted(org.announcements, key=lambda x: x.submitted_at or x.created_at, reverse=True)
    return render_template("dashboard/announcements.html", org=org, announcements=posts)

@dashboard_bp.route("/setup", methods=["GET", "POST"])
@org_admin_required
def setup_org():
    user = User.query.get(session["user_id"])
    if user.organization:
        return redirect(url_for('dashboard.index'))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        category = (request.form.get("category") or "").strip()
        adviser_name = (request.form.get("adviser_name") or "").strip()
        contact_email = (request.form.get("contact_email") or "").strip()
        bio = (request.form.get("bio") or "").strip()

        if not all([name, category, adviser_name, contact_email, bio]):
            flash("Please complete all required registration fields for moderator validation.")
            return render_template("dashboard/setup.html", org=None, form_data=request.form)

        org = OrgService.create_profile(
            user.user_id,
            name,
            category,
            bio=bio,
            adviser_name=adviser_name,
            contact_email=contact_email,
            registration_notes=request.form.get("registration_notes"),
            proof_file=request.files.get("proof_document"),
            proof_url=request.form.get("proof_url"),
        )
        if not org:
            flash("Invalid organization details. Please select a valid category.")
            return render_template("dashboard/setup.html", org=None, form_data=request.form)

        flash("Organization registration submitted! It is now pending validation by a moderator.")
        return redirect(url_for('dashboard.index'))

    return render_template("dashboard/setup.html", org=None, form_data={})

@dashboard_bp.route("/resubmit", methods=["GET", "POST"])
@org_admin_required
def resubmit_org():
    user = User.query.get(session["user_id"])
    if not user.organization:
        return redirect(url_for('dashboard.setup_org'))
    if user.organization.status != Organization.STATUS_REJECTED:
        return redirect(url_for('dashboard.index'))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        category = (request.form.get("category") or "").strip()
        adviser_name = (request.form.get("adviser_name") or "").strip()
        contact_email = (request.form.get("contact_email") or "").strip()
        bio = (request.form.get("bio") or "").strip()

        if not all([name, category, adviser_name, contact_email, bio]):
            flash("Please complete all required registration fields before resubmitting.")
            return render_template("dashboard/setup.html", org=user.organization, form_data=request.form)

        success, result = OrgService.resubmit_profile(
            user.organization,
            request.form,
            proof_file=request.files.get("proof_document"),
        )
        if not success:
            flash(result)
            return render_template("dashboard/setup.html", org=user.organization, form_data=request.form)

        flash("Organization registration resubmitted for moderator validation!")
        return redirect(url_for('dashboard.index'))

    return render_template("dashboard/setup.html", org=user.organization, form_data={})

@dashboard_bp.route("/settings", methods=["GET", "POST"])
@approved_org_required
def settings():
    user = User.query.get(session["user_id"])
    org = user.organization

    if request.method == "POST":
        OrgService.update_profile(
            org, 
            request.form, 
            request.files.get("logo"), 
            request.files.get("cover")
        )
        flash("Profile updated successfully!")
        return redirect(url_for('dashboard.settings'))

    org_links = []
    if org.links:
        try:
            org_links = json.loads(org.links)
        except:
            pass

    return render_template("dashboard/settings.html", org=org, org_links=org_links)

@dashboard_bp.route("/announcements/create", methods=["POST"])
@approved_org_required
def create_announcement():
    user = User.query.get(session["user_id"])
    title = (request.form.get("title") or "").strip()
    content = (request.form.get("content") or "").strip()
    
    if title and content:
        OrgService.create_announcement(
            user.organization.id, 
            request.form, 
            request.files.get("image")
        )
        flash("Announcement submitted! It is now pending moderator approval before being posted.")
    else:
        flash("Title and content are required.")
        
    return redirect(url_for('dashboard.announcements'))

@dashboard_bp.route("/announcements/<int:announcement_id>/resubmit", methods=["POST"])
@approved_org_required
def resubmit_announcement(announcement_id):
    user = User.query.get(session["user_id"])
    success, result = OrgService.resubmit_announcement(
        announcement_id,
        user.organization.id,
        request.form,
        request.files.get("image"),
    )
    if success:
        flash("Announcement updated and resubmitted for moderator approval!")
    else:
        flash(result)
    return redirect(url_for('dashboard.announcements'))

@dashboard_bp.route("/announcements/<int:announcement_id>/delete", methods=["POST"])
@approved_org_required
def delete_announcement(announcement_id):
    user = User.query.get(session["user_id"])
    if OrgService.delete_announcement(announcement_id, user.organization.id):
        flash("Announcement deleted.")
    else:
        flash("Announcement not found.")
        
    return redirect(url_for('dashboard.announcements'))

@dashboard_bp.route("/merch")
@approved_org_required
def merch():
    user = User.query.get(session["user_id"])
    products = user.organization.products
    return render_template("dashboard/merch.html", org=user.organization, products=products)

@dashboard_bp.route("/merch/add", methods=["GET", "POST"])
@approved_org_required
def add_merch():
    user = User.query.get(session["user_id"])
    
    if request.method == "POST":
        OrgService.create_product(
            user.organization.id, 
            request.form, 
            request.files.get("image")
        )
        flash("Merch added successfully!")
        return redirect(url_for('dashboard.merch'))
        
    return render_template("dashboard/merch_form.html", org=user.organization, product=None)

@dashboard_bp.route("/merch/<int:product_id>/edit", methods=["GET", "POST"])
@approved_org_required
def edit_merch(product_id):
    user = User.query.get(session["user_id"])
    product = Product.query.filter_by(id=product_id, org_id=user.organization.id).first_or_404()
    
    if request.method == "POST":
        success = OrgService.update_product(
            product_id, 
            user.organization.id, 
            request.form, 
            request.files.get("image")
        )
        if success:
            flash("Merch updated successfully!")
            return redirect(url_for('dashboard.merch'))
            
    return render_template("dashboard/merch_form.html", org=user.organization, product=product)

@dashboard_bp.route("/orders")
@approved_org_required
def orders():
    user = User.query.get(session["user_id"])
    
    # Safety check in case the org profile isn't set up yet
    if not user.organization:
        return redirect(url_for('dashboard.setup_org'))
        
    current_org_id = user.organization.id
    
    # Active orders (anything not completed)
    active_orders = Order.query.filter(
        Order.org_id == current_org_id, 
        Order.status != 'Completed'
    ).order_by(Order.created_at.desc()).all()
    
    # Completed orders (History)
    completed_orders = Order.query.filter(
        Order.org_id == current_org_id, 
        Order.status == 'Completed'
    ).order_by(Order.created_at.desc()).all()
    
    return render_template(
        "dashboard/orders.html", 
        org=user.organization, 
        active_orders=active_orders, 
        completed_orders=completed_orders
    )

@dashboard_bp.route("/orders/<int:order_id>/update", methods=["POST"])
@approved_org_required
def update_order(order_id):
    user = User.query.get(session["user_id"])
    new_status = request.form.get("status")
    instructions = request.form.get("instructions")
    
    OrderService.update_order_status(order_id, user.organization.id, new_status, instructions)
    flash("Order updated!")
    return redirect(url_for('dashboard.orders'))

@dashboard_bp.route("/merch/<int:product_id>/delete", methods=["POST"])
@approved_org_required
def delete_merch(product_id):
    user = User.query.get(session["user_id"])
    if OrgService.delete_product(product_id, user.organization.id):
        flash("Merch deleted.")
    return redirect(url_for('dashboard.merch'))

@dashboard_bp.app_context_processor
def inject_pending_orders():
    if session.get('role') == 'org_admin' and 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user and user.organization and user.organization.is_approved:
            count = Order.query.filter_by(org_id=user.organization.id, status='Pending').count()
            return dict(pending_orders_count=count)
    return dict(pending_orders_count=0)

@dashboard_bp.route("/members")
@org_admin_required
def members():
    user = User.query.get(session["user_id"])
    if not user.organization:
        return redirect(url_for('dashboard.setup_org'))

    org = user.organization
    pending_members = OrgMembership.query.filter_by(org_id=org.id, status='pending').order_by(OrgMembership.joined_at.desc()).all()
    approved_members = OrgMembership.query.filter_by(org_id=org.id, status='approved').order_by(OrgMembership.joined_at.desc()).all()

    return render_template(
        "dashboard/members.html",
        org=org,
        pending_members=pending_members,
        approved_members=approved_members
    )

@dashboard_bp.route("/members/<int:membership_id>/<action>", methods=["POST"])
@org_admin_required
def update_membership(membership_id, action):
    user = User.query.get(session["user_id"])
    membership = OrgMembership.query.filter_by(id=membership_id, org_id=user.organization.id).first_or_404()

    if action == "approve":
        membership.status = "approved"
        flash(f"{membership.user.full_name} has been approved!")
    elif action == "reject":
        membership.status = "rejected"
        flash(f"{membership.user.full_name}'s request was rejected.")

    db.session.commit()
    return redirect(url_for('dashboard.members'))

@dashboard_bp.app_context_processor
def inject_pending_counts():
    if session.get('role') == 'org_admin' and 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user and user.organization:
            orders_count = Order.query.filter_by(org_id=user.organization.id, status='Pending').count()
            members_count = OrgMembership.query.filter_by(org_id=user.organization.id, status='pending').count()
            return dict(pending_orders_count=orders_count, pending_members_count=members_count)
    return dict(pending_orders_count=0, pending_members_count=0)