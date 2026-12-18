import argparse
import os
os.system("")
import json
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


TELEMETRY_TOPIC = "smartcity/poles/+/telemetry"
STATUS_TOPIC = "smartcity/poles/+/status"
REQUIRED_FIELDS = {"pole_id", "timestamp", "ambient_lux", "motion_detected", "temperature_c"}


def utc_now():
    return datetime.now(timezone.utc)


def format_timestamp(value):
    return utc_now().strftime("%H:%M:%S") if value is None else value


class PoleMonitor:
    def __init__(self, broker, port, keepalive, offline_timeout):
        self.broker = broker
        self.port = port
        self.keepalive = keepalive
        self.offline_timeout = offline_timeout
        self.last_seen = {}
        self.offline_poles = set()
        self.stop_event = threading.Event()

        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id="central_monitor",
        )
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_subscribe = self.on_subscribe
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            print(f"[{format_timestamp(None)}] Connected to MQTT broker {self.broker}:{self.port}")
            client.subscribe(TELEMETRY_TOPIC, qos=1)
            client.subscribe(STATUS_TOPIC, qos=1)
        else:
            print(f"[{format_timestamp(None)}] Connection failed: {reason_code}")

    def on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        if reason_code != 0:
            print(f"[{format_timestamp(None)}] Unexpected disconnection: {reason_code}")

    def on_subscribe(self, client, userdata, mid, reason_code_list, properties):
        print(f"[{format_timestamp(None)}] Subscriptions ready:")
        print(f"  - {TELEMETRY_TOPIC} (QoS 1)")
        print(f"  - {STATUS_TOPIC} (QoS 1)")

    def on_message(self, client, userdata, message):
        try:
            raw_text = message.payload.decode("utf-8").strip()
        except UnicodeDecodeError:
            print(f"[{format_timestamp(None)}] Invalid UTF-8 payload on {message.topic}")
            return

        # Part 3: Handle plain-text LWT/status messages ("ONLINE" / "OFFLINE")
        if message.topic.endswith("/status"):
            parts = message.topic.split("/")
            pole_id = parts[2] if len(parts) > 2 else "unknown"
            status = raw_text.upper()

            retained = " (retained)" if message.retain else ""
            if status == "OFFLINE":
                print(
                    f"\033[91m[{format_timestamp(None)}] [ALERT] CRITICAL: pole={pole_id} "
    f"is OFFLINE{retained} (topic={message.topic})\033[0m"
                )
                self.offline_poles.add(pole_id)
            elif status == "ONLINE":
                print(
                    f"[{format_timestamp(None)}] [INFO]  pole={pole_id} "
                    f"is ONLINE{retained} (topic={message.topic})"
                )
                self.last_seen[pole_id] = time.monotonic()
                self.offline_poles.discard(pole_id)
            else:
                print(
                    f"[{format_timestamp(None)}] STATUS  pole={pole_id} "
                    f"status={raw_text}{retained} topic={message.topic}"
                )
            return

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError:
            print(f"[{format_timestamp(None)}] Invalid JSON payload on {message.topic}")
            return

        missing = REQUIRED_FIELDS - payload.keys()
        if missing:
            print(
                f"[{format_timestamp(None)}] Invalid telemetry payload; "
                f"missing fields: {', '.join(sorted(missing))}"
            )
            return

        pole_id = str(payload["pole_id"])
        self.last_seen[pole_id] = time.monotonic()
        if pole_id in self.offline_poles:
            print(f"[{format_timestamp(None)}] ONLINE  pole={pole_id} resumed publishing")
            self.offline_poles.discard(pole_id)

        retained = " (retained)" if message.retain else ""
        print(
            f"[{format_timestamp(None)}] TELEMETRY pole={pole_id}{retained} "
            f"timestamp={payload['timestamp']} lux={payload['ambient_lux']} "
            f"motion={payload['motion_detected']} temperature={payload['temperature_c']}C"
        )

        # Closed-loop control: evaluate the lighting rule and command the pole.
        self.control_lighting(pole_id, payload["ambient_lux"], payload["motion_detected"])

    def control_lighting(self, pole_id, ambient_lux, motion_detected):
        """Apply the lighting rule and publish the command with retain=True."""
        if ambient_lux < 400 and motion_detected:
            command = "ON_100"
        elif ambient_lux < 400:
            command = "DIM_20"
        else:
            command = "OFF"

        topic = f"smartcity/poles/{pole_id}/command"
        # retain=True: a rebooting pole immediately receives its latest state.
        self.client.publish(topic, command, qos=1, retain=True)
        print(
            f"[{format_timestamp(None)}] COMMAND pole={pole_id} "
            f"lux={ambient_lux} motion={motion_detected} -> {command} "
            f"(topic={topic}, retain=True)"
        )

    def watch_offline_poles(self):
        while not self.stop_event.is_set():
            now = time.monotonic()
            for pole_id, last_seen in list(self.last_seen.items()):
                if now - last_seen > self.offline_timeout and pole_id not in self.offline_poles:
                    print(
                        f"[{format_timestamp(None)}] [ALERT] pole={pole_id} "
                        f"marked OFFLINE (no update for {self.offline_timeout} seconds)"
                    )
                    self.offline_poles.add(pole_id)
            time.sleep(1)

    def run(self):
        self.client.connect(self.broker, self.port, keepalive=self.keepalive)
        self.client.loop_start()

        watcher = threading.Thread(target=self.watch_offline_poles, daemon=True)
        watcher.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print(f"[{format_timestamp(None)}] Shutting down monitor...")
        finally:
            self.stop_event.set()
            self.client.loop_stop()
            self.client.disconnect()


def parse_args():
    parser = argparse.ArgumentParser(description="Central MQTT monitor for smart-city poles")
    parser.add_argument("--broker", default="localhost", help="MQTT broker address")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--keepalive", type=int, default=10, help="MQTT keepalive in seconds")
    parser.add_argument(
        "--offline-timeout",
        type=int,
        default=10,
        help="Seconds without telemetry before a pole is marked OFFLINE",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    monitor = PoleMonitor(
        broker=arguments.broker,
        port=arguments.port,
        keepalive=arguments.keepalive,
        offline_timeout=arguments.offline_timeout,
    )
    monitor.run()