import ast
from typing import Any, AnyStr, Callable, Dict, Text, Tuple

from riposte.exceptions import GuideError


def literal(value: str) -> Any:
    try:
        return ast.literal_eval(value)
    except Exception:
        raise GuideError(value, literal)


def encode(value: str) -> Any:
    try:
        return value.encode()
    except Exception:
        raise GuideError(value, encode)


def get_guides(annotation) -> Tuple[Callable]:
    """Based on given annotation get chain of guides."""
    # Handle string annotations (forward references)
    if isinstance(annotation, str):
        # Try to evaluate the string as a type name
        try:
            annotation = ast.literal_eval(annotation)
        except Exception:
            pass
    
    # Map annotation types to their corresponding guides
    if annotation is bytes:
        return (encode,)
    elif annotation in (int, float, bool, list, dict, set, tuple, str):
        return (literal,)
    else:
        return ()


def extract_guides(func: Callable) -> Dict[str, Tuple[Callable]]:
    """Extract guides out of type-annotations."""
    annotations = list(func.__annotations__.items())[:-1]
    return {
        arg: get_guides(annotation)
        for arg, annotation in annotations
    }
