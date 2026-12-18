"""WM_NATIVE_READERS: which core readers answer natively. Empty by default: every reader is production's.

    from native.b2.switch import switched
    wm = switched(WorldModel(...))                 # with the variable unset or empty, `wm` behaves exactly as before

The value is a comma-separated list of reader names. A name that is not a B2 reader, or a reader whose native version
does not exist yet, is an error: nothing falls back silently. Turning the variable off restores production exactly,
because the wrapper then forwards every attribute to the production object untouched."""
import os

READERS = ("visible", "identity", "holds", "judgement", "value_at", "value_of", "facts_about", "history",
           "office_holders")


def enabled(env=None):
    env = os.environ if env is None else env
    names = {x.strip() for x in env.get("WM_NATIVE_READERS", "").split(",") if x.strip()}
    unknown = names - set(READERS)
    if unknown:
        raise ValueError(f"WM_NATIVE_READERS names unknown readers: {sorted(unknown)}; known: {', '.join(READERS)}")
    return names


class Switched:
    """Forwards everything to the production WorldModel except the enabled readers, which go to `native`."""

    def __init__(self, production, native, names):
        missing = {n for n in names if not callable(getattr(native, n, None))}
        if missing:
            raise ValueError(f"no native version yet of: {sorted(missing)}")
        self._production, self._native, self._names = production, native, frozenset(names)

    def __getattr__(self, name):
        if name in self._names:
            return getattr(self._native, name)
        return getattr(self._production, name)


def switched(production, native_factory=None, env=None):
    """The production object itself when no reader is enabled; otherwise a wrapper. `native_factory(production)`
    builds the native readers only when needed."""
    names = enabled(env)
    if not names:
        return production
    from native.b2.readers import NativeReaders
    return Switched(production, (native_factory or NativeReaders)(production), names)
