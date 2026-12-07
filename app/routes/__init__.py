from app.routes.admin_routes import admin_bp
from app.routes.auth_routes import auth_bp
from app.routes.balance_routes import balance_bp
from app.routes.dashboard_routes import dashboard_bp
from app.routes.expense_routes import expense_bp
from app.routes.group_routes import group_bp
from app.routes.member_routes import member_bp
from app.routes.notification_routes import notification_bp
from app.routes.report_routes import report_bp
from app.routes.settlement_routes import settlement_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(group_bp)
    app.register_blueprint(member_bp)
    app.register_blueprint(expense_bp)
    app.register_blueprint(balance_bp)
    app.register_blueprint(settlement_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(admin_bp)
