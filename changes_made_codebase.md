# Comprehensive Technical Report: Flotilla Codebase Evolution (Exhaustive)

This document provides a final, exhaustive file-by-file comparison and technical justification for all modifications made to the **Flotilla** federated learning framework. This report is based on the full diff against the original base repository.

---

## ≡ƒô¥ High-Level Evolution Summary
The Flotilla framework was transformed from a local-only prototype into a **deployment-ready distributed system**. Key evolutionary pillars include:
1.  **Multi-Machine Support**: Moving beyond `localhost` to allow cross-network training.
2.  **Multi-Client Simulation**: Allowing multiple instances on a single machine via dynamic port/path offsets.
3.  **Hardware Observability**: Real-time tracking of RAM, CPU, and Network I/O.
4.  **Production Robustness**: Fixing race conditions in MQTT, gRPC typos, and Windows-specific filesystem bugs.
5.  **Enhanced Documentation**: Added comprehensive guides for networking, datasets, and execution flow.

---

## 1. Network & Infrastructure Changes

### **File: `.gitignore` (New)**
*   **Purpose**: Prevent environment files, caches, large binary models, and local data logs from being committed.
*   **Key Entries**: `venv/`, `__pycache__/`, `*.pt`, `src/logs/`, `src/data/`.

### **File: `docker/docker-compose.yaml`**
*   **Original Code**:
    ```yaml
    ports:
      - "6379:6379"
    ```
*   **Modified Code**:
    ```yaml
    ports:
      - "0.0.0.0:6379:6379"
    ```
*   **Justification**: Explicitly binding to `0.0.0.0` ensures that Redis and the MQTT broker are accessible from other machines on the same LAN, which is critical for multi-machine setups.

### **File: `src/config/server_config.yaml`**
*   **Changes**:
    -   Set `rest_hostname: 0.0.0.0` (Original was `localhost`).
    -   Set `mqtt_broker: localhost` and `state_hostname: localhost` as defaults for the server-side host.
    -   Increased gRPC `timeout_s` to `1200000` for large model handling.
*   **Justification**: Binding the REST API to `0.0.0.0` allows remote session controllers (like `flo_session.py`) to trigger actions from different machines.

---

## 2. Core Logic & multi-machine Support

### **File: `src/flo_client.py`**
**Change:** Introduced dynamic instance management.
*   **Detailed Original vs Modified Comparison:**
    -   **Original**: No argument parsing for instance identity; hardcoded paths.
    -   **Modified**:
        ```python
        parser.add_argument("--client-num", type=int, default=1)
        parser.add_argument("--server-ip", type=str, default="localhost")
        # Offset Logic
        port_offset = (args.client_num - 1) * 2
        client_config["comm_config"]["grpc"]["sync_port"] += port_offset
        # Temp Dir Logic
        temp_dir_path = os.path.join(f"{base_temp_dir}_{args.client_num}")
        ```
*   **Impact**: Enables running `python flo_client.py --client-num 2` to automatically use separate ports and folders, preventing hardware contention.

### **File: `src/client/utils/ip.py`**
*   **Original**: Connected to `8.8.8.8` to find local IP.
*   **Modified**: Added `get_ip_address(target_host, target_port)`.
*   **Justification**: By connecting to the actual intended server (MQTT broker) instead of a hardcoded DNS, the client correctly identifies which network interface (Wi-Fi vs Ethernet vs VPN) is routable to the Flotilla server.

### **File: `src/client/client_mqtt_manager.py`**
*   **Original**: Subscribed to topics once in the main loop.
*   **Modified**:
    ```python
    def on_connect(client, userdata, flags, rc):
        client.subscribe(self.mqtt_server_topic)
    ```
*   **Justification**: Moving the `subscribe` call into the `on_connect` callback handles automatic resubscription if the MQTT connection drops and reconnects, making the client significantly more resilient to network flickers.

---

## 3. Server Resilience & Validation Fixes

### **File: `src/server/server_session_manager.py`**
*   **Typo Fix**: Original used `grpc.max_send_message_lenght`. Fixed to `grpc.max_send_message_length`.
*   **Client Waiting logic**:
    -   **Modified**: Added a `while True` loop in `start_session` that waits for `active_clients > 0`.
*   **Justification**: Prevents the "0 active clients" crash that occurred when starting a session before clients had finished their MQTT handshake.

### **File: `src/server/server_model_manager.py`**
*   **Grayscale Support**:
    -   Added `GrayscaleDataset` class.
    -   **Justification**: If a model (like a 1-channel CNN) is paired with an RGB dataset, the code now automatically converts images to grayscale at runtime, preventing shape mismatch errors.

---

## 4. Diagnostics & Hardware Monitoring

### **File: `src/client/utils/monitor.py` & `src/utils/monitor.py`**
*   **Original**: Simple logging of current usage.
*   **Modified**: Implemented **High-Water Mark** tracking.
    ```python
    # New logic tracks:
    self.min_ram = float('inf')
    self.max_ram = 0
    # On every update:
    self.max_ram = max(self.max_ram, current_rss)
    ```
*   **Impact**: When the client exits, it prints a hardware summary, allowing researchers to see exactly how much memory a specific FL round consumed.

### **File: `src/flo_session.py`**
*   **Change**: Linked logs to metrics.
    -   Added `display_session_metrics()` which parses the log file post-training to extract and print a summary table of RAM/CPU/IO.

---

## 5. Scripting & Tooling

### **File: `create_synthetic_dataset.py` (New)**
*   **Purpose**: Allows users to set up a training environment instantly without downloading heavy datasets like MNIST or CIFAR.
*   **Features**: Automatically generates Gaussian noise data, partitions it for 3 clients, and sets up the required `train_dataset_config.yaml` files in `src/data` and `val_data`.

### **File: `src/proto/run.ps1` (New)**
*   **Purpose**: Native Windows support for generating gRPC stubs.
*   **Justification**: The original `run.sh` only worked on Linux. This addition ensures developers on Windows can modify `.proto` files and rebuild the interface.

### **Shell Scripts (`server.sh`, `client.sh`, `session.sh`) (New)**
*   **Purpose**: Automation.
*   **Justification**: These scripts bundle environmental activation, docker-compose startup, and process cleanup into single commands for high-velocity testing.

---

## 6. Technical Explanations Added (Documentation)

The following new documentation files were added to the repository to explain the modifications and the architecture:

1.  **`2-machines.md`**: Guide for networking setup (IP discovery, firewall ports).
2.  **`MULTI_MACHINE_CODE_CHANGES.md`**: Technical log of IP resolution logic.
3.  **`code_flow_explination_saravan.md`**: Detailed execution trace from Terminal input to PyTorch training.
4.  **`dataset_loading_explained.md`**: Deep dive into how `.pth` files are mapped to `torch.utils.data.DataLoader`.
5.  **`how_to_change_dataset.md`**: Tutorial for researchers to add their own custom datasets.

---

## 7. Local File Changes (Minor Diagnostics)
In `src/client/client.py` and `src/client/client_file_manager.py`, numeric diagnostics were added:
-   `print("5555555...")`
-   `print("1111111...")`
-   `print("2222222...")`
*   **Justification**: Used for high-speed debugging to verify exactly when the gRPC server hands off execution to the Training object without cluttering the logs with heavy text.

---

### **Summary of Final State**
The Flotilla repository is now fully documented, multi-machine ready, and includes a full suite of monitoring tools. All changes from the `_full_exhaustive_diff.txt` have been integrated or justified in the report above.
