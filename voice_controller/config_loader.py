'''
 * @Author: Xuelin.Wu
 * @Date: 2026-12-31 14:01:06
 * @LastEditors: Xuelin.Wu
 * @LastEditTime: 2026-12-31 14:02:15
'''
import yaml
from ament_index_python.packages import get_package_share_directory
import os

def load_config(path = None):
  if path is None:
    pkg_share = get_package_share_directory('voice_controller')
    path = os.path.join(
      # os.path.dirname(__file__)返回文件当前目录，嵌套一个返回文件的上级目录
      pkg_share, "config.yaml")
    with open(path, "r", encoding='utf-8') as f:
      cfg = yaml.safe_load(f)
    if cfg is None:
      raise ValueError(f'配置文件为空或格式错误: {path}')
    return cfg
