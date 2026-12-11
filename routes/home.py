import json
<<<<<<< Updated upstream
from flask import Blueprint, render_template, request, session, redirect, url_for, abort
from models import Organization, Announcement, PageView
=======
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from models import Organization, Announcement, PageView, OrgMembership
>>>>>>> Stashed changes
from extensions import db
from sqlalchemy import desc, or_

home_bp = Blueprint("home", __name__)

@home_bp.route("/landing")
def landing():
    if session.get("user_id"):
        return redirect(url_for("home.index"))
    return render_template("landing.html")

@home_bp.route("/")
def index():
    if not session.get("user_id"):
        return redirect(url_for("home.landing"))

    search_query = request.args.get("search", "").strip()
    category_filter = request.args.get("category", "").strip()

    orgs_query = Organization.query.filter(Organization.status == Organization.STATUS_APPROVED)
    announcements_query = Announcement.query.join(Organization).filter(
        Organization.status == Organization.STATUS_APPROVED,
        Announcement.status == Announcement.STATUS_APPROVED,
    )

    if search_query:
        orgs_query = orgs_query.filter(Organization.name.ilike(f"%{search_query}%"))
        announcements_query = announcements_query.filter(
            or_(
                Announcement.title.ilike(f"%{search_query}%"),
                Announcement.content.ilike(f"%{search_query}%"),
<<<<<<< Updated upstream
                Organization.name.ilike(f"%{search_query}%"),
            )
        )

    # Apply Category Filter
    if category_filter and category_filter in Organization.VALID_CATEGORIES:
        orgs_query = orgs_query.filter(Organization.category == category_filter)
        announcements_query = announcements_query.filter(Organization.category == category_filter)
=======
                Announcement.organization.has(Organization.name.ilike(f"%{search_query}%"))
            )
        )

    if category_filter and category_filter in ['curricular', 'extra-curricular', 'department']:
        orgs_query = orgs_query.filter_by(category=category_filter)
        announcements_query = announcements_query.join(Organization).filter(Organization.category == category_filter)
>>>>>>> Stashed changes

    recent_announcements = announcements_query.order_by(desc(Announcement.created_at)).limit(10).all()
    filtered_orgs = orgs_query.all()

    categorized_orgs = {
        "curricular": [],
        "extra-curricular": [],
        "department": []
    }
    for org in filtered_orgs:
        if org.category in categorized_orgs:
            categorized_orgs[org.category].append(org)

    return render_template(
        "home.html", 
        recent_announcements=recent_announcements,
        categorized_orgs=categorized_orgs,
        search_query=search_query,
        category_filter=category_filter
    )

@home_bp.route("/org/<slug>")
def public_org_page(slug):
    org = Organization.query.filter_by(slug=slug).first_or_404()

    is_moderator = session.get("role") == "moderator"
    is_owner = session.get("role") == "org_admin" and session.get("user_id") == org.user_id
    if not org.is_approved and not (is_moderator or is_owner):
        abort(404)
    
    org_links = []
    if org.links:
        try:
            org_links = json.loads(org.links)
        except:
            pass

    merch_search = request.args.get("merch_search", "").strip()
    
    if merch_search:
        filtered_products = [p for p in org.products if merch_search.lower() in p.name.lower() or (p.description and merch_search.lower() in p.description.lower())]
    else:
        filtered_products = org.products

<<<<<<< Updated upstream
    if org.is_approved:
        try:
            new_view = PageView(org_id=org.id)
            db.session.add(new_view)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Failed to save PageView: {e}")
=======
    membership = None
    if session.get("user_id"):
        membership = OrgMembership.query.filter_by(
            user_id=session["user_id"],
            org_id=org.id
        ).first()

    try:
        new_view = PageView(org_id=org.id)
        db.session.add(new_view)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Failed to save PageView: {e}")
>>>>>>> Stashed changes
    
    approved_announcements = sorted(
        [a for a in org.announcements if a.is_approved],
        key=lambda x: x.created_at,
        reverse=True,
    )

    return render_template(
        "org_page.html", 
        org=org, 
        org_links=org_links, 
        products=filtered_products, 
<<<<<<< Updated upstream
        announcements=approved_announcements,
        merch_search=merch_search
    )
=======
        merch_search=merch_search,
        membership=membership
    )

@home_bp.route("/org/<int:org_id>/join", methods=["POST"])
def join_org(org_id):
    if not session.get("user_id"):
        flash("Please log in to join an organization.")
        return redirect(url_for("auth.login"))

    org = Organization.query.get_or_404(org_id)

    if session.get("role") != "student":
        flash("Only student accounts can join organizations.")
        return redirect(url_for("home.public_org_page", slug=org.slug))

    if org.category != "extra-curricular":
        flash("You are automatically a member of your curricular and department organizations.")
        return redirect(url_for("home.public_org_page", slug=org.slug))

    existing = OrgMembership.query.filter_by(user_id=session["user_id"], org_id=org.id).first()
    if existing:
        if existing.status == "rejected":
            existing.status = "pending"
            db.session.commit()
            flash("Membership application re-submitted!")
        else:
            flash("You already have an active or pending membership.")
        return redirect(url_for("home.public_org_page", slug=org.slug))

    new_membership = OrgMembership(
        user_id=session["user_id"],
        org_id=org.id,
        status="pending"
    )
    db.session.add(new_membership)
    db.session.commit()
    flash(f"Application sent to {org.name}!")
    return redirect(url_for("home.public_org_page", slug=org.slug))
>>>>>>> Stashed changes
