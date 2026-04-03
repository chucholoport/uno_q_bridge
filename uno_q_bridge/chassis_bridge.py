#!/usr/bin/env python3

"""
ROS 2 node that bridges ROS topics with an STM32-based controller
through an Arduino UNO Q Router using MessagePack RPC.

Responsibilities:
- Forward /cmd_vel (Twist) directly to STM32
- Receive encoder feedback from STM32
- Publish encoder data to ROS

No kinematics or control logic is implemented here.
"""

import socket
import threading
import msgpack

import rclpy
from rclpy.node import Node

from geometry_msgs.msg import Twist
from std_msgs.msg import Int32MultiArray
from std_msgs.msg import Float32MultiArray


class UnoQBridge(Node):
    """Bridge node for high-level command forwarding and encoder feedback."""

    SOCKET_PATH = "/var/run/arduino-router.sock"

    def __init__(self) -> None:
        """Initialize ROS interfaces, socket, and threads."""
        super().__init__('uno_q_bridge')

        self._request_id = 0
        self._socket = None
        self._connected = False

        # ROS interfaces
        self._cmd_sub = self.create_subscription(
            Twist,
            'cmd_vel',
            self._cmd_vel_callback,
            10
        )

        self._encoder_pub = self.create_publisher(
            Int32MultiArray,
            'wheel_ticks',
            10
        )

        self._velocity_pub = self.create_publisher(
            Float32MultiArray,
            'wheel_velocities',
            10
        )

        self._connect_socket()

        self._rx_thread = threading.Thread(
            target=self._rx_loop,
            daemon=True
        )
        self._rx_thread.start()

        self.get_logger().info("UNO Q Bridge node started")

    def _connect_socket(self) -> None:
        """
        Establish connection to the UNIX socket.
        """
        try:
            self._socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self._socket.settimeout(1.0)
            self._socket.connect(self.SOCKET_PATH)
            self._connected = True

            self.get_logger().info("Connected to Arduino router")

        except OSError as exc:
            self._connected = False
            self.get_logger().error(f"Socket connection failed: {exc}")

    def _reconnect(self) -> None:
        """
        Attempt to reconnect to the socket.
        """
        self.get_logger().warning("Reconnecting...")

        try:
            if self._socket:
                self._socket.close()
        except Exception:
            pass

        self._connect_socket()

    def _next_request_id(self) -> int:
        """
        Generate a new RPC request ID.
        
        Returns:
            int: Unique request ID.
        """
        self._request_id += 1
        return self._request_id

    def _send_rpc_request(self, method: str, params: list) -> None:
        """
        Send a MessagePack RPC request.
        
        Args:
            method (str): RPC method name.
            params (list): List of parameters for the RPC call.
        """
        if not self._connected:
            self._reconnect()
            return

        request = [0, self._next_request_id(), method, params]

        try:
            packed = msgpack.packb(request)
            self._socket.sendall(packed)

        except OSError as exc:
            self.get_logger().error(f"Send failed: {exc}")
            self._connected = False

    def _cmd_vel_callback(self, msg: Twist) -> None:
        """
        Forward Twist command directly to STM32.

        Args:
            msg (Twist): Velocity command.
        """
        linear_x = msg.linear.x
        angular_z = msg.angular.z

        self.get_logger().debug(
            f"Forwarding cmd_vel -> vx: {linear_x:.3f}, wz: {angular_z:.3f}"
        )

        self._send_rpc_request(
            "set_cmd_vel",
            [linear_x, angular_z]
        )

    def _rx_loop(self) -> None:
        """
        Continuously receive incoming messages.
        """
        unpacker = msgpack.Unpacker(raw=False)

        while rclpy.ok():
            if not self._connected:
                self._reconnect()
                continue

            try:
                data = self._socket.recv(1024)

                if not data:
                    self._connected = False
                    continue

                unpacker.feed(data)

                for msg in unpacker:
                    self._handle_incoming(msg)

            except socket.timeout:
                continue

            except OSError as exc:
                self.get_logger().error(f"Receive failed: {exc}")
                self._connected = False

    def _handle_incoming(self, msg) -> None:
        """
        Handle incoming messages from router.

        Expected format (MessagePack notification):
        [type, method, params]
        """
        try:
            if isinstance(msg, list):
                msg_type = msg[0]

                # Notification (fire-and-forget from MCU)
                if msg_type == 2 and len(msg) == 3:
                    method = msg[1]
                    params = msg[2]

                    if method == "encoder_update":
                        self._publish_encoders(params)

        except Exception as exc:
            self.get_logger().error(f"Invalid message: {exc}")

    def _publish_encoders(self, data: list) -> None:
        """
        Publish encoder ticks and wheel velocities.

        Args:
            data (list): [left_ticks, right_ticks, vel_left, vel_right]
        """
        try:
            if len(data) != 4:
                self.get_logger().warning("Invalid encoder packet size")
                return

            left_ticks, right_ticks, vel_left, vel_right = data

            # Publish ticks
            ticks_msg = Int32MultiArray()
            ticks_msg.data = [int(left_ticks), int(right_ticks)]
            self._encoder_pub.publish(ticks_msg)

            # Publish velocities
            vel_msg = Float32MultiArray()
            vel_msg.data = [float(vel_left), float(vel_right)]
            self._velocity_pub.publish(vel_msg)

        except Exception as exc:
            self.get_logger().error(f"Publish failed: {exc}")

    def destroy_node(self):
        """
        Clean shutdown.
        """
        try:
            if self._socket:
                self._socket.close()
        except Exception:
            pass

        super().destroy_node()


def main(args=None) -> None:
    """Initialize ROS 2 and run the node."""
    rclpy.init(args=args)

    node = UnoQBridge()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()