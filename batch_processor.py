import csv
from contextlib import ExitStack
from datetime import datetime


class BatchError(Exception):
    """Erreur de lecture ou d'écriture pendant le traitement par lots."""


class BatchProcessor:
    """Lit un CSV d'opérations et journalise le traitement dans un fichier.

    Les deux fichiers sont fermés à la sortie du bloc `with`, même en cas
    d'exception.
    """

    def __init__(self, chemin_csv, chemin_journal="journal.log", delimiteur=";"):
        self.chemin_csv = chemin_csv
        self.chemin_journal = chemin_journal
        self.delimiteur = delimiteur
        self.lignes_traitees = 0
        self._pile = None
        self._csv = None
        self._journal = None

    def __enter__(self):
        pile = ExitStack()
        self._pile = pile
        try:
            try:
                self._csv = pile.enter_context(
                    open(self.chemin_csv, newline="", encoding="utf-8")
                )
            except OSError as e:
                raise BatchError(f"Impossible de lire '{self.chemin_csv}' : {e}") from e

            try:
                self._journal = pile.enter_context(
                    open(self.chemin_journal, "a", encoding="utf-8")
                )
            except OSError as e:
                raise BatchError(
                    f"Impossible d'ouvrir le journal '{self.chemin_journal}' : {e}"
                ) from e

            self._journaliser("Début du lot")
        except BaseException:
            # __exit__ n'est pas appelé si __enter__ échoue : on ferme nous-mêmes
            pile.close()
            raise
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is None:
                self._journaliser(
                    f"Fin du lot : {self.lignes_traitees} ligne(s) traitée(s)"
                )
            else:
                try:
                    self._journaliser(
                        f"Lot interrompu : {exc_type.__name__} - {exc_val}"
                    )
                except BatchError:
                    pass  # on ne masque pas l'exception d'origine
        finally:
            self._pile.close()  # ferme les deux fichiers dans tous les cas
        return False  # l'exception éventuelle continue de se propager

    def _journaliser(self, message):
        try:
            self._journal.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}\n")
            self._journal.flush()
        except (OSError, ValueError) as e:
            raise BatchError(
                f"Écriture impossible dans '{self.chemin_journal}' : {e}"
            ) from e

    @staticmethod
    def _operation_par_defaut(ligne):
        nom = ligne[0].strip()
        arguments = [c.strip() for c in ligne[1:]]
        print(f"  -> opération '{nom}' avec arguments {arguments}")
        return nom.upper()

    def traiter(self, operation=None):
        """Traite chaque ligne du CSV et renvoie la liste des résultats."""
        if operation is None:
            operation = self._operation_par_defaut

        resultats = []
        try:
            lecteur = csv.reader(self._csv, delimiter=self.delimiteur)
            for numero, ligne in enumerate(lecteur, start=1):
                if not any(c.strip() for c in ligne):
                    continue  # ligne vide ignorée
                self._journaliser(f"Début traitement ligne {numero} : {ligne}")
                resultats.append(operation(ligne))
                self.lignes_traitees += 1
                self._journaliser(f"Fin traitement ligne {numero}")
        except csv.Error as e:
            raise BatchError(f"Fichier CSV invalide : {e}") from e
        except (OSError, UnicodeDecodeError) as e:
            raise BatchError(f"Erreur de lecture de '{self.chemin_csv}' : {e}") from e
        return resultats


if __name__ == "__main__":
    try:
        with BatchProcessor("operations.csv") as lot:
            lot.traiter()
    except BatchError as e:
        print("Erreur :", e)