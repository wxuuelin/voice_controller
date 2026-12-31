import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from std_msgs.msg import String, Bool
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
import math
import re  # 正则表达式模块
from . import Respeaker
from . import stt
from . import tts
from .config_loader import load_config

class VoiceNode(Node):
  def __init__(self):
    super().__init__('voice_node')
    self.cfg = load_config()
    self.commands = self.cfg['commands']
    qos = QoSProfile(reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            history=HistoryPolicy.KEEP_LAST,
            depth=1)
    self.state_pub = self.create_publisher(Bool, '/is_dog', qos)
    self.cmd_pub = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
    self.text_pub = self.create_publisher(String, '/speech_text', 10)
    self.llm_sub = self.create_subscription(String, '/llm_response', self.on_llm_tts, 10)
    self.pose_sub = self.create_subscription(Pose, "/turtle1/pose", self.on_pose, 10)
    self.target_angle = 0
    self.current_angle = 0
    self.awake_reply = False
    self.is_dog = True
    try:
      self.stt = stt.Stt()
      self.tts = tts.Tts()
      self.speaker = Respeaker.ReSpeaker()
    except Exception as e:
      self.get_logger().error(f'ERROR: {e}')
    self.get_logger().info('VoiceNode 已启动...')

  def on_pose(self, msg):
    err = math.atan2(math.sin(self.target_angle - msg.theta),
                    math.cos(self.target_angle - msg.theta))
    cmd = Twist()
    self.current_angle = msg.theta
    if abs(err) > 0.01:
      cmd.angular.z = 2.0 * err
      self.cmd_pub.publish(cmd)

  def on_llm_tts(self, msg):
    # 去掉颜文字和表情
    text = msg.data.strip()
    text = re.sub(r'[\U0001F000-\U0001FAFF\U00002600-\U000027BF\u2728\u2764\u2705\u274c]', '', text)
    text = re.sub(r'[～~✨😊🐶""“”]', '', text)
    if self.is_dog:
      if text == '开心':
        self.tts.bark("比熊犬兴奋.wav")
      elif text == '生气':
        self.tts.bark("比熊犬生气.wav")
      elif text == '焦虑':
        self.tts.bark("比熊犬撒娇.wav")
      elif text == '难过':
        self.tts.bark("比熊犬难过.wav")
      elif text == '警觉':
        self.tts.bark("比熊犬警觉.wav")
      else:
        self.tts.bark("比熊犬友好.wav")
    else:
      self.tts.speak(text)

  def is_command(self, text):
    for action, keywords in self.commands.items():
      if any(k in text for k in keywords):
        return action
    return None

  def execute_command(self, text):
    text = text.replace(' ', '').replace('，', '').replace('。', '')
    self.get_logger().info(f'识别文本: {text}')
    twist = Twist()
    self.stt.kws.reset_wake_time()
    action = self.is_command(text)
    if action == '前进':
      twist.linear.x = 1.0
      self.cmd_pub.publish(twist)
      self.get_logger().info('执行: 前进')
      self.tts.bark("比熊犬友好.wav")
    elif action == '后退':
      twist.linear.x = -1.0
      self.cmd_pub.publish(twist)
      self.get_logger().info('执行: 后退')
      self.tts.bark("比熊犬友好.wav")
    elif action == '停止':
      self.cmd_pub.publish(Twist())
      self.get_logger().info('执行: 停止')
      self.tts.bark("比熊犬友好.wav")
    elif action == '左转':
      deg = self.stt.parse_cn_number(text) or 90
      self.target_angle += math.radians(deg)
      self.get_logger().info(f'执行: 左转{deg}度, 目标角:{math.degrees(self.target_angle)}')
      self.tts.bark("比熊犬友好.wav")
    elif action == '右转':
      deg = self.stt.parse_cn_number(text) or 90
      self.target_angle -= math.radians(deg)
      self.get_logger().info(f'目标角:{math.degrees(self.target_angle)}')
      self.tts.bark("比熊犬友好.wav")
    elif action == '面向我':
      deg = self.speaker.get_doa()
      self.target_angle = math.radians(deg)
      self.get_logger().info(f'目标角:{math.degrees(self.target_angle)}')
      self.tts.bark("比熊犬友好.wav")
    elif action == '说人话':
      self.get_logger().info('执行: 说话')
      self.tts.speak('好的，我在')
      self.is_dog = False
      self.state_pub.publish(Bool(data=self.is_dog))
    elif action == '变小狗':
      self.get_logger().info('执行: 变回小狗')
      self.tts.bark("比熊犬友好.wav")
      self.is_dog = True
      self.state_pub.publish(Bool(data=self.is_dog))
    else:
      self.text_pub.publish(String(data=text))

  def loop(self):
    while rclpy.ok():
      if not self.stt.kws.get_kws_status():
        self.awake_reply = False
        rclpy.spin_once(self, timeout_sec=0.1)
        continue
      if not self.awake_reply:
        self.tts.bark("比熊犬友好.wav")
        self.awake_reply = True
      text = self.stt.get_stt_text()
      if text:
        self.execute_command(text)
      rclpy.spin_once(self, timeout_sec=0.1)

def main(args=None):
  rclpy.init(args=args)
  node = VoiceNode()
  try:
    node.loop()
  except KeyboardInterrupt:
    pass
  finally:
    node.speaker.close()
    node.stt.close()
    node.destroy_node()
    if rclpy.ok():
      rclpy.shutdown()

if __name__ == '__main__':
  main()