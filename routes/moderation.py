from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.decorators import moderator_required
from services.org_service import OrgService
from models import Organization, Announcement

moderation_bp = Blueprint("moderation", __name__, url_prefix="/moderation")


@moderation_bp.route("/")
@moderator_required
def index():
    active_section = request.args.get("section", "orgs")
    if active_section not in ("orgs", "announcements"):
        active_section = "orgs"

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

    pending_announcements = (
        Announcement.query.filter_by(status=Announcement.STATUS_PENDING)
        .order_by(Announcement.submitted_at.asc(), Announcement.created_at.asc())
        .all()
    )
    approved_announcements = (
        Announcement.query.filter_by(status=Announcement.STATUS_APPROVED)
        .order_by(Announcement.reviewed_at.desc(), Announcement.created_at.desc())
        .all()
    )
    rejected_announcements = (
        Announcement.query.filter_by(status=Announcement.STATUS_REJECTED)
        .order_by(Announcement.reviewed_at.desc(), Announcement.created_at.desc())
        .all()
    )

    return render_template(
        "moderation/index.html",
        active_section=active_section,
        pending_orgs=pending_orgs,
        approved_orgs=approved_orgs,
        rejected_orgs=rejected_orgs,
        pending_announcements=pending_announcements,
        approved_announcements=approved_announcements,
        rejected_announcements=rejected_announcements,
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
    return redirect(url_for("moderation.index", section="orgs"))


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
    return redirect(url_for("moderation.index", section="orgs"))


@moderation_bp.route("/announcements/<int:announcement_id>/approve", methods=["POST"])
@moderator_required
def approve_announcement(announcement_id):
    remarks = request.form.get("remarks")
    success, result = OrgService.approve_announcement(
        announcement_id=announcement_id,
        moderator_id=session["user_id"],
        remarks=remarks,
    )
    if success:
        flash(f"Announcement '{result.title}' has been approved and is now posted on OrgHub.")
    else:
        flash(result)
    return redirect(url_for("moderation.index", section="announcements"))


@moderation_bp.route("/announcements/<int:announcement_id>/reject", methods=["POST"])
@moderator_required
def reject_announcement(announcement_id):
    remarks = request.form.get("remarks")
    success, result = OrgService.reject_announcement(
        announcement_id=announcement_id,
        moderator_id=session["user_id"],
        remarks=remarks,
    )
    if success:
        flash(f"Announcement '{result.title}' was rejected.")
    else:
        flash(result)
    return redirect(url_for("moderation.index", section="announcements"))


@moderation_bp.app_context_processor
def inject_pending_orgs():
    if session.get("role") == "moderator" and "user_id" in session:
        orgs_count = Organization.query.filter_by(status=Organization.STATUS_PENDING).count()
        ann_count = Announcement.query.filter_by(status=Announcement.STATUS_PENDING).count()
        return dict(
            pending_orgs_count=orgs_count,
            pending_announcements_count=ann_count,
            pending_moderation_count=orgs_count + ann_count,
        )
    return dict(
        pending_orgs_count=0,
        pending_announcements_count=0,
        pending_moderation_count=0,
    )
