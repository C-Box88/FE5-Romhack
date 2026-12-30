"""Stand-in for a module that has not been loaded yet."""
import sys

class later:
    def __init__(self, name):
        self._name = f"{__package__}.{name}"

    def __getattr__(self, attr):
        module = sys.modules.get(self._name)
        if module is None:
            raise AttributeError(f"{self._name} is not loaded yet ({attr})")
        return getattr(module, attr)
