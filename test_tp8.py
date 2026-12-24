import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from exercice1 import TempFileWriter, temp_file, ecrire_plusieurs
from exercice2 import ConnectionManager, executer_tache


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def chemin(self, nom):
        return os.path.join(self.tmp.name, nom)


class TestFichierTemporaire(Base):
    def test_classe_cree_puis_supprime(self):
        chemin = self.chemin("temp.txt")
        with TempFileWriter(chemin) as f:
            f.write("x")
            self.assertTrue(os.path.exists(chemin))
        self.assertFalse(os.path.exists(chemin))

    def test_classe_supprime_meme_en_cas_d_erreur(self):
        chemin = self.chemin("temp.txt")
        with self.assertRaises(ValueError):
            with TempFileWriter(chemin):
                raise ValueError("boom")
        self.assertFalse(os.path.exists(chemin))

    def test_contextmanager(self):
        chemin = self.chemin("temp.txt")
        with temp_file(chemin) as f:
            f.write("x")
            self.assertTrue(os.path.exists(chemin))
        self.assertFalse(os.path.exists(chemin))

    def test_contextmanager_erreur(self):
        chemin = self.chemin("temp.txt")
        with self.assertRaises(ValueError):
            with temp_file(chemin):
                raise ValueError("boom")
        self.assertFalse(os.path.exists(chemin))

    def test_exitstack_ecrit_tous_les_fichiers(self):
        chemins = [self.chemin(n) for n in ("a.txt", "b.txt", "c.txt")]
        ecrire_plusieurs(chemins, "test\n")
        for c in chemins:
            with open(c, encoding="utf-8") as f:
                self.assertEqual(f.read(), "test\n")


class TestConnexion(Base):
    def test_connexion_et_deconnexion(self):
        conn = ConnectionManager("Serveur X")
        with redirect_stdout(io.StringIO()):
            with conn:
                self.assertTrue(conn.connecte)
        self.assertFalse(conn.connecte)

    def test_deconnexion_apres_erreur(self):
        conn = ConnectionManager("Base Y")
        sortie = io.StringIO()
        with redirect_stdout(sortie):
            with self.assertRaises(RuntimeError):
                with conn:
                    raise RuntimeError("boom")
        self.assertFalse(conn.connecte)
        self.assertIn("RuntimeError", sortie.getvalue())

    def test_tache_ecrit_dans_le_log(self):
        log = self.chemin("log.txt")
        with redirect_stdout(io.StringIO()):
            executer_tache(log, "Serveur X")
        with open(log, encoding="utf-8") as f:
            self.assertIn("Tâche effectuée sur Serveur X", f.read())

    def test_tache_en_erreur_ferme_tout_et_propage(self):
        log = self.chemin("log.txt")
        sortie = io.StringIO()
        with redirect_stdout(sortie):
            with self.assertRaises(RuntimeError):
                executer_tache(log, "Base Y", erreur=True)
        # le texte est lisible : le fichier a bien été fermé (donc vidé sur disque)
        with open(log, encoding="utf-8") as f:
            self.assertIn("Base Y", f.read())
        self.assertIn("Déconnexion de Base Y", sortie.getvalue())


if __name__ == "__main__":
    unittest.main()