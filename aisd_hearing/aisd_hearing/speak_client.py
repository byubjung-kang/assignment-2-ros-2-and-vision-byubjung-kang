
#!/usr/bin/env python

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node


class SpeakClient(Node):
    def __init__(self):
        super().__init__('speak_client')

        # Create a client for the speak service.
        self.cli = self.create_client(Speak, 'speak')

        # Wait until the speak service becomes available.
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info(
                'service not available, waiting again...')

        # Create a service request object.
        self.req = Speak.Request()

        # Subscribe to the recognized words from WordsPublisher.
        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            10)

        self.subscription  # prevent unused variable warning



    def listener_callback(self, msg):

        # Display the recognized words.
        self.get_logger().info('I heard tgk: "%s"' % msg.data)

        # Send a request without blocking the callback.
        self.send_request('I heard: "%s"' % msg.data)

    def send_request(self, text):

        # Create a new service request.
        request = Speak.Request()
        request.words = text

        # Send the request asynchronously.
        self.future = self.cli.call_async(request)

        # Process the response when it becomes available.
        self.future.add_done_callback(self.response_callback)

    def response_callback(self, future):

        try:
            # Get the completed service response.
            response = future.result()

            self.get_logger().info(
                'I got tgk: "%s"' % response.response)

        except Exception as e:
            self.get_logger().error(
                'Service call failed: %s' % str(e))


def main(args=None):

    # Initialize ROS 2.
    rclpy.init(args=args)

    # Create the SpeakClient node.
    speak_client = SpeakClient()

    # Keep the node running.
    rclpy.spin(speak_client)

    # Release resources and shut down ROS 2.
    speak_client.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
