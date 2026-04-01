# uno_q_bridge

ROS 2 Jazzy package that bridges high-level ROS topics with an **Arduino UNO Q Router** using a UNIX domain socket and MessagePack RPC.

---

## Overview

`uno_q_bridge` enables communication between ROS 2 nodes and an Arduino UNO Q running the **Arduino Router firmware**, using the UNIX socket interface exposed by the system.

The node translates ROS messages into **MessagePack-RPC requests**, which are sent to the Arduino via:

```bash
/var/run/arduino-router.sock
```

This approach provides:

* Low-latency IPC (no serial parsing required)
* Structured communication via RPC
* Clean separation between ROS logic and hardware control

---

## Dependencies

* `jazzy-ros-base`
* `ros-jazzy-rclpy`
* `ros-jazzy-std-msgs`
* `python3`
* `python3-msgpack`

---

## Arduino UNO Q Router Interface

This package relies on the UNIX socket interface described in the official Arduino documentation:

[**Arduino UNO Q – UNIX Socket Interface (Advanced)**](https://docs.arduino.cc/tutorials/uno-q/user-manual/#interacting-via-unix-socket-advanced)

### Key Concepts

* The Arduino Router exposes a UNIX socket:

  ```bash
  /var/run/arduino-router.sock
  ```

* Communication uses **MessagePack-RPC format**:

  ```text
  [type, msgid, method, params]
  ```

Where:

* `type = 0` → request
* `msgid` → arbitrary request ID
* `method` → string identifying the function
* `params` → array of arguments

---

## Example RPC Message

Turning the LED ON:

```python
request = [0, 1, "set_led_state", [True]]
```

Turning the LED OFF:

```python
request = [0, 1, "set_led_state", [False]]
```

---

## Node: uno_q_bridge

### Subscribed Topics

| Topic     | Type            | Description         |
| --------- | --------------- | ------------------- |
| `set_led` | `std_msgs/Bool` | LED control command |

---

### Behavior

When a message is received:

1. The node extracts the boolean value
2. Maps it to an RPC method (`set_led_state`)
3. Sends a MessagePack request via UNIX socket
4. Waits for and logs the response

---

## Running the Node

Source your workspace:

```bash
source install/setup.bash
```

Run the bridge:

```bash
ros2 run uno_q_bridge uno_q_bridge
```

---

## Testing

Publish a test message:

```bash
ros2 topic pub /set_led std_msgs/Bool "{data: true} --once"
```

You should observe:

* Log output from `uno_q_bridge`
* Response from Arduino Router
* LED state change on hardware

---

## Extending the Bridge

To support additional hardware (e.g., motors, encoders):

1. Define new ROS topics (e.g., `/cmd_vel`, `/set_pwm`)
2. Map them to RPC methods:

   ```python
   self._send_rpc_request("set_motor_speed", [left, right])
   ```
3. Implement corresponding handlers in Arduino firmware

---

## Notes

* Ensure the Arduino Router service is running and accessible
* Permissions may be required to access `/var/run/arduino-router.sock`
* Use `sudo` or configure user groups if necessary

---

## Known Limitations

* Blocking socket communication (can be improved with async I/O)
* Fixed RPC method mapping (no dynamic discovery)
* No retry mechanism on communication failure

---

## Author

**Jesus Salvador Lopez Ortega**

Digital Systems & Robotics Engineer, graduated from [Tecnologico de Monterrey Campus Queretaro](https://tec.mx/es/queretaro/)

Software & Robotics professor at [Universidad Politecnica de Santa Rosa](https://upsrj.edu.mx/)

**Contact:**
- [LinkedIn](https://www.linkedin.com/in/jesus-salvador-lopez-ortega/)
- [GitHub](https://github.com/chucholoport)
