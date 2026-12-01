import unittest
from conversation import build_timeline, dimensions
from document import document_timeline

class DocumentTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(dimensions({"mode":"document"}),(1500,958))
        self.assertEqual(dimensions({}),(958,1500))
    def test_typing_and_rewrite(self):
        c={"mode":"document","simulate_mistakes":False,"actions":[
            {"type":"type","text":"Hi 👋"},
            {"type":"pause","seconds":5},
            {"type":"rewrite","count":1,"text":"there"}]}
        events,duration=build_timeline(c)
        self.assertEqual(events[-1][1]["text"],"Hi there")
        self.assertTrue(any(s["selection"]==1 for t,s in events))
        self.assertEqual((events,duration),build_timeline(c))
        self.assertEqual(sorted(t for t,s in events),[t for t,s in events])
    def test_mistakes_corrected(self):
        events,_=document_timeline({"content":"Hello","mistake_probability":1})
        self.assertEqual(events[-1][1]["text"],"Hello")
        self.assertTrue(any(s["key"]=="delete" for t,s in events))
    def test_invalid_rewrite(self):
        with self.assertRaises(ValueError):
            document_timeline({"actions":[{"type":"rewrite","count":1,"text":"x"}]})
    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            build_timeline({"mode":"unknown"})
