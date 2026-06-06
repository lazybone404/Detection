from flask import Blueprint, Response
from ..services.stream_service import generate_stream

stream_bp = Blueprint("stream", __name__)


@stream_bp.route("/video")
def video_stream():
    return Response(
        generate_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )