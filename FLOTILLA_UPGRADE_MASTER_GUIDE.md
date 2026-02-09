# ≡ƒÜ¬ Flotilla Upgrade Master Guide (Saravana Edition)

This is the definitive guide to transforming a fresh clone of the original [dream-lab/flotilla](https://github.com/dream-lab/flotilla) repository into the robust, distributed, and multi-machine capable **flo_up** system.

---

## ≡ƒôé Phase 1: Setup & Whole-File Swaps

The most efficient way to upgrade is to **replace these specific files entirely** from your `flo_up` repository to the new clone. These contain too many diagnostic/logic changes to edit manually.

### **1. Copy These Files Entirely (Overwrite):**
*   **The Command Engine**: `src/flo_session.py` (Contains the Metrics Dashboard).
*   **The Model Loader**: `src/server/server_file_manager.py` (Contains dynamic imports).
*   **The Selection Fix**: `src/server/clientselection/client_selection_all_clients.py`.
*   **The IP Logic**: `src/client/utils/ip.py`.
*   **The Monitor**: `src/utils/monitor.py`.

### **2. Add These New Utility Files:**
*   **Automation**: `server.sh`, `client.sh`, `session.sh`.
*   **Data Generation**: `create_synthetic_dataset.py`, `src/scripts/generate_mnist_train.py`, `src/scripts/generate_mnist_test.py`.
*   **Infrastructure**: `requirements.txt`, `src/proto/run.ps1`.

### **2. YAML System Config Updates**
Update `config/server_config.yaml` and `config/client_config.yaml`:
*   **Server**: Set `rest_hostname: "0.0.0.0"` and increase gRPC `timeout_s` to `1200000`.
*   **Client**: Ensure `datasets_dir_path` points to `src/data`.

---

## ≡ƒöÑ Phase 2: Core Code Replacements

Follow these side-by-side blocks to modify the original logic.

### **1. `src/flo_client.py` (Multi-Client & Remote Support)**
**🔍 Find (Original):**
```python
parser = argparse.ArgumentParser()
parser.add_argument("-m", "--monitor", action="store_true", default=False)
args = parser.parse_args()

client_config = OpenYaML("config/client_config.yaml")
```
**Γ£à Replace With:**
```python
parser = argparse.ArgumentParser()
parser.add_argument("-m", "--monitor", action="store_true", default=False)
parser.add_argument("--client-num", type=int, default=1)
parser.add_argument("--server-ip", type=str, default="localhost")
args = parser.parse_args()

client_num = args.client_num
client_config = OpenYaML(os.path.join("config", "client_config.yaml"))

# Dynamic Port & Path Offsets
port_offset = (client_num - 1) * 2
client_config["comm_config"]["grpc"]["sync_port"] += port_offset
client_config["comm_config"]["grpc"]["async_port"] += port_offset
client_config["general_config"]["temp_dir_path"] += f"_{client_num}"

if args.server_ip != "localhost":
    client_config["comm_config"]["mqtt"]["mqtt_broker"] = args.server_ip
```

### **2. `src/flo_server.py` (IP Connectivity)**
**🔍 Find (Original):**
```python
def main():
    print("Starting FLo_Server")
    # ...
    serve(app, host=server_config["comm_config"]["restful"]["rest_hostname"] ... )
```
**Γ£à Replace With:**
```python
def main():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        server_ip = s.getsockname()[0]
        print(f"\nSERVER IP: {server_ip}\n")
    except: pass

    # ... initialize flo_server ...
    serve(app, host="0.0.0.0", port=server_config["comm_config"]["restful"]["rest_port"])
```

### **3. `src/server/server_session_manager.py` (The Exit/Crash Fix)**
**🔍 Find (Original):**
```python
async def start_session(self):
    active_clients = self.get_active_clients()
```
**Γ£à Replace With:**
```python
async def start_session(self):
    while True:
        active_clients = self.get_active_clients()
        if len(active_clients) > 0: break
        print("Waiting for clients via MQTT...")
        await asyncio.sleep(3)
```

---

## Γæ┐ Phase 3: Stability & Version Compatibility

### **1. MQTT Resubscription (`src/client/client_mqtt_manager.py`)**
**🔍 Find (Original):**
```python
def on_connect(client, userdata, flags, rc):
    print("Connected with result code "+str(rc))
```
**Γ£à Replace With:**
```python
def on_connect(client, userdata, flags, rc):
    print(f"Connected to Broker! Result code: {rc}")
    # CRITICAL: Re-subscribe on every connection (Fixes Wi-Fi flicker)
    client.subscribe(self.mqtt_server_topic)
```

### **2. Python 3 Aggregation Fix (`src/server/aggregation/aggregator_fedavg.py`)**
**🔍 Find (Original):**
```python
finished_clients = aggregator_state.keys()
```
**Γ£à Replace With:**
```python
finished_clients = list(aggregator_state.keys()) # Required for Python 3 index compatibility
```

### **3. PyTorch 2.x Safe-Loading Fix (`src/client/client_dataset_loader.py`)**
**🔍 Find (Original):**
```python
data = torch.load(file_path)
```
**Γ£à Replace With:**
```python
# weights_only=False is required for loading custom pickled datasets in PyTorch 2.x
data = torch.load(file_path, weights_only=False)
```

### **4. Global Stability Fix (The Typo)**
**Action**: Search the **entire project** (use Ctrl+Shift+F)
*   **Search for:** `max_send_message_lenght`
*   **Replace with:** `max_send_message_length`

---

## 📊 Phase 4: Observability & Logging

### **1. Windows Path Normalization (`src/utils/logger.py`)**
**🔍 Find (Original):**
```python
log_path = os.path.join(self.log_dir, self.log_name)
```
**Γ£à Replace With:**
```python
# Normalized paths to prevent Windows index/escape crashes
log_path = os.path.join(self.log_dir, self.log_name).replace("\\", "/")
```

### **2. High-Water Mark RAM Monitoring (`src/utils/monitor.py`)**
**🔍 Find (Original):**
```python
def __init__(self, client_id, pid):
    # ... other initialization ...
```
**Γ£à Add to Constructor:**
```python
    self.max_ram = 0
```
**🔍 Find in Loop (Original):**
```python
memory_rss = process.memory_info().rss
```
**Γ£à Add below it:**
```python
current_usage_mb = memory_rss / (1024 * 1024)
self.max_ram = max(self.max_ram, current_usage_mb)
```

---
**Congratulations!** Following these steps ensures your Flotilla instance is distributed-ready, resilient to hardware failures, and compatible with modern Python/PyTorch environments.
