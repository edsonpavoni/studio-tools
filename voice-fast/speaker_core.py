"""voice-fast: the Oracle voice, streamed. Same model (Qwen3-TTS 0.6B bf16, mlx-audio 0.4.1 in Voicebox's venv, read-only),
same full 30 s reference + its exact transcript from Voicebox's database. Three fixes over Voicebox's call (research 2026-11-10):
model loaded once and kept warm, reference loaded once, stream=True (0.32 s chunks), speaker embedding cast to bf16."""
import os, sqlite3
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import mlx.core as mx
from mlx_audio.tts import load
from mlx_audio.utils import load_audio

DATA = os.path.expanduser("~/Library/Application Support/sh.voicebox.app")
MODEL = "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-bf16"
SR = 24000
MAX_S_PER_CHAR, MAX_EXTRA_S = 0.15, 2.0  # runaway cap: Voicebox's retry check is lost when streaming


def oracle_reference(profile="Oracle"):
    db = sqlite3.connect(f"file:{DATA}/voicebox.db?mode=ro", uri=True)
    row = db.execute("select s.audio_path, s.reference_text from profile_samples s join profiles p on p.id=s.profile_id "
                     "where p.name=?", (profile,)).fetchone()
    path = row[0] if os.path.isabs(row[0]) else os.path.join(DATA, row[0])
    return path, row[1]


class Speaker:
    def __init__(self):
        self.model = load(MODEL)
        orig = self.model.extract_speaker_embedding
        self.model.extract_speaker_embedding = lambda *a, **k: orig(*a, **k).astype(mx.bfloat16)
        path, self.ref_text = oracle_reference()
        self.ref = load_audio(path, sample_rate=SR)
        mx.eval(self.ref)
        for _ in self.chunks("Ready, honey."):  # warm-up
            pass

    def chunks(self, text):
        """Yield float32 numpy chunks of one sentence as soon as each is made."""
        cap = (len(text) * MAX_S_PER_CHAR + MAX_EXTRA_S) * SR
        n = 0
        for r in self.model.generate(text, ref_audio=self.ref, ref_text=self.ref_text, lang_code="english",
                                     stream=True, streaming_interval=0.32):
            a = r.audio
            mx.eval(a)
            a = np.array(a, dtype=np.float32)
            n += a.shape[0]
            yield a
            if n > cap:  # runaway speech: stop this sentence
                return
