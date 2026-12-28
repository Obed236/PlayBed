"""Banque du Quiz Express (data/quiz.json) : équilibre et tirage.

Le Quiz Express tire 10 questions au hasard dans cette banque
(core.load_quiz_questions, surchargée par l'administration qui ne
conserve que question/options/answer). Ces tests vérifient le format
consommé par le jeu, l'équilibre des catégories et des niveaux, et la
diversité effective d'une partie de 10 questions.
"""
import collections
import json
import pathlib
import random
import statistics
import unicodedata
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
BANK = ROOT / "data" / "quiz.json"

CATEGORIES = {
    "Géographie", "Histoire", "Sciences et nature", "Sport",
    "Arts et cinéma", "Musique", "Littérature", "Vie quotidienne",
    "Informatique",
}
NIVEAUX = {"facile", "moyen", "difficile"}


def _norm(text):
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


class QuizQuestionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = json.loads(BANK.read_text(encoding="utf-8"))

    def test_format_consomme_par_le_jeu(self):
        # Même nombre d'entrées qu'avant le rééquilibrage : les
        # surcharges d'administration, indexées par position, restent
        # alignées sur la banque.
        self.assertEqual(len(self.questions), 117)
        for item in self.questions:
            self.assertTrue(item["question"].strip())
            self.assertEqual(len(item["options"]), 4)
            self.assertEqual(len(set(item["options"])), 4)
            self.assertEqual(item["options"].count(item["answer"]), 1)
            self.assertIn(item["categorie"], CATEGORIES)
            self.assertIn(item["niveau"], NIVEAUX)

    def test_aucun_doublon(self):
        normalized = [_norm(item["question"]) for item in self.questions]
        self.assertEqual(len(set(normalized)), len(normalized))

    def test_categories_equilibrees(self):
        counts = collections.Counter(
            item["categorie"] for item in self.questions)
        self.assertEqual(set(counts), CATEGORIES)
        # 13 questions par catégorie : l'informatique pèse 1/9 de la
        # banque, comme chaque autre thème de culture générale.
        self.assertEqual(set(counts.values()), {13})

    def test_niveaux_varies(self):
        counts = collections.Counter(
            item["niveau"] for item in self.questions)
        self.assertEqual(counts["facile"], 45)
        self.assertEqual(counts["moyen"], 45)
        self.assertEqual(counts["difficile"], 27)
        for categorie in CATEGORIES:
            niveaux = {item["niveau"] for item in self.questions
                       if item["categorie"] == categorie}
            self.assertEqual(niveaux, NIVEAUX, categorie)

    def test_positions_de_la_bonne_reponse(self):
        positions = collections.Counter(
            item["options"].index(item["answer"])
            for item in self.questions)
        for position in range(4):
            self.assertGreaterEqual(positions[position], 25)
            self.assertLessEqual(positions[position], 35)

    def test_diversite_effective_d_une_partie(self):
        # Même tirage que le jeu : 10 questions sans remise.
        rng = random.Random(20261228)
        categories_par_partie = []
        informatique_par_partie = []
        for _ in range(2000):
            partie = rng.sample(self.questions, 10)
            categories_par_partie.append(
                len({item["categorie"] for item in partie}))
            informatique_par_partie.append(sum(
                item["categorie"] == "Informatique" for item in partie))
        # Une partie couvre en moyenne plus de 6 catégories sur 9,
        # et presque toujours au moins 5.
        self.assertGreaterEqual(statistics.mean(categories_par_partie), 6.0)
        part_cinq_et_plus = sum(
            c >= 5 for c in categories_par_partie) / len(categories_par_partie)
        self.assertGreaterEqual(part_cinq_et_plus, 0.95)
        # L'informatique reste une question sur dix en moyenne.
        self.assertLessEqual(statistics.mean(informatique_par_partie), 1.3)


if __name__ == "__main__":
    unittest.main()
