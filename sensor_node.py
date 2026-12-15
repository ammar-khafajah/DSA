import paho.mqtt.client as mqtt
import time
import argparse
import json, random
from datetime import datetime, timezone
parser = argparse.ArgumentParser(description="Smart-city pole sensor node")
parser.add_argument("--broker", default="localhost", help="MQTT broker address")
parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
parser.add_argument("--pole-id", default="pole_01", help="Unique ID of this pole")
parser.add_argument("--keepalive", type=int, default=5, help="Keepalive in seconds")
args = parser.parse_args()
BROKER = args.broker
PORT = args.port
POLE_ID = args.pole_id          # argparse turns --pole-id into pole_id
KEEPALIVE = args.keepalive
TOPIC = f"smartcity/poles/{POLE_ID}/telemetry"
def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected, reason code: {reason_code}")
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
client_id=f"sensor_{POLE_ID}")
client.on_connect = on_connect
client.connect(BROKER, PORT, keepalive=KEEPALIVE)
client.loop_start()
def make_payload():
    return {
            "pole_id": POLE_ID,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ambient_lux": random.randint(100, 700),
            "motion_detected": random.random() < 0.5,
            "temperature_c": round(random.uniform(15, 35), 1),
            }
try:
    while True:
        payload = make_payload()
        client.publish(TOPIC, json.dumps(payload), qos=1)
        print(f"[{datetime.now():%H:%M:%S}] Sent: {json.dumps(payload)}")
        time.sleep(2)
except KeyboardInterrupt:
    client.loop_stop()
    client.disconnect()