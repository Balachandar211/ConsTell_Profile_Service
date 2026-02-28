from flask import Blueprint, jsonify

user_profile = Blueprint('user_profile', __name__)

@user_profile.route("/", methods = ["GET"])
def health():
    return jsonify({"health":"up and running"}), 200