from flask import Blueprint, render_template, jsonify


bp = Blueprint("main", __name__)

@bp.route("/ping")
def ping():
    return jsonify({"message": "Success",
                    "status": 200})

@bp.route("/")
def index():
    return render_template("index.html")

