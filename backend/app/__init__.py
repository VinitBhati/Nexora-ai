"""Flask application factory for Nexora AI."""
from flask import Flask, jsonify
from app.config import Config
from app.extensions import cors, db, jwt


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    from app.blueprints.ai import ai_bp
    from app.blueprints.analytics import analytics_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.automation import automation_bp
    from app.blueprints.campaigns import campaigns_bp
    from app.blueprints.communications import comm_bp
    from app.blueprints.crm import crm_bp
    from app.blueprints.inbox import inbox_bp
    from app.blueprints.operations import ops_bp
    from app.blueprints.social import social_bp
    from app.blueprints.tickets import tickets_bp
    from app.security import tokens  # noqa: F401  (loading it switches on the token rules)
    from app.security.scope import AccessError
    from app.utils.parsing import InputError

    app.register_blueprint(auth_bp)
    app.register_blueprint(social_bp)
    app.register_blueprint(crm_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(inbox_bp)
    app.register_blueprint(campaigns_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(comm_bp)
    app.register_blueprint(ops_bp)
    app.register_blueprint(automation_bp)

    # Turns access errors from app/security/scope.py into a clean JSON answer.
    @app.errorhandler(AccessError)
    def handle_access_error(err):
        db.session.rollback()
        return jsonify({"error": err.message}), err.status_code

    # Turns a typing mistake (wrong date, number or email) into a clear message.
    @app.errorhandler(InputError)
    def handle_input_error(err):
        db.session.rollback()
        return jsonify({"error": err.message}), 400

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "nexora-ai-api"})

    with app.app_context():
        from app.services.migration_service import ensure_schema_updates
        ensure_schema_updates()
        if not app.config.get("TESTING"):
            from app.seed import seed_demo_data
            from app.seed_team import seed_demo_team
            seed_demo_data()
            seed_demo_team()

    return app
