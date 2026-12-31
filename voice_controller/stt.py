'''
 * @Author: Xuelin.Wu
 * @Date: 2026-12-29 19:27:06
 * @LastEditors: Xuelin.Wu
 * @LastEditTime: 2026-12-29 19:27:06
'''
import sounddevice as sd
import sherpa_onnx 
import numpy as np 
import queue, time, threading, re
from . import kws
from .config_loader import load_config

# 语音转文字+关键词唤醒
class Stt:
  def __init__(self):
    self.cfg = load_config()
    self.device_index = self.cfg['XVF3800']['device_index']
    self.sample_rate = self.cfg['XVF3800']['sample_rate']
    self.channel = self.cfg['XVF3800']['channels']
    self.stt_model_dir = self.cfg['stt']['stt_model_dir']
    self.silence_threshold = self.cfg['stt']['silence_threshold']
    self.min_speech_sec = self.cfg['stt']['min_speech_sec']
    self.max_speech_sec = self.cfg['stt']['max_speech_sec']
    self.silence_sec = self.cfg['stt']['silence_sec']
    self.kws = kws.Kws()
    self.recognizer = sherpa_onnx.OfflineRecognizer.from_zipformer_ctc(
      model=f"{self.stt_model_dir}/model.int8.onnx",
      tokens=f"{self.stt_model_dir}/tokens.txt",
      num_threads=2,
    )
    self.buffer = []
    self.audio_queue = queue.Queue(maxsize=8) # 识别队列
    self.text_queue = queue.Queue(maxsize=8) # 文字队列
    self.speech_start = False
    self.is_running =False
    # 转文字线程
    self.worker = threading.Thread(target=self._recognize_worker, daemon=True)
    self.worker.start()
    # 声音采集线程
    self.runner = threading.Thread(target=self._run, daemon=True)
    self.runner.start()

  def _cut_speech(self):
    if not self.buffer:
      return
    audio = np.concatenate(self.buffer)
    self.buffer.clear()
    self.speech_start = False
    if len(audio) / self.sample_rate < self.min_speech_sec:
      return
    try:
      self.audio_queue.put_nowait(audio)
    except queue.Full: # 队列满：丢掉旧句子
      try:
        self.audio_queue.get_nowait()
      except queue.Empty:
        pass
      try:
        self.audio_queue.put_nowait(audio)
      except queue.Full:
        pass

  def _recognize_worker(self):
    self.is_running = True
    while self.is_running:
      try:
        audio = self.audio_queue.get(timeout=0.2)
      except queue.Empty:
        continue
      if len(audio) / self.sample_rate < self.min_speech_sec:
        continue
      stream = self.recognizer.create_stream()
      stream.accept_waveform(self.sample_rate, audio)
      self.recognizer.decode_stream(stream)
      text = stream.result.text.strip()
      if text:
        try: 
          self.text_queue.put_nowait(text)
        except queue.Full:
            self.text_queue.get_nowait()
            self.text_queue.put_nowait(text)

  def _audio_cb(self, indata, frames, time_info, status):
    if status:
      print(f'Warn: {status}', flush = True)
    # indata 是 numpy array，shape=(frames, channels)
    mono = indata[:, 0].astype(np.float32) / 32768.0 # 取单声道并归一化
    # 未唤醒
    if not self.kws.get_kws_status():
      self.kws.run(mono) # (KWS模型)尝试唤醒
      return
    # 已唤醒
    rms = float(np.sqrt(np.mean(mono ** 2)))
    now = time.time()
    if rms > self.silence_threshold:
      self.speech_start = True
      self.last_speech_time = now
      self.buffer.append(mono.copy())
    elif self.speech_start:
      self.buffer.append(mono.copy())
      if now - self.last_speech_time > self.silence_sec:
        self._cut_speech()
    # 声音过长切断 frame/SAMPLE_RETE=0.1s
    if self.speech_start and len(self.buffer) * frames / self.sample_rate > self.max_speech_sec:
      self._cut_speech()

  def _cn_to_int(self, text): # 识别中文0-999的数字
    if not text:
      return None
    CN_DIGITS = {'零':0,'一':1,'二':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}
    CN_UNITS  = {'十':10,'百':100,'千':1000}
    total = current = 0
    last_unit = None
    saw_zero = False
    for ch in text:
      if ch == '零':
        saw_zero = True
        current = 0
      elif ch in CN_DIGITS:
        current = CN_DIGITS[ch]
      elif ch in CN_UNITS:
        unit = CN_UNITS[ch]
        if current == 0:
          current = 1
        total += current * unit
        last_unit = unit
        current = 0
        saw_zero = False
      else:
        break
    if current != 0 and last_unit == 100 and not saw_zero:
      total += current * 10
      current = 0
    return total + current

  def get_stt_text(self) -> str:
    # if not self.kws.get_kws_status():
    #  self.text_queue = queue.Queue(maxsize=8)
    try:
      text = self.text_queue.get_nowait()
    except queue.Empty:
      text = None
    finally:
      return text

  def _run(self):
    self.is_running = True
    with sd.InputStream(samplerate=self.sample_rate, blocksize=1600,
                        device=self.device_index, dtype='int16',
                        channels=self.channel, callback=self._audio_cb):
      while self.is_running:
        time.sleep(0.1)
        self.kws.check_wake_timeout()

  def parse_cn_number(self, text: str):
    m = re.search(r'(\d+(?:\.\d+)?)', text)
    if m: # 阿拉伯数字
      return float(m.group(1))
    m = re.search(r'[零一二两三四五六七八九十百千]+', text)
    if m: # 中文数字
      val = self._cn_to_int(m.group(0))
      if val is not None:
        return float(val)
    return None

  def close(self):
    self.is_running = False
    self.worker.join()
    self.runner.join()