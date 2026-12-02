import tempfile
import unittest
import wave
from pathlib import Path
from phone import phone_timeline
from notification_audio import arrival_frames,write_track,settings

class AudioTests(unittest.TestCase):
    def test_arrivals_and_silent_override(self):
        events,_=phone_timeline({"actions":[{"type":"wait","seconds":.51},{"type":"burst","interval":.5,"notifications":[{},{"sound":False},{}]}]})
        self.assertEqual(arrival_frames(events,30,100),[16,46])
        self.assertEqual(arrival_frames(events,30,30),[16])
    def test_wav(self):
        events,_=phone_timeline({"actions":[{"type":"wait","seconds":.5},{"type":"notification"}]})
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"audio.wav"
            self.assertTrue(write_track({"notification_audio":True},events,30,60,path,"ffmpeg"))
            with wave.open(str(path),"rb") as w:
                self.assertEqual(w.getnframes(),96000)
                self.assertEqual(w.readframes(24000),bytes(48000))
                self.assertTrue(any(w.readframes(1000)))
    def test_disabled(self):
        self.assertFalse(settings({})[0])
