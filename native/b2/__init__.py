"""E3-B2 (LABS-1.085): the core readers answered by the native TypeQL library. Experimental, off by default.

- transport.py  one read transaction per query over the TypeDB driver; counts requests and converts values
- byteproxy.py  a TCP proxy that counts the bytes between a client and the server (measurement only)
- switch.py     WM_NATIVE_READERS: which readers answer natively; empty by default, so production answers
- readers.py    the native readers: query text, input checks and arranging rows, and no rule of the world model
- membudget.py  the Docker memory budget every experiment checks before it starts a server
Nothing in src/ imports this package; production is unchanged."""
