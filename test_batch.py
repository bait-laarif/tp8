import os
import tempfile
import unittest

from batch_processor import BatchProcessor, BatchError


class TestBatchProcessor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.journal = os.path.join(self.tmp.name, "journal.log")

    def creer_csv(self, contenu):
        chemin = os.path.join(self.tmp.name, "operations.csv")
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(contenu)
        return chemin

    def lire_journal(self):
        with open(self.journal, encoding="utf-8") as f:
            return f.read()

    def silencieuse(self, ligne):
        return ligne[0].upper()

    def test_traitement_complet(self):
        chemin = self.creer_csv("addition;2;3\nmultiplication;4;5\n")
        with BatchProcessor(chemin, self.journal) as lot:
            resultats = lot.traiter(self.silencieuse)
        self.assertEqual(resultats, ["ADDITION", "MULTIPLICATION"])
        journal = self.lire_journal()
        self.assertIn("Début du lot", journal)
        self.assertIn("Début traitement ligne 1", journal)
        self.assertIn("Fin traitement ligne 2", journal)
        self.assertIn("Fin du lot : 2 ligne(s) traitée(s)", journal)

    def test_lignes_vides_ignorees(self):
        chemin = self.creer_csv("a;1\n\n   \nb;2\n")
        with BatchProcessor(chemin, self.journal) as lot:
            resultats = lot.traiter(self.silencieuse)
        self.assertEqual(resultats, ["A", "B"])

    def test_fichiers_fermes_apres_le_with(self):
        chemin = self.creer_csv("a;1\n")
        lot = BatchProcessor(chemin, self.journal)
        with lot:
            lot.traiter(self.silencieuse)
            self.assertFalse(lot._csv.closed)
            self.assertFalse(lot._journal.closed)
        self.assertTrue(lot._csv.closed)
        self.assertTrue(lot._journal.closed)

    def test_fichiers_fermes_apres_exception_dans_le_bloc(self):
        chemin = self.creer_csv("a;1\n")
        lot = BatchProcessor(chemin, self.journal)
        with self.assertRaises(ValueError):
            with lot:
                raise ValueError("boom")
        self.assertTrue(lot._csv.closed)
        self.assertTrue(lot._journal.closed)
        self.assertIn("Lot interrompu : ValueError", self.lire_journal())

    def test_erreur_dans_une_operation(self):
        chemin = self.creer_csv("a;1\nb;2\n")

        def mauvaise(ligne):
            raise ValueError("opération impossible")

        lot = BatchProcessor(chemin, self.journal)
        with self.assertRaises(ValueError):
            with lot:
                lot.traiter(mauvaise)
        self.assertTrue(lot._csv.closed)
        self.assertTrue(lot._journal.closed)
        self.assertIn("opération impossible", self.lire_journal())

    def test_csv_absent(self):
        lot = BatchProcessor(os.path.join(self.tmp.name, "absent.csv"), self.journal)
        with self.assertRaises(BatchError):
            with lot:
                pass
        self.assertFalse(os.path.exists(self.journal))

    def test_journal_impossible_a_ouvrir_ferme_le_csv(self):
        chemin = self.creer_csv("a;1\n")
        # un dossier n'est pas un fichier : l'ouverture du journal échoue
        lot = BatchProcessor(chemin, self.tmp.name)
        with self.assertRaises(BatchError):
            with lot:
                pass
        self.assertTrue(lot._csv.closed)


if __name__ == "__main__":
    unittest.main()