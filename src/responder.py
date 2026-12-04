"""Deconectarea automata (Omul 4, branch feature/core).

Evenimente: source "system", type "auto_disconnect".
"""


def disconnect(reason):
    """Ruleaza netsh wlan disconnect (nu si in demo_mode) si scrie auto_disconnect."""
    raise NotImplementedError


def respond():
    """Bucla care reactioneaza la evenimentele grave noi, cu pauza de 60 s."""
    raise NotImplementedError
