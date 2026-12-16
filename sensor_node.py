import paho.mqtt.client as mqtt
import time
import argparse
import json, random
from datetime import datetime, timezone
#Create the parser that reads options typed in the terminal
parser = argparse.ArgumentParser(description="Smart-city pole sensor node") 
# set the Broker address (default: localhost)
parser.add_argument("--broker", default="localhost", help="MQTT broker address")
#set the broker port (default: 1883)
parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
#set ID of this pole, used in the topic and client ID (default: pole_01)
parser.add_argument("--pole-id", default="pole_01", help="Unique ID of this pole")
# Keepalive in seconds: a small value lets the broker detect a dead client faster
parser.add_argument("--keepalive", type=int, default=5, help="Keepalive in seconds")
# Read the values typed by the user and store them in args
args = parser.parse_args()
BROKER = args.broker
PORT = args.port
POLE_ID = args.pole_id          # argparse turns --pole-id into pole_id
KEEPALIVE = args.keepalive
TOPIC = f"smartcity/poles/{POLE_ID}/telemetry"

#This function runs automatically when the client connects to the broker, and it prints whether the connection worked.It prints Connected, reason code: Success in the terminal once the sensor connects to the broker, so you know the connection worked
def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected, reason code: {reason_code}")

#This function creates one fake sensor reading each time it is called and returns it as a Python dictionary. The main loop converts it to JSON with json.dumps and publishes it.
def make_payload():
    return {
            "pole_id": POLE_ID,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ambient_lux": random.randint(100, 700),
            "motion_detected": random.random() < 0.5,
            "temperature_c": round(random.uniform(15, 35), 1),
            }

#This line creates the MQTT client object that connects to the broker and publishes and receives messages.
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                     client_id=f"sensor_{POLE_ID}")
#registers your on_connect function on the client, so paho calls it automatically when the connection to the broker is made
client.on_connect = on_connect
#connects the client to the broker.
client.connect(BROKER, PORT, keepalive=KEEPALIVE)
#This line starts a background thread that handles all the MQTT network traffic for the client
# The thread does three jobs:
# Sends the keepalive pings, so the broker knows the pole is alive.
# Receives incoming messages and calls the callbacks (such as on_connect).
# Reconnects automatically if the connection drops.
client.loop_start()

try:
    while True:
        payload = make_payload()
        client.publish(TOPIC, json.dumps(payload), qos=1)
        print(f"[{datetime.now():%H:%M:%S}] Sent: {json.dumps(payload)}")
        time.sleep(2)
except KeyboardInterrupt:
    client.loop_stop()
    client.disconnect()