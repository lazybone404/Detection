import importlib
import pkgutil
import app.models as models_pkg

def auto_load_models():
    for _, module_name, _ in pkgutil.iter_modules(models_pkg.__path__):
        importlib.import_module(f"app.models.{module_name}")