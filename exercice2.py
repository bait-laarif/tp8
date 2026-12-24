from contextlib import ExitStack
from datetime import datetime


class ConnectionManager:
    def __init__(self, service_name):
        self.service_name = service_name
        self.connecte = False

    def __enter__(self):
        self.connecte = True
        print(f"[{datetime.now()}] Connexion à {self.service_name} établie.")
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.connecte = False
        print(f"[{datetime.now()}] Déconnexion de {self.service_name}.")
        if exc_type:
            print(f"Erreur détectée : {exc_type.__name__} — {exc_value}")
        return False  # ne pas masquer l'exception


def executer_tache(chemin_log, service, erreur=False):
    """Ouvre un fichier de log et une connexion ; les deux sont fermés quoi qu'il arrive."""
    with ExitStack() as stack:
        log = stack.enter_context(open(chemin_log, "a", encoding="utf-8"))
        conn = stack.enter_context(ConnectionManager(service))
        log.write(f"[{datetime.now()}] Tâche effectuée sur {conn.service_name}\n")
        if erreur:
            raise RuntimeError("Erreur de traitement")


if __name__ == "__main__":
    executer_tache("log.txt", "Serveur X")

    try:
        executer_tache("log.txt", "Base Y", erreur=True)
    except RuntimeError as e:
        print("Exception propagée :", e)