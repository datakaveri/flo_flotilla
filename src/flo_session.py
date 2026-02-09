"""
Authors: Prince Modi, Roopkatha Banerjee, Yogesh Simmhan
Copyright 2023 Indian Institute of Science
Licensed under the Apache License, Version 2.0
"""

import argparse
import os
import pprint
import sys
from datetime import datetime
from uuid import uuid4

import requests
import yaml


def display_session_metrics(session_id):
    """Display monitoring metrics for the completed session"""

    log_path = os.path.join("logs", f"flotilla_{session_id}.log")

    if not os.path.exists(log_path):
        print(f"\n⚠️  Log file not found: {log_path}")
        print("Run server/client with --monitor flag to collect metrics.")
        return

    metrics = {
        'min_ram_mb': float('inf'),
        'max_ram_mb': 0,
        'min_disk_mb': float('inf'),
        'max_disk_mb': 0,
        'avg_cpu': [],
        'memory_samples': [],
        'disk_samples': [],
        'start_time': None,
        'end_time': None,
        'total_network_sent_mb': 0,
        'total_network_recv_mb': 0
    }

    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split(',')
                if len(parts) < 3:
                    continue

                timestamp_str = parts[0]
                message_type = parts[1]

                # ---- Time Tracking ----
                try:
                    timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S.%f')
                    if metrics['start_time'] is None:
                        metrics['start_time'] = timestamp
                    metrics['end_time'] = timestamp
                except:
                    pass

                # ---- RAM Usage ----
                if 'MEMORY_USAGE_PHYSICAL' in message_type:
                    try:
                        mem_mb = float(parts[2]) / (1024 * 1024)
                        metrics['memory_samples'].append(mem_mb)
                        metrics['min_ram_mb'] = min(metrics['min_ram_mb'], mem_mb)
                        metrics['max_ram_mb'] = max(metrics['max_ram_mb'], mem_mb)
                    except:
                        pass

                # ---- Disk Usage ----
                elif 'DISK_USAGE' in message_type:
                    try:
                        disk_mb = float(parts[2]) / (1024 * 1024)
                        metrics['disk_samples'].append(disk_mb)
                        metrics['min_disk_mb'] = min(metrics['min_disk_mb'], disk_mb)
                        metrics['max_disk_mb'] = max(metrics['max_disk_mb'], disk_mb)
                    except:
                        pass

                # ---- CPU Usage ----
                elif 'CPU_USAGE' in message_type:
                    try:
                        metrics['avg_cpu'].append(float(parts[2]))
                    except:
                        pass

                # ---- Network I/O ----
                elif 'TOTAL_NETWORK_IO' in message_type:
                    try:
                        values = parts[2].split(',')
                        metrics['total_network_sent_mb'] = float(values[0])
                        metrics['total_network_recv_mb'] = float(values[1])
                    except:
                        pass

    except Exception as e:
        print(f"\n⚠️  Error reading log file: {e}")
        return

    # ---- Total Execution Time ----
    total_time = None
    if metrics['start_time'] and metrics['end_time']:
        total_time = (metrics['end_time'] - metrics['start_time']).total_seconds()

    # ---- Averages ----
    avg_cpu_percent = sum(metrics['avg_cpu']) / len(metrics['avg_cpu']) if metrics['avg_cpu'] else 0
    avg_ram_mb = sum(metrics['memory_samples']) / len(metrics['memory_samples']) if metrics['memory_samples'] else 0
    avg_disk_mb = sum(metrics['disk_samples']) / len(metrics['disk_samples']) if metrics['disk_samples'] else 0

    if metrics['min_ram_mb'] == float('inf'):
        metrics['min_ram_mb'] = 0
    if metrics['min_disk_mb'] == float('inf'):
        metrics['min_disk_mb'] = 0

    has_monitoring = metrics['memory_samples'] or metrics['disk_samples'] or metrics['avg_cpu']

    if not has_monitoring:
        print("\n" + "="*70)
        print("⚠️  NO MONITORING DATA FOUND")
        print("="*70)
        return

    print("\n" + "="*70)
    print("📊 SESSION MONITORING METRICS")
    print("="*70)
    print(f"Session ID: {session_id}")

    if total_time:
        minutes = int(total_time // 60)
        seconds = total_time % 60
        print(f"\n⏱️  Total Execution Time: {total_time:.2f}s ({minutes}m {seconds:.1f}s)")

    print(f"\n💾 RAM Usage:")
    print(f"   Min: {metrics['min_ram_mb']:.2f} MB")
    print(f"   Max: {metrics['max_ram_mb']:.2f} MB")
    if avg_ram_mb:
        print(f"   Avg: {avg_ram_mb:.2f} MB")

    print(f"\n💿 Disk Usage:")
    print(f"   Min: {metrics['min_disk_mb']:.2f} MB")
    print(f"   Max: {metrics['max_disk_mb']:.2f} MB")
    if avg_disk_mb:
        print(f"   Avg: {avg_disk_mb:.2f} MB")

    if avg_cpu_percent:
        print(f"\n🖥️  Avg CPU Usage: {avg_cpu_percent:.2f}%")

    if metrics['total_network_sent_mb'] or metrics['total_network_recv_mb']:
        print(f"\n🌐 Network I/O:")
        print(f"   Sent:     {metrics['total_network_sent_mb']:.2f} MB")
        print(f"   Received: {metrics['total_network_recv_mb']:.2f} MB")

    print("="*70 + "\n")


# ------------------- ARGPARSE + SESSION EXECUTION -------------------

parser = argparse.ArgumentParser(description="Submit a job to a Federated Learning Server")

parser.add_argument("config_path", type=str)
parser.add_argument("--file", action="store_true", default=False)
parser.add_argument("--restore", action="store_true", default=False)
parser.add_argument("--revive", action="store_true", default=False)

if "--restore" in sys.argv or "--revive" in sys.argv or "--file" in sys.argv:
    parser.add_argument("--session_id", type=str, required=True)

parser.add_argument("--server-ip", type=str, default="0.0.0.0")
parser.add_argument("--server-port", type=int, default=12345)
parser.add_argument("--federated_server_endpoint", type=str)

args = parser.parse_args()

endpoint = args.federated_server_endpoint if args.federated_server_endpoint else f"{args.server_ip}:{args.server_port}"
api_url = f"http://{endpoint}/execute_command"

federated_learning_config = {"session_id": str(uuid4())}

with open(args.config_path) as file:
    federated_learning_config["federated_learning_config"] = yaml.safe_load(file)

federated_learning_config["restore"] = args.restore
federated_learning_config["revive"] = args.revive
federated_learning_config["file"] = args.file

if args.restore or args.revive or args.file:
    federated_learning_config["session_id"] = args.session_id

try:
    pprint.pprint(federated_learning_config)
    print(f"\n[FLOW] Sending POST request to {api_url}")
    response = requests.post(api_url, json=federated_learning_config)

    if response.status_code == 200:
        print("[FLOW] Request successful!")
        print("Response JSON:", response.json())

        session_id = federated_learning_config["session_id"]
        display_session_metrics(session_id)
    else:
        print(f"[FLOW] Request failed with status code {response.status_code}")
        print("Response JSON:", response.json())

except requests.exceptions.ConnectionError:
    print(f"\n[ERROR] Could not connect to Flotilla Server at {api_url}")
except Exception as e:
    print(f"\n[ERROR] An unexpected error occurred: {e}")
