import unittest, unittest.mock as mock, tempfile, pathlib, engine, voice
class Tests(unittest.TestCase):
    def test_artifacts(self):
        self.assertEqual(len(engine.SYMBOLS),84)
        self.assertEqual(len(engine.IDS),84)
        self.assertEqual(engine.MAP["Z"],"ʒ")
    def test_split(self):
        self.assertEqual(engine.chunks("سلام! خوبم."),["سلام!","خوبم."])
        self.assertTrue(all(len(x)<=120 for x in engine.chunks("سلام "*200)))
    def test_validation(self):
        for req in [{"text":""},{"text":"hello","model":"x"},{"text":"سلام","model":"studio","voice":"reference"},{"text":"سلام","speed":2}]:
            with self.assertRaises(ValueError):voice.generate(req)
    def test_save(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(voice,"generate",return_value=b"wave"):
            p=pathlib.Path(d)/"out.wav"
            self.assertEqual(voice.save({},p)["bytes"],4)
            with self.assertRaises(FileExistsError):voice.save({},p)
    def test_catalog(self):
        self.assertEqual(voice.catalog()["fast"]["voices"],["mana","parisa","maya"])
    def test_studio_builtin_and_consent(self):
        self.assertFalse(voice.catalog()["studio"]["reference_required"])
        self.assertIn("default", voice.catalog()["studio"]["voices"])
        for request in ({"reference":"private.wav"}, {"consent":True}, {"voice":"reference"}):
            with self.assertRaises(ValueError):
                voice.generate(dict(model="studio",text="سلام",**request))

    def test_preset_rejects_personal_wav(self):
        for preset in voice.PERSIAN_PRESETS:
            with self.assertRaises(ValueError):
                with voice.speaker_for("studio",preset,"private.wav"):
                    self.fail("A preset must not open a personal file")
        with voice.speaker_for("studio","default",None) as speaker:
            self.assertIsNone(speaker)

    def test_studio_reference_isolation(self):
        # Even failed custom requests must not carry a voice into the next call.
        runtime=engine.Studio.__new__(engine.Studio)
        runtime.builtin=object()
        runtime.model=mock.Mock()
        seen=[]
        def record(text, **kw):
            seen.append((runtime.model.conds,kw["audio_prompt_path"]))
            runtime.model.conds=object()
            raise RuntimeError("interrupted")
        runtime.model.generate.side_effect=record
        for ref in ("synthetic.wav",None):
            with self.assertRaisesRegex(RuntimeError,"interrupted"):
                runtime.synth("سلام",ref,1,0,.5)
            self.assertIs(runtime.model.conds,runtime.builtin)
        self.assertEqual(seen,[(runtime.builtin,"synthetic.wav"),(runtime.builtin,None)])

if __name__=="__main__":unittest.main()
