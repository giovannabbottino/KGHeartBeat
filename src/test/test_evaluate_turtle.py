"""Local unit tests for the standalone five-dimension Turtle adapter."""

import importlib.util
import unittest
from pathlib import Path


ADAPTER_PATH = Path(__file__).resolve().parents[1] / "evaluate_turtle.py"
SPEC = importlib.util.spec_from_file_location("evaluate_turtle_adapter", ADAPTER_PATH)
ADAPTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ADAPTER)


class EvaluateTurtleTests(unittest.TestCase):
    def test_score_is_the_mean_of_five_dimensions(self):
        result = ADAPTER.evaluate('''
            @prefix ex: <https://example.org/> .
            @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
            ex:a rdfs:label "Alice"@en ; ex:knows ex:b .
            ex:b rdfs:label "Bob"@en .
        ''')

        self.assertEqual(result["dimension_scores"], {
            "accuracy": 1.0,
            "consistency": 0.5,
            "conciseness": 1.0,
            "understandability": 1.0,
            "interpretability": 1.0,
        })
        self.assertEqual(result["normalized_score"], 0.9)
        self.assertEqual(result["score"], 90.0)
        self.assertEqual(result["score_scale"], "0-100")

    def test_remaining_formulas_keep_annotation_and_blank_node_penalties(self):
        result = ADAPTER.evaluate('''
            @prefix ex: <https://example.org/> .
            @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
            ex:a rdfs:label " Alice " ;
                 ex:knows [ rdfs:label "" ], ex:b .
        ''')

        self.assertEqual(result["dimension_scores"], {
            "accuracy": 0.5,
            "consistency": 0.5,
            "conciseness": 1.0,
            "understandability": 0.666667,
            "interpretability": 0.666667,
        })
        self.assertEqual(result["normalized_score"], 0.666667)
        self.assertEqual(result["score"], 66.667)

    def test_excluded_metadata_fields_are_absent_and_title_labels_remain(self):
        result = ADAPTER.evaluate('''
            @prefix ex: <https://example.org/> .
            @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
            @prefix owl: <http://www.w3.org/2002/07/owl#> .
            @prefix dc: <http://purl.org/dc/elements/1.1/> .
            @prefix dct: <http://purl.org/dc/terms/> .
            ex:a dc:title "Title"@en ;
                 owl:sameAs ex:b ; rdfs:seeAlso ex:c ;
                 dct:license ex:license ; dc:rights "Copyright" .
            ex:b dct:title "Titulo"@pt .
        ''')

        self.assertTrue({"interlinking", "licensing"} <= set(result["not_evaluated"]))
        self.assertTrue({"interlinking", "licensing"}.isdisjoint(result["dimension_scores"]))
        self.assertTrue({"same_as_links", "external_links", "licenses"}.isdisjoint(result["metrics"]))
        self.assertEqual(result["metrics"]["number_of_labels_or_comments"], 2)
        self.assertEqual(result["metrics"]["languages"], ["en", "pt"])


if __name__ == "__main__":
    unittest.main()
