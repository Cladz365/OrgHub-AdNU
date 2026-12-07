from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.decorators import moderator_required
from services.org_service import OrgService
from models import Organization

moderation_bp = Blueprint("moderation", __name__, url_prefix="/moderation")


@moderation_bp.route("/")
@moderator_required
def index():
    pending_orgs = (
        Organization.query.filter_by(status=Organization.STATUS_PENDING)
        .order_by(Organization.submitted_at.asc(), Organization.created_at.asc())
        .all()
    )
    approved_orgs = (
        Organization.query.filter_by(status=Organization.STATUS_APPROVED)
        .order_by(Organization.reviewed_at.desc(), Organization.created_at.desc())
        .all()
    )
    rejected_orgs = (
        Organization.query.filter_by(status=Organization.STATUS_REJECTED)
        .order_by(Organization.reviewed_at.desc(), Organization.created_at.desc())
        .all()
    )

    return render_template(
        "moderation/index.html",
        pending_orgs=pending_orgs,
        approved_orgs=approved_orgs,
        rejected_orgs=rejected_orgs,
    )


@moderation_bp.route("/organizations/<int:org_id>/approve", methods=["POST"])
@moderator_required
def approve_organization(org_id):
    remarks = request.form.get("remarks")
    success, result = OrgService.approve_organization(
        org_id=org_id,
        moderator_id=session["user_id"],
        remarks=remarks,
    )
    if success:
        flash(f"Organization '{result.name}' has been approved and is now live on OrgHub.")
    else:
        flash(result)
    return redirect(url_for("moderation.index"))


@moderation_bp.route("/organizations/<int:org_id>/reject", methods=["POST"])
@moderator_required
def reject_organization(org_id):
    remarks = request.form.get("remarks")
    success, result = OrgService.reject_organization(
        org_id=org_id,
        moderator_id=session["user_id"],
        remarks=remarks,
    )
    if success:
        flash(f"Organization '{result.name}' registration was rejected.")
    else:
        flash(result)
    return redirect(url_for("moderation.index"))


@moderation_bp.app_context_processor
def inject_pending_orgs():
    if session.get("role") == "moderator" and "user_id" in session:
        count = Organization.query.filter_by(status=Organization.STATUS_PENDING).count()
        return dict(pending_orgs_count=count)
    return dict(pending_orgs_count=0)
