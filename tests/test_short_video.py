import random
import unittest
from short_video import engagement, plan, compact, normalisation_jobs, decoder_command

class ShortVideoTests(unittest.TestCase):
    def settings(self):
        return dict(frames=900,fps=30,seed=2026,shuffle=True,most=.7,replay=.3,transition=9,like_probability=1,bookmark_probability=1)
    def test_counts(self):
        self.assertEqual(engagement({"likes":1000},random.Random(1),0),{"likes":1000,"comments":100,"bookmarks":200,"shares":50})
        self.assertEqual(engagement({"likes":0,"comments":0},random.Random(1))["likes"],0)
    def test_explicit_skip_and_target(self):
        clips=[dict(id=0,scroll="random",duration=3),dict(id=1,scroll="immediate",duration=3)]
        visits=plan(clips,self.settings())
        self.assertEqual(sum(v["frames"] for v in visits),900)
        self.assertTrue(all((v["behaviour"]=="immediate")== (v["clip"]["id"]==1) for v in visits))
        self.assertEqual(visits,plan(clips,self.settings()))
    def test_interactions_persist(self):
        visits=plan([dict(id=0,scroll="replay",duration=3)],self.settings())
        self.assertIsNotNone(visits[0]["like_at"])
        self.assertTrue(visits[1]["liked"])
        self.assertTrue(visits[1]["saved"])
        self.assertIsNone(visits[1]["like_at"])
    def test_format(self):
        self.assertEqual(compact(1200),"1.2K")
        self.assertEqual(compact(1000000),"1M")

    def test_normalisation_only_used_frames(self):
        clip = dict(id=0,duration=10)
        other = dict(id=1,duration=2)
        jobs = normalisation_jobs([dict(clip=clip,frames=15),dict(clip=clip,frames=45),dict(clip=other,frames=90)],30)
        self.assertEqual(jobs, [(clip,45),(other,60)])

    def test_decoder_frame_limit(self):
        cmd = decoder_command("ffmpeg", "clip.mp4", 42)
        self.assertEqual(cmd[cmd.index("-frames:v")+1], "42")
        self.assertEqual(cmd[cmd.index("-stream_loop")+1], "-1")
        self.assertEqual(cmd[-1], "-")
