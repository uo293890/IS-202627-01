from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import app_config
import os

db = SQLAlchemy()

def create_app(config_name):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(app_config[config_name])
    app.config.from_pyfile('config.py', silent=True)
    # La variable de entorno permite desplegar un clon sin secretos locales.
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URI', app.config.get('SQLALCHEMY_DATABASE_URI', 'sqlite://'))
    db.init_app(app)
    
    migrate = Migrate(app, db)
    from app import models
    from . import fcm
    if not app.config.get('TESTING', False):
        fcm.inicializar()

    # Blueprint HTML
    from .html import html as html_blueprint
    app.register_blueprint(html_blueprint, url_prefix='/html')

    # Blueprint API REST
    from .api import api as api_blueprint
    app.register_blueprint(api_blueprint, url_prefix='/api')

    return app
