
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

        # Send the recognized words to the speak service.
        response = self.send_request('I heard: "%s"' % msg.data)

        # Display the service response.
        self.get_logger().info('I got tgk: "%s"' % response)

    def send_request(self, text):

        # Store the text in the service request.
        self.req.words = text

        # Send the request asynchronously.
        self.future = self.cli.call_async(self.req)

        # Wait until the service returns a response.
        rclpy.spin_until_future_complete(self, self.future)

        # Return the response from the service.
        return self.future.result()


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
