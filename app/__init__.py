from flask import Flask


async def create_app():
    app = Flask(__name__)

    from .routes import user_profile

    app.register_blueprint(user_profile)

    
    return app