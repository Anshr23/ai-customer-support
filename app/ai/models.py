from pydantic_ai.models.fallback import FallbackModel


def build_model(model_spec: str) -> str | FallbackModel:
    """Build a model or FallbackModel from a comma-separated list of model IDs."""
    models = [m.strip() for m in model_spec.split(",") if m.strip()]
    if len(models) == 1:
        return models[0]
    return FallbackModel(*models)
