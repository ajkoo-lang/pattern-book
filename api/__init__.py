"""API Blueprint 등록."""

from api.data import data_bp
from api.analysis import analysis_bp
from api.planning import planning_bp


def register_blueprints(app):
    app.register_blueprint(data_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(planning_bp)
