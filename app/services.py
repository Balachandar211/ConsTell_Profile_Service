from flask import Blueprint, request, jsonify, g, Response
import strawberry
from .user_mutations import Mutation
from .user_query import Query
from strawberry.flask.views import AsyncGraphQLView
from .supabase_services import upload_file_to_supabase, delete_from_supabase
from .models import UserProfile
from sqlmodel import func, select, Session
from .config import engine
import os

PROFILE_SERVICE_API_KEY = os.getenv("PROFILE_SERVICE_API_KEY")

user_profile = Blueprint('user_profile', __name__)

schema = strawberry.Schema(query=Query, mutation=Mutation)

@user_profile.before_request
def validate_internal_api_key():
    incoming_key = request.headers.get('X-API-KEY')
    
    if not incoming_key or incoming_key != PROFILE_SERVICE_API_KEY:
        return jsonify({
            "status": "error",
            "message": "Unauthorized: Missing or invalid internal API Key"
        }), 401


@user_profile.app_errorhandler(405)
def method_not_allowed(e):
    return jsonify({
        "error": "Method Not Allowed",
        "message": "The method you used is not permitted for this endpoint.",
        "allowed_methods": list(e.valid_methods) if hasattr(e, "valid_methods") else []
    }), 405


@user_profile.before_request
def before_request():
    g.session = Session(engine)

@user_profile.teardown_request
async def teardown_request(exception):
    session = g.pop('session', None)
    if session:
        session.close()

@user_profile.route("/health", methods = ["GET"])
def health():
    return jsonify({"health":"up and running"}), 200


class ContextualGraphQLView(AsyncGraphQLView):
    async def get_context(self, request, response):
        return {
            "session": g.session,
            "request": request,
            "response": response
        }

user_profile.add_url_rule(
    "/graphql",
    view_func=ContextualGraphQLView.as_view("graphql_view", schema=schema),
)

@user_profile.route("/update_profile_picture", methods=["PATCH"])
async def update_profile_picture():
    if not request.content_type.startswith("multipart/form-data"):
        return jsonify({"error": "Content-Type must be multipart/form-data"}), 400

    profile_picture = request.files

    if "profile_picture" not in profile_picture:
        return jsonify({"error": "No profile picture file provided"}), 400

    profile_picture_file = profile_picture["profile_picture"]

    username = request.headers.get("x-user-name")

    if not username:
        return jsonify({"error": "Username is required in x-user-name header"}), 400

    stmt    = select(UserProfile).where(
        func.lower(UserProfile.username) == func.lower(username)
    )

    session = Session(engine)

    db_user = session.exec(stmt).one_or_none()

    profile_picture_url = db_user.profile_picture

    upload_response, status = await upload_file_to_supabase(profile_picture_file)
    
    if isinstance(upload_response, Response):
        return upload_response, status

    try:
        db_user.profile_picture = upload_response
        session.commit()
        new_profile_picture_flag = True
    except Exception as e:
        session.rollback()
        new_profile_picture_flag = False
    
    session.close()

    if profile_picture_url and new_profile_picture_flag:
        delete_response, status = await delete_from_supabase(profile_picture_url.split('ConsTellMedia/')[1])

        if isinstance(delete_response, Response):
            return delete_response, status
    
    return jsonify({"message":"profile picture updated successfully"}), 202

@user_profile.route("/delete_profile_picture", methods=["DELETE"])
async def delete_profile_picture():
    username = request.headers.get("x-user-name")

    if not username:
        return jsonify({"error": "Username is required in x-user-name header"}), 400

    stmt    = select(UserProfile).where(
        func.lower(UserProfile.username) == func.lower(username)
    )

    session = Session(engine)

    db_user = session.exec(stmt).one_or_none()

    profile_picture_url = db_user.profile_picture

    try:
        db_user.profile_picture = None
        session.commit()
        delete_profile_picture_flag = True
    except Exception as e:
        session.rollback()
        delete_profile_picture_flag = False

    if profile_picture_url and delete_profile_picture_flag:
        delete_response, status = await delete_from_supabase(profile_picture_url.split('ConsTellMedia/')[-1])

        if isinstance(delete_response, Response):
            return delete_response, status
    
    return jsonify({"message":"profile picture deleted successfully"}), 204

