from contextlib import contextmanager, ExitStack
from pathlib import Path


# Partie 1 : __enter__ / __exit__
class TempFileWriter:
    def __init__(self, chemin="temp.txt"):
        self.filepath = Path(chemin)

    def __enter__(self):
        self.f = self.filepath.open("w", encoding="utf-8")
        return self.f

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.f.close()
        self.filepath.unlink()
        return False  # l'exception éventuelle continue de se propager


# Partie 2 : contextlib.contextmanager
@contextmanager
def temp_file(chemin="temp.txt"):
    path = Path(chemin)
    f = path.open("w", encoding="utf-8")
    try:
        yield f
    finally:
        f.close()
        path.unlink()


# Partie 3 : ExitStack
def ecrire_plusieurs(chemins, texte="test\n"):
    with ExitStack() as stack:
        fichiers = [stack.enter_context(open(p, "w", encoding="utf-8")) for p in chemins]
        for f in fichiers:
            f.write(texte)


if __name__ == "__main__":
    with TempFileWriter() as f:
        f.write("Contenu temporaire\n")
        f.flush()
        print("Pendant le with :", Path("temp.txt").exists())
    print("Après le with :", Path("temp.txt").exists())

    with temp_file() as f:
        f.write("Autre test\n")
        f.flush()
        print("Pendant le with :", Path("temp.txt").exists())
    print("Après le with :", Path("temp.txt").exists())

    chemins = ["a.txt", "b.txt", "c.txt"]
    ecrire_plusieurs(chemins)
    print("Fichiers créés :", [p for p in chemins if Path(p).exists()])
    for p in chemins:
        Path(p).unlink()