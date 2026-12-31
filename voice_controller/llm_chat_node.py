'''
 * @Author: Xuelin.Wu
 * @Date: 2026-12-29 19:27:06
 * @LastEditors: Xuelin.Wu
 * @LastEditTime: 2026-12-29 19:27:06
'''
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from std_msgs.msg import String, Bool
from std_msgs.msg import String, Bool
import requests
import json
from .config_loader import load_config

class LLMChatNode(Node):
    def __init__(self):
        super().__init__('llm_chat_node')
        self.cfg = load_config()
        self.ollama_url = self.cfg['llm']['ollama_url']
        self.model = self.cfg['llm']['model']
        self.system_prompt = self.cfg['llm']['system_prompt']
        self.emotion_prompt = self.cfg['llm']['emotion_prompt']
        self.num_predict = self.cfg['llm']['num_predict']
        self.sub = self.create_subscription(String, '/speech_text', self.on_speech, 10)
        qos = QoSProfile(reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            history=HistoryPolicy.KEEP_LAST,
            depth=1)
        self.state_sub = self.create_subscription(Bool, '/is_dog', self.on_state, qos)
        self.pub = self.create_publisher(String, '/llm_response', 10)
        self.history = []  # 保留最近几轮对话
        self.is_dog = True
        self.get_logger().info('LLM 对话节点已启动，监听 /speech_text ...')
        self._warm_up()

    def on_speech(self, msg):
        user_text = msg.data.strip()
        if not user_text:
            return
        self.get_logger().info(f'收到用户输入: {user_text}')
        if self.is_dog:
            reply = self._detect_emotion(user_text)
        else:
            reply = self._ask_ollama(user_text)
        if reply:
            self.get_logger().info(f'LLM 回复: {reply}')
            self.pub.publish(String(data=reply))

    def on_state(self, msg):
        self.is_dog = msg.data

    def _warm_up(self):
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": "hi"}],
            "stream": False,
            "think": False,
            "options": {
                "num_predict": 1,
            }
        }
        try:
            session = requests.Session()
            session.trust_env = False
            session.post(self.ollama_url, json=payload, timeout=(5, 120))
            self.get_logger().info('模型预热完成')
        except Exception as e:
            self.get_logger().warn(f'预热失败（不影响后续）:{e}')

    def _detect_emotion(self, user_text):
        messages = [{"role": "system", "content": self.emotion_prompt}, 
                    {"role": "user", "content": user_text}]
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0.0,
                "num_predict": 20,
            }
        }
        try:
            session = requests.Session()
            session.trust_env = False
            resp = session.post(self.ollama_url, json=payload, timeout=10)
            data = resp.json()
            reply  =data.get("message", {}).get("content", "").strip()
            if reply:
                return reply
        except Exception as e:
            self.get_logger().error(f"LLM调用失败: {e}")
            return None

    def _ask_ollama(self, user_text):
        # 维护最近 4 轮对话作为上下文
        self.history.append({"role": "user", "content": user_text})
        if len(self.history) > 8:
            self.history = self.history[-8:]
        messages = [{"role": "system", "content": self.system_prompt}] + self.history
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0.8,     # 回答温度，越低越重复死板
                "num_predict": self.num_predict,      # 越大，回答的话越长
                "presence_penalty": 1.5, # 减少重复
            }
        }
        try:
            # 用session把trust_env=Fasle跳过代理检查变量
            session = requests.Session()
            session.trust_env = False
            resp = session.post(self.ollama_url, json=payload, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            reply = data.get("message", {}).get("content", "").strip()
            if reply:
                self.history.append({"role": "assistant", "content": reply})
            return reply
        except requests.exceptions.ConnectionError:
            self.get_logger().error('无法连接 Ollama，请确认 ollama serve 已运行')
            return None
        except Exception as e:
            self.get_logger().error(f'LLM 调用失败: {e}')
            return None

def main(args=None):
    rclpy.init(args=args)
    node = LLMChatNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()