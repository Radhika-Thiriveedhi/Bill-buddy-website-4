from collections import defaultdict
from app.models import Expense, Group, GroupMember, Settlement, User
from extensions import db


def compute_group_ledger(group_id: int) -> dict:
    """
    Calculate complete financial state for a group in integer paise:
    - total_expenses_paise
    - total_settlements_paise
    - paid_by_user: {user_id: paise}
    - share_by_user: {user_id: paise}
    - sent_by_user: {user_id: paise}
    - received_by_user: {user_id: paise}
    - net_balances: {user_id: paise} (+ means owed money, - means owes money)
    - raw_transfers: direct pairwise transfers before debt simplification
    - simplified_transfers: minimal cash-flow transfers after clearing circular debts
    """
    group = db.session.get(Group, group_id)
    if not group:
        return {}

    expenses = Expense.query.filter_by(group_id=group_id).all()
    settlements = Settlement.query.filter_by(group_id=group_id, status="confirmed").all()

    paid_by_user = defaultdict(int)
    share_by_user = defaultdict(int)
    sent_by_user = defaultdict(int)
    received_by_user = defaultdict(int)
    net_balances = defaultdict(int)

    # Track direct pairwise debts: direct_owes[(debtor_id, creditor_id)] = paise
    direct_owes = defaultdict(int)

    # Seed all active members with 0 so everyone appears cleanly
    member_map: dict[int, User] = {}
    for gm in group.members:
        if gm.status == "active" and gm.user:
            member_map[gm.user_id] = gm.user
            net_balances[gm.user_id] += 0

    total_expenses_paise = 0
    for exp in expenses:
        total_expenses_paise += exp.amount_paise
        paid_by_user[exp.paid_by] += exp.amount_paise
        net_balances[exp.paid_by] += exp.amount_paise
        if exp.paid_by not in member_map and exp.payer:
            member_map[exp.paid_by] = exp.payer

        for sp in exp.splits:
            share_by_user[sp.user_id] += sp.share_amount_paise
            net_balances[sp.user_id] -= sp.share_amount_paise
            if sp.user_id not in member_map and sp.user:
                member_map[sp.user_id] = sp.user
            if sp.user_id != exp.paid_by and sp.share_amount_paise > 0:
                direct_owes[(sp.user_id, exp.paid_by)] += sp.share_amount_paise

    total_settlements_paise = 0
    for st in settlements:
        total_settlements_paise += st.amount_paise
        sent_by_user[st.sender_id] += st.amount_paise
        received_by_user[st.receiver_id] += st.amount_paise
        # Sender paid receiver, so sender's net balance increases and receiver's decreases
        net_balances[st.sender_id] += st.amount_paise
        net_balances[st.receiver_id] -= st.amount_paise
        if st.sender_id not in member_map and st.sender:
            member_map[st.sender_id] = st.sender
        if st.receiver_id not in member_map and st.receiver:
            member_map[st.receiver_id] = st.receiver
        # Reduce pairwise debt from sender to receiver (or offset reverse)
        direct_owes[(st.sender_id, st.receiver_id)] -= st.amount_paise

    # Net out mutual pairwise debts (A->B vs B->A) without full cycle simplification
    raw_transfers = []
    seen_pairs = set()
    all_uids = sorted(member_map.keys())
    for i, u1 in enumerate(all_uids):
        for u2 in all_uids[i + 1 :]:
            pair = (u1, u2)
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            net_1_to_2 = direct_owes[(u1, u2)] - direct_owes[(u2, u1)]
            if net_1_to_2 > 0:
                raw_transfers.append({
                    "from_user_id": u1,
                    "to_user_id": u2,
                    "from_user": member_map[u1],
                    "to_user": member_map[u2],
                    "amount_paise": net_1_to_2,
                })
            elif net_1_to_2 < 0:
                raw_transfers.append({
                    "from_user_id": u2,
                    "to_user_id": u1,
                    "from_user": member_map[u2],
                    "to_user": member_map[u1],
                    "amount_paise": -net_1_to_2,
                })

    simplified_transfers = simplify_debts(net_balances, member_map)

    member_summaries = []
    for uid, user in sorted(member_map.items(), key=lambda kv: kv[1].name.lower()):
        member_summaries.append({
            "user": user,
            "paid_paise": paid_by_user[uid],
            "share_paise": share_by_user[uid],
            "sent_paise": sent_by_user[uid],
            "received_paise": received_by_user[uid],
            "net_paise": net_balances[uid],
        })

    return {
        "group": group,
        "total_expenses_paise": total_expenses_paise,
        "total_settlements_paise": total_settlements_paise,
        "paid_by_user": dict(paid_by_user),
        "share_by_user": dict(share_by_user),
        "sent_by_user": dict(sent_by_user),
        "received_by_user": dict(received_by_user),
        "net_balances": dict(net_balances),
        "raw_transfers": raw_transfers,
        "simplified_transfers": simplified_transfers,
        "active_transfers": simplified_transfers if group.simplify_debts else raw_transfers,
        "member_summaries": member_summaries,
        "member_map": member_map,
    }


def simplify_debts(net_balances: dict[int, int], member_map: dict[int, User] | None = None) -> list[dict]:
    """
    Minimize the number of transfers required to settle all balances.
    Circular debts (e.g., A owes B 500, B owes C 500, C owes A 500 -> net all 0)
    naturally cancel out to zero transfers.
    """
    creditors = []
    debtors = []
    for uid, bal in net_balances.items():
        if bal > 0:
            creditors.append([uid, bal])
        elif bal < 0:
            debtors.append([uid, -bal])

    # Sort descending by amount for greedy matching
    creditors.sort(key=lambda x: (-x[1], x[0]))
    debtors.sort(key=lambda x: (-x[1], x[0]))

    transfers = []
    i, j = 0, 0
    while i < len(debtors) and j < len(creditors):
        d_uid, d_amt = debtors[i]
        c_uid, c_amt = creditors[j]
        transfer_amt = min(d_amt, c_amt)
        if transfer_amt > 0:
            transfers.append({
                "from_user_id": d_uid,
                "to_user_id": c_uid,
                "from_user": member_map.get(d_uid) if member_map else None,
                "to_user": member_map.get(c_uid) if member_map else None,
                "amount_paise": transfer_amt,
            })
        debtors[i][1] -= transfer_amt
        creditors[j][1] -= transfer_amt
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1

    return transfers


def get_user_balance_overview(user_id: int) -> dict:
    """
    Aggregate integer-paise dashboard & balance overview for a user across all active groups.
    """
    memberships = (
        GroupMember.query.filter_by(user_id=user_id, status="active")
        .join(Group)
        .filter(Group.is_archived.is_(False))
        .all()
    )

    total_group_expenses_paise = 0
    your_contribution_paise = 0
    your_share_paise = 0
    owed_to_you_paise = 0
    you_owe_paise = 0
    net_balance_paise = 0

    group_cards = []
    counterparty_net = defaultdict(int)  # positive => counterparty owes user; negative => user owes counterparty
    counterparty_users = {}
    outstanding_items = []

    for gm in memberships:
        ledger = compute_group_ledger(gm.group_id)
        if not ledger:
            continue
        grp = ledger["group"]
        g_total = ledger["total_expenses_paise"]
        g_paid = ledger["paid_by_user"].get(user_id, 0)
        g_share = ledger["share_by_user"].get(user_id, 0)
        g_net = ledger["net_balances"].get(user_id, 0)

        total_group_expenses_paise += g_total
        your_contribution_paise += g_paid
        your_share_paise += g_share
        net_balance_paise += g_net

        if g_net > 0:
            owed_to_you_paise += g_net
        elif g_net < 0:
            you_owe_paise += abs(g_net)

        user_transfers = []
        for tr in ledger["active_transfers"]:
            if tr["from_user_id"] == user_id:
                other = tr["to_user"]
                counterparty_net[other.id] -= tr["amount_paise"]
                counterparty_users[other.id] = other
                user_transfers.append({
                    "direction": "owe",
                    "other_user": other,
                    "amount_paise": tr["amount_paise"],
                    "group": grp,
                })
                outstanding_items.append({
                    "direction": "owe",
                    "other_user": other,
                    "amount_paise": tr["amount_paise"],
                    "group": grp,
                })
            elif tr["to_user_id"] == user_id:
                other = tr["from_user"]
                counterparty_net[other.id] += tr["amount_paise"]
                counterparty_users[other.id] = other
                user_transfers.append({
                    "direction": "owed",
                    "other_user": other,
                    "amount_paise": tr["amount_paise"],
                    "group": grp,
                })
                outstanding_items.append({
                    "direction": "owed",
                    "other_user": other,
                    "amount_paise": tr["amount_paise"],
                    "group": grp,
                })

        group_cards.append({
            "group": grp,
            "role": gm.role,
            "total_expenses_paise": g_total,
            "paid_paise": g_paid,
            "share_paise": g_share,
            "net_paise": g_net,
            "transfers": user_transfers,
            "member_count": len(grp.active_members()),
        })

    counterparty_balances = []
    for uid, amt in sorted(counterparty_net.items(), key=lambda kv: abs(kv[1]), reverse=True):
        if amt != 0:
            counterparty_balances.append({
                "user": counterparty_users[uid],
                "net_paise": amt,
            })

    return {
        "total_group_expenses_paise": total_group_expenses_paise,
        "your_contribution_paise": your_contribution_paise,
        "your_share_paise": your_share_paise,
        "owed_to_you_paise": owed_to_you_paise,
        "you_owe_paise": you_owe_paise,
        "net_balance_paise": net_balance_paise,
        "group_cards": group_cards,
        "counterparty_balances": counterparty_balances,
        "outstanding_items": outstanding_items,
    }
