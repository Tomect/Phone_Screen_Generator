import unittest
from phone import phone_timeline

class PhoneTests(unittest.TestCase):
    def test_burst(self):
        events,duration=phone_timeline({"mode":"lockscreen","dnd":True,"actions":[{"type":"burst","interval":.5,"notifications":[{"title":"A"},{"title":"B"}]}]})
        self.assertEqual(len(events[-1][1]["notifications"]),2)
        self.assertEqual(events[-1][1]["screen"],"lock")
        self.assertTrue(events[-1][1]["dnd"])
        self.assertAlmostEqual(duration,5.5)
    def test_notes(self):
        events,_=phone_timeline({"actions":[{"type":"unlock"},{"type":"open","app":"notes"},{"type":"type","text":"Hello"},{"type":"clear"},{"type":"home"},{"type":"lock"}]})
        self.assertTrue(any(s["selection"] for _,s in events))
        self.assertEqual(events[-1][1]["text"],"")
        self.assertEqual(events[-1][1]["screen"],"lock")
    def test_open_requires_home(self):
        with self.assertRaises(ValueError):
            phone_timeline({"actions":[{"type":"open","app":"notes"}]})
