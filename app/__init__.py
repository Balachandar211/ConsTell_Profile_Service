import asyncio
from flask import Flask
from .user_type import http_client


def create_app():
    app = Flask(__name__, template_folder="email_templates")

    from .services import user_profile

    app.register_blueprint(user_profile, url_prefix='/profile')

        
    return app