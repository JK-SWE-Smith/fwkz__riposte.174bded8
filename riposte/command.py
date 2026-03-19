import inspect
from typing import Callable, Dict, Iterable, List, Sequence

from .exceptions import CommandError
from .guides import extract_guides


class Command:

    def __init__(self, name: str, func: Callable, description: str, guides:
        Dict[str, Iterable[Callable]]=None):
        """TODO: Implement this function"""
        self._name = name
        self._func = func
        self._description = description
        self._guides = guides if guides is not None else {}
        self._completer = None

    def _validate_guides(self) ->None:
        """Validate guides setup.

        Check if guides setup is valid and raise exception with
        informative message what is wrong.

        """
        sig = inspect.signature(self._func)
        param_names = set(sig.parameters.keys())
        
        for param_name, guide_chain in self._guides.items():
            if param_name not in param_names:
                raise CommandError(
                    f"Guide '{param_name}' does not match any parameter "
                    f"in function '{self._func.__name__}'. "
                    f"Valid parameters are: {param_names}"
                )
            
            if not isinstance(guide_chain, Iterable):
                raise CommandError(
                    f"Guide for '{param_name}' must be an iterable, "
                    f"got {type(guide_chain)}"
                )
            
            for guide in guide_chain:
                if not callable(guide):
                    raise CommandError(
                        f"Guide for '{param_name}' must contain only "
                        f"callable objects, got {type(guide)}"
                    )

    def _process_arguments(self, name: str, *args) ->List:
        """Process each argument according to selected chain of guides

        Process each argument according to selected chain of guides. Each
        guide from the collection is applied to the every argument.
        Guide as input uses output from previous guide e.g.

            guide_3(guide_2(guide_1("scoo")))

        """
        guide_chain = self._guides.get(name, [])
        
        result = []
        for arg in args:
            processed_arg = arg
            for guide in guide_chain:
                processed_arg = guide(processed_arg)
            result.append(processed_arg)
        
        return result

    def _apply_guides(self, bound_arguments: inspect.BoundArguments) ->List:
        """Apply guide functions.

        Apply guide functions to values of type `str` delivered by user
        using `input()`.

        Assumes that `args` have been already validated `_bind_arguments`,
        hence `args` is matching `_func` signature, (`args <= parameters`)

        """
        self._validate_guides()
        
        processed_args = []
        
        for param_name, param_value in bound_arguments.arguments.items():
            if param_name in self._guides and param_value is not None:
                if isinstance(param_value, (list, tuple)):
                    processed = self._process_arguments(param_name, *param_value)
                else:
                    processed = self._process_arguments(param_name, param_value)
                    processed = processed[0] if processed else None
                bound_arguments.arguments[param_name] = processed
        
        return list(bound_arguments.arguments.values())

    def _bind_arguments(self, *args) ->inspect.BoundArguments:
        """Check whether given `args` match `_func` signature."""
        sig = inspect.signature(self._func)
        try:
            bound_args = sig.bind(*args)
            bound_args.apply_defaults()
            return bound_args
        except TypeError as e:
            raise CommandError(
                f"Argument mismatch for command '{self._name}': {e}"
            )

    def execute(self, *args: str) ->None:
        """Execute handling function (`self._func`) bound to command.

        In case of argument mismatch during function call we want to give
        user informative feedback that's why we are wrapping
        `TypeError` with `CommandError`.

        """
        try:
            bound_arguments = self._bind_arguments(*args)
            self._apply_guides(bound_arguments)
            self._func(*bound_arguments.args, **bound_arguments.kwargs)
        except TypeError as e:
            raise CommandError(
                f"Error executing command '{self._name}': {e}"
            )

    def complete(self, *args, **kwargs) ->Sequence:
        """Execute completer function bound to this command."""
        if self._completer is None:
            return []
        return self._completer(*args, **kwargs)

    def attach_completer(self, completer_function: Callable) ->None:
        """Attach complater function.

        # TODO: Maybe we should make it @property?
        """
        self._completer = completer_function

    def __str__(self):
        """TODO: Implement this function"""
        return f"Command(name='{self._name}', func={self._func.__name__}, description='{self._description}')"

    def __eq__(self, other):
        """TODO: Implement this function"""
        if not isinstance(other, Command):
            return False
        return (self._name == other._name and 
                self._func == other._func and
                self._description == other._description)
