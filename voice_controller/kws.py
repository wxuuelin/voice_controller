'''
 * @Author: Xuelin.Wu
 * @Date: 2026-12-29 19:27:06
 * @LastEditors: Xuelin.Wu
 * @LastEditTime: 2026-12-29 19:27:06
'''
import sounddevice as sd
import sherpa_onnx 
import time
import numpy as np
from .config_loader import load_config

class Kws:
  def __init__(self):
    self.cfg = load_config()
    self.wake_timeout_sec = self.cfg['kws']['wake_timeout_sec']
    self.kws_model_dir = self.cfg['kws']['kws_model_dir']
    self.kws_threshold = self.cfg['kws']['kws_threshold']
    self.sample_rate = self.cfg['XVF3800']['sample_rate']
    self.kws =  sherpa_onnx.KeywordSpotter(
      tokens=f"{self.kws_model_dir}/tokens.txt",
      encoder=f"{self.kws_model_dir}/encoder-epoch-12-avg-2-chunk-16-left-64.onnx",
      decoder=f"{self.kws_model_dir}/decoder-epoch-12-avg-2-chunk-16-left-64.onnx",
      joiner=f"{self.kws_model_dir}/joiner-epoch-12-avg-2-chunk-16-left-64.onnx",
      keywords_file=f"{self.kws_model_dir}/keywords.txt",
      keywords_threshold=self.kws_threshold, # 灵敏度，越低越容易唤醒
      num_threads=1,
      )
    self.kws_stream = self.kws.create_stream()
    self.awake = False
    self.wake_time = 0.0

  def get_kws_status(self) -> bool:
    return self.awake

  def reset_wake_time(self):
    self.wake_time = time.time()

  def check_wake_timeout(self):
    if self.awake and time.time()-self.wake_time > self.wake_timeout_sec:
      self.awake = False
      print(f'唤醒超时，回到监听状态', flush=True)

  def run(self, audio : np.ndarray):
    self.kws_stream.accept_waveform(self.sample_rate, audio)
    while self.kws.is_ready(self.kws_stream): # 判断流有无攒足够的解码帧
      self.kws.decode_stream(self.kws_stream) # 对帧解码，并消耗解码帧
      result = self.kws.get_result(self.kws_stream) # 不匹配返回"",匹配返回KW名
      if result:
        self.awake = True
        self.wake_time = time.time()
        print(f'我在，准备执行指令！', flush=True)
        self.kws.reset_stream(self.kws_stream)
        break
