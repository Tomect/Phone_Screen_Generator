import unittest
from conversation import timeline

class TimelineTests(unittest.TestCase):
    def config(self):
        return {"initial_delay": 0, "messages": [
            {"side":"other","text":"Hello","typing_seconds":2},
            {"side":"user","text":"Hi 👨‍👩‍👧‍👦 ❤️","typing_seconds":3},
            {"side":"other","text":"OK","typing_seconds":1}
        ]}

    def test_reply_delay(self):
        events, _ = timeline(self.config())
        incoming = next(t for t,s in events if len(s["messages"]) == 1)
        outgoing_start = next(t for t,s in events if s["draft"])
        self.assertGreaterEqual(outgoing_start-incoming, 5)

    def test_incoming_typing(self):
        events, _ = timeline(self.config())
        self.assertTrue(any(s["typing"] and not s["messages"] for t,s in events))
        self.assertEqual(next(t for t,s in events if s["messages"]), 2)

    def test_emoji_clusters(self):
        events, _ = timeline(self.config())
        drafts = [s["draft"] for t,s in events if s["draft"]]
        self.assertIn("Hi 👨‍👩‍👧‍👦", drafts)
        self.assertNotIn("Hi 👨", drafts)
        self.assertIn("Hi 👨‍👩‍👧‍👦 ❤️", drafts)

    def test_reject_short_delay(self):
        c = self.config()
        c["messages"][1]["delay"] = 4.99
        with self.assertRaises(ValueError):
            timeline(c)

    def test_deterministic_and_final_hold(self):
        c = self.config()
        events, duration = timeline(c)
        self.assertEqual((events,duration), timeline(c))
        self.assertEqual(len(events[-1][1]["messages"]), 3)
        self.assertAlmostEqual(duration-events[-1][0], 8)
        self.assertEqual(sorted(t for t,s in events), [t for t,s in events])

    def test_invalid_side(self):
        with self.assertRaises(ValueError):
            timeline({"messages":[{"side":"invalid","text":"Hi"}]})

if __name__ == "__main__":
    unittest.main()
