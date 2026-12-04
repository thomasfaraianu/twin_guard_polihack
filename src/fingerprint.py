"""Amprenta retelelor de incredere (Omul 2, branch feature/detector).

Salvate in data/known_wifi.json.
"""


def learn(network):
    """Salveaza amprenta unei retele; un BSSID nou se adauga la lista existenta."""
    raise NotImplementedError


def forget(ssid):
    """Sterge o retea din lista."""
    raise NotImplementedError


def load_known():
    """Intoarce retelele de incredere."""
    raise NotImplementedError
