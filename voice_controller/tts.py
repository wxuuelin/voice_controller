'''
 * @Author: Xuelin.Wu
 * @Date: 2026-12-29 19:27:06
 * @LastEditors: Xuelin.Wu
 * @LastEditTime: 2026-12-29 19:27:06
'''
import sounddevice as sd
import soundfile as sf
import sherpa_onnx, threading
from .config_loader import load_config

class Tts:
  def __init__(self):
    self.cfg = load_config()
    self.tts_model_dir = self.cfg['tts']['tts_model_dir']
    self.vocoder_path = self.cfg['tts']['vocoder_path']
    self.sound_dir = self.cfg['tts']['sound_dir']
    self.device_index = self.cfg['XVF3800']['device_index']
    tts_config = sherpa_onnx.OfflineTtsConfig(
      model=sherpa_onnx.OfflineTtsModelConfig(
        matcha=sherpa_onnx.OfflineTtsMatchaModelConfig(
          acoustic_model=f"{self.tts_model_dir }/model-steps-3.onnx",
          vocoder=self.vocoder_path,
          tokens=f"{self.tts_model_dir }/tokens.txt",
          lexicon=f"{self.tts_model_dir }/lexicon.txt",
          data_dir=f"{self.tts_model_dir }/espeak-ng-data",
        ),
        num_threads=2,
      ),
    )
    self.tts = sherpa_onnx.OfflineTts(tts_config)
    self.speaking = False
    self.speak_lock = threading.Lock()

  def speak(self, text: str):
    threading.Thread(target=self._speak_worker, args=(text,), daemon=True).start()

  def _speak_worker(self, text):
    try:
      audio = self.tts.generate(text, sid=0, speed=1.0)
      if not audio.samples:
        print(f'TTS 生成空音频 {text}', flush=True)
        return
      with self.speak_lock:
        self.speaking = True
        try:
          sd.play(audio.samples, samplerate=audio.sample_rate,
                  device=self.device_index)
          sd.wait()
        finally:
          self.speaking = False
    except Exception as e:
      print(f'TTS 播放失败: {e}', flush=True)
      with self.speak_lock:
        self.speaking = False

  def bark(self, filename: str):
    threading.Thread(target=self._bark_worker, args=(filename,), daemon=True).start()

  def _bark_worker(self, filename):
    data, sr = sf.read(f'{self.sound_dir}/{filename}')
    with self.speak_lock:
      self.speaking = True
      try:
        sd.play(data, samplerate=sr, device=self.device_index)
        sd.wait()
      finally:
        self.speaking = False