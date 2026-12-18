import os
import paho.mqtt.client as mqtt
import time
import argparse
import json, random
from datetime import datetime, timezone

# Read options from the command line.
parser = argparse.ArgumentParser(description="Smart-city pole sensor node")
# Broker address (defaults to localhost).
parser.add_argument("--broker", default="localhost", help="MQTT broker address")
# Broker port.
parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
# Pole ID, used in the topic and client ID.
parser.add_argument("--pole-id", default="pole_01", help="Unique ID of this pole")
# How often the client checks in with the broker.
parser.add_argument("--keepalive", type=int, default=5, help="Keepalive in seconds")
# argparse maps --pole-id to args.pole_id.
args = parser.parse_args()

BROKER = args.broker
PORT = args.port
POLE_ID = args.pole_id
KEEPALIVE = args.keepalive
TOPIC = f"smartcity/poles/{POLE_ID}/telemetry"
# Topic used by the central controller to send lighting commands.
COMMAND_TOPIC = f"smartcity/poles/{POLE_ID}/command"
# Topic used for node health status and LWT (Part 3).
STATUS_TOPIC = f"smartcity/poles/{POLE_ID}/status"

# Called by the client when it connects to the broker.
def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected, reason code: {reason_code} (PID: {os.getpid()})")
    if reason_code == 0:
        # Subscribe to our dedicated lighting command topic (QoS 1).
        client.subscribe(COMMAND_TOPIC, qos=1)
        print(f"Subscribed to {COMMAND_TOPIC} (QoS 1)")
        # Announce node is ONLINE with QoS 1 and retain=True (Part 3).
        client.publish(STATUS_TOPIC, payload="ONLINE", qos=1, retain=True)
        print(f"Published 'ONLINE' to {STATUS_TOPIC} (QoS 1, retained)")

# Keeps the last command so we only log real state transitions.
last_command = {"value": None}

# Called when a lighting command arrives from the central controller.
def on_command(client, userdata, message):
    command = message.payload.decode("utf-8", errors="replace").strip()
    previous = last_command["value"]
    if command == previous:
        return
    last_command["value"] = command
    retained = " (retained)" if message.retain else ""
    print(
        f"[{datetime.now():%H:%M:%S}] LIGHTING TRANSITION: "
        f"{previous or 'INITIAL'} -> {command}{retained} "
        f"topic={message.topic}"
    )

# Generate one set of sample readings.
def make_payload():
    return {
        "pole_id": POLE_ID,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ambient_lux": random.randint(100, 700),
        "motion_detected": random.random() < 0.5,
        "temperature_c": round(random.uniform(15, 35), 1),
    }

# Set up an MQTT client for this pole.
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                     client_id=f"sensor_{POLE_ID}")
# Register the connection callback and the lighting command handler.
client.on_connect = on_connect
client.on_message = on_command
# Configure Last Will and Testament (LWT) before connecting (Part 3).
client.will_set(STATUS_TOPIC, payload="OFFLINE", qos=1, retain=True)

# Connect to the broker.
client.connect(BROKER, PORT, keepalive=KEEPALIVE)
# Keep MQTT traffic running in the background while we publish.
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