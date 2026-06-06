from .train_routes import train_bp
from .infer_routes import infer_bp
from .dataset_routes import dataset_bp
from .model_routes import model_bp
from .metrics_routes import metrics_bp
from .stream_routes import stream_bp

def register_routes(app):
    app.register_blueprint(train_bp)
    app.register_blueprint(infer_bp)
    app.register_blueprint(dataset_bp)
    app.register_blueprint(model_bp)
    app.register_blueprint(metrics_bp)
    app.register_blueprint(stream_bp)