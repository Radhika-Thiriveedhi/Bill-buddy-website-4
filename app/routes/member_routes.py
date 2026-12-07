from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from extensions import db
from app.forms import InviteMemberForm
from app.models import Group, GroupMember, User
from app.services import compute_group_ledger, create_notification, log_activity, notify_group_members
from app.utils import require_group_member, require_group_organizer

member_bp = Blueprint("members", __name__)


@member_bp.route("/groups/<int:group_id>/members")
@login_required
def group_members(group_id):
    group, membership = require_group_member(group_id)
    ledger = compute_group_ledger(group_id)
    members = (
        GroupMember.query.filter_by(group_id=group_id)
        .filter(GroupMember.status.in_(["active", "invited"]))
        .join(User, GroupMember.user_id == User.id)
        .order_by(GroupMember.status.asc(), GroupMember.role.desc(), User.name.asc())
        .all()
    )
    return render_template(
        "groups/group_members.html",
        group=group,
        membership=membership,
        members=members,
        net_balances=ledger.get("net_balances", {}),
    )


@member_bp.route("/groups/<int:group_id>/invite", methods=["GET", "POST"])
@login_required
def invite_member(group_id):
    group, membership = require_group_organizer(group_id)
    form = InviteMemberForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        target_user = User.query.filter_by(email=email).first()
        if not target_user:
            flash("No registered BillBuddy user found with that email address.", "warning")
            return render_template("groups/invite_member.html", group=group, form=form)

        existing = GroupMember.query.filter_by(group_id=group.id, user_id=target_user.id).first()
        mode = request.form.get("add_mode", "direct")  # 'direct' adds immediately; 'invite' sends invitation

        if existing and existing.status == "active":
            flash(f"{target_user.name} is already an active member of this group.", "info")
            return redirect(url_for("members.group_members", group_id=group.id))

        new_status = "invited" if mode == "invite" else "active"
        if existing:
            existing.status = new_status
            existing.role = form.role.data
            existing.invited_by = current_user.id
        else:
            db.session.add(
                GroupMember(
                    group_id=group.id,
                    user_id=target_user.id,
                    role=form.role.data,
                    status=new_status,
                    invited_by=current_user.id,
                )
            )

        if new_status == "invited":
            create_notification(
                user_id=target_user.id,
                group_id=group.id,
                title=f"Invitation to join '{group.name}'",
                message=f"{current_user.name} invited you to join '{group.name}'.",
                category="invite",
                link=url_for("groups.my_groups"),
            )
            log_activity(
                user_id=current_user.id,
                group_id=group.id,
                action="Invited member",
                details=f"Sent invitation to {target_user.name} ({target_user.email})",
                entity_type="group",
                entity_id=group.id,
            )
            db.session.commit()
            flash(f"Invitation sent to {target_user.name}.", "success")
        else:
            notify_group_members(
                group=group,
                actor_user_id=current_user.id,
                title=f"New member in {group.name}",
                message=f"{target_user.name} was added to '{group.name}' by {current_user.name}.",
                category="member",
                link=url_for("members.group_members", group_id=group.id),
                include_actor=False,
            )
            create_notification(
                user_id=target_user.id,
                group_id=group.id,
                title=f"Added to '{group.name}'",
                message=f"{current_user.name} added you to '{group.name}'.",
                category="member",
                link=url_for("groups.group_details", group_id=group.id),
            )
            log_activity(
                user_id=current_user.id,
                group_id=group.id,
                action="Added member",
                details=f"Added {target_user.name} to {group.name}",
                entity_type="group",
                entity_id=group.id,
            )
            db.session.commit()
            flash(f"{target_user.name} has been added to {group.name}.", "success")
        return redirect(url_for("members.group_members", group_id=group.id))

    return render_template("groups/invite_member.html", group=group, form=form)


@member_bp.route("/invitations/<int:membership_id>/accept", methods=["POST"])
@login_required
def accept_invite(membership_id):
    gm = db.session.get(GroupMember, membership_id)
    if not gm or gm.user_id != current_user.id or gm.status != "invited":
        flash("Invitation not found.", "warning")
        return redirect(url_for("groups.my_groups"))

    gm.status = "active"
    notify_group_members(
        group=gm.group,
        actor_user_id=current_user.id,
        title=f"Member joined {gm.group.name}",
        message=f"{current_user.name} accepted the invitation and joined '{gm.group.name}'.",
        category="member",
        link=url_for("groups.group_details", group_id=gm.group_id),
    )
    log_activity(
        user_id=current_user.id,
